"""Adapter Himalayas (https://himalayas.app/jobs/api/search).

Kepatuhan (lihat https://himalayas.app/api dan https://himalayas.app/terms#api):
- robots.txt mengizinkan; API publik tanpa key.
- Wajib: tautkan ke lowongan di Himalayas sebagai sumber; gunakan `applicationLink`.
- Jangan meneruskan listing ke job board/aggregator lain (proyek ini hanya
  analisis agregat, bukan job board).
- Maksimal 20 item per halaman; gunakan `page` untuk pencarian.

Catatan data:
- `categories` / `parentCategories` adalah kategori pekerjaan, bukan industri
  perusahaan.
- `seniority` adalah array (mis. ["Senior"]) -> disimpan sebagai `portal_level_raw`.
- `pubDate` adalah Unix timestamp detik.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlencode

from ..base import BaseSource


class HimalayasSource(BaseSource):
    name = "himalayas"
    display_name = "Himalayas"
    base_url = "https://himalayas.app/jobs/api/search"
    attribution = "Data lowongan dari Himalayas (https://himalayas.app), ditautkan sebagai sumber."
    default_max_pages = 10

    def __init__(self, **kwargs: str) -> None:
        super().__init__(**kwargs)
        self.query = self.source_params.get("q", "data analyst")
        self.country = self.source_params.get("country", "")
        self.seniority = self.source_params.get("seniority", "")
        self.employment_type = self.source_params.get("employment_type", "")

    def build_url(self, page: int) -> str:
        params: dict[str, Any] = {"q": self.query, "page": page}
        if self.country:
            params["country"] = self.country
        if self.seniority:
            params["seniority"] = self.seniority
        if self.employment_type:
            params["employment_type"] = self.employment_type
        return f"{self.base_url}?{urlencode(params)}"

    def extract_items(self, payload: Any) -> list[dict[str, Any]]:
        if isinstance(payload, dict):
            jobs = payload.get("jobs")
            if isinstance(jobs, list):
                return [job for job in jobs if isinstance(job, dict)]
        return []

    def has_next_page(self, payload: Any, page: int) -> bool:
        return bool(self.extract_items(payload))

    def map_item(self, item: dict[str, Any]) -> dict[str, Any] | None:
        title = str(item.get("title") or "").strip()
        company = str(item.get("companyName") or "").strip()
        guid = item.get("guid")
        if not title or not company or not guid:
            return None

        posted_date, posted_date_raw = self._parse_pubdate(item.get("pubDate"))

        locations = [str(x) for x in (item.get("locationRestrictions") or []) if x]
        categories = [str(x) for x in (item.get("categories") or []) if x]
        seniority = [str(x) for x in (item.get("seniority") or []) if x]

        min_salary = self._positive_number(item.get("minSalary"))
        max_salary = self._positive_number(item.get("maxSalary"))
        currency = str(item.get("currency") or "").strip() or None
        period = str(item.get("salaryPeriod") or "").strip() or None
        salary_raw = None
        if min_salary or max_salary:
            salary_raw = (
                f"{currency or ''} {min_salary or '?'} - {max_salary or '?'} "
                f"per {period or 'unknown period'}"
            ).strip()

        return {
            "source_job_id": str(guid),
            "url": item.get("applicationLink") or item.get("url"),
            "title_raw": title,
            "company_name_raw": company,
            "location_raw": ", ".join(locations) or "Worldwide",
            "description_html": item.get("description") or item.get("excerpt") or "",
            "posted_date": posted_date,
            "posted_date_raw": posted_date_raw,
            "employment_type_raw": str(item.get("employmentType") or "").strip() or None,
            "portal_category_raw": ", ".join(categories) or None,
            "portal_tags": [],
            "portal_level_raw": ", ".join(seniority) or None,
            "work_mode_raw": "Remote",
            "salary_min": min_salary,
            "salary_max": max_salary,
            "salary_currency": currency,
            "salary_period": period,
            "salary_raw": salary_raw,
            "portal_industry_raw": None,
        }

    @staticmethod
    def _parse_pubdate(value: Any) -> tuple[str | None, str | None]:
        if isinstance(value, (int, float)):
            moment = datetime.fromtimestamp(value, tz=timezone.utc)
            return moment.date().isoformat(), moment.isoformat()
        if isinstance(value, str) and value.strip():
            raw = value.strip()
            if raw[:4].isdigit() and len(raw) >= 10:
                return raw[:10], raw
        return None, None if value is None else str(value)

    @staticmethod
    def _positive_number(value: Any) -> float | None:
        try:
            number = float(value)
        except (TypeError, ValueError):
            return None
        return number if number > 0 else None
