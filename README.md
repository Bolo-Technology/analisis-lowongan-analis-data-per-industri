# Data Analyst Jobs by Industry

Portfolio project: collecting Data Analyst job postings from public job APIs,
storing them in MySQL, analysing them with Python, and presenting the results in an
interactive Streamlit dashboard.

**North Star question:** *Which industries hire the most Data Analysts?*

> Status: **Day 2 of 7** — 1,029 unique postings collected from four sources,
> profiled, and loaded into MySQL (idempotent ETL). Industry mapping and the
> analysis/dashboard layers are next.

## Documents

| File | Purpose |
|------|---------|
| [`PRD.md`](PRD.md) | Single source of truth for scope, questions, and data rules |
| [`PLAN.md`](PLAN.md) | 7-day implementation plan, milestones, and key risks |
| [`PROGRESS.md`](PROGRESS.md) | Session-by-session progress log |
| [`docs/data_sourcing.md`](docs/data_sourcing.md) | Source legality review, API terms, volume results |
| [`docs/decision_log.md`](docs/decision_log.md) | Locked analytical decisions (D-001…D-022) |
| [`docs/cleaning_log.md`](docs/cleaning_log.md) | Cleaning decisions and row counts |
| [`docs/setup_mysql.md`](docs/setup_mysql.md) | MySQL setup (installed service or portable) |
| [`docs/ERD/erd.mmd`](docs/ERD/erd.mmd) | Mermaid ER diagram of the star schema |
| [`notebooks/01_profiling.ipynb`](notebooks/01_profiling.ipynb) | Field completeness, role mix, duplicates, PII scan |

## Data sources

| Source | Access | What it contributes | Attribution requirement |
|--------|--------|---------------------|-------------------------|
| [Himalayas](https://himalayas.app) | Public JSON API | Volume; seniority; some salary | Link to the job on Himalayas |
| [Arbeitnow](https://www.arbeitnow.com) | Public JSON API | European (mostly German) comparison | Link back to Arbeitnow |
| [Jobicy](https://jobicy.com) | Public JSON API | Salary + level metadata | Credit + link to Jobicy |
| [Remote OK](https://remoteok.com) | Public JSON API | Small US/remote comparison | Follow link back + mention Remote OK |

LinkedIn, Indeed, and Remotive are deliberately excluded (ToS / `robots.txt`).
See [`docs/data_sourcing.md`](docs/data_sourcing.md) for the full review.

## Pipeline

```
scraper/  →  data/raw (immutable payloads + manifest)
          →  data/interim/*.jsonl (normalised, PII-redacted)
          →  load.py  →  MySQL star schema
          →  notebooks/ + data/clean/*.parquet  (analysis snapshot)
          →  dashboard/ (Streamlit, reads Parquet)
```

The dashboard never queries MySQL directly (PRD §3.3).

## Setup

```powershell
# Python 3.12 + virtual environment
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# Configuration
Copy-Item .env.example .env   # then edit values

# MySQL: use an installed server on 3306 or the portable server on 3307
# (see docs/setup_mysql.md for both paths)
```

## Collect data

```powershell
# List approved sources
.\.venv\Scripts\python.exe -m scraper.run --list

# Smoke test (no files written)
.\.venv\Scripts\python.exe -m scraper.run --source jobicy --max-pages 1 --dry-run

# Collection used on Day 2 (sequentially, respecting rate limits)
.\.venv\Scripts\python.exe -m scraper.run --source remoteok
.\.venv\Scripts\python.exe -m scraper.run --source jobicy --max-pages 10
.\.venv\Scripts\python.exe -m scraper.run --source himalayas --max-pages 20 --param "q=data analyst"
.\.venv\Scripts\python.exe -m scraper.run --source himalayas --max-pages 8  --param "q=data engineer"
.\.venv\Scripts\python.exe -m scraper.run --source himalayas --max-pages 8  --param "q=data scientist"
.\.venv\Scripts\python.exe -m scraper.run --source himalayas --max-pages 8  --param "q=business analyst"
.\.venv\Scripts\python.exe -m scraper.run --source himalayas --max-pages 4  --param "q=business intelligence analyst"
.\.venv\Scripts\python.exe -m scraper.run --source himalayas --max-pages 4  --param "q=analytics engineer"
.\.venv\Scripts\python.exe -m scraper.run --source arbeitnow --max-pages 50
```

Output layout:

```
data/raw/<source>/<date>/<run_id>/payload_page001.json   # untouched API response
data/raw/<source>/<date>/<run_id>/manifest.json          # URLs, status, sha256
data/interim/<source>/<date>/postings_<run_id>.jsonl      # normalised, PII-redacted
data/raw/_logs/scrape_log.jsonl                          # one line per run
```

## Load into MySQL

```powershell
.\.venv\Scripts\python.exe load.py --init          # destructive: rebuild schema + seeds
.\.venv\Scripts\python.exe load.py --sync-scrape-log
.\.venv\Scripts\python.exe load.py                 # idempotent upsert; safe to re-run
```

The schema is a small star model (`sql/schema.sql`): `fact_job_posting` plus
`dim_company`, `dim_industry`, `dim_role`, `dim_portal`, `dim_location`,
`dim_work_mode`, `dim_seniority`, `dim_skill`, and `bridge_posting_skill`.
Duplicates are **flagged** (`dedup_key`, `is_duplicate`), not deleted.

## Day 2 snapshot

| Metric | Value |
|--------|-------|
| Unique postings | **1,029** (from 7,965 fetched) |
| Data Analyst postings | **317** (30.8%) |
| Companies | 727 |
| Sources | 4 (Himalayas 831, Arbeitnow 163, Jobicy 33, RemoteOK 2) |
| Posted-date range | 2026-09-30 → 2026-11-25 |
| Salary coverage | 29.2% (9 currencies) |
| PII after normalisation | 0 emails, 0 phones |

Portal mix is skewed toward Himalayas; every industry ranking will be checked
against portal composition, and counts describe postings on these portals — not
the global labour market.

## Tests

Offline unit tests (no network required):

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Data ethics

- Only sources whose `robots.txt` / terms allow access are used.
- LinkedIn, Indeed, and Remotive are explicitly excluded.
- Personal data (recruiter emails/phone numbers) is redacted during normalisation.
- Requests are rate-limited, identify the project honestly, and honour
  `Crawl-delay` / `Retry-After`.

## Limitations (expanded in the final README)

- Collection window is 5–7 days instead of the 4 weeks suggested in the PRD;
  time trends rely on each posting's `posted_date`.
- Public job APIs skew toward technology and remote roles; results are not a
  representative sample of the global labour market.
- No portal provides the **company's** industry; a share of postings will remain
  `Other / Unknown` until the mapping layer is built and measured.
- Small sources (RemoteOK: 2 postings) cannot support source-level comparisons.

## Attribution

Job data from **Himalayas** (https://himalayas.app), **Arbeitnow**
(https://www.arbeitnow.com), **Jobicy** (https://jobicy.com), and **Remote OK**
(https://remoteok.com). Source links are preserved on every posting and repeated
in the dashboard. No portal logos are used.
