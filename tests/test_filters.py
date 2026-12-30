"""Uji offline untuk filter peran dan redaksi PII (tanpa jaringan)."""

from __future__ import annotations

import unittest

from scraper.filters import match_role, normalize_title


class TestNormalizeTitle(unittest.TestCase):
    def test_accents_and_punctuation(self):
        self.assertEqual(normalize_title("Analyste de Données (H/F)"), "analyste de donnees h f")
        self.assertEqual(normalize_title("Sr. Data-Analyst"), "sr. data analyst")


class TestMatchRole(unittest.TestCase):
    def test_primary_role_variants(self):
        cases = [
            "Data Analyst",
            "Senior Data Analyst",
            "Junior Data Analyst (Remote)",
            "Data Analytics Specialist",
            "Datenanalyst (m/w/d)",
            "Analis Data",
            "Analista de Datos",
            "Analyste de Données",
        ]
        for title in cases:
            with self.subTest(title=title):
                result = match_role(title)
                self.assertIsNotNone(result)
                self.assertEqual(result.role_family, "Data Analyst")

    def test_adjacent_roles(self):
        cases = {
            "Business Intelligence Analyst": "Business Intelligence Analyst",
            "BI Developer": "Business Intelligence Analyst",
            "Analytics Engineer": "Analytics Engineer",
            "Data Engineer": "Data Engineer",
            "Senior Data Scientist": "Data Scientist",
            "Business Systems Analyst": "Business Analyst",
        }
        for title, expected in cases.items():
            with self.subTest(title=title):
                result = match_role(title)
                self.assertIsNotNone(result)
                self.assertEqual(result.role_family, expected)

    def test_out_of_scope_roles(self):
        for title in [
            "Sales Analyst",
            "Financial Analyst",
            "Marketing Manager",
            "Business Recruiter",
            "Product Engineer",
            "Account Executive",
            "Solutions Architect",
        ]:
            with self.subTest(title=title):
                self.assertIsNone(match_role(title))

    def test_business_intelligence_not_business_analyst(self):
        result = match_role("Business Intelligence Analyst")
        self.assertEqual(result.role_family, "Business Intelligence Analyst")

    def test_empty_title(self):
        self.assertIsNone(match_role(""))
        self.assertIsNone(match_role("   "))


if __name__ == "__main__":
    unittest.main()
