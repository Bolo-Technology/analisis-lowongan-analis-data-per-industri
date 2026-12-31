"""Adapter Jobicy (https://jobicy.com/api/jobs).

Kepatuhan (lihat `docs/data_sourcing.md` dan https://jobi.cy/apidocs):
- robots.txt mengizinkan; API publik tanpa API key.
- Fair use: kredit Jobicy + tautkan ke sumber; maksimal 1 request/detik per IP;
  patuhi `Retry-After` saat HTTP 429.
- Data boleh disimpan/diproses; jendela feed 7 hari.

Catatan data:
- `jobIndustry` adalah **kategori pekerjaan** (mis. "Data Science & Analytics"),
  BUKAN industri perusahaan. Jangan dipakai sebagai `dim_company.industry_id`.
- `jobLevel` adalah sinyal seniority yang dapat dipakai pada Tahap 3.
"""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlencode

from ..base import BaseSource

_ISO_DATE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})")


class JobicySource(BaseSource):
    name = "jobicy"
    display_name = "Jobicy"
    base_url = "https://jobicy.com/api/jobs"
    attribution = "Data lowongan dari Jobicy (https://jobicy.com), diberi kredit dan tautan sesuai ketentuan."
    default_max_pages = 10

    def __init__(self, **kwargs: str) -> None:
        super().__init__(**kwargs)
        self.count = int(self.source_params.get("count", "100"))
        self.industry = self.source_params.get("industry", "data-science")
        self.geo = self.source_params.get("geo", "")
        self.tag = self.source_params.get("tag", "")
        self.pagination_state["cursor"] = None

    def build_url(self, page: int) -> str:
        params: dict[str, Any] = {"count": min(self.count, 100)}
        if self.industry:
            params["industry"] = self.industry
        if self.geo:
            params["geo"] = self.geo
        if self.tag:
            params["tag"] = self.tag
        cursor = self.pagination_state.get("cursor")
        if cursor:
            params["cursor"] = cursor
        return f"{self.base_url}?{urlencode(params)}"

    def extract_items(self, payload: Any) -> list[dict[str, Any]]:
        if isinstance(payload, dict) and payload.get("success", True):
            jobs = payload.get("jobs")
            if isinstance(jobs, list):
                return [job for job in jobs if isinstance(job, dict)]
        return []

    def after_page(self, payload: Any, page: int) -> None:
        if isinstance(payload, dict):
            cursor = payload.get("nextCursor")
            self.pagination_state["cursor"] = cursor if isinstance(cursor, str) else None

    def has_next_page(self, payload: Any, page: int) -> bool:
        return bool(self.pagination_state.get("cursor")) and bool(self.extract_items(payload))

    def map_item(self, item: dict[str, Any]) -> dict[str, Any] | None:
        title = str(item.get("jobTitle") or "").strip()
        company = str(item.get("companyName") or "").strip()
        job_id = item.get("id")
        if not title or not company or job_id is None:
            return None

        posted_date = None
        posted_date_raw = item.get("pubDate")
        if isinstance(posted_date_raw, str):
            match = _ISO_DATE_RE.match(posted_date_raw.strip())
            if match:
                posted_date = match.group(1)

        industries = [str(x) for x in (item.get("jobIndustry") or []) if x]
        job_types = [str(x) for x in (item.get("jobType") or []) if x]

        salary_min = self._positive_number(item.get("salaryMin"))
        salary_max = self._positive_number(item.get("salaryMax"))
        currency = str(item.get("salaryCurrency") or "").strip() or None
        period = str(item.get("salaryPeriod") or "").strip() or None
        salary_raw = None
        if salary_min or salary_max:
            salary_raw = (
                f"{currency or ''} {salary_min or '?'} - {salary_max or '?'} "
                f"per {period or 'unknown period'}"
            ).strip()

        return {
            "source_job_id": str(job_id),
            "url": item.get("url"),
            "title_raw": title,
            "company_name_raw": company,
            "location_raw": str(item.get("jobGeo") or "").strip() or None,
            "description_html": item.get("jobDescription") or item.get("jobExcerpt") or "",
            "posted_date": posted_date,
            "posted_date_raw": posted_date_raw,
            "employment_type_raw": ", ".join(job_types) or None,
            "portal_category_raw": ", ".join(industries) or None,
            "portal_tags": [],
            "portal_level_raw": str(item.get("jobLevel") or "").strip() or None,
            "work_mode_raw": "Remote",
            "salary_min": salary_min,
            "salary_max": salary_max,
            "salary_currency": currency,
            "salary_period": period,
            "salary_raw": salary_raw,
            # jobIndustry = kategori pekerjaan, bukan industri perusahaan.
            "portal_industry_raw": None,
        }

    @staticmethod
    def _positive_number(value: Any) -> float | None:
        try:
            number = float(value)
        except (TypeError, ValueError):
            return None
        return number if number > 0 else None
