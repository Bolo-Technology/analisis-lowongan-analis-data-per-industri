"""Konfigurasi path dan parameter scraping.

Semua path bersifat relatif terhadap root repo sehingga kode dapat dijalankan
ulang dari mesin mana pun tanpa path absolut (PRD §10.6).
"""

from __future__ import annotations

import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

try:  # python-dotenv opsional saat bootstrap
    from dotenv import load_dotenv

    load_dotenv(ROOT_DIR / ".env")
except ImportError:  # pragma: no cover
    pass

DATA_DIR = ROOT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
INTERIM_DIR = DATA_DIR / "interim"
CLEAN_DIR = DATA_DIR / "clean"
LOG_PATH = RAW_DIR / "_logs" / "scrape_log.jsonl"

DEFAULT_USER_AGENT = (
    "da-industry-analysis/0.1 (personal portfolio research; "
    "set SCRAPER_USER_AGENT in .env with a contact address)"
)
USER_AGENT = os.getenv("SCRAPER_USER_AGENT", DEFAULT_USER_AGENT)

REQUEST_TIMEOUT = float(os.getenv("SCRAPER_TIMEOUT", "30"))
RATE_LIMIT_SECONDS = float(os.getenv("SCRAPER_RATE_LIMIT", "1.5"))
MAX_RETRIES = int(os.getenv("SCRAPER_MAX_RETRIES", "3"))


def relative_to_root(path: Path) -> str:
    """Kembalikan path relatif terhadap root repo (untuk log yang portabel)."""
    try:
        return str(path.relative_to(ROOT_DIR)).replace("\\", "/")
    except ValueError:
        return str(path)
