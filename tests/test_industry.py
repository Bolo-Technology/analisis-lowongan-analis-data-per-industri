"""Uji offline untuk agregasi industri per perusahaan."""

from __future__ import annotations

import unittest

from pipeline.industry import assign_industries


def record(rid, company, description, industry_raw=None):
    return {
        "record_id": rid,
        "company_key": company.lower(),
        "company_name_raw": company,
        "description_text": description,
        "portal_industry_raw": industry_raw,
    }


class TestAssignIndustries(unittest.TestCase):
    def test_override_applies_to_all_postings(self):
        records = [
            record("a", "Monzo", "We build software"),
            record("b", "Monzo", "We build software"),
        ]
        result = assign_industries(records, {"monzo": ("Finance & Banking", "neobank")})
        self.assertEqual(result["monzo"].industry, "Finance & Banking")
        self.assertEqual(result["monzo"].n_postings, 2)
        self.assertEqual(result["monzo"].source, "override")

    def test_scores_are_aggregated(self):
        records = [
            record("a", "Acme", "We are a hospital and clinic serving patients."),
            record("b", "Acme", "Our hospital has 200 beds and clinics."),
        ]
        result = assign_industries(records)
        self.assertEqual(result["acme"].industry, "Healthcare & Pharma")
        self.assertEqual(result["acme"].n_postings, 2)

    def test_unknown_when_no_signal(self):
        result = assign_industries([record("a", "Acme", "Write SQL and build dashboards.")])
        self.assertEqual(result["acme"].industry, "Other / Unknown")

    def test_industry_raw_is_preserved(self):
        result = assign_industries([record("a", "Acme", "Hospital", industry_raw="Healthcare")])
        self.assertEqual(result["acme"].industry_raw, "Healthcare")


if __name__ == "__main__":
    unittest.main()