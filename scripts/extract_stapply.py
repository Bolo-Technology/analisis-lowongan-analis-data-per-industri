"""Extract 2026 data-role postings from the CC0 `stapply/job-postings` dataset.

The full snapshot is ~4.8 GB across 13 Parquet shards. DuckDB's remote HTTP
reader stalled on this network, so this script downloads one shard at a time,
filters it in streaming batches with PyArrow, and deletes the temporary file.
That keeps memory and disk use bounded and makes progress observable.

Usage:
    .\\.venv\\Scripts\\python.exe scripts\\extract_stapply.py
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
import time
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pandas as pd
import requests

ROOT_DIR = Path(__file__).resolve().parent.parent

DATASET = "stapply/job-postings"
SHARD_URL = (
    "https://huggingface.co/datasets/stapply/job-postings/resolve/main/"
    "data/jobs/jobs-{:05d}-of-00013.parquet"
)
N_SHARDS = 13
BATCH_SIZE = 50_000
MAX_DESCRIPTION_CHARS = 20_000

COLUMNS = [
    "global_id", "uuid", "url", "title", "company", "ats_type", "ats_id",
    "location", "country_iso", "region", "language", "is_remote",
    "salary_min", "salary_max", "salary_currency", "salary_period",
    "salary_summary", "employment_type", "department", "team", "description",
    "posted_at", "requisition_id", "apply_url", "commitment",
    "source_created_at", "source_updated_at", "experience", "workplace_type",
    "job_category",
]

ROLE_PATTERN = re.compile(
    r"analytics engineer|analytics engineering|"
    r"business intelligence analyst|business intelligence developer|"
    r"bi analyst|bi developer|power bi|"
    r"data scientist|machine learning scientist|applied scientist|"
    r"data engineer|data platform engineer|big data engineer|"
    r"etl developer|analytics infrastructure engineer|"
    r"data analyst|data analytics|analytics analyst|data analysis|"
    r"datenanalyst|datenanalytiker|analis data|analista de datos|"
    r"analyste de donnees|"
    r"business analyst|business systems analyst|functional analyst",
    re.IGNORECASE,
)

HEADERS = {"User-Agent": "da-industry-analysis/0.1 (portfolio research)"}

# Columns are coerced to a fixed dtype before writing because the remote
# shards disagree on null-only columns (e.g. `experience` arrives as int64 in
# one batch and double in another, which PyArrow cannot concatenate).
STRING_COLUMNS = [
    "global_id", "uuid", "url", "title", "company", "ats_type", "ats_id",
    "location", "country_iso", "region", "language", "salary_currency",
    "salary_period", "salary_summary", "employment_type", "department", "team",
    "description", "posted_at", "requisition_id", "apply_url", "commitment",
    "source_created_at", "source_updated_at", "experience", "workplace_type",
    "job_category",
]
FLOAT_COLUMNS = ["salary_min", "salary_max"]
BOOL_COLUMNS = ["is_remote"]


def normalize_dtypes(frame: "pd.DataFrame") -> "pd.DataFrame":
    for column in STRING_COLUMNS:
        frame[column] = frame[column].astype("string")
    for column in FLOAT_COLUMNS:
        frame[column] = pd.to_numeric(frame[column], errors="coerce").astype("float64")
    for column in BOOL_COLUMNS:
        frame[column] = frame[column].astype("boolean")
    return frame


def is_valid_parquet(path: Path) -> bool:
    if not path.exists() or path.stat().st_size == 0:
        return False
    try:
        pq.ParquetFile(path).metadata
        return True
    except Exception:
        return False


def download(url: str, dest: Path, attempts: int = 3) -> None:
    """Stream a shard to disk with retries and coarse progress output."""
    for attempt in range(1, attempts + 1):
        try:
            with requests.get(url, headers=HEADERS, stream=True, timeout=(30, 180)) as response:
                response.raise_for_status()
                total = int(response.headers.get("content-length") or 0)
                written = 0
                last_report = 0
                with dest.open("wb") as handle:
                    for chunk in response.iter_content(chunk_size=1 << 20):
                        if not chunk:
                            continue
                        handle.write(chunk)
                        written += len(chunk)
                        if written - last_report >= 50 * 1024 * 1024:
                            last_report = written
                            pct = f"{written / total:.0%}" if total else "?"
                            print(f"    {written / 1e6:.0f} MB ({pct})", flush=True)
            print(f"    downloaded {dest.stat().st_size / 1e6:.1f} MB", flush=True)
            return
        except Exception as exc:  # network hiccups are common with large downloads
            print(f"    download attempt {attempt} failed: {exc}", file=sys.stderr, flush=True)
            if attempt == attempts:
                raise
            time.sleep(3 * attempt)


def process_shard(path: Path, out_path: Path, start: str, end: str) -> int:
    """Filter one local shard and write a Parquet part. Returns rows written."""
    parquet_file = pq.ParquetFile(path)
    tables: list[pa.Table] = []
    try:
        for batch in parquet_file.iter_batches(batch_size=BATCH_SIZE, columns=COLUMNS):
            frame = batch.to_pandas()
            posted = frame["posted_at"].fillna("")
            title = frame["title"].fillna("")
            mask = (
                (posted >= start)
                & (posted < end)
                & title.str.contains(ROLE_PATTERN, regex=True, na=False)
            )
            selected = frame.loc[mask].copy()
            if selected.empty:
                continue
            selected["description"] = (
                selected["description"].fillna("").astype(str).str.slice(0, MAX_DESCRIPTION_CHARS)
            )
            selected = normalize_dtypes(selected)
            tables.append(pa.Table.from_pandas(selected, preserve_index=False))
    finally:
        pass

    if not tables:
        return 0
    combined = pa.concat_tables(tables, promote_options="default")
    pq.write_table(combined, out_path, compression="zstd")
    return combined.num_rows


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract 2026 data roles from stapply")
    parser.add_argument(
        "--output",
        default=str(ROOT_DIR / "data" / "raw" / "stapply" / "stapply_data_roles_2026.parquet"),
        help="Final Parquet path",
    )
    parser.add_argument("--start", default="2026-01-01", help="Inclusive start date (YYYY-MM-DD)")
    parser.add_argument("--end", default="2026-11-27", help="Exclusive end date (YYYY-MM-DD)")
    parser.add_argument("--keep-temp", action="store_true", help="Keep downloaded shards")
    args = parser.parse_args()

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    parts_dir = output.parent / (output.stem + "_parts")
    temp_dir = output.parent / "_tmp"
    parts_dir.mkdir(parents=True, exist_ok=True)
    temp_dir.mkdir(parents=True, exist_ok=True)

    started = time.time()
    part_paths: list[Path] = []
    for i in range(N_SHARDS):
        part = parts_dir / f"part-{i:02d}.parquet"
        part_paths.append(part)
        if part.exists() and part.stat().st_size > 0:
            if is_valid_parquet(part):
                print(f"[{i + 1}/{N_SHARDS}] cached {part.name}", flush=True)
                continue
            print(f"[{i + 1}/{N_SHARDS}] removing invalid {part.name}", flush=True)
            part.unlink(missing_ok=True)

        shard = temp_dir / f"shard-{i:02d}.parquet"
        if is_valid_parquet(shard):
            print(f"[{i + 1}/{N_SHARDS}] using cached {shard.name}", flush=True)
        else:
            if shard.exists():
                shard.unlink(missing_ok=True)
            print(f"[{i + 1}/{N_SHARDS}] downloading shard {i:02d} ...", flush=True)
            download(SHARD_URL.format(i), shard)
        rows = process_shard(shard, part, args.start, args.end)
        print(f"[{i + 1}/{N_SHARDS}] {part.name}: {rows:,} matching rows", flush=True)
        if not args.keep_temp:
            shard.unlink(missing_ok=True)

    tables = [pq.read_table(path) for path in part_paths if path.exists() and path.stat().st_size > 0]
    if not tables:
        print("No matching rows found.", file=sys.stderr)
        return 1
    # Parts written by earlier runs may disagree on null-only dtypes, so the
    # final merge goes through pandas with the same normalization.
    frames = [normalize_dtypes(table.to_pandas()) for table in tables]
    combined_frame = pd.concat(frames, ignore_index=True)
    combined = pa.Table.from_pandas(combined_frame, preserve_index=False)
    pq.write_table(combined, output, compression="zstd")
    print(f"Wrote {combined.num_rows:,} rows to {output} in {time.time() - started:.1f}s")
    if not args.keep_temp:
        shutil.rmtree(temp_dir, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
