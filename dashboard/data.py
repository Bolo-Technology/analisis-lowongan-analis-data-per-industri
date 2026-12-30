"""Data loading and metric calculations for the Streamlit dashboard.

The dashboard reads the clean Parquet snapshot directly (never MySQL), so the
same numbers can be reproduced locally and on Streamlit Community Cloud.
"""

from __future__ import annotations

import pandas as pd

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA_PATH = ROOT / "data" / "clean" / "postings.parquet"

UNKNOWN_INDUSTRY = "Other / Unknown"
UNKNOWN = "Unknown"

SOURCE_LABELS = {
    "stapply": "Stapply",
    "himalayas": "Himalayas",
    "arbeitnow": "Arbeitnow",
    "jobicy": "Jobicy",
    "remoteok": "RemoteOK",
}

ROLE_LABELS = {
    "Data Analyst": "Data Analyst",
    "Data Engineer": "Data Engineer",
    "Data Scientist": "Data Scientist",
    "Business Analyst": "Business Analyst",
    "Analytics Engineer": "Analytics Engineer",
    "Business Intelligence Analyst": "Business Intelligence Analyst",
}


def prepare_postings(df: pd.DataFrame) -> pd.DataFrame:
    """Normalise the clean snapshot for display without changing source data."""
    data = df.copy()
    # Defensive filter: the final snapshot is non-manual only.
    data = data[~data["source"].fillna("").str.contains("_manual", na=False)].copy()

    for col in ["source", "role_family", "country", "work_mode", "seniority"]:
        data[col] = data[col].fillna(UNKNOWN)
    data["industry_name"] = data["industry_name"].fillna(UNKNOWN_INDUSTRY)

    data["is_duplicate"] = data["is_duplicate"].fillna(False).astype(bool)
    data["company_key"] = data["company_key"].fillna("Unknown company")
    data["posted_date"] = pd.to_datetime(data["posted_date"], errors="coerce")
    return data


def load_postings(path: Path | str = DEFAULT_DATA_PATH) -> pd.DataFrame:
    """Load the clean Parquet snapshot."""
    return prepare_postings(pd.read_parquet(path))


def filter_postings(
    df: pd.DataFrame,
    sources: list[str] | None = None,
    countries: list[str] | None = None,
    industries: list[str] | None = None,
    unique_only: bool = False,
) -> pd.DataFrame:
    """Apply dashboard filters consistently to every visual."""
    data = df.copy()
    if sources is not None:
        data = data[data["source"].isin(sources)]
    if countries is not None and "All countries" not in countries:
        data = data[data["country"].isin(countries)]
    if industries is not None:
        data = data[data["industry_name"].isin(industries)]
    if unique_only:
        data = data[~data["is_duplicate"]]
    return data.copy()


def kpi_metrics(df: pd.DataFrame) -> dict[str, float | int]:
    """Headline metrics for the current filter selection."""
    total = len(df)
    unique = int((~df["is_duplicate"]).sum()) if total else 0
    da = df[df["role_family"] == "Data Analyst"]
    unknown = int((df["industry_name"] == UNKNOWN_INDUSTRY).sum()) if total else 0
    return {
        "postings": int(total),
        "unique_postings": unique,
        "companies": int(df["company_key"].nunique()) if total else 0,
        "data_analyst": int(len(da)),
        "data_analyst_share_pct": round(len(da) / total * 100, 2) if total else 0.0,
        "unknown_industry": unknown,
        "unknown_industry_pct": round(unknown / total * 100, 2) if total else 0.0,
    }


def industry_distribution(df: pd.DataFrame, role: str | None = "Data Analyst") -> pd.DataFrame:
    """Count postings per industry for a role focus.

    The denominator includes ``Other / Unknown`` (matching the EDA charts),
    while the returned ranked bars exclude it so the chart stays readable.
    """
    subset = df[df["role_family"] == role] if role else df
    total = len(subset)
    counts = subset["industry_name"].value_counts()
    known = counts.drop(UNKNOWN_INDUSTRY, errors="ignore")
    out = pd.DataFrame({"industry": known.index, "postings": known.values})
    out["share_pct"] = (out["postings"] / total * 100).round(2) if total else 0.0
    return out.sort_values("postings", ascending=False).reset_index(drop=True)


def industry_role_comparison(df: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    """Compare each industry's share of all postings vs Data Analyst postings.

    Both denominators come from the full filtered selection:
    - all_roles_share_pct = postings in industry / all postings in view
    - da_share_pct        = Data Analyst postings in industry / all Data Analyst postings
    """
    total_all = len(df)
    da = df[df["role_family"] == "Data Analyst"]
    total_da = len(da)

    all_counts = df["industry_name"].value_counts().drop(UNKNOWN_INDUSTRY, errors="ignore")
    da_counts = da["industry_name"].value_counts().drop(UNKNOWN_INDUSTRY, errors="ignore")
    industries = all_counts.head(top_n).index.tolist()

    rows = []
    for industry in industries:
        rows.append(
            {
                "industry": industry,
                "postings_all": int(all_counts.get(industry, 0)),
                "postings_da": int(da_counts.get(industry, 0)),
                "all_roles_share_pct": round(float(all_counts.get(industry, 0)) / total_all * 100, 2)
                if total_all
                else 0.0,
                "da_share_pct": round(float(da_counts.get(industry, 0)) / total_da * 100, 2)
                if total_da
                else 0.0,
            }
        )
    return pd.DataFrame(rows).sort_values("all_roles_share_pct", ascending=False).reset_index(drop=True)


def role_mix(df: pd.DataFrame, industry: str) -> pd.DataFrame:
    """Role-family composition inside one industry (all role families)."""
    subset = df[df["industry_name"] == industry]
    total = len(subset)
    counts = subset["role_family"].value_counts()
    counts = counts[counts.index != UNKNOWN]
    out = pd.DataFrame({"role_family": counts.index, "postings": counts.values})
    out["share_pct"] = (out["postings"] / total * 100).round(2) if total else 0.0
    return out.sort_values("postings", ascending=False).reset_index(drop=True)


def role_lift(df: pd.DataFrame, min_cell_n: int = 25) -> pd.DataFrame:
    """Role over/under-representation by industry.

    lift = role share within industry / overall role share. Values above 1 mean
    the role is over-represented in that industry (descriptive, not causal).
    """
    known = df[df["industry_name"] != UNKNOWN_INDUSTRY]
    if known.empty:
        return pd.DataFrame(columns=["role", "industry", "lift", "n", "shown"])

    ct = pd.crosstab(known["role_family"], known["industry_name"])
    top_industries = ct.sum(axis=0).sort_values(ascending=False).head(10).index.tolist()
    top_roles = ct.sum(axis=1).sort_values(ascending=False).index.tolist()
    counts = ct.loc[top_roles, top_industries]
    overall_share = ct.sum(axis=1) / ct.values.sum()
    lift = counts.div(counts.sum(axis=0), axis=1).div(overall_share, axis=0)

    rows = []
    for role in top_roles:
        for industry in top_industries:
            n = int(counts.loc[role, industry])
            rows.append(
                {
                    "role": role,
                    "industry": industry,
                    "lift": round(float(lift.loc[role, industry]), 2),
                    "n": n,
                    "shown": bool(n >= min_cell_n),
                }
            )
    return pd.DataFrame(rows)


def source_sensitivity(df: pd.DataFrame, top_n: int = 10) -> tuple[pd.DataFrame, int, int]:
    """Industry mix with all postings vs excluding Stapply.

    Returns (comparison_frame, n_all, n_excluding_stapply). Shares use all
    postings in the filtered selection as denominator; ``Other / Unknown`` is
    excluded from the bars only.
    """
    n_all = len(df)
    no_stapply = df[df["source"] != "stapply"]
    n_no_stapply = len(no_stapply)
    if n_all == 0 or n_no_stapply == 0:
        return pd.DataFrame(columns=["industry", "all_pct", "excluding_stapply_pct"]), n_all, n_no_stapply

    all_share = df["industry_name"].value_counts(normalize=True).mul(100)
    no_st_share = no_stapply["industry_name"].value_counts(normalize=True).mul(100)
    industries = all_share.drop(UNKNOWN_INDUSTRY, errors="ignore").sort_values(ascending=False).head(top_n).index.tolist()

    rows = []
    for industry in industries:
        rows.append(
            {
                "industry": industry,
                "all_pct": round(float(all_share.get(industry, 0)), 2),
                "excluding_stapply_pct": round(float(no_st_share.get(industry, 0)), 2),
            }
        )
    return pd.DataFrame(rows), n_all, n_no_stapply


def employer_concentration(df: pd.DataFrame) -> tuple[pd.DataFrame, float]:
    """Top-5 employer share within each known industry."""
    known = df[df["industry_name"] != UNKNOWN_INDUSTRY]
    if known.empty:
        return pd.DataFrame(columns=["industry", "postings", "companies", "top5_share_pct"]), 0.0

    rows = []
    for industry, group in known.groupby("industry_name"):
        counts = group["company_key"].value_counts()
        top5 = int(counts.head(5).sum())
        rows.append(
            {
                "industry": industry,
                "postings": int(len(group)),
                "companies": int(group["company_key"].nunique()),
                "top5_share_pct": round(top5 / len(group) * 100, 2),
            }
        )
    overall_top5 = round(float(known["company_key"].value_counts().head(5).sum() / len(known) * 100), 2)
    out = pd.DataFrame(rows).sort_values("top5_share_pct", ascending=False).reset_index(drop=True)
    return out, overall_top5


def data_completeness(df: pd.DataFrame) -> pd.DataFrame:
    """Share of postings with populated fields, by source."""
    fields = {
        "Industry": df["industry_name"].ne(UNKNOWN_INDUSTRY),
        "Country": df["country"].ne(UNKNOWN),
        "Work mode": df["work_mode"].ne(UNKNOWN),
        "Seniority": df["seniority"].ne(UNKNOWN),
        "Salary": df["salary_min"].notna() | df["salary_max"].notna(),
        "Posted date": df["posted_date"].notna(),
    }
    rows = []
    for source, group in df.groupby("source"):
        row = {"source": source, "n": int(len(group))}
        for field, mask in fields.items():
            row[field] = round(float(mask.loc[group.index].mean() * 100), 2)
        rows.append(row)
    out = pd.DataFrame(rows).sort_values("n", ascending=False).reset_index(drop=True)
    out["source_label"] = out["source"].map(SOURCE_LABELS).fillna(out["source"].str.title())
    return out


def source_mix(df: pd.DataFrame) -> pd.DataFrame:
    """Posting counts and share by source."""
    total = len(df)
    counts = df["source"].value_counts()
    out = pd.DataFrame({"source": counts.index, "postings": counts.values})
    out["source_label"] = out["source"].map(SOURCE_LABELS).fillna(out["source"].str.title())
    out["share_pct"] = (out["postings"] / total * 100).round(2) if total else 0.0
    return out.sort_values("postings", ascending=False).reset_index(drop=True)


def industry_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Compact industry table for the dashboard detail expander."""
    known = df[df["industry_name"] != UNKNOWN_INDUSTRY]
    if known.empty:
        return pd.DataFrame(
            columns=[
                "Industry",
                "Postings",
                "Unique",
                "Companies",
                "Data Analyst",
                "DA share of DA (%)",
                "Top-5 share (%)",
            ]
        )

    total_da = int((df["role_family"] == "Data Analyst").sum())
    rows = []
    for industry, group in known.groupby("industry_name"):
        da_count = int((group["role_family"] == "Data Analyst").sum())
        counts = group["company_key"].value_counts()
        top5 = round(float(counts.head(5).sum() / len(group) * 100), 2)
        rows.append(
            {
                "Industry": industry,
                "Postings": int(len(group)),
                "Unique": int((~group["is_duplicate"]).sum()),
                "Companies": int(group["company_key"].nunique()),
                "Data Analyst": da_count,
                "DA share of DA (%)": round(da_count / total_da * 100, 2) if total_da else 0.0,
                "Top-5 share (%)": top5,
            }
        )
    return pd.DataFrame(rows).sort_values("Postings", ascending=False).reset_index(drop=True)
