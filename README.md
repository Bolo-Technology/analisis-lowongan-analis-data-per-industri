# Data Analyst Jobs by Industry

Portfolio project: collecting Data Analyst job postings from public job APIs and a
CC0 historical dataset, cleaning them with Python, and presenting the results in an
interactive **Streamlit** dashboard.

**North Star question:** *Which industries hire the most Data Analysts?*

> **Status: delivery-ready (2026-12-30).** Final clean snapshot: **24,919 non-manual
> postings**, **9,057 companies**, **21,255 unique postings** for analysis, and
> **4,356 (`17.48%`) `Other / Unknown` industry**. The earlier 150-row manual capture
> sample was removed; the dataset, EDA, and dashboard use non-manual sources only.
> See [`docs/decision_log.md`](docs/decision_log.md) D-033–D-035.

![Streamlit dashboard preview](docs/figures/dashboard_preview.png)

*Preview of `dashboard/app.py` (default filters, full 24,919-posting snapshot).*

## Read this in 2 minutes

1. **What I built:** an end-to-end pipeline (collection → normalisation → industry
   mapping → deduplication → clean Parquet) plus an interactive dashboard that reads
   the committed clean snapshot directly.
2. **What the data says:** Technology is the largest industry for Data Analyst
   postings (`1,319`, `27.35%`), but it is much less dominant than in the all-role
   mix (`42.06%`). Finance & Banking and Consulting & Professional Services are tied
   for second (`455`, `9.44%` each), followed by Healthcare & Pharma (`426`,
   `8.83%`) and Logistics & Transportation (`303`, `6.28%`).
3. **Why you can trust the numbers:** duplicates are flagged (not deleted), source
   bias is shown explicitly (Stapply is `95.87%` of the data), small cells are
   suppressed, and the dashboard reports `n` next to every view.
4. **What it does not claim:** no causal statements, no salary analysis (coverage
   `11.29%`, mixed currencies), and Stapply monthly counts are **not** hiring trends
   (the snapshot only contains jobs still open on 2026-11-23).

## Interactive dashboard

The public dashboard is **Streamlit + Plotly** (`dashboard/app.py`), backed by pure
helper functions in `dashboard/data.py` and unit tests in
`tests/test_dashboard_data.py`. It reads `data/clean/postings.parquet` directly and
**never queries MySQL**, so it runs locally and on Streamlit Community Cloud without a
database.

What it shows on one page:

- sidebar filters: Source, Industry, Country, and a **Deduplicated view** toggle
  (excludes rows flagged `is_duplicate = True`);
- five KPI cards: postings, unique postings, companies, Data Analyst postings, and
  `Other / Unknown` industry share;
- Data Analyst industry distribution, role mix by industry, all-role vs
  Data-Analyst industry share, role lift heatmap, source sensitivity (all sources vs
  excluding Stapply), data completeness by source, employer concentration, and source
  mix;
- expandable industry summary table and methodology/limitations notes.

### Run locally

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py
```

On macOS/Linux, use `python -m streamlit run dashboard/app.py` after activating the
virtual environment. The app opens on `http://localhost:8501`; it needs no `.env`
values or MySQL connection.

### Deploy on Streamlit Community Cloud

1. Push this repository to GitHub (see [Delivery notes](#delivery-notes)).
2. In Streamlit Community Cloud, create an app pointing to the repo.
3. Set **Main file path** to `dashboard/app.py` and keep `requirements.txt` as the
   dependency file.
4. Leave secrets empty: the app only needs the committed
   `data/clean/postings.parquet` and `.streamlit/config.toml`.

## Key findings

| Question | Finding (collected sample) |
|---|---|
| Where are Data Analyst postings concentrated? | Technology `1,319` (`27.35%`, `n = 4,822` Data Analyst postings); Finance & Banking `455` (`9.44%`); Consulting & Professional Services `455` (`9.44%`); Healthcare & Pharma `426` (`8.83%`); Logistics & Transportation `303` (`6.28%`). `Other / Unknown` is `924` (`19.16%`) and stays in the denominator. |
| Is Data Analyst demand different from the all-role mix? | Yes: Technology is `42.06%` of all postings but `27.35%` of Data Analyst postings. Finance & Banking (`9.29%` all vs `9.44%` DA), Consulting (`8.56%` vs `9.44%`), and Healthcare (`6.14%` vs `8.83%`) are relatively more represented in the Data Analyst view. |
| Does deduplication change the ranking? | No: Technology is `42.06%` of all postings and `41.17%` of unique postings. Duplicates are flagged with `is_duplicate` and kept. |
| Is one employer driving Technology? | No: Technology has `10,481` postings from `2,772` companies (`~3.78` postings per company); its top-5 employer share is `12.0%`. Across all known industries, top-5 concentration is `6.36%`; it is higher in Government & Public Sector (`30.7%`) and Telecommunications (`67.4%`, small `n = 46`). |
| How strong is the source bias? | Stapply supplies `95.87%` of postings. Excluding Stapply (`n = 1,029`), Technology drops from `42.06%` to `31.00%`, while Consulting rises from `8.56%` to `14.97%` and Healthcare from `6.14%` to `12.05%`. Technology remains first, but its lead is partly source composition. |
| Which roles are over-represented where? | Lift = role share in industry ÷ overall role share. Data Engineer is `1.30x` in Technology, Business Analyst `1.65x` in Consulting & Professional Services, and Data Analyst `2.77x` in Education. Descriptive, not causal. |

Charts and detailed findings are in [`eda_output_no_manual_v3/`](eda_output_no_manual_v3/README.md);
the same views are interactive in the dashboard.

## Data sources

Final dataset: five public sources, no manual capture rows.

| Source | Access | Contribution | Attribution |
|---|---|---|---|
| [Himalayas](https://himalayas.app) | Public JSON API | Volume; seniority; some salary | Link to the job on Himalayas |
| [Arbeitnow](https://www.arbeitnow.com) | Public JSON API | European (mostly German) comparison | Link back to Arbeitnow |
| [Jobicy](https://jobicy.com) | Public JSON API | Salary + level metadata | Credit + link to Jobicy |
| [Remote OK](https://remoteok.com) | Public JSON API | Small US/remote comparison | Follow link back + mention Remote OK |
| [Stapply](https://data.stapply.ai) | Hugging Face dataset (`stapply/job-postings`, CC0 1.0) | Jan–Nov 2026 historical snapshot | Credit Stapply + link to the dataset |

Automated scraping is **not** used on LinkedIn, Indeed, JobStreet, or Glints.
Remotive is excluded because its `robots.txt` disallows `/api/*`. The earlier
150-row manual capture sample (LinkedIn/Indeed/JobStreet) was removed from the final
clean dataset; it is kept only as historical documentation in
[`docs/data_sourcing.md`](docs/data_sourcing.md) §10 and
[`docs/cleaning_log.md`](docs/cleaning_log.md) CL-014/CL-015.

### Source mix (final clean snapshot)

| Source | Postings | Share |
|---|---:|---:|
| Stapply (CC0 snapshot) | 23,890 | 95.87% |
| Himalayas | 831 | 3.33% |
| Arbeitnow | 163 | 0.65% |
| Jobicy | 33 | 0.13% |
| Remote OK | 2 | 0.01% |
| **Total** | **24,919** | **100.00%** |

## Clean dataset

Built by `pipeline/build_dataset.py` from normalised JSONL interim data:

```powershell
.\.venv\Scripts\python.exe -m pipeline.build_dataset --block-by-company
```

Writes `data/clean/postings.parquet`, `company_industry.csv`, `dedup_pairs.csv`, and
`summary.json`. Industry mapping has four layers (company overrides → company-name
rules → keyword scoring → `Other / Unknown`); dedup combines exact company+title keys
with fuzzy matching at threshold 90 (`±14`-day window) plus seniority/requisition
guards. Duplicates are **flagged, not deleted**. Raw and interim payloads are
gitignored for size/PII reasons, so a fresh clone reproduces all analysis from the
committed clean Parquet; re-running collection requires the source access described
in `docs/data_sourcing.md`.

| Metric | Final value |
|---|---:|
| Postings | **24,919** |
| Companies | **9,057** |
| Unique postings for analysis | **21,255** |
| Duplicates flagged | **3,664** (2,001 groups) |
| `Other / Unknown` industry | **4,356 (17.48%)** |
| Data Analyst postings | **4,822** (`19.35%` of all postings) |
| Posted-date range | 2026-01-01 → 2026-11-25 |
| Salary coverage | 11.29% (mixed currencies; not analysed) |

Role mix: Data Engineer `6,819`, Business Analyst `6,583`, Data Scientist `5,103`,
Data Analyst `4,822`, Analytics Engineer `934`, Business Intelligence Analyst `658`.

## Repository map

```text
dashboard/                  Streamlit app + pure data/metric helpers
.streamlit/config.toml      Dashboard theme and headless server config
data/clean/                 Final Parquet snapshot + audit CSVs + summary.json
pipeline/                   Build, dedup, and industry-mapping pipeline
scraper/                    Public-API collectors and role/location/text rules
mapping/                    Industry taxonomy, keyword rules, company overrides
scripts/                    Stapply import, EDA v3, audits, MySQL helper
sql/schema.sql, load.py     Optional MySQL star schema + loader (dashboard never queries it)
notebooks/                  Profiling notebook
eda_output_no_manual_v3/    9 presentation-ready EDA charts + summary + README
docs/                       Sourcing, cleaning log, decision log, validation, preview
tests/                      Offline unit tests (pipeline + dashboard)
```

## Documents

| File | Purpose |
|---|---|
| [`docs/decision_log.md`](docs/decision_log.md) | Locked analytical and delivery decisions (D-001–D-035) |
| [`docs/cleaning_log.md`](docs/cleaning_log.md) | Cleaning steps and row counts (CL-001–CL-017); CL-014/CL-015 marked historical |
| [`docs/data_sourcing.md`](docs/data_sourcing.md) | Robots.txt/ToS review, API terms, volumes, source bias; §10 historical manual capture |
| [`docs/setup_mysql.md`](docs/setup_mysql.md) | Optional MySQL setup (installed service or portable server) |
| [`docs/ERD/erd.mmd`](docs/ERD/erd.mmd) | Mermaid ER diagram of the optional star schema |
| [`docs/validation/`](docs/validation/) | Audits of industry labels and dedup pairs |
| [`eda_output_no_manual_v3/README.md`](eda_output_no_manual_v3/README.md) | EDA v3 chart guide and findings |
| [`PROGRESS.md`](PROGRESS.md) | Session-by-session progress log |
| [`PRD.md`](PRD.md) / [`PLAN.md`](PLAN.md) | Historical planning documents (see status banners) |

## Pipeline and optional MySQL

```text
APIs + Stapply extract
  → data/raw (immutable payloads + manifests; gitignored)
  → data/interim/**/postings_*.jsonl (normalised, PII-redacted; gitignored)
  → pipeline/build_dataset.py
  → data/clean/postings.parquet + audit CSVs + summary.json
  → dashboard/app.py (Streamlit, reads Parquet) + eda scripts
  → optional load.py → MySQL star schema
```

The dashboard **never** connects to MySQL (PRD §3.3). MySQL is an optional,
portfolio-only relational layer:

```powershell
.\.venv\Scripts\python.exe load.py --init          # destructive: rebuild schema + seeds
.\.venv\Scripts\python.exe load.py                 # idempotent upsert; safe to re-run
.\.venv\Scripts\python.exe load.py --sync-scrape-log
.\.venv\Scripts\python.exe load.py --apply-clean   # industry, location, dedup flags
```

The schema is a small star model (`sql/schema.sql`): `fact_job_posting` plus
`dim_company`, `dim_industry`, `dim_role`, `dim_portal`, `dim_location`,
`dim_work_mode`, `dim_seniority`, `dim_skill`, and `bridge_posting_skill`.
Duplicates are **flagged** (`dedup_key`, `is_duplicate`), not deleted. MySQL and the
committed Parquet reflect the same final non-manual snapshot; `load.py --apply-clean`
refreshes the schema after a pipeline rebuild.

## Collect data (optional re-run)

```powershell
# Configuration: copy .env.example to .env and edit values
Copy-Item .env.example .env

# List approved sources
.\.venv\Scripts\python.exe -m scraper.run --list

# Smoke test (no files written)
.\.venv\Scripts\python.exe -m scraper.run --source jobicy --max-pages 1 --dry-run

# Live API collection
.\.venv\Scripts\python.exe -m scraper.run --source remoteok
.\.venv\Scripts\python.exe -m scraper.run --source jobicy --max-pages 10
.\.venv\Scripts\python.exe -m scraper.run --source himalayas --max-pages 20 --param "q=data analyst"
.\.venv\Scripts\python.exe -m scraper.run --source arbeitnow --max-pages 50
```

Stapply extraction/import scripts are `scripts/extract_stapply.py` and
`scripts/import_stapply.py` (requires the gitignored Stapply Parquet described in
`docs/data_sourcing.md` §9.5).

## Tests and EDA

```powershell
# Offline unit tests (no network required)
.\.venv\Scripts\python.exe -m unittest discover -s tests -v

# Regenerate EDA v3 charts + summary from the final clean Parquet
.\.venv\Scripts\python.exe scripts\eda_no_manual_v3.py
```

Current result: **77 tests pass** (64 pipeline/helper tests + 13 dashboard metric
tests). Streamlit smoke checks: `AppTest` reports 0 exceptions with 5 metrics and 8
Plotly charts; `/_stcore/health` returns `ok`.

## Limitations

- **Stapply is a snapshot of jobs still open on 2026-11-23**, not a full archive of
  every posting ever published. Monthly counts are **not** hiring trends (D-030).
- **Source bias:** Stapply is `95.87%` of postings and small sources (Remote OK: 2
  postings) cannot support source-level comparisons. Excluding Stapply changes the
  industry mix (Technology `42.06% → 31.00%`), so rankings describe the collected
  sample, not the global labour market.
- **Industry is inferred:** no portal provides the employer's industry; `17.48%`
  remains `Other / Unknown` after four-layer mapping. This is above the original 15%
  gate but below the 25% taxonomy-shrink trigger (D-031).
- **Work mode and seniority** coverage is too low for population claims.
- **Salary** is excluded from analysis (coverage `11.29%`, mixed currencies); it
  appears only as a completeness check.
- **No causal claims** are made. All findings are descriptive associations in the
  collected sample.
- **Deployment link** is not live yet: the repository is committed locally and ready
  for Streamlit Community Cloud once a GitHub remote is connected.

## Data ethics

- Only sources whose `robots.txt` / terms allow access are used; Remotive is
  excluded and LinkedIn/Indeed/JobStreet/Glints are not scraped automatically.
- Personal data (recruiter emails/phone numbers) is redacted during normalisation.
- Requests are rate-limited, identify the project honestly, and honour
  `Crawl-delay` / `Retry-After`.
- Raw payloads are kept local and gitignored; only redacted samples and the clean
  analysis snapshot are committed.

## Attribution

Job data from **Himalayas** (https://himalayas.app), **Arbeitnow**
(https://www.arbeitnow.com), **Jobicy** (https://jobicy.com), **Remote OK**
(https://remoteok.com), and **Stapply** (https://data.stapply.ai, CC0 1.0).
Source links are preserved on every posting and repeated in the dashboard. No portal
logos are used.

## License

Code and documentation: [MIT](LICENSE). Source data remains subject to each source's
terms and attribution requirements listed above.
