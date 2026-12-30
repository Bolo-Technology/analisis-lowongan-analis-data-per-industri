"""Uji offline untuk pemetaan adapter Remote OK dan Jobicy."""

from __future__ import annotations

import unittest

from scraper.sources.jobicy import JobicySource
from scraper.sources.remoteok import RemoteOkSource
from scraper.sources.himalayas import HimalayasSource


class TestRemoteOkMapping(unittest.TestCase):
    def setUp(self):
        self.source = RemoteOkSource()
        self.item = {
            "id": "12345",
            "position": "Senior Data Analyst",
            "company": "Acme",
            "description": "<p>SQL and Python</p>",
            "url": "https://remoteok.com/remote-jobs/12345",
            "location": "Worldwide",
            "date": "2026-11-24T00:20:07+00:00",
            "tags": ["sql", "python"],
            "salary_min": 90000,
            "salary_max": 120000,
        }

    def test_legal_metadata_item_is_skipped(self):
        payload = [{"last_updated": 1795566028, "legal": "terms..."}, self.item]
        self.assertEqual(self.source.extract_items(payload), [self.item])

    def test_maps_core_fields(self):
        record = self.source.map_item(self.item)
        self.assertIsNotNone(record)
        self.assertEqual(record["source_job_id"], "12345")
        self.assertEqual(record["title_raw"], "Senior Data Analyst")
        self.assertEqual(record["company_name_raw"], "Acme")
        self.assertEqual(record["posted_date"], "2026-11-24")
        self.assertEqual(record["work_mode_raw"], "Remote")
        self.assertEqual(record["salary_min"], 90000.0)
        self.assertEqual(record["salary_max"], 120000.0)
        self.assertEqual(record["salary_currency"], "USD")
        self.assertEqual(record["salary_period"], "yearly")
        self.assertIsNone(record["portal_industry_raw"])

    def test_zero_salary_becomes_none(self):
        item = dict(self.item)
        item["salary_min"] = 0
        item["salary_max"] = 0
        record = self.source.map_item(item)
        self.assertIsNone(record["salary_min"])
        self.assertIsNone(record["salary_max"])
        self.assertIsNone(record["salary_currency"])
        self.assertIsNone(record["salary_raw"])

    def test_no_pagination(self):
        self.assertFalse(self.source.has_next_page([], 1))


class TestJobicyMapping(unittest.TestCase):
    def setUp(self):
        self.source = JobicySource()
        self.item = {
            "id": 164191,
            "url": "https://jobicy.com/jobs/164191-data-analyst",
            "jobTitle": "Data Analyst",
            "companyName": "Example Co",
            "jobIndustry": ["Data Science & Analytics"],
            "jobType": ["Full-Time"],
            "jobGeo": "APAC",
            "jobLevel": "Senior",
            "jobExcerpt": "short",
            "jobDescription": "<p>SQL and Tableau</p>",
            "pubDate": "2026-11-24T22:45:20+00:00",
            "salaryMin": 60000,
            "salaryMax": 80000,
            "salaryCurrency": "USD",
            "salaryPeriod": "yearly",
        }

    def test_extracts_jobs(self):
        payload = {"success": True, "jobs": [self.item], "nextCursor": None}
        self.assertEqual(self.source.extract_items(payload), [self.item])
        self.assertEqual(self.source.extract_items({"success": False}), [])

    def test_maps_core_fields(self):
        record = self.source.map_item(self.item)
        self.assertIsNotNone(record)
        self.assertEqual(record["source_job_id"], "164191")
        self.assertEqual(record["title_raw"], "Data Analyst")
        self.assertEqual(record["posted_date"], "2026-11-24")
        self.assertEqual(record["work_mode_raw"], "Remote")
        self.assertEqual(record["portal_level_raw"], "Senior")
        self.assertEqual(record["employment_type_raw"], "Full-Time")
        self.assertEqual(record["salary_currency"], "USD")
        self.assertEqual(record["salary_period"], "yearly")

    def test_job_industry_is_not_company_industry(self):
        record = self.source.map_item(self.item)
        self.assertEqual(record["portal_category_raw"], "Data Science & Analytics")
        self.assertIsNone(record["portal_industry_raw"])

    def test_cursor_pagination(self):
        payload = {"success": True, "jobs": [self.item], "nextCursor": "abc"}
        self.source.after_page(payload, 1)
        self.assertIn("cursor=abc", self.source.build_url(2))
        self.assertTrue(self.source.has_next_page(payload, 1))

        payload_end = {"success": True, "jobs": [self.item], "nextCursor": None}
        self.source.after_page(payload_end, 2)
        self.assertFalse(self.source.has_next_page(payload_end, 2))
        self.assertNotIn("cursor=", self.source.build_url(3))

    def test_custom_industry_param(self):
        source = JobicySource(industry="")
        self.assertNotIn("industry=", source.build_url(1))
        source_default = JobicySource()
        self.assertIn("industry=data-science", source_default.build_url(1))


class TestHimalayasMapping(unittest.TestCase):
    def setUp(self):
        self.source = HimalayasSource()
        self.item = {
            "guid": "abc-guid",
            "title": "Data Analyst",
            "companyName": "Example Co",
            "description": "<p>SQL and Python</p>",
            "applicationLink": "https://himalayas.app/companies/example/jobs/data-analyst",
            "locationRestrictions": ["Indonesia", "Singapore"],
            "categories": ["Data Analysis"],
            "parentCategories": ["Data"],
            "seniority": ["Mid-level"],
            "employmentType": "Full Time",
            "pubDate": 1795568115,
            "minSalary": 1000,
            "maxSalary": 2000,
            "currency": "USD",
            "salaryPeriod": "monthly",
        }

    def test_maps_core_fields(self):
        record = self.source.map_item(self.item)
        self.assertIsNotNone(record)
        self.assertEqual(record["source_job_id"], "abc-guid")
        self.assertEqual(record["title_raw"], "Data Analyst")
        self.assertEqual(record["posted_date"], "2026-11-25")
        self.assertEqual(record["location_raw"], "Indonesia, Singapore")
        self.assertEqual(record["work_mode_raw"], "Remote")
        self.assertEqual(record["portal_level_raw"], "Mid-level")
        self.assertEqual(record["portal_category_raw"], "Data Analysis")
        self.assertEqual(record["salary_currency"], "USD")
        self.assertEqual(record["salary_period"], "monthly")

    def test_worldwide_when_no_location_restriction(self):
        item = dict(self.item)
        item["locationRestrictions"] = []
        record = self.source.map_item(item)
        self.assertEqual(record["location_raw"], "Worldwide")

    def test_categories_are_not_company_industry(self):
        record = self.source.map_item(self.item)
        self.assertIsNone(record["portal_industry_raw"])

    def test_page_pagination_url(self):
        self.assertIn("page=3", self.source.build_url(3))
        self.assertIn("q=data+analyst", self.source.build_url(1))


if __name__ == "__main__":
    unittest.main()
