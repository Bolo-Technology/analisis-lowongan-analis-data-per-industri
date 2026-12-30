"""Kelas dasar untuk semua adapter sumber data.

Tanggung jawab bersama:
- rate limiting + retry dengan backoff (tanpa menembus 4xx selain 429)
- menyimpan payload mentah apa adanya + checksum SHA-256
- menormalkan item, memfilter peran, meredaksi PII
- menulis JSONL siap dimuat ke MySQL
- mencatat setiap run ke `data/raw/_logs/scrape_log.jsonl`

Adapter baru cukup mengimplementasikan `build_url`, `extract_items`, `map_item`,
dan (opsional) `has_next_page`.
"""

from __future__ import annotations

import hashlib
import json
import logging
import time
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

from . import __version__
from .config import (
    INTERIM_DIR,
    LOG_PATH,
    MAX_RETRIES,
    RATE_LIMIT_SECONDS,
    RAW_DIR,
    REQUEST_TIMEOUT,
    USER_AGENT,
    relative_to_root,
)
from .filters import match_role
from .text import html_to_text, redact_pii

logger = logging.getLogger("scraper")

RETRYABLE_STATUS = {429, 500, 502, 503, 504}
BLOCKED_STATUS = {401, 403}


@dataclass
class RunSummary:
    source: str
    run_id: str
    display_name: str = ""
    pages_fetched: int = 0
    records_fetched: int = 0
    records_kept: int = 0
    records_rejected: int = 0
    role_counts: dict[str, int] = field(default_factory=dict)
    pii_redactions: dict[str, int] = field(default_factory=dict)
    raw_dir: str | None = None
    interim_path: str | None = None
    started_at: str = ""
    finished_at: str = ""
    dry_run: bool = False
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class BaseSource(ABC):
    """Adapter sumber data. Subclass mendefinisikan cara fetch dan parsing."""

    name: str = ""
    display_name: str = ""
    base_url: str = ""
    attribution: str = ""
    default_max_pages: int = 1

    def __init__(
        self,
        rate_limit_seconds: float = RATE_LIMIT_SECONDS,
        timeout: float = REQUEST_TIMEOUT,
        **source_params: str,
    ) -> None:
        self.rate_limit_seconds = rate_limit_seconds
        self.timeout = timeout
        self.source_params = source_params
        self.pagination_state: dict[str, Any] = {}
        self._last_request_at = 0.0
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": USER_AGENT,
                "Accept": "application/json, text/plain;q=0.9, */*;q=0.8",
            }
        )

    # ------------------------------------------------------------------ hooks
    @abstractmethod
    def build_url(self, page: int) -> str:
        """URL halaman ke-`page` (mulai dari 1)."""

    @abstractmethod
    def extract_items(self, payload: Any) -> list[dict[str, Any]]:
        """Ambil daftar lowongan dari payload mentah."""

    @abstractmethod
    def map_item(self, item: dict[str, Any]) -> dict[str, Any] | None:
        """Petakan satu item mentah ke bentuk normalisasi (tanpa filter peran)."""

    def has_next_page(self, payload: Any, page: int) -> bool:
        return bool(self.extract_items(payload))

    def after_page(self, payload: Any, page: int) -> None:
        """Hook untuk paginasi berbasis cursor (mis. Jobicy)."""
        return None

    # ------------------------------------------------------------------ http
    def _throttle(self) -> None:
        elapsed = time.monotonic() - self._last_request_at
        wait_for = self.rate_limit_seconds - elapsed
        if wait_for > 0:
            time.sleep(wait_for)
        self._last_request_at = time.monotonic()

    def fetch_page(self, page: int) -> tuple[Any, dict[str, Any]]:
        url = self.build_url(page)
        last_error: Exception | None = None

        for attempt in range(1, MAX_RETRIES + 1):
            self._throttle()
            started = time.perf_counter()
            try:
                response = self.session.get(url, timeout=self.timeout)
                elapsed_ms = int((time.perf_counter() - started) * 1000)

                if response.status_code in BLOCKED_STATUS:
                    raise PermissionError(
                        f"{self.name}: HTTP {response.status_code} pada {url}. "
                        "Sumber memblokir akses. Jangan dicoba ulang; ganti sumber "
                        "atau hentikan pengumpulan dari portal ini."
                    )

                if response.status_code == 429 and attempt < MAX_RETRIES:
                    retry_after = response.headers.get("Retry-After", "")
                    backoff = min(60, 2 ** attempt)
                    if retry_after.isdigit():
                        backoff = max(backoff, int(retry_after))
                    logger.warning(
                        "%s: HTTP 429 pada halaman %s (percobaan %s/%s), tunggu %ss",
                        self.name,
                        page,
                        attempt,
                        MAX_RETRIES,
                        backoff,
                    )
                    time.sleep(backoff)
                    continue

                if 400 <= response.status_code < 500 and response.status_code not in RETRYABLE_STATUS:
                    detail = response.text[:200].replace("\n", " ")
                    raise RuntimeError(
                        f"{self.name}: HTTP {response.status_code} pada {url} "
                        f"(tidak diulang): {detail}"
                    )

                if response.status_code in RETRYABLE_STATUS and attempt < MAX_RETRIES:
                    backoff = min(30, 2 ** attempt)
                    logger.warning(
                        "%s: HTTP %s pada halaman %s (percobaan %s/%s), tunggu %ss",
                        self.name,
                        response.status_code,
                        page,
                        attempt,
                        MAX_RETRIES,
                        backoff,
                    )
                    time.sleep(backoff)
                    continue

                response.raise_for_status()
                payload = response.json()
                meta = {
                    "page": page,
                    "url": url,
                    "status_code": response.status_code,
                    "elapsed_ms": elapsed_ms,
                    "content_type": response.headers.get("Content-Type", ""),
                    "bytes": len(response.content),
                    "fetched_at": datetime.now(timezone.utc).isoformat(),
                }
                return payload, meta

            except (requests.RequestException, ValueError) as exc:
                last_error = exc
                if attempt < MAX_RETRIES:
                    backoff = min(30, 2 ** attempt)
                    logger.warning(
                        "%s: error halaman %s (percobaan %s/%s): %s -- tunggu %ss",
                        self.name,
                        page,
                        attempt,
                        MAX_RETRIES,
                        exc,
                        backoff,
                    )
                    time.sleep(backoff)
                    continue
                break

        raise RuntimeError(f"{self.name}: gagal mengambil {url}: {last_error}") from last_error

    # ------------------------------------------------------------------ flow
    def run(
        self,
        max_pages: int | None = None,
        dry_run: bool = False,
        run_id: str | None = None,
    ) -> RunSummary:
        max_pages = max_pages or self.default_max_pages
        started = datetime.now(timezone.utc)
        run_id = run_id or started.strftime("%Y%m%dT%H%M%SZ")
        run_date = started.strftime("%Y-%m-%d")

        summary = RunSummary(
            source=self.name,
            display_name=self.display_name or self.name,
            run_id=run_id,
            started_at=started.isoformat(),
            dry_run=dry_run,
        )

        raw_dir = RAW_DIR / self.name / run_date / run_id
        interim_dir = INTERIM_DIR / self.name / run_date
        if not dry_run:
            raw_dir.mkdir(parents=True, exist_ok=True)
            interim_dir.mkdir(parents=True, exist_ok=True)

        kept: list[dict[str, Any]] = []
        rejected: list[dict[str, Any]] = []
        page_metas: list[dict[str, Any]] = []

        for page in range(1, max_pages + 1):
            try:
                payload, meta = self.fetch_page(page)
            except Exception as exc:  # noqa: BLE001 - dicatat lalu dihentikan
                message = str(exc)
                summary.errors.append(message)
                logger.error(message)
                break

            summary.pages_fetched += 1
            items = self.extract_items(payload)
            summary.records_fetched += len(items)

            if not dry_run:
                payload_bytes = json.dumps(
                    payload, ensure_ascii=False, separators=(",", ":")
                ).encode("utf-8")
                payload_path = raw_dir / f"payload_page{page:03d}.json"
                payload_path.write_bytes(payload_bytes)
                meta["payload_file"] = relative_to_root(payload_path)
                meta["payload_sha256"] = hashlib.sha256(payload_bytes).hexdigest()

            page_metas.append(meta)

            for item in items:
                record = self.map_item(item)
                if record is None:
                    continue

                role = match_role(str(record.get("title_raw") or ""))
                if role is None:
                    rejected.append(
                        {
                            "source": self.name,
                            "title_raw": record.get("title_raw"),
                            "company_name_raw": record.get("company_name_raw"),
                            "url": record.get("url"),
                            "reason": "role_out_of_scope",
                        }
                    )
                    continue

                source_job_id = str(record.get("source_job_id") or "").strip()
                if not source_job_id:
                    source_job_id = hashlib.sha1(
                        str(record.get("url") or "").encode("utf-8")
                    ).hexdigest()[:16]

                description_html = str(record.pop("description_html", "") or "")
                description_text, pii_counts = redact_pii(html_to_text(description_html))

                record.update(
                    {
                        "source": self.name,
                        "source_job_id": source_job_id,
                        "record_id": hashlib.sha1(
                            f"{self.name}|{source_job_id}".encode("utf-8")
                        ).hexdigest()[:16],
                        "role_family": role.role_family,
                        "role_match_keyword": role.matched_keyword,
                        "description_text": description_text,
                        "description_chars": len(description_text),
                        "pii_redactions": pii_counts,
                        "scraped_at": started.isoformat(),
                        "run_id": run_id,
                        "scraper_version": __version__,
                    }
                )

                summary.records_kept += 1
                summary.role_counts[role.role_family] = (
                    summary.role_counts.get(role.role_family, 0) + 1
                )
                for key, value in pii_counts.items():
                    summary.pii_redactions[key] = summary.pii_redactions.get(key, 0) + value

                kept.append(record)

            logger.info(
                "%s: halaman %s -- %s item, total kept=%s",
                self.name,
                page,
                len(items),
                summary.records_kept,
            )

            self.after_page(payload, page)

            if not self.has_next_page(payload, page):
                break

        summary.records_rejected = len(rejected)
        summary.finished_at = datetime.now(timezone.utc).isoformat()

        if not dry_run:
            interim_path = interim_dir / f"postings_{run_id}.jsonl"
            self._write_jsonl(interim_path, kept)
            self._write_jsonl(interim_dir / f"rejected_{run_id}.jsonl", rejected)

            manifest = {
                "source": self.name,
                "display_name": summary.display_name,
                "attribution": self.attribution,
                "base_url": self.base_url,
                "scraper_version": __version__,
                "user_agent": USER_AGENT,
                "rate_limit_seconds": self.rate_limit_seconds,
                "source_params": self.source_params,
                "pages": page_metas,
                "summary": summary.to_dict(),
            }
            (raw_dir / "manifest.json").write_text(
                json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
            )

            summary.raw_dir = relative_to_root(raw_dir)
            summary.interim_path = relative_to_root(interim_path)

            summary_path = interim_dir / f"summary_{run_id}.json"
            summary_path.write_text(
                json.dumps(summary.to_dict(), ensure_ascii=False, indent=2),
                encoding="utf-8",
            )

            self._append_log(summary)

        return summary

    # ------------------------------------------------------------------ utils
    @staticmethod
    def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
        with path.open("w", encoding="utf-8", newline="\n") as handle:
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=False))
                handle.write("\n")

    @staticmethod
    def _append_log(summary: RunSummary) -> None:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        entry = {
            "logged_at": datetime.now(timezone.utc).isoformat(),
            **summary.to_dict(),
        }
        with LOG_PATH.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False))
            handle.write("\n")
