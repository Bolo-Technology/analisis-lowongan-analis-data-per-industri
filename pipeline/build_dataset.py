"""Bangun snapshot bersih hari 3: `data/clean/postings.parquet` + artefak audit.

Pipeline:
1. Baca JSONL interim (1.029 record unik).
2. Petakan industri per perusahaan (override -> nama -> aturan teks).
3. Parse lokasi (kota/negara/benua/region).
4. Dedup lintas portal (company+title eksak, fuzzy 85/90/95, guard level/req-id).
5. Tulis Parquet + CSV audit + ringkasan JSON.

Raw data tidak pernah diubah; semua turunan ditulis ke `data/clean/`.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import pandas as pd

from mapping.industry_rules import OTHER, is_staffing
from mapping.location_rules import parse_location
from mapping.overrides import load_overrides
from pipeline.dataset import read_rows, prepare
from pipeline.dedup import find_duplicates, sensitivity
from pipeline.industry import assign_industries
from scraper.config import ROOT_DIR

TAXONOMY_PATH = ROOT_DIR / "mapping" / "industry_taxonomy.csv"
CLEAN_DIR = ROOT_DIR / "data" / "clean"


def industry_ids() -> dict[str, int]:
    taxonomy = pd.read_csv(TAXONOMY_PATH)
    return {str(name): int(i) for name, i in zip(taxonomy["industry_name"], taxonomy["industry_id"])}


def build(threshold: int = 90, window_days: int = 14, block_by_company: bool = False) -> dict:
    records = prepare(read_rows())
    overrides = load_overrides()
    companies = assign_industries(records, overrides)
    dedup = find_duplicates(
        records, threshold=threshold, window_days=window_days, block_by_company=block_by_company
    )
    sens = sensitivity(
        records, window_days=window_days, block_by_company=block_by_company
    )
    ids = industry_ids()

    group_of: dict[str, int] = {}
    for group_id, members in enumerate(sorted(dedup.groups.values(), key=lambda m: m[0]), start=1):
        for rid in members:
            group_of[rid] = group_id

    rows: list[dict] = []
    for record in records:
        company = companies[record["company_key"]]
        location = parse_location(record.get("location_raw"))
        industry_name = company.industry
        rows.append(
            {
                "record_id": record["record_id"],
                "source": record.get("source"),
                "source_job_id": record.get("source_job_id"),
                "job_url": record.get("url"),
                "title_raw": record.get("title_raw"),
                "company_name_raw": record.get("company_name_raw"),
                "company_key": record["company_key"],
                "location_raw": record.get("location_raw"),
                "city": location.city,
                "country": location.country or "Unknown",
                "country_code": location.country_code,
                "continent": location.continent,
                "region_group": location.region_group,
                "is_multi_country": location.is_multi_country,
                "posted_date": record.get("posted_date_parsed"),
                "posted_date_raw": record.get("posted_date"),
                "scraped_at": record.get("scraped_at_parsed"),
                "run_id": record.get("run_id"),
                "role_family": record.get("role_family"),
                "seniority": record.get("seniority"),
                "work_mode": record.get("work_mode_raw") or "Unknown",
                "salary_min": record.get("salary_min"),
                "salary_max": record.get("salary_max"),
                "salary_currency": record.get("salary_currency"),
                "salary_period": record.get("salary_period"),
                "salary_usd_est": record.get("salary_usd_est"),
                "description_chars": record.get("description_chars"),
                "portal_category_raw": record.get("portal_category_raw"),
                "portal_level_raw": record.get("portal_level_raw"),
                "industry_id": ids.get(industry_name),
                "industry_name": industry_name,
                "industry_source": company.source,
                "industry_confidence": company.confidence,
                "industry_raw": company.industry_raw,
                "is_staffing": is_staffing(record.get("company_name_raw")),
                "dedup_group_id": group_of.get(record["record_id"]),
                "is_duplicate": bool(dedup.is_duplicate.get(record["record_id"], False)),
            }
        )

    frame = pd.DataFrame(rows)
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    parquet_path = CLEAN_DIR / "postings.parquet"
    frame.to_parquet(parquet_path, index=False)

    # --- artefak audit -----------------------------------------------------
    company_rows = []
    for key, company in sorted(companies.items(), key=lambda item: item[1].company_name.lower()):
        company_rows.append(
            {
                "company_key": key,
                "company_name": company.company_name,
                "industry_name": company.industry,
                "industry_source": company.source,
                "industry_confidence": company.confidence,
                "industry_score": company.score,
                "runner_up": company.runner_up,
                "n_postings": company.n_postings,
                "industry_raw": company.industry_raw,
            }
        )
    pd.DataFrame(company_rows).to_csv(CLEAN_DIR / "company_industry.csv", index=False)

    pair_rows = []
    by_id = {r["record_id"]: r for r in records}
    for pair in sorted(dedup.pairs, key=lambda p: -p.score):
        left, right = by_id[pair.left], by_id[pair.right]
        pair_rows.append(
            {
                "record_id_a": pair.left,
                "record_id_b": pair.right,
                "company_a": left.get("company_name_raw"),
                "company_b": right.get("company_name_raw"),
                "title_a": left.get("title_raw"),
                "title_b": right.get("title_raw"),
                "source_a": left.get("source"),
                "source_b": right.get("source"),
                "location_a": left.get("location_raw"),
                "location_b": right.get("location_raw"),
                "posted_a": left.get("posted_date"),
                "posted_b": right.get("posted_date"),
                "day_gap": pair.day_gap,
                "score": pair.score,
                "company_score": pair.company_score,
                "title_score": pair.title_score,
                "kind": pair.kind,
            }
        )
    pd.DataFrame(pair_rows).to_csv(CLEAN_DIR / "dedup_pairs.csv", index=False)

    industry_counts = Counter(frame["industry_name"])
    source_counts = Counter(frame["industry_source"])
    summary = {
        "n_postings": int(len(frame)),
        "n_companies": int(frame["company_key"].nunique()),
        "n_duplicates": int(frame["is_duplicate"].sum()),
        "n_unique_for_analysis": int(len(frame) - frame["is_duplicate"].sum()),
        "n_groups": int(frame["dedup_group_id"].nunique()),
        "dedup_threshold": threshold,
        "dedup_window_days": window_days,
        "dedup_blocked_by_company": bool(block_by_company),
        "dedup_sensitivity": sens,
        "unknown_industry_postings": int(industry_counts.get(OTHER, 0)),
        "unknown_industry_share": round(industry_counts.get(OTHER, 0) / len(frame), 4),
        "industry_source_counts": dict(source_counts),
        "industry_counts": dict(industry_counts.most_common()),
        "source_counts": dict(Counter(frame["source"]).most_common()),
        "role_counts": dict(Counter(frame["role_family"]).most_common()),
        "region_counts": dict(Counter(frame["region_group"]).most_common()),
        "country_counts": dict(Counter(frame["country"]).most_common(15)),
        "salary_coverage": round(float(frame["salary_currency"].notna().mean()), 4),
        "date_min": str(frame["posted_date"].min()),
        "date_max": str(frame["posted_date"].max()),
        "stale_over_30d": int((pd.Timestamp("2026-11-26") - pd.to_datetime(frame["posted_date"])).dt.days.gt(30).sum()),
    }

    summary["by_source"] = {}
    for source, group in frame.groupby("source"):
        summary["by_source"][str(source)] = {
            "n_postings": int(len(group)),
            "n_companies": int(group["company_key"].nunique()),
            "date_min": str(group["posted_date"].min()),
            "date_max": str(group["posted_date"].max()),
            "unknown_industry_share": round(float((group["industry_name"] == OTHER).mean()), 4),
            "industry_counts": dict(Counter(group["industry_name"]).most_common(8)),
            "role_counts": dict(Counter(group["role_family"]).most_common()),
        }

    recent_cutoff = pd.Timestamp("2026-10-27")
    recent = frame[pd.to_datetime(frame["posted_date"]) >= recent_cutoff]
    summary["last_30d"] = {
        "cutoff": str(recent_cutoff.date()),
        "n_postings": int(len(recent)),
        "unknown_industry_share": round(float((recent["industry_name"] == OTHER).mean()), 4) if len(recent) else None,
        "industry_counts": dict(Counter(recent["industry_name"]).most_common(8)),
        "role_counts": dict(Counter(recent["role_family"]).most_common()),
        "source_counts": dict(Counter(recent["source"]).most_common()),
    }
    (CLEAN_DIR / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Bangun dataset bersih hari 3")
    parser.add_argument("--threshold", type=int, default=90, help="ambang dedup fuzzy")
    parser.add_argument("--window-days", type=int, default=14, help="jendela tanggal dedup")
    parser.add_argument(
        "--block-by-company",
        action="store_true",
        help="batasi perbandingan fuzzy pada blok perusahaan yang sama (untuk snapshot besar)",
    )
    args = parser.parse_args()
    summary = build(
        threshold=args.threshold,
        window_days=args.window_days,
        block_by_company=args.block_by_company,
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()