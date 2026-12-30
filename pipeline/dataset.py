"""Pemuat data interim + normalisasi bersama untuk pipeline hari 3.

Satu sumber kebenaran untuk:
- membaca JSONL hasil scraping (dedup pada record_id),
- normalisasi nama perusahaan/judul/lokasi,
- menambahkan kolom bantu (company_key, title_normalized, location_normalized).
"""

from __future__ import annotations

import json
import re
import unicodedata
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterable

from load import map_seniority
from scraper.config import INTERIM_DIR
from scraper.filters import normalize_title

NON_WORD_RE = re.compile(r"[^a-z0-9]+")
WS_RE = re.compile(r"\s+")


def strip_accents(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value)
    return decomposed.encode("ascii", "ignore").decode("ascii")


def company_key(name: str | None) -> str:
    """Kunci nama perusahaan tanpa tanda baca (selaras dengan override)."""
    if not name:
        return ""
    text = strip_accents(str(name)).lower()
    text = NON_WORD_RE.sub(" ", text)
    return WS_RE.sub(" ", text).strip()


def location_key(value: str | None) -> str:
    if not value:
        return ""
    return company_key(value)


def parse_date(value: Any) -> date | None:
    if not value:
        return None
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def parse_datetime(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        moment = datetime.fromisoformat(str(value))
    except ValueError:
        return None
    return moment


def discover_files(source: str | None = None) -> list[Path]:
    files = sorted(INTERIM_DIR.glob("*/*/postings_*.jsonl"))
    if source:
        files = [p for p in files if p.parts[-3] == source]
    return files


def read_rows(paths: Iterable[Path] | None = None, limit: int | None = None) -> list[dict[str, Any]]:
    """Baca semua JSONL, dedup pada record_id, urut deterministik."""
    rows: dict[str, dict[str, Any]] = {}
    for path in paths or discover_files():
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                record = json.loads(line)
                rid = record.get("record_id")
                if not rid:
                    continue
                rows[rid] = record
                if limit and len(rows) >= limit:
                    return list(rows.values())
    return [rows[k] for k in sorted(rows)]


def prepare(records: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Tambahkan kolom turunan yang dipakai pipeline (tidak mengubah data mentah)."""
    prepared: list[dict[str, Any]] = []
    for record in records:
        row = dict(record)
        row["company_key"] = company_key(row.get("company_name_raw"))
        row["title_normalized"] = normalize_title(row.get("title_raw") or "")
        row["location_normalized"] = location_key(row.get("location_raw"))
        row["posted_date_parsed"] = parse_date(row.get("posted_date"))
        row["scraped_at_parsed"] = parse_datetime(row.get("scraped_at"))
        row["seniority"] = map_seniority(row.get("portal_level_raw"))
        prepared.append(row)
    return prepared