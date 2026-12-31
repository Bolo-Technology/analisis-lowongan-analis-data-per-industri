"""Adapter Remote OK (https://remoteok.com/api).

Kepatuhan (lihat `docs/data_sourcing.md`):
- robots.txt: `Allow: /`, `Crawl-delay: 1`; endpoint AJAX `get_jobs` dilarang,
  tetapi API publik `/api` diizinkan.
- Ketentuan API (dikutip dari item pertama respons):
  "Please link back (with follow, and without nofollow!) to the URL on Remote OK
  and mention Remote OK as a source... If you do not we'll have to suspend API
  access."

Catatan data:
- Feed berisi 100 lowongan terbaru; tidak ada paginasi.
- Semua lowongan remote; gaji (jika ada) dalam USD per tahun.
- `tags` adalah tag teknologi/skill, bukan industri perusahaan.
"""

from __future__ import annotations

import re
from typing import Any

from ..base import BaseSource

_ISO_DATE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})")


class RemoteOkSource(BaseSource):
    name = "remoteok"
    display_name = "Remote OK"
    base_url = "https://remoteok.com/api"
    attribution = (
        "Data lowongan dari Remote OK (https://remoteok.com), ditautkan balik sesuai "
        "ketentuan API Remote OK."
    )
    default_max_pages = 1

    def build_url(self, page: int) -> str:
        # API Remote OK tidak memakai paginasi; `page` diabaikan.
        return self.base_url

    def extract_items(self, payload: Any) -> list[dict[str, Any]]:
        if not isinstance(payload, list):
            return []
        # Item pertama adalah metadata legal (tanpa `id`); sisanya lowongan.
        return [
            item
            for item in payload
            if isinstance(item, dict) and item.get("id") and item.get("position")
        ]

    def has_next_page(self, payload: Any, page: int) -> bool:
        return False

    def map_item(self, item: dict[str, Any]) -> dict[str, Any] | None:
        title = str(item.get("position") or "").strip()
        company = str(item.get("company") or "").strip()
        if not title or not company:
            return None

        posted_date = None
        posted_date_raw = item.get("date")
        if isinstance(posted_date_raw, str):
            match = _ISO_DATE_RE.match(posted_date_raw.strip())
            if match:
                posted_date = match.group(1)

        salary_min = self._positive_number(item.get("salary_min"))
        salary_max = self._positive_number(item.get("salary_max"))
        currency = "USD" if (salary_min or salary_max) else None
        salary_raw = None
        if salary_min or salary_max:
            salary_raw = f"USD {salary_min or '?'} - {salary_max or '?'} per year"

        tags = [str(tag) for tag in (item.get("tags") or []) if tag]

        return {
            "source_job_id": str(item.get("id")),
            "url": item.get("url") or item.get("apply_url"),
            "title_raw": title,
            "company_name_raw": company,
            "location_raw": str(item.get("location") or "").strip() or None,
            "description_html": item.get("description") or "",
            "posted_date": posted_date,
            "posted_date_raw": posted_date_raw,
            "employment_type_raw": None,
            "portal_category_raw": None,
            "portal_tags": tags,
            "portal_level_raw": None,
            "work_mode_raw": "Remote",
            "salary_min": salary_min,
            "salary_max": salary_max,
            "salary_currency": currency,
            "salary_period": "yearly" if currency else None,
            "salary_raw": salary_raw,
            "portal_industry_raw": None,
        }

    @staticmethod
    def _positive_number(value: Any) -> float | None:
        try:
            number = float(value)
        except (TypeError, ValueError):
            return None
        return number if number > 0 else None
