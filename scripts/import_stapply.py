"""Impor Parquet Stapply 2026 hasil ekstraksi ke JSONL interim.

Input : data/raw/stapply/stapply_data_roles_2026.parquet
Output: data/interim/stapply/<date>/postings_<run_id>.jsonl

Pemetaan mengikuti bentuk record yang sama dengan scraper portal sehingga pipeline
pembersihan, dedup, dan industri yang ada dapat memakainya tanpa perubahan.

Catatan
-------
- Stapply adalah snapshot lowongan yang *masih terbuka*. `posted_at` adalah tanggal
  publikasi asli, jadi bulan yang lebih lama kurang terwakili (bias survivorship).
  Ini dicatat di ringkasan dan harus dinyatakan di README/dashboard.
- `department`/`job_category` adalah kategori pekerjaan, bukan industri perusahaan.
  Nilainya disimpan sebagai `portal_category_raw`, tidak pernah sebagai industri.
- Deskripsi diredaksi dan dipotong sampai 5.000 karakter untuk lapisan interim;
  Parquet mentah menyimpan hingga 20.000 karakter untuk audit.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scraper.filters import match_role, normalize_title  # noqa: E402
from scraper.text import html_to_text, redact_pii  # noqa: E402

DEFAULT_INPUT = ROOT_DIR / "data" / "raw" / "stapply" / "stapply_data_roles_2026.parquet"
MAX_DESCRIPTION_CHARS = 5000

SALARY_PERIOD_MAP = {
    "annual": "yearly", "annually": "yearly", "per year": "yearly",
    "year": "yearly", "yearly": "yearly",
    "per month": "monthly", "month": "monthly", "monthly": "monthly",
    "per hour": "hourly", "hour": "hourly", "hourly": "hourly",
    "per day": "daily", "day": "daily", "daily": "daily",
}

COUNTRY_DUP_RE = re.compile(r"\b([A-Z]{2})\s+\1\b")


def sha16(value: str) -> str:
    return hashlib.sha1(value.encode("utf-8")).hexdigest()[:16]


def is_missing(value: Any) -> bool:
    """True untuk None, NaN, pd.NA, dan sentinel missing pandas lainnya."""
    if value is None:
        return True
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def get_text(row: pd.Series, key: str) -> str | None:
    value = row.get(key)
    if is_missing(value):
        return None
    text = str(value).strip()
    return text or None


def parse_number(value: Any) -> float | None:
    if is_missing(value):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number > 0 else None


def normalize_period(value: Any) -> str | None:
    if is_missing(value):
        return None
    text = str(value).strip().lower()
    return SALARY_PERIOD_MAP.get(text, text[:20] or None)


def clean_location(value: Any) -> str | None:
    if is_missing(value):
        return None
    text = str(value).strip()
    if not text:
        return None
    text = COUNTRY_DUP_RE.sub(r"\1", text)
    text = re.sub(r"\s+", " ", text)
    return text


def work_mode(row: pd.Series) -> str:
    remote = row.get("is_remote")
    if remote is True:
        return "Remote"
    text = (get_text(row, "workplace_type") or "").lower()
    if "remote" in text:
        return "Remote"
    if "hybrid" in text:
        return "Hybrid"
    if "on-site" in text or "onsite" in text or "on site" in text:
        return "On-site"
    return "Unknown"


def clean_company(value: Any) -> str | None:
    if is_missing(value):
        return None
    text = str(value).strip()
    if not text or text.lower() in {"non renseigné", "non renseigne", "unknown", "n/a", "na"}:
        return None
    return text


def to_record(row: pd.Series, run_id: str, scraped_at: str) -> dict[str, Any] | None:
    title = get_text(row, "title") or ""
    company = clean_company(row.get("company"))
    url = get_text(row, "url") or ""
    posted = get_text(row, "posted_at") or ""
    if not (title and company and url and posted):
        return None

    posted_date = posted[:10]
    try:
        datetime.fromisoformat(posted_date)
    except ValueError:
        return None

    role = match_role(title)
    if role is None:
        return None

    source_job_id = get_text(row, "global_id") or get_text(row, "uuid") or sha16(url)

    description = html_to_text(get_text(row, "description") or "")[:MAX_DESCRIPTION_CHARS]
    description, pii_counts = redact_pii(description)

    category = get_text(row, "department") or get_text(row, "job_category")
    category = category[:150] if category else None
    experience = get_text(row, "experience")
    experience = experience[:80] if experience else None

    salary_min = parse_number(row.get("salary_min"))
    salary_max = parse_number(row.get("salary_max"))
    if salary_min and salary_max and salary_min > salary_max:
        salary_min, salary_max = salary_max, salary_min
    has_salary = bool(salary_min or salary_max)

    return {
        "record_id": sha16(f"stapply|{source_job_id}"),
        "source": "stapply",
        "source_job_id": source_job_id,
        "url": url,
        "title_raw": title,
        "company_name_raw": company,
        "location_raw": clean_location(row.get("location")),
        "posted_date": posted_date,
        "posted_date_raw": posted,
        "scraped_at": scraped_at,
        "run_id": run_id,
        "role_family": role.role_family,
        "work_mode_raw": work_mode(row),
        "salary_min": salary_min,
        "salary_max": salary_max,
        "salary_currency": get_text(row, "salary_currency") if has_salary else None,
        "salary_period": normalize_period(row.get("salary_period")) if has_salary else None,
        "salary_usd_est": None,
        "description_text": description,
        "description_chars": len(description),
        "portal_category_raw": category,
        "portal_level_raw": experience,
        "employment_type_raw": (get_text(row, "employment_type") or "")[:80] or None,
        "portal_tags": [],
        "salary_raw": (get_text(row, "salary_summary") or "")[:200] or None,
        "portal_industry_raw": None,
        "role_match_keyword": role.matched_keyword,
        "pii_redactions": pii_counts,
        "scraper_version": "stapply-hf/0.1",
        "country_iso": get_text(row, "country_iso"),
        "ats_type": get_text(row, "ats_type"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Impor Parquet Stapply 2026 ke JSONL interim")
    parser.add_argument("--input", default=str(DEFAULT_INPUT))
    parser.add_argument("--limit", type=int, default=None, help="Hanya proses N baris (debug)")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.is_absolute():
        input_path = (ROOT_DIR / input_path).resolve()
    if not input_path.exists():
        print(f"Input tidak ditemukan: {input_path}", file=sys.stderr)
        return 2

    frame = pd.read_parquet(input_path)
    if args.limit:
        frame = frame.head(args.limit)

    now = datetime.now(timezone.utc)
    run_id = now.strftime("%Y%m%dT%H%M%SZ") + "_stapply"
    scraped_at = now.isoformat()

    records: dict[str, dict[str, Any]] = {}
    skipped = 0
    role_counts: dict[str, int] = {}
    pii_total = {"email": 0, "phone": 0}
    dates: list[str] = []

    for _, row in frame.iterrows():
        record = to_record(row, run_id=run_id, scraped_at=scraped_at)
        if record is None:
            skipped += 1
            continue
        records[record["record_id"]] = record
        role_counts[record["role_family"]] = role_counts.get(record["role_family"], 0) + 1
        dates.append(record["posted_date"])
        for key in pii_total:
            pii_total[key] += int(record["pii_redactions"].get(key, 0))

    values = sorted(records.values(), key=lambda r: r["record_id"])
    date_part = now.strftime("%Y-%m-%d")
    out_dir = ROOT_DIR / "data" / "interim" / "stapply" / date_part
    out_file = out_dir / f"postings_{run_id}.jsonl"
    summary_file = out_dir / f"summary_{run_id}.json"

    print(f"Baris dibaca    : {len(frame):,}")
    print(f"Record valid    : {len(values):,} (dilewati {skipped:,}, didedup {len(frame)-skipped-len(values):,})")
    print(f"Hitung peran    : {dict(sorted(role_counts.items(), key=lambda x: -x[1]))}")
    print(f"Rentang tanggal : {min(dates) if dates else None} .. {max(dates) if dates else None}")
    print(f"PII diredaksi   : {pii_total}")
    print(f"Output          : {out_file.relative_to(ROOT_DIR)}")

    if args.dry_run:
        print("Dry run - tidak menulis file.")
        return 0

    out_dir.mkdir(parents=True, exist_ok=True)
    with out_file.open("w", encoding="utf-8") as handle:
        for record in values:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")

    summary = {
        "source": "stapply",
        "run_id": run_id,
        "input_parquet": str(input_path.relative_to(ROOT_DIR)).replace("\\", "/"),
        "rows_read": len(frame),
        "records_written": len(values),
        "skipped": skipped,
        "role_counts": role_counts,
        "date_min": min(dates) if dates else None,
        "date_max": max(dates) if dates else None,
        "pii_redactions": pii_total,
        "interim_path": str(out_file.relative_to(ROOT_DIR)).replace("\\", "/"),
        "created_at": scraped_at,
        "sampling_note": (
            "Snapshot lowongan yang masih terbuka pada 2026-11-23; posted_at adalah tanggal "
            "publikasi asli. Bulan yang lebih lama kurang terwakili karena lowongan yang lama "
            "terbuka adalah subset yang bias. Jangan menafsirkan hitungan bulanan sebagai volume perekrutan."
        ),
    }
    summary_file.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Ringkasan       : {summary_file.relative_to(ROOT_DIR)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
