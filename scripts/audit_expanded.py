"""Buat sampel audit manual yang dapat direproduksi untuk dataset 2026 yang diperluas.

Output (di docs/validation/):
- expanded_dedup_sample.csv   : 50 pasangan keyakinan tinggi untuk diverifikasi
- expanded_industry_sample.csv: 50 perusahaan lintas lapisan penugasan

Kolom verdict sengaja dikosongkan; manusia yang mengisinya. Ini menjaga audit tetap
jujur alih-alih melabeli output model sendiri secara otomatis.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from pipeline.dataset import company_key  # noqa: E402

CLEAN_DIR = ROOT_DIR / "data" / "clean"
VALIDATION_DIR = ROOT_DIR / "docs" / "validation"


def load_descriptions() -> dict[str, str]:
    """Kembalikan {company_key: cuplikan deskripsi pertama yang tidak kosong}."""
    snippets: dict[str, str] = {}
    for path in sorted((ROOT_DIR / "data" / "interim").glob("*/*/postings_*.jsonl")):
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                record = json.loads(line)
                key = company_key(record.get("company_name_raw"))
                if key and key not in snippets and record.get("description_text"):
                    snippets[key] = str(record["description_text"])[:400]
    return snippets


def main() -> int:
    parser = argparse.ArgumentParser(description="Ambil sampel dataset diperluas untuk audit manual")
    parser.add_argument("--pairs", type=int, default=50)
    parser.add_argument("--companies", type=int, default=50)
    args = parser.parse_args()

    VALIDATION_DIR.mkdir(parents=True, exist_ok=True)

    pairs_path = CLEAN_DIR / "dedup_pairs.csv"
    if pairs_path.exists():
        pairs = pd.read_csv(pairs_path)
        pairs = pairs[pairs["score"] >= 90].copy()
        if len(pairs) > args.pairs:
            pairs = pairs.sample(n=args.pairs, random_state=42)
        pairs["verdict"] = ""
        pairs["notes"] = ""
        out = VALIDATION_DIR / "expanded_dedup_sample.csv"
        pairs.to_csv(out, index=False)
        print(f"Sampel dedup: {len(pairs)} pasangan -> {out.relative_to(ROOT_DIR)}")
        print(
            pairs[["company_a", "company_b", "title_a", "title_b", "score", "kind"]]
            .to_string(index=False, max_colwidth=50)
        )

    companies_path = CLEAN_DIR / "company_industry.csv"
    if companies_path.exists():
        companies = pd.read_csv(companies_path)
        # Stratifikasi agar sampel tidak didominasi lapisan terbesar.
        frames = []
        per_layer = max(1, args.companies // max(1, companies["industry_source"].nunique()))
        for _, group in companies.groupby("industry_source"):
            frames.append(group.sample(n=min(per_layer, len(group)), random_state=42))
        sample = pd.concat(frames).head(args.companies).copy()
        descriptions = load_descriptions()
        sample["description_snippet"] = sample["company_key"].map(descriptions).fillna("")
        sample["verdict"] = ""
        sample["notes"] = ""
        out = VALIDATION_DIR / "expanded_industry_sample.csv"
        sample.to_csv(out, index=False)
        print(f"\nSampel industri: {len(sample)} perusahaan -> {out.relative_to(ROOT_DIR)}")
        print(
            sample[["company_name", "industry_name", "industry_source", "confidence", "n_postings"]]
            .to_string(index=False, max_colwidth=45)
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
