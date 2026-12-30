"""Pemuat kamus override industri perusahaan (lapis 1).

Berkas: `mapping/company_overrides.csv` dengan kolom
`company_name,industry_name,note`. Nama perusahaan dinormalisasi memakai
`industry_rules.company_key` agar tahan perbedaan tanda baca/kapitalisasi.
"""

from __future__ import annotations

import csv
from pathlib import Path

from mapping.industry_rules import OTHER, company_key

DEFAULT_PATH = Path(__file__).with_name("company_overrides.csv")


def load_overrides(path: Path | str = DEFAULT_PATH) -> dict[str, tuple[str, str]]:
    """Kembalikan {company_key: (industry_name, note)}."""
    overrides: dict[str, tuple[str, str]] = {}
    with open(path, encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            name = (row.get("company_name") or "").strip()
            industry = (row.get("industry_name") or "").strip()
            if not name or not industry or industry == OTHER:
                continue
            overrides[company_key(name)] = (industry, (row.get("note") or "").strip())
    return overrides