"""Uji offline untuk helper pembersihan di `load.py`."""

from __future__ import annotations

import unittest

from load import (
    make_dedup_key,
    map_seniority,
    normalize_company,
    normalize_salary_period,
    parse_date,
    parse_number,
)


class TestNormalization(unittest.TestCase):
    def test_company_suffix_and_accents(self):
        self.assertEqual(normalize_company("Acme, Inc."), "acme")
        self.assertEqual(normalize_company("Société Générale S.A."), "societe generale")
        self.assertEqual(normalize_company("PT Maju Bersama Tbk"), "maju bersama")

    def test_company_normalization_is_stable(self):
        self.assertEqual(
            normalize_company("  Example   Corp. "), normalize_company("example")
        )

    def test_dedup_key_ignores_case_and_punctuation(self):
        first = make_dedup_key("Acme, Inc.", "Senior Data Analyst", "Jakarta, ID")
        second = make_dedup_key("acme", "senior data analyst", "jakarta id")
        self.assertEqual(first, second)
        self.assertEqual(len(first), 40)

    def test_salary_period_synonyms(self):
        self.assertEqual(normalize_salary_period("annual"), "yearly")
        self.assertEqual(normalize_salary_period("Per Year"), "yearly")
        self.assertEqual(normalize_salary_period("monthly"), "monthly")
        self.assertEqual(normalize_salary_period("Hour"), "hourly")
        self.assertIsNone(normalize_salary_period(None))
        self.assertEqual(normalize_salary_period("fortnightly"), "fortnightly")


class TestParsing(unittest.TestCase):
    def test_seniority_from_portal_level(self):
        self.assertEqual(map_seniority("Senior"), "Senior")
        self.assertEqual(map_seniority("Entry Level"), "Junior")
        self.assertEqual(map_seniority("Internship"), "Intern")
        self.assertEqual(map_seniority("Mid-level"), "Mid")
        self.assertEqual(map_seniority(None), "Unknown")

    def test_parse_date_handles_iso_and_garbage(self):
        self.assertEqual(parse_date("2026-11-24T15:25:36+00:00").isoformat(), "2026-11-24")
        self.assertIsNone(parse_date("not-a-date"))
        self.assertIsNone(parse_date(None))

    def test_parse_number_rejects_negative(self):
        self.assertEqual(parse_number("90000"), 90000.0)
        self.assertIsNone(parse_number(-1))
        self.assertIsNone(parse_number("n/a"))


if __name__ == "__main__":
    unittest.main()
