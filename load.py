"""Muat data hasil scraping (JSONL) ke MySQL secara idempoten.

Contoh:
    python load.py --init                  # buat database + tabel (DESTRUKTIF)
    python load.py                         # muat semua run yang ada
    python load.py --source jobicy
    python load.py --run-id 20261125T041945Z
    python load.py --dry-run --limit 20
    python load.py --sync-scrape-log       # sinkronkan log scraper ke tabel

Idempotensi:
- fact_job_posting unik pada (portal_id, external_job_id) dan record_id.
- Baris yang sama di-upsert (update), bukan diduplikasi.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import unicodedata
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import quote_plus

import pymysql
from sqlalchemy import MetaData, Table, create_engine, select
from sqlalchemy.dialects.mysql import insert as mysql_insert

from scraper.config import INTERIM_DIR, LOG_PATH, ROOT_DIR
from scraper.filters import normalize_title

try:
    from dotenv import load_dotenv

    load_dotenv(ROOT_DIR / ".env")
except ImportError:  # pragma: no cover
    pass

LEGAL_SUFFIX_RE = re.compile(
    r"\b(pt|cv|tbk|inc|ltd|limited|llc|gmbh|ag|sa|bv|nv|plc|corp|corporation|co|pty|sas|spa|kk)\b"
)
DOTTED_LEGAL_RE = re.compile(
    r"\b(?:s\.\s*a\.?s?|s\.\s*p\.\s*a\.?|n\.\s*v\.?|b\.\s*v\.?|k\.\s*k\.?)\b"
)
NON_WORD_RE = re.compile(r"[^a-z0-9]+")

SENIORITY_PATTERNS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Intern", ("intern", "internship", "magang", "praktikum")),
    ("Junior", ("junior", "jr", "entry", "graduate", "trainee", "associate")),
    ("Senior", ("senior", "sr", "lead", "principal", "staff", "head", "director", "manager")),
    ("Mid", ("mid", "intermediate", "medior")),
)


def db_settings() -> dict[str, Any]:
    return {
        "host": os.getenv("MYSQL_HOST", "localhost"),
        "port": int(os.getenv("MYSQL_PORT", "3306")),
        "user": os.getenv("MYSQL_USER", "root"),
        "password": os.getenv("MYSQL_PASSWORD", ""),
        "database": os.getenv("MYSQL_DATABASE", "da_industry_analysis"),
    }


def build_engine(database: str | None = None):
    cfg = db_settings()
    db = database or cfg["database"]
    url = (
        f"mysql+pymysql://{cfg['user']}:{quote_plus(cfg['password'])}"
        f"@{cfg['host']}:{cfg['port']}/{db}?charset=utf8mb4"
    )
    return create_engine(url, pool_pre_ping=True, future=True)


def run_schema() -> None:
    """Jalankan sql/schema.sql. PERINGATAN: menghapus tabel yang ada."""
    cfg = db_settings()
    script = (ROOT_DIR / "sql" / "schema.sql").read_text(encoding="utf-8")
    connection = pymysql.connect(
        host=cfg["host"],
        port=cfg["port"],
        user=cfg["user"],
        password=cfg["password"],
        charset="utf8mb4",
        autocommit=True,
        client_flag=pymysql.constants.CLIENT.MULTI_STATEMENTS,
    )
    try:
        with connection.cursor() as cursor:
            cursor.execute(script)
            while cursor.nextset():
                pass
    finally:
        connection.close()
    print("Skema dibuat/di-reset:", cfg["database"])


# ---------------------------------------------------------------------------
# Normalisasi
# ---------------------------------------------------------------------------

def strip_accents(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value)
    return decomposed.encode("ascii", "ignore").decode("ascii")


def normalize_company(name: str | None) -> str:
    if not name:
        return ""
    text = strip_accents(str(name)).lower()
    text = DOTTED_LEGAL_RE.sub(" ", text)
    text = LEGAL_SUFFIX_RE.sub(" ", text)
    text = NON_WORD_RE.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip()


def normalize_location(value: str | None) -> str:
    if not value:
        return ""
    text = strip_accents(str(value)).lower()
    text = NON_WORD_RE.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip()


def make_dedup_key(company: str | None, title: str | None, location: str | None) -> str:
    raw = "|".join(
        [normalize_company(company), normalize_title(title or ""), normalize_location(location)]
    )
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()


def map_seniority(portal_level: str | None) -> str:
    if not portal_level:
        return "Unknown"
    text = str(portal_level).lower()
    for label, needles in SENIORITY_PATTERNS:
        for needle in needles:
            if re.search(rf"\b{re.escape(needle)}\b", text):
                return label
    return "Unknown"


def parse_date(value: Any) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def parse_datetime(value: Any) -> datetime:
    if not value:
        return datetime.now(timezone.utc).replace(tzinfo=None)
    try:
        moment = datetime.fromisoformat(str(value))
    except ValueError:
        return datetime.now(timezone.utc).replace(tzinfo=None)
    if moment.tzinfo is not None:
        moment = moment.astimezone(timezone.utc).replace(tzinfo=None)
    return moment


def parse_number(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number >= 0 else None


SALARY_PERIOD_MAP = {
    "annual": "yearly",
    "annually": "yearly",
    "per year": "yearly",
    "year": "yearly",
    "yearly": "yearly",
    "per month": "monthly",
    "month": "monthly",
    "monthly": "monthly",
    "per hour": "hourly",
    "hour": "hourly",
    "hourly": "hourly",
    "per day": "daily",
    "day": "daily",
    "daily": "daily",
}


def normalize_salary_period(value: Any) -> str | None:
    """Samakan label periode antar-portal (annual/yearly dsb) — CL-002."""
    if not value:
        return None
    text = str(value).strip().lower()
    return SALARY_PERIOD_MAP.get(text, text[:20])


# ---------------------------------------------------------------------------
# Discovery
# ---------------------------------------------------------------------------

def discover_files(source: str | None, run_id: str | None) -> list[Path]:
    files = sorted(INTERIM_DIR.glob("*/*/postings_*.jsonl"))
    selected: list[Path] = []
    for path in files:
        file_source = path.parts[-3]
        file_run = path.stem.replace("postings_", "")
        if source and file_source != source:
            continue
        if run_id and file_run != run_id:
            continue
        selected.append(path)
    return selected


def read_rows(paths: Iterable[Path], limit: int | None = None) -> list[dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}
    for path in paths:
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                record = json.loads(line)
                record_id = record.get("record_id") or hashlib.sha1(
                    f"{record.get('source')}|{record.get('source_job_id')}".encode("utf-8")
                ).hexdigest()[:16]
                record["record_id"] = record_id
                rows[record_id] = record
                if limit and len(rows) >= limit:
                    return list(rows.values())
    return list(rows.values())


# ---------------------------------------------------------------------------
# Load
# ---------------------------------------------------------------------------

def reflect_tables(engine) -> dict[str, Table]:
    metadata = MetaData()
    metadata.reflect(bind=engine)
    return {name: metadata.tables[name] for name in metadata.tables}


def load_rows(engine, rows: list[dict[str, Any]], batch_size: int = 500) -> dict[str, int]:
    tables = reflect_tables(engine)
    t_fact = tables["fact_job_posting"]
    t_company = tables["dim_company"]
    t_location = tables["dim_location"]
    t_portal = tables["dim_portal"]
    t_role = tables["dim_role"]
    t_work = tables["dim_work_mode"]
    t_seniority = tables["dim_seniority"]
    t_load = tables["load_log"]

    counters = {"inserted": 0, "updated": 0, "read": len(rows)}

    with engine.begin() as conn:
        portal_cache = {
            name: pid for name, pid in conn.execute(select(t_portal.c.portal_name, t_portal.c.portal_id))
        }
        role_cache = {
            family: rid
            for family, rid in conn.execute(select(t_role.c.role_family, t_role.c.role_id))
        }
        work_cache = {
            name: wid for name, wid in conn.execute(select(t_work.c.work_mode_name, t_work.c.work_mode_id))
        }
        seniority_cache = {
            name: sid
            for name, sid in conn.execute(select(t_seniority.c.seniority_name, t_seniority.c.seniority_id))
        }
        company_cache = {
            norm: cid
            for norm, cid in conn.execute(
                select(t_company.c.company_name_normalized, t_company.c.company_id)
            )
        }
        location_cache = {
            key: lid for key, lid in conn.execute(select(t_location.c.location_key, t_location.c.location_id))
        }

        def get_portal(name: str) -> int:
            name = (name or "unknown")[:60]
            if name not in portal_cache:
                conn.execute(t_portal.insert().values(portal_name=name))
                portal_cache[name] = conn.execute(
                    select(t_portal.c.portal_id).where(t_portal.c.portal_name == name)
                ).scalar_one()
            return portal_cache[name]

        def get_company(name: str) -> int:
            display = (name or "Unknown company").strip()[:255]
            norm = normalize_company(display)[:255] or display.lower()[:255]
            if norm not in company_cache:
                conn.execute(
                    t_company.insert().values(
                        company_name=display,
                        company_name_normalized=norm,
                        industry_id=None,
                        industry_source="unknown",
                    )
                )
                company_cache[norm] = conn.execute(
                    select(t_company.c.company_id).where(
                        t_company.c.company_name_normalized == norm
                    )
                ).scalar_one()
            return company_cache[norm]

        def get_location(raw: str | None) -> int:
            key = normalize_location(raw)[:255] or "unknown"
            if key not in location_cache:
                conn.execute(t_location.insert().values(location_key=key))
                location_cache[key] = conn.execute(
                    select(t_location.c.location_id).where(t_location.c.location_key == key)
                ).scalar_one()
            return location_cache[key]

        def fact_row(record: dict[str, Any]) -> dict[str, Any]:
            portal_id = get_portal(record.get("source", "unknown"))
            company_id = get_company(record.get("company_name_raw", ""))
            location_id = get_location(record.get("location_raw"))
            role_family = record.get("role_family") or "Data Analyst"
            role_id = role_cache.get(role_family, role_cache.get("Data Analyst", 1))
            work_name = record.get("work_mode_raw") or "Unknown"
            work_id = work_cache.get(work_name, work_cache["Unknown"])
            seniority_id = seniority_cache[map_seniority(record.get("portal_level_raw"))]

            salary_min = parse_number(record.get("salary_min"))
            salary_max = parse_number(record.get("salary_max"))
            has_salary = salary_min is not None or salary_max is not None

            tags = record.get("portal_tags") or []
            return {
                "record_id": record["record_id"],
                "source": str(record.get("source") or "unknown")[:40],
                "role_id": role_id,
                "portal_id": portal_id,
                "company_id": company_id,
                "location_id": location_id,
                "work_mode_id": work_id,
                "seniority_id": seniority_id,
                "job_title_raw": str(record.get("title_raw") or "")[:300],
                "job_url": (str(record.get("url"))[:700] if record.get("url") else None),
                "external_job_id": str(record.get("source_job_id") or record["record_id"])[:120],
                "location_raw": (str(record.get("location_raw"))[:255] if record.get("location_raw") else None),
                "posted_date": parse_date(record.get("posted_date")),
                "scraped_at": parse_datetime(record.get("scraped_at")),
                "salary_min": salary_min,
                "salary_max": salary_max,
                "salary_currency": (str(record.get("salary_currency"))[:3].upper()
                                    if has_salary and record.get("salary_currency") else None),
                "salary_period": (normalize_salary_period(record.get("salary_period"))
                                  if has_salary else None),
                "salary_usd_est": None,
                "description_text": record.get("description_text"),
                "description_chars": int(record.get("description_chars") or 0),
                "portal_category_raw": (str(record["portal_category_raw"])[:150]
                                        if record.get("portal_category_raw") else None),
                "portal_level_raw": (str(record["portal_level_raw"])[:80]
                                     if record.get("portal_level_raw") else None),
                "portal_tags": json.dumps(tags, ensure_ascii=False) if tags else None,
                "dedup_key": make_dedup_key(
                    record.get("company_name_raw"),
                    record.get("title_raw"),
                    record.get("location_raw"),
                ),
                "dedup_group_id": None,
                "is_duplicate": False,
            }

        prepared = [fact_row(record) for record in rows]

        existing_keys = {
            (source, str(external)[:120])
            for source, external in conn.execute(
                select(t_fact.c.source, t_fact.c.external_job_id)
            )
        }
        new_keys = {
            (row["source"], row["external_job_id"]) for row in prepared
        } - existing_keys
        counters["inserted"] = len(new_keys)
        counters["updated"] = len(prepared) - len(new_keys)

        update_columns = [
            column
            for column in prepared[0].keys()
            if column not in {"record_id", "source", "external_job_id"}
        ] if prepared else []

        for start in range(0, len(prepared), batch_size):
            batch = prepared[start : start + batch_size]
            if not batch:
                continue
            statement = mysql_insert(t_fact).values(batch)
            statement = statement.on_duplicate_key_update(
                **{column: statement.inserted[column] for column in update_columns}
            )
            conn.execute(statement)

        sources: dict[str, set[str]] = {}
        for record in rows:
            sources.setdefault(record.get("source", "unknown"), set()).add(
                str(record.get("run_id", "unknown"))
            )
        for source, run_ids in sources.items():
            for run_id in run_ids:
                subset = [r for r in rows if r.get("source") == source and str(r.get("run_id")) == run_id]
                subset_keys = {
                    (r.get("source"), str(r.get("source_job_id") or r["record_id"])[:120])
                    for r in subset
                }
                inserted = len(subset_keys & new_keys)
                log_stmt = mysql_insert(t_load).values(
                    source=source,
                    run_id=run_id,
                    rows_read=len(subset),
                    rows_inserted=inserted,
                    rows_updated=len(subset_keys) - inserted,
                    loaded_at=datetime.now(timezone.utc).replace(tzinfo=None),
                )
                log_stmt = log_stmt.on_duplicate_key_update(
                    rows_read=log_stmt.inserted.rows_read,
                    rows_inserted=log_stmt.inserted.rows_inserted,
                    rows_updated=log_stmt.inserted.rows_updated,
                    loaded_at=log_stmt.inserted.loaded_at,
                )
                conn.execute(log_stmt)

    return counters


def sync_scrape_log(engine) -> int:
    if not LOG_PATH.exists():
        print("Tidak ada scrape log:", LOG_PATH)
        return 0
    tables = reflect_tables(engine)
    t_log = tables["raw_scrape_log"]
    entries = [json.loads(line) for line in LOG_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    inserted = 0
    with engine.begin() as conn:
        for entry in entries:
            started = parse_datetime(entry.get("started_at"))
            finished = parse_datetime(entry.get("finished_at"))
            status = "partial" if entry.get("errors") else "success"
            statement = mysql_insert(t_log).values(
                source=str(entry.get("source"))[:40],
                run_id=str(entry.get("run_id"))[:40],
                pages=int(entry.get("pages_fetched") or 0),
                fetched=int(entry.get("records_fetched") or 0),
                kept=int(entry.get("records_kept") or 0),
                rejected=int(entry.get("records_rejected") or 0),
                started_at=started,
                finished_at=finished,
                status=status,
                notes=json.dumps(entry.get("errors") or [], ensure_ascii=False),
            )
            statement = statement.on_duplicate_key_update(
                pages=statement.inserted.pages,
                fetched=statement.inserted.fetched,
                kept=statement.inserted.kept,
                rejected=statement.inserted.rejected,
                started_at=statement.inserted.started_at,
                finished_at=statement.inserted.finished_at,
                status=statement.inserted.status,
                notes=statement.inserted.notes,
            )
            conn.execute(statement)
            inserted += 1
    return inserted


SOURCE_ENUM = {
    "override": "manual",
    "company_name": "dictionary",
    "rule": "rule",
    "rule:staffing": "rule",
    "unknown": "unknown",
}


def apply_clean(engine) -> dict[str, int]:
    """Terapkan hasil Hari 3 (industri, lokasi, dedup) dari `data/clean` ke MySQL.

    Idempoten: dijalankan setelah `load_rows` untuk memperbarui baris yang sama.
    """
    import pandas as pd

    clean_dir = ROOT_DIR / "data" / "clean"
    companies = pd.read_csv(clean_dir / "company_industry.csv")
    postings = pd.read_parquet(clean_dir / "postings.parquet")

    tables = reflect_tables(engine)
    t_company = tables["dim_company"]
    t_industry = tables["dim_industry"]
    t_location = tables["dim_location"]
    t_fact = tables["fact_job_posting"]

    counters = {"companies": 0, "locations": 0, "postings": 0}

    with engine.begin() as conn:
        industry_map = {
            name: iid
            for name, iid in conn.execute(
                select(t_industry.c.industry_name, t_industry.c.industry_id)
            )
        }
        for row in companies.itertuples(index=False):
            normalized = normalize_company(row.company_name)[:255]
            confidence = row.industry_confidence
            conn.execute(
                t_company.update()
                .where(t_company.c.company_name_normalized == normalized)
                .values(
                    industry_id=industry_map.get(row.industry_name),
                    industry_raw=(str(row.industry_raw)[:150] if pd.notna(row.industry_raw) else None),
                    industry_source=SOURCE_ENUM.get(row.industry_source, "unknown"),
                    industry_confidence=(float(confidence) if pd.notna(confidence) else None),
                )
            )
            counters["companies"] += 1

        for row in postings.itertuples(index=False):
            key = normalize_location(row.location_raw)[:255] or "unknown"
            conn.execute(
                t_location.update()
                .where(t_location.c.location_key == key)
                .values(
                    city=(str(row.city)[:120] if pd.notna(row.city) else None),
                    country=(str(row.country)[:80] if pd.notna(row.country) else None),
                    country_code=(str(row.country_code)[:2] if pd.notna(row.country_code) else None),
                    continent=(str(row.continent)[:30] if pd.notna(row.continent) else None),
                    region_group=(str(row.region_group)[:30] if pd.notna(row.region_group) else None),
                )
            )
            counters["locations"] += 1

            group_id = row.dedup_group_id
            conn.execute(
                t_fact.update()
                .where(t_fact.c.record_id == row.record_id)
                .values(
                    dedup_group_id=(int(group_id) if pd.notna(group_id) else None),
                    is_duplicate=bool(row.is_duplicate),
                )
            )
            counters["postings"] += 1

    return counters


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Muat JSONL hasil scraping ke MySQL.")
    parser.add_argument("--init", action="store_true", help="Jalankan sql/schema.sql (DESTRUKTIF)")
    parser.add_argument("--source", help="Hanya muat sumber ini")
    parser.add_argument("--run-id", help="Hanya muat run ini")
    parser.add_argument("--limit", type=int, help="Batasi jumlah baris (debug)")
    parser.add_argument("--dry-run", action="store_true", help="Baca file saja, tanpa database")
    parser.add_argument("--sync-scrape-log", action="store_true", help="Sinkronkan scrape log")
    parser.add_argument("--apply-clean", action="store_true", help="Terapkan industri/lokasi/dedup dari data/clean")
    args = parser.parse_args(argv)

    files = discover_files(args.source, args.run_id)
    print(f"File interim: {len(files)}")
    for path in files:
        print("  -", path.relative_to(ROOT_DIR))

    rows = read_rows(files, limit=args.limit)
    print(f"Baris unik dibaca: {len(rows)}")
    by_source: dict[str, int] = {}
    for record in rows:
        by_source[record.get("source", "unknown")] = by_source.get(record.get("source", "unknown"), 0) + 1
    for source, count in sorted(by_source.items(), key=lambda kv: -kv[1]):
        print(f"  {source:<12} {count}")

    if args.dry_run:
        print("Dry run: tidak menulis ke database.")
        return 0

    if args.init:
        run_schema()

    try:
        engine = build_engine()
        with engine.connect() as conn:
            conn.execute(select(1))
    except Exception as exc:  # noqa: BLE001
        print("\nGagal terhubung ke MySQL:", exc)
        print("Periksa: MySQL berjalan, .env benar, database sudah dibuat (--init).")
        return 2

    counters = load_rows(engine, rows)
    print(
        f"Load selesai: {counters['read']} dibaca, "
        f"~{counters['inserted']} insert, ~{counters['updated']} update."
    )

    if args.sync_scrape_log:
        synced = sync_scrape_log(engine)
        print(f"Scrape log disinkronkan: {synced} entri.")

    if args.apply_clean:
        applied = apply_clean(engine)
        print(
            "Hasil hari 3 diterapkan: "
            f"{applied['companies']} perusahaan, "
            f"{applied['locations']} lokasi, "
            f"{applied['postings']} posting."
        )

    return 0


if __name__ == "__main__":
    sys.exit(main())
