"""Uji offline untuk parsing lokasi."""

from __future__ import annotations

import unittest

from mapping.location_rules import parse_location


class TestParseLocation(unittest.TestCase):
    def test_country_only(self):
        result = parse_location("United States")
        self.assertEqual(result.country, "United States")
        self.assertEqual(result.country_code, "US")
        self.assertEqual(result.region_group, "North America")
        self.assertFalse(result.is_multi_country)

    def test_aliases(self):
        self.assertEqual(parse_location("USA").country, "United States")
        self.assertEqual(parse_location("UK").country, "United Kingdom")

    def test_city_wins(self):
        result = parse_location("Berlin")
        self.assertEqual(result.city, "Berlin")
        self.assertEqual(result.country, "Germany")

    def test_city_with_qualifier(self):
        result = parse_location("London (Shoreditch)")
        self.assertEqual(result.city, "London")
        self.assertEqual(result.country, "United Kingdom")

    def test_city_and_country_parts(self):
        result = parse_location("Birmingham , England, United Kingdom")
        self.assertEqual(result.city, "Birmingham")
        self.assertEqual(result.country, "United Kingdom")
        self.assertFalse(result.is_multi_country)

    def test_hyphenated_city(self):
        result = parse_location("Ivry-sur-Seine")
        self.assertEqual(result.country, "France")
        self.assertTrue(result.matched)

    def test_multi_country(self):
        result = parse_location("Canada, United States")
        self.assertEqual(result.country, "Multiple countries")
        self.assertTrue(result.is_multi_country)
        self.assertEqual(result.region_group, "North America")

    def test_global(self):
        self.assertEqual(parse_location("Worldwide").region_group, "Global")
        self.assertEqual(parse_location("Remote job").region_group, "Global")

    def test_empty_is_unknown(self):
        result = parse_location(None)
        self.assertEqual(result.region_group, "Unknown")
        self.assertFalse(result.matched)

    def test_region_keyword(self):
        self.assertEqual(parse_location("LATAM").region_group, "Latin America")


if __name__ == "__main__":
    unittest.main()