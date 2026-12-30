"""Uji offline untuk normalisasi teks dan redaksi PII."""

from __future__ import annotations

import unittest

from scraper.text import html_to_text, redact_pii


class TestHtmlToText(unittest.TestCase):
    def test_strips_tags_and_normalises_whitespace(self):
        html = "<p>Hello <b>world</b></p><br/><p>Second   line</p>"
        text = html_to_text(html)
        self.assertIn("Hello world", text)
        self.assertIn("Second line", text)
        self.assertNotIn("<p>", text)

    def test_empty(self):
        self.assertEqual(html_to_text(None), "")
        self.assertEqual(html_to_text(""), "")


class TestRedactPii(unittest.TestCase):
    def test_email(self):
        text, counts = redact_pii("Kirim CV ke recruiter@example.com segera.")
        self.assertNotIn("recruiter@example.com", text)
        self.assertIn("[REDACTED_EMAIL]", text)
        self.assertEqual(counts["email"], 1)

    def test_labelled_phone(self):
        text, counts = redact_pii("Hubungi: Tel 06174 29040 untuk info.")
        self.assertNotIn("06174 29040", text)
        self.assertEqual(counts["phone"], 1)

    def test_plus_phone(self):
        text, counts = redact_pii("WA +62 812-3456-7890 ya")
        self.assertNotIn("812-3456-7890", text)
        self.assertEqual(counts["phone"], 1)

    def test_salary_numbers_are_not_redacted(self):
        text, counts = redact_pii("Compensation: $95K - $115K, 2026-11-25")
        self.assertEqual(counts["phone"], 0)
        self.assertIn("$95K", text)

    def test_clean_text_untouched(self):
        original = "We need SQL, Python, and Tableau skills."
        text, counts = redact_pii(original)
        self.assertEqual(text, original)
        self.assertEqual(counts, {"email": 0, "phone": 0})


if __name__ == "__main__":
    unittest.main()
