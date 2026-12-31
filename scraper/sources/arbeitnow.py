"""Adapter Arbeitnow (https://www.arbeitnow.com/api/job-board-api).

Kepatuhan (lihat `docs/data_sourcing.md`):
- robots.txt: `User-agent: *` / `Disallow:` (kosong) -> seluruh situs diizinkan.
- API publik tanpa API key.

Keterbatasan data:
- Tidak ada field industri maupun gaji.
- `remote = false` TIDAK berarti onsite -> dipetakan ke `Unknown` (D-009).
- `tags` adalah kategori pekerjaan, bukan industri perusahaan.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from ..base import BaseSource

_ISO_DATE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})")


class ArbeitnowSource(BaseSource):
    name = "arbeitnow"
    display_name = "Arbeitnow"
    base_url = "https://www.arbeitnow.com/api/job-board-api"
    attribution = "Data lowongan dari Arbeitnow (https://www.arbeitnow.com)"
    default_max_pages = 2

    def build_url(self, page: int) -> str:
        return f"{self.base_url}?page={page}"

    def extract_items(self, payload: Any) -> list[dict[str, Any]]:
        if isinstance(payload, dict):
            data = payload.get("data")
            if isinstance(data, list):
                return [item for item in data if isinstance(item, dict)]
        return []

    def has_next_page(self, payload: Any, page: int) -> bool:
        items = self.extract_items(payload)
        if not items:
            return False
        if not isinstance(payload, dict):
            return False

        links = payload.get("links") or {}
        next_link = links.get("next") if isinstance(links, dict) else None
        if next_link:
            return True

        meta = payload.get("meta") or {}
        last_page = meta.get("last_page") if isinstance(meta, dict) else None
        if isinstance(last_page, int):
            return page < last_page

        return True

    def map_item(self, item: dict[str, Any]) -> dict[str, Any] | None:
        title = str(item.get("title") or "").strip()
        company = str(item.get("company_name") or "").strip()
        if not title or not company:
            return None

        posted_date, posted_date_raw = self._parse_created_at(item.get("created_at"))

        tags = [str(tag) for tag in (item.get("tags") or []) if tag]
        job_types = [str(job_type) for job_type in (item.get("job_types") or []) if job_type]

        return {
            "source_job_id": str(item.get("slug") or "").strip() or None,
            "url": item.get("url"),
            "title_raw": title,
            "company_name_raw": company,
            "location_raw": str(item.get("location") or "").strip() or None,
            "description_html": item.get("description") or "",
            "posted_date": posted_date,
            "posted_date_raw": posted_date_raw,
            "employment_type_raw": ", ".join(job_types) or None,
            "portal_category_raw": tags[0] if tags else None,
            "portal_tags": tags,
            "portal_level_raw": None,
            "work_mode_raw": "Remote" if item.get("remote") else "Unknown",
            "salary_min": None,
            "salary_max": None,
            "salary_currency": None,
            "salary_period": None,
            "salary_raw": None,
            "portal_industry_raw": None,
        }

    @staticmethod
    def _parse_created_at(value: Any) -> tuple[str | None, str | None]:
        if isinstance(value, (int, float)):
            moment = datetime.fromtimestamp(value, tz=timezone.utc)
            return moment.date().isoformat(), moment.isoformat()
        if isinstance(value, str):
            match = _ISO_DATE_RE.match(value.strip())
            if match:
                return match.group(1), value
        return None, None if value is None else str(value)
