"""Uji offline untuk deduplikasi lintas portal."""

from __future__ import annotations

import unittest
from datetime import date

from pipeline.dedup import find_duplicates, sensitivity


def record(rid, company, title, posted="2026-11-20", source="himalayas", level=None, location="United States"):
    return {
        "record_id": rid,
        "company_key": company.lower(),
        "company_name_raw": company,
        "title_raw": title,
        "title_normalized": title.lower(),
        "location_normalized": location.lower(),
        "posted_date": posted,
        "posted_date_parsed": date.fromisoformat(posted),
        "source": source,
        "seniority": level or "Unknown",
        "salary_min": None,
    }


class TestExact(unittest.TestCase):
    def test_same_company_and_title_merges(self):
        records = [
            record("a", "Monzo", "Data Analyst", source="jobicy"),
            record("b", "Monzo", "Data Analyst", source="arbeitnow"),
        ]
        result = find_duplicates(records)
        self.assertEqual(result.duplicate_count, 1)
        self.assertEqual(len(result.pairs), 1)
        self.assertEqual(result.pairs[0].kind, "exact")

    def test_outside_window_not_merged(self):
        records = [
            record("a", "Monzo", "Data Analyst", posted="2026-10-01"),
            record("b", "Monzo", "Data Analyst", posted="2026-11-20"),
        ]
        result = find_duplicates(records)
        self.assertEqual(result.duplicate_count, 0)

    def test_different_company_not_merged(self):
        records = [
            record("a", "Monzo", "Data Analyst"),
            record("b", "Revolut", "Data Analyst"),
        ]
        result = find_duplicates(records)
        self.assertEqual(result.duplicate_count, 0)


class TestFuzzy(unittest.TestCase):
    def test_minor_title_difference_merges(self):
        records = [
            record("a", "Mutt Data", "Data Engineer Senior - Databricks"),
            record("b", "Mutt Data", "Data Engineer Senior - Databricks (Remote)"),
        ]
        result = find_duplicates(records)
        self.assertEqual(result.duplicate_count, 1)
        self.assertEqual(result.pairs[0].kind, "fuzzy")

    def test_seniority_conflict_blocks(self):
        records = [
            record("a", "Mutt Data", "Data Scientist", level="Mid"),
            record("b", "Mutt Data", "Data Scientist Lead", level="Senior"),
        ]
        result = find_duplicates(records)
        self.assertEqual(result.duplicate_count, 0)
        self.assertGreater(result.guarded, 0)

    def test_title_level_conflict_blocks(self):
        records = [
            record("a", "Intercom", "Staff Data Scientist"),
            record("b", "Intercom", "Senior Data Scientist"),
        ]
        result = find_duplicates(records)
        self.assertEqual(result.duplicate_count, 0)

    def test_req_id_conflict_blocks(self):
        records = [
            record("a", "Customertimes", "JR-226353 Data Business Analyst Lead"),
            record("b", "Customertimes", "JR-220860 Data Business Analyst Lead"),
        ]
        result = find_duplicates(records)
        self.assertEqual(result.duplicate_count, 0)


class TestSensitivity(unittest.TestCase):
    def test_thresholds_are_monotonic(self):
        records = [
            record("a", "Mutt Data", "Data Engineer Senior - Databricks"),
            record("b", "Mutt Data", "Data Engineer Senior dl"),
            record("c", "Monzo", "Data Analyst"),
            record("d", "Monzo", "Data Analyst"),
        ]
        output = sensitivity(records)
        self.assertGreaterEqual(output[85]["duplicate_rows"], output[90]["duplicate_rows"])
        self.assertGreaterEqual(output[90]["duplicate_rows"], output[95]["duplicate_rows"])


if __name__ == "__main__":
    unittest.main()