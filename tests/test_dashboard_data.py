"""Unit test untuk fungsi bantu metrik dashboard (tanpa runtime Streamlit)."""

from __future__ import annotations

import unittest

import pandas as pd

from dashboard.data import (
    data_completeness,
    employer_concentration,
    filter_postings,
    industry_distribution,
    industry_role_comparison,
    kpi_metrics,
    prepare_postings,
    role_lift,
    role_mix,
    source_sensitivity,
)


def sample_frame() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "source": "stapply",
                "industry_name": "Technology",
                "role_family": "Data Analyst",
                "country": "United States",
                "work_mode": "Remote",
                "seniority": "Unknown",
                "company_key": "acme",
                "is_duplicate": False,
                "posted_date": "2026-11-01",
                "salary_min": 100.0,
                "salary_max": 200.0,
            },
            {
                "source": "stapply",
                "industry_name": "Technology",
                "role_family": "Data Engineer",
                "country": "United States",
                "work_mode": "Remote",
                "seniority": "Unknown",
                "company_key": "acme",
                "is_duplicate": True,
                "posted_date": "2026-11-01",
                "salary_min": None,
                "salary_max": None,
            },
            {
                "source": "himalayas",
                "industry_name": "Finance & Banking",
                "role_family": "Data Analyst",
                "country": "Unknown",
                "work_mode": "Unknown",
                "seniority": "Mid",
                "company_key": "beta",
                "is_duplicate": False,
                "posted_date": "2026-10-15",
                "salary_min": None,
                "salary_max": None,
            },
            {
                "source": "himalayas",
                "industry_name": "Other / Unknown",
                "role_family": "Data Analyst",
                "country": "Unknown",
                "work_mode": "Unknown",
                "seniority": "Unknown",
                "company_key": "gamma",
                "is_duplicate": False,
                "posted_date": "2026-10-15",
                "salary_min": None,
                "salary_max": None,
            },
        ]
    )


class TestPrepareAndFilter(unittest.TestCase):
    def test_prepare_drops_manual_and_fills_unknowns(self):
        frame = sample_frame()
        frame.loc[0, "source"] = "linkedin_manual"
        prepared = prepare_postings(frame)
        self.assertEqual(len(prepared), 3)
        self.assertNotIn("linkedin_manual", prepared["source"].tolist())

    def test_prepare_fills_missing_values(self):
        frame = sample_frame()
        frame.loc[2, "industry_name"] = None
        prepared = prepare_postings(frame)
        self.assertEqual(prepared.loc[2, "industry_name"], "Other / Unknown")

    def test_filter_unique_only_and_source(self):
        prepared = prepare_postings(sample_frame())
        unique = filter_postings(prepared, unique_only=True)
        self.assertEqual(len(unique), 3)
        self.assertFalse(unique["is_duplicate"].any())

        stapply_only = filter_postings(prepared, sources=["stapply"])
        self.assertEqual(len(stapply_only), 2)

    def test_filter_country(self):
        prepared = prepare_postings(sample_frame())
        us = filter_postings(prepared, countries=["United States"])
        self.assertEqual(len(us), 2)
        all_countries = filter_postings(prepared, countries=["All countries"])
        self.assertEqual(len(all_countries), 4)


class TestMetrics(unittest.TestCase):
    def setUp(self):
        self.df = prepare_postings(sample_frame())

    def test_kpi_metrics(self):
        kpi = kpi_metrics(self.df)
        self.assertEqual(kpi["postings"], 4)
        self.assertEqual(kpi["unique_postings"], 3)
        self.assertEqual(kpi["companies"], 3)
        self.assertEqual(kpi["data_analyst"], 3)
        self.assertEqual(kpi["data_analyst_share_pct"], 75.0)
        self.assertEqual(kpi["unknown_industry"], 1)
        self.assertEqual(kpi["unknown_industry_pct"], 25.0)

    def test_industry_distribution_uses_all_role_postings_in_denominator(self):
        dist = industry_distribution(self.df, role="Data Analyst")
        shares = dict(zip(dist["industry"], dist["share_pct"]))
        # Total 3 lowongan Analis Data; Teknologi 1, Keuangan 1.
        self.assertAlmostEqual(shares["Technology"], 33.33, places=2)
        self.assertAlmostEqual(shares["Finance & Banking"], 33.33, places=2)
        self.assertNotIn("Other / Unknown", dist["industry"].tolist())

    def test_industry_role_comparison_denominators(self):
        comp = industry_role_comparison(self.df, top_n=10)
        row = comp[comp["industry"] == "Technology"].iloc[0]
        # Semua peran: 2 dari 4 lowongan = 50%; Analis Data: 1 dari 3 = 33,33%.
        self.assertAlmostEqual(row["all_roles_share_pct"], 50.0, places=2)
        self.assertAlmostEqual(row["da_share_pct"], 33.33, places=2)

    def test_role_mix(self):
        mix = role_mix(self.df, "Technology")
        self.assertEqual(set(mix["role_family"]), {"Data Analyst", "Data Engineer"})
        self.assertEqual(mix["postings"].sum(), 2)

    def test_role_lift_marks_small_cells(self):
        lift = role_lift(self.df, min_cell_n=2)
        self.assertTrue((lift["n"] >= 0).all())
        # Semua sel di sini memiliki n < 2, jadi tidak ada yang ditampilkan.
        self.assertFalse(lift["shown"].any())

    def test_source_sensitivity(self):
        sens, n_all, n_no_st = source_sensitivity(self.df, top_n=10)
        self.assertEqual(n_all, 4)
        self.assertEqual(n_no_st, 2)
        tech = sens[sens["industry"] == "Technology"].iloc[0]
        # Semua: 2/4 = 50%; tanpa stapply: 0/2 = 0%.
        self.assertAlmostEqual(tech["all_pct"], 50.0, places=2)
        self.assertAlmostEqual(tech["excluding_stapply_pct"], 0.0, places=2)

    def test_employer_concentration(self):
        conc, overall = employer_concentration(self.df)
        tech = conc[conc["industry"] == "Technology"].iloc[0]
        self.assertEqual(tech["postings"], 2)
        self.assertAlmostEqual(tech["top5_share_pct"], 100.0, places=2)
        self.assertAlmostEqual(overall, 100.0, places=2)

    def test_data_completeness(self):
        comp = data_completeness(self.df)
        stapply = comp[comp["source"] == "stapply"].iloc[0]
        self.assertEqual(stapply["n"], 2)
        self.assertEqual(stapply["Industry"], 100.0)
        self.assertEqual(stapply["Salary"], 50.0)
        self.assertEqual(stapply["Seniority"], 0.0)

    def test_empty_filter_returns_zero_metrics(self):
        empty = filter_postings(self.df, sources=["jobicy"])
        kpi = kpi_metrics(empty)
        self.assertEqual(kpi["postings"], 0)
        self.assertEqual(kpi["data_analyst"], 0)
        self.assertEqual(kpi["unknown_industry_pct"], 0.0)


if __name__ == "__main__":
    unittest.main()
