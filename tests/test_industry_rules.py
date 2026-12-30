"""Uji offline untuk pemetaan industri berbasis aturan."""

from __future__ import annotations

import unittest

from mapping.industry_rules import OTHER, classify, company_key, is_staffing, normalize_text


class TestNormalizeText(unittest.TestCase):
    def test_strips_html_and_accents(self):
        text = normalize_text("<p>Café <b>Bank</b> of México</p>")
        self.assertEqual(text, "cafe bank of mexico")

    def test_empty(self):
        self.assertEqual(normalize_text(None), "")
        self.assertEqual(normalize_text(""), "")

    def test_company_key_removes_punctuation(self):
        self.assertEqual(company_key("Bausch Health US, LLC"), "bausch health us llc")
        self.assertEqual(company_key("6sense Insights, Inc."), "6sense insights inc")


class TestClassify(unittest.TestCase):
    def test_override_wins(self):
        overrides = {"monzo": ("Finance & Banking", "neobank")}
        result = classify("Monzo", "We build software for developers", overrides)
        self.assertEqual(result.industry, "Finance & Banking")
        self.assertEqual(result.source, "override")
        self.assertEqual(result.confidence, 1.0)

    def test_company_name_rule(self):
        result = classify("Boston Medical Center", "We are hiring a data analyst")
        self.assertEqual(result.industry, "Healthcare & Pharma")
        self.assertEqual(result.source, "company_name")

    def test_rule_from_description(self):
        result = classify("Acme Ltd", "We are a global streaming and entertainment company.")
        self.assertEqual(result.industry, "Media & Entertainment")
        self.assertEqual(result.source, "rule")

    def test_unknown_when_no_signal(self):
        result = classify("Acme Ltd", "Build dashboards and write SQL.")
        self.assertEqual(result.industry, OTHER)
        self.assertEqual(result.source, "unknown")

    def test_tie_is_unknown(self):
        # Netflix: sinyal media dan teknologi sama kuat -> konservatif Unknown.
        result = classify("Example", "We are a technology and media platform")
        self.assertEqual(result.industry, OTHER)

    def test_staffing_flag(self):
        result = classify(
            "AIDA Recruitment",
            "We are a recruitment firm helping clients hire analysts.",
        )
        self.assertEqual(result.industry, "Consulting & Professional Services")
        self.assertTrue(is_staffing("AIDA Recruitment"))


if __name__ == "__main__":
    unittest.main()