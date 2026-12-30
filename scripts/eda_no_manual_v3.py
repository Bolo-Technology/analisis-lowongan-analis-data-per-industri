"""Generate EDA v3 charts from the final clean dataset.

Scope:
- Reads ``data/clean/postings.parquet``, which contains non-manual sources only
  (manual sources were removed during final delivery cleanup).
- Keeps flagged duplicate rows in the dataset and uses ``is_duplicate`` for
  sensitivity checks rather than deleting them.
- Produces presentation-ready PNGs plus a JSON summary.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import TwoSlopeNorm
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "clean" / "postings.parquet"
OUT_DIR = ROOT / "eda_output_no_manual_v3"
OUT_DIR.mkdir(parents=True, exist_ok=True)

sns.set_theme(style="whitegrid", context="notebook")
plt.rcParams.update(
    {
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.titleweight": "bold",
        "axes.titlesize": 16,
        "axes.labelsize": 10.5,
        "xtick.labelsize": 9.5,
        "ytick.labelsize": 9.5,
        "legend.fontsize": 9,
        "savefig.dpi": 170,
    }
)


def add_title(ax: plt.Axes, title: str, subtitle: str | None = None, pad: int = 28) -> None:
    ax.set_title(title, loc="left", fontsize=16, fontweight="bold", pad=pad)
    if subtitle:
        ax.text(
            0,
            1.012,
            subtitle,
            transform=ax.transAxes,
            ha="left",
            va="bottom",
            fontsize=9.3,
            color="#4d4d4d",
        )


def add_footnote(fig: plt.Figure, text: str) -> None:
    fig.text(0.01, 0.01, text, fontsize=8, color="#666666", ha="left", va="bottom")


def save(fig: plt.Figure, filename: str) -> None:
    fig.savefig(OUT_DIR / filename, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def pct(value: float, digits: int = 1) -> str:
    return f"{value:.{digits}f}%"


def main() -> None:
    raw = pd.read_parquet(DATA_PATH)
    manual_mask = raw.source.str.contains("_manual", na=False)
    manual_rows_excluded = int(manual_mask.sum())
    d = raw[~manual_mask].copy()

    for col in ["source", "role_family", "country", "work_mode", "seniority"]:
        d[col] = d[col].fillna("Unknown")
    d["industry_name"] = d["industry_name"].fillna("Other / Unknown")
    d["is_duplicate"] = d["is_duplicate"].fillna(False).astype(bool)
    d["company_key"] = d["company_key"].fillna("Unknown company")

    n_all = len(d)
    n_unique = int((~d.is_duplicate).sum())
    n_known_industry = int(d.industry_name.ne("Other / Unknown").sum())
    n_unknown_industry = n_all - n_known_industry
    known = d[d.industry_name != "Other / Unknown"].copy()
    unique = d[~d.is_duplicate].copy()

    summary: dict = {
        "scope": {
            "source_file": str(DATA_PATH.relative_to(ROOT)),
            "manual_rows_excluded": manual_rows_excluded,
            "total_non_manual_postings": n_all,
            "unique_non_manual_postings": n_unique,
            "duplicate_postings": n_all - n_unique,
            "known_industry": n_known_industry,
            "unknown_industry": n_unknown_industry,
            "unknown_industry_share": round(n_unknown_industry / n_all * 100, 2),
            "stapply_share": round((d.source == "stapply").mean() * 100, 2),
        },
        "charts": [],
    }

    # ------------------------------------------------------------------
    # 1. Data Analyst-only industry distribution
    # ------------------------------------------------------------------
    da = d[d.role_family == "Data Analyst"].copy()
    da_counts = da.industry_name.value_counts()
    da_unknown = int(da_counts.get("Other / Unknown", 0))
    da_known = da_counts.drop("Other / Unknown", errors="ignore").sort_values()
    da_pct = da_known / len(da) * 100

    fig, ax = plt.subplots(figsize=(13, 7.5))
    colors = sns.color_palette("viridis", n_colors=len(da_known))
    bars = ax.barh(da_known.index, da_known.values, color=colors)
    max_val = int(da_known.max())
    for bar, value, share in zip(bars, da_known.values, da_pct.values):
        ax.text(
            value + max_val * 0.012,
            bar.get_y() + bar.get_height() / 2,
            f"{value:,} ({share:.1f}%)",
            va="center",
            fontsize=9,
            color="#222222",
        )
    ax.set_xlim(0, max_val * 1.22)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{int(x):,}"))
    ax.set_xlabel("Number of postings")
    ax.set_ylabel("")
    ax.grid(axis="y", visible=False)
    add_title(
        ax,
        "Industry Distribution",
        f"Data Analyst roles · n = {len(da):,} · Other / Unknown excluded from bars: "
        f"{da_unknown:,} ({da_unknown / len(da):.1%})",
    )
    add_footnote(
        fig,
        "Other / Unknown is included in the denominator but excluded from the bars so the ranked industries stay readable.",
    )
    fig.tight_layout()
    save(fig, "01_data_analyst_industry_distribution.png")
    summary["charts"].append(
        {
            "file": "01_data_analyst_industry_distribution.png",
            "title": "Industry Distribution (Data Analyst roles)",
            "n": len(da),
            "note": f"Other / Unknown excluded from bars: {da_unknown:,}",
        }
    )
    summary["data_analyst_industry"] = {
        "n": len(da),
        "unknown_industry": da_unknown,
        "counts": {k: int(v) for k, v in da_known.sort_values(ascending=False).items()},
        "shares_pct": {k: round(float(v), 2) for k, v in da_pct.sort_values(ascending=False).items()},
    }

    # ------------------------------------------------------------------
    # 2. All postings vs unique postings (dumbbell)
    # ------------------------------------------------------------------
    all_counts = d.industry_name.value_counts().drop("Other / Unknown", errors="ignore")
    unique_counts = unique.industry_name.value_counts().drop("Other / Unknown", errors="ignore")
    inds = all_counts.sort_values(ascending=True).index.tolist()
    all_share = all_counts / n_all * 100
    unique_share = unique_counts / n_unique * 100

    fig, ax = plt.subplots(figsize=(12.5, 7.5))
    y = np.arange(len(inds))
    for i, ind in enumerate(inds):
        ax.plot(
            [unique_share.get(ind, 0), all_share.get(ind, 0)],
            [i, i],
            color="#c7c7c7",
            linewidth=2.2,
            zorder=1,
        )
    ax.scatter(
        [all_share.get(ind, 0) for ind in inds],
        y,
        s=70,
        color="#1f77b4",
        label=f"All postings (n = {n_all:,})",
        zorder=3,
    )
    ax.scatter(
        [unique_share.get(ind, 0) for ind in inds],
        y,
        s=70,
        color="#ff7f0e",
        label=f"Unique postings (n = {n_unique:,})",
        zorder=3,
    )
    for i, ind in enumerate(inds):
        ax.text(
            max(all_share.get(ind, 0), unique_share.get(ind, 0)) + 0.7,
            i,
            f"{all_share.get(ind, 0):.1f}% → {unique_share.get(ind, 0):.1f}%",
            va="center",
            fontsize=8.4,
            color="#333333",
        )
    ax.set_yticks(y)
    ax.set_yticklabels(inds)
    ax.set_xlabel("Share of postings (%)")
    ax.set_xlim(0, max(all_share.max(), unique_share.max()) * 1.28)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:.0f}%"))
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower right", frameon=True)
    add_title(
        ax,
        "Industry Ranking: All vs Unique Postings",
        "Share of postings by industry · rankings are stable after deduplication · Other / Unknown excluded",
    )
    add_footnote(fig, "Duplicates are flagged with is_duplicate, not deleted from the dataset.")
    fig.tight_layout()
    save(fig, "02_all_vs_unique_industry_ranking.png")
    summary["charts"].append(
        {
            "file": "02_all_vs_unique_industry_ranking.png",
            "title": "Industry Ranking: All vs Unique Postings",
            "n_all": n_all,
            "n_unique": n_unique,
        }
    )

    # ------------------------------------------------------------------
    # 3. Posting volume vs employer breadth
    # ------------------------------------------------------------------
    ind_stats = (
        known.groupby("industry_name")
        .agg(postings=("record_id", "size"), companies=("company_key", "nunique"))
        .reset_index()
    )
    ind_stats["postings_per_company"] = ind_stats["postings"] / ind_stats["companies"]
    ind_stats = ind_stats.sort_values("postings", ascending=False)

    fig, ax = plt.subplots(figsize=(12.5, 8))
    sizes = 90 + 650 * (ind_stats["postings"] / ind_stats["postings"].max()) ** 0.55
    scatter = ax.scatter(
        ind_stats["companies"],
        ind_stats["postings"],
        s=sizes,
        c=ind_stats["postings_per_company"],
        cmap="viridis",
        alpha=0.88,
        edgecolor="white",
        linewidth=1.2,
        zorder=3,
    )
    ax.set_xscale("log")
    ax.set_yscale("log")

    x_limits = (8, 5000)
    y_limits = (18, 18000)
    ax.set_xlim(*x_limits)
    ax.set_ylim(*y_limits)
    x_line = np.array(x_limits)
    for ratio in [1, 2, 5, 10]:
        ax.plot(x_line, ratio * x_line, linestyle="--", linewidth=0.8, color="#9e9e9e", alpha=0.7, zorder=1)
        label_x = min(x_limits[1] * 0.9, y_limits[1] * 0.9 / ratio)
        label_y = ratio * label_x
        ax.text(
            label_x,
            label_y,
            f"{ratio}x",
            fontsize=8,
            color="#777777",
            ha="right",
            va="center",
        )

    label_positions = {
        "Technology": (2100, 12000, "right"),
        "Finance & Banking": (1030, 2450, "left"),
        "Consulting & Professional Services": (470, 2420, "right"),
        "Healthcare & Pharma": (780, 1320, "left"),
        "Logistics & Transportation": (430, 790, "left"),
        "Government & Public Sector": (140, 850, "right"),
        "E-commerce & Retail": (245, 560, "left"),
        "Media & Entertainment": (300, 480, "left"),
        "Manufacturing & Industrial": (300, 410, "left"),
        "Education": (150, 410, "right"),
        "Energy & Mining": (120, 250, "right"),
        "FMCG & F&B": (95, 180, "left"),
        "Telecommunications": (26, 54, "left"),
    }
    for row in ind_stats.itertuples():
        label_x, label_y, align = label_positions.get(row.industry_name, (row.companies * 1.1, row.postings * 1.1, "left"))
        ax.annotate(
            row.industry_name,
            (row.companies, row.postings),
            xytext=(label_x, label_y),
            textcoords="data",
            fontsize=7.8,
            color="#222222",
            ha=align,
            va="center",
            arrowprops=dict(arrowstyle="-", color="#bdbdbd", linewidth=0.7, shrinkA=3, shrinkB=4),
        )

    ax.set_xlabel("Unique companies (log scale)")
    ax.set_ylabel("Postings (log scale)")
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{int(x):,}"))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{int(x):,}"))
    cbar = fig.colorbar(scatter, ax=ax, pad=0.02)
    cbar.set_label("Postings per company", fontsize=9)
    add_title(
        ax,
        "Posting Volume vs Employer Breadth",
        f"Known-industry postings · n = {int(ind_stats['postings'].sum()):,} · bubble size = postings · dashed lines = postings-per-company ratios",
    )
    add_footnote(
        fig,
        "A point far above a diagonal line means more postings per company; a point near the line means broader employer participation.",
    )
    fig.tight_layout()
    save(fig, "03_volume_vs_employer_breadth.png")
    summary["charts"].append(
        {
            "file": "03_volume_vs_employer_breadth.png",
            "title": "Posting Volume vs Employer Breadth",
            "n": int(ind_stats["postings"].sum()),
        }
    )
    summary["industry_stats"] = [
        {
            "industry": row.industry_name,
            "postings": int(row.postings),
            "unique_companies": int(row.companies),
            "postings_per_company": round(float(row.postings_per_company), 2),
        }
        for row in ind_stats.itertuples()
    ]

    # ------------------------------------------------------------------
    # 4. Employer concentration: top-5 share within each industry
    # ------------------------------------------------------------------
    concentration_rows = []
    for industry, group in known.groupby("industry_name"):
        company_counts = group.company_key.value_counts()
        concentration_rows.append(
            {
                "industry": industry,
                "postings": int(len(group)),
                "companies": int(group.company_key.nunique()),
                "top5_postings": int(company_counts.head(5).sum()),
                "top5_share": float(company_counts.head(5).sum() / len(group) * 100),
            }
        )
    concentration = pd.DataFrame(concentration_rows).sort_values("top5_share", ascending=True)
    overall_top5_share = known.company_key.value_counts().head(5).sum() / len(known) * 100

    fig, ax = plt.subplots(figsize=(13, 7.5))
    colors = sns.color_palette("magma_r", n_colors=len(concentration))
    bars = ax.barh(concentration["industry"], concentration["top5_share"], color=colors)
    for bar, row in zip(bars, concentration.itertuples()):
        ax.text(
            row.top5_share + 0.6,
            bar.get_y() + bar.get_height() / 2,
            f"{row.top5_share:.1f}%  (n={row.postings:,}, {row.companies:,} companies)",
            va="center",
            fontsize=8.4,
            color="#222222",
        )
    ax.axvline(
        overall_top5_share,
        color="#222222",
        linestyle="--",
        linewidth=1,
        label=f"All industries: {overall_top5_share:.1f}%",
    )
    ax.set_xlim(0, max(concentration["top5_share"].max() * 1.42, overall_top5_share * 1.5))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:.0f}%"))
    ax.set_xlabel("Share of postings from the top 5 employers (%)")
    ax.set_ylabel("")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower right", frameon=True)
    add_title(
        ax,
        "Employer Concentration by Industry",
        "Top-5 employer share of postings · known industry · higher = more concentrated",
    )
    add_footnote(
        fig,
        "A high share means a large part of an industry's postings comes from a small number of employers; it is not a causal statement.",
    )
    fig.tight_layout()
    save(fig, "04_employer_concentration.png")
    summary["charts"].append(
        {
            "file": "04_employer_concentration.png",
            "title": "Employer Concentration by Industry",
            "n": int(concentration["postings"].sum()),
            "overall_top5_share_pct": round(float(overall_top5_share), 2),
        }
    )
    summary["employer_concentration"] = [
        {
            "industry": row.industry,
            "postings": row.postings,
            "companies": row.companies,
            "top5_share_pct": round(float(row.top5_share), 2),
        }
        for row in concentration.sort_values("top5_share", ascending=False).itertuples()
    ]

    # ------------------------------------------------------------------
    # 5a. Role mix per industry (100% stacked bars)
    # ------------------------------------------------------------------
    top_industries = known.industry_name.value_counts().head(10).index.tolist()
    role_order = known.role_family.value_counts().index.tolist()
    role_ct = pd.crosstab(known.industry_name, known.role_family)
    role_ct = role_ct.loc[top_industries, role_order]
    role_pct = role_ct.div(role_ct.sum(axis=1), axis=0) * 100

    fig, ax = plt.subplots(figsize=(13, 7.5))
    left = np.zeros(len(role_pct))
    role_colors = sns.color_palette("tab10", n_colors=len(role_order))
    for role, color in zip(role_order, role_colors):
        values = role_pct[role].values
        ax.barh(role_pct.index, values, left=left, color=color, label=role, height=0.68)
        for i, value in enumerate(values):
            if value >= 5:
                text_color = "white" if role in {"Data Engineer", "Data Scientist", "Business Analyst", "Data Analyst"} else "#222222"
                ax.text(
                    left[i] + value / 2,
                    i,
                    f"{value:.0f}%",
                    ha="center",
                    va="center",
                    fontsize=7.8,
                    color=text_color,
                )
        left += values

    ax.set_xlim(0, 100)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:.0f}%"))
    ax.set_xlabel("Share of postings within industry (%)")
    ax.set_ylabel("")
    ax.set_yticks(np.arange(len(role_pct)))
    ax.set_yticklabels([f"{ind} (n={int(role_ct.loc[ind].sum()):,})" for ind in role_pct.index])
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    ax.legend(bbox_to_anchor=(1.01, 1), loc="upper left", frameon=False, title="Role family")
    add_title(
        ax,
        "Role Mix by Industry",
        "Share of data-role postings within each industry · top 10 industries by volume",
    )
    add_footnote(fig, "Percentages may not sum to 100 because of rounding.")
    fig.tight_layout()
    save(fig, "05_role_mix_by_industry.png")
    summary["charts"].append(
        {
            "file": "05_role_mix_by_industry.png",
            "title": "Role Mix by Industry",
            "n": int(role_ct.values.sum()),
        }
    )

    # ------------------------------------------------------------------
    # 5b. Role over-representation (lift) heatmap
    # ------------------------------------------------------------------
    lift_ct = pd.crosstab(known.role_family, known.industry_name)
    top_lift_industries = lift_ct.sum(axis=0).sort_values(ascending=False).head(10).index.tolist()
    lift_roles = lift_ct.sum(axis=1).sort_values(ascending=False).index.tolist()
    lift_counts = lift_ct.loc[lift_roles, top_lift_industries]
    overall_role_share = (lift_ct.sum(axis=1) / lift_ct.values.sum()).reindex(lift_roles)
    lift = lift_counts.div(lift_counts.sum(axis=0), axis=1).div(overall_role_share, axis=0)
    lift = lift.reindex(index=lift_counts.index, columns=lift_counts.columns)

    mask = lift_counts < 25
    annotations = np.empty(lift.shape, dtype=object)
    for i, role in enumerate(lift_roles):
        for j, industry in enumerate(top_lift_industries):
            n_cell = int(lift_counts.loc[role, industry])
            if n_cell < 25:
                annotations[i, j] = ""
            else:
                annotations[i, j] = f"{lift.loc[role, industry]:.2f}x\nn={n_cell:,}"

    fig, ax = plt.subplots(figsize=(14, 8))
    norm = TwoSlopeNorm(vmin=0.25, vcenter=1.0, vmax=2.8)
    sns.heatmap(
        lift,
        mask=mask,
        annot=annotations,
        fmt="",
        cmap="RdBu_r",
        norm=norm,
        linewidths=0.6,
        linecolor="white",
        cbar_kws={"label": "Lift (1.0 = overall role share)"},
        annot_kws={"fontsize": 7.5},
        ax=ax,
    )
    ax.set_xlabel("Industry")
    ax.set_ylabel("Role family")
    ax.set_xticklabels(
        [f"{ind}\n(n={int(lift_counts[ind].sum()):,})" for ind in top_lift_industries],
        rotation=35,
        ha="right",
    )
    add_title(
        ax,
        "Role Over-Representation by Industry",
        "Lift vs overall role share · top 10 industries · cells with n < 25 are blank",
        pad=34,
    )
    add_footnote(
        fig,
        "Lift > 1 means the role is over-represented in that industry; lift < 1 means under-represented. This is descriptive, not causal.",
    )
    fig.tight_layout()
    save(fig, "06_role_lift_heatmap.png")
    summary["charts"].append(
        {
            "file": "06_role_lift_heatmap.png",
            "title": "Role Over-Representation by Industry",
            "n": int(lift_counts.values.sum()),
            "min_cell_n": 25,
        }
    )
    summary["role_lift"] = {
        "industries": top_lift_industries,
        "roles": lift_roles,
        "values": {
            role: {
                industry: {
                    "lift": round(float(lift.loc[role, industry]), 2),
                    "n": int(lift_counts.loc[role, industry]),
                    "shown": bool(lift_counts.loc[role, industry] >= 25),
                }
                for industry in top_lift_industries
            }
            for role in lift_roles
        },
    }

    # ------------------------------------------------------------------
    # 6. Source-bias sensitivity: all non-manual vs excluding Stapply
    # ------------------------------------------------------------------
    no_stapply = d[d.source != "stapply"].copy()
    all_industry_share = d.industry_name.value_counts(normalize=True).mul(100)
    no_stapply_industry_share = no_stapply.industry_name.value_counts(normalize=True).mul(100)
    sensitivity_industries = (
        all_industry_share.drop("Other / Unknown", errors="ignore").sort_values(ascending=False).head(10).index.tolist()
    )

    fig, ax = plt.subplots(figsize=(13, 7.5))
    y = np.arange(len(sensitivity_industries))
    height = 0.36
    all_values = [all_industry_share.get(ind, 0) for ind in sensitivity_industries]
    no_st_values = [no_stapply_industry_share.get(ind, 0) for ind in sensitivity_industries]
    ax.barh(y - height / 2, all_values, height=height, color="#1f77b4", label=f"All non-manual (n = {n_all:,})")
    ax.barh(
        y + height / 2,
        no_st_values,
        height=height,
        color="#ff7f0e",
        label=f"Excluding Stapply (n = {len(no_stapply):,})",
    )
    for i, (all_value, no_st_value) in enumerate(zip(all_values, no_st_values)):
        ax.text(all_value + 0.35, i - height / 2, f"{all_value:.1f}%", va="center", fontsize=8.3)
        ax.text(no_st_value + 0.35, i + height / 2, f"{no_st_value:.1f}%", va="center", fontsize=8.3)
    ax.set_yticks(y)
    ax.set_yticklabels(sensitivity_industries)
    ax.invert_yaxis()
    ax.set_xlim(0, max(all_values + no_st_values) * 1.18)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:.0f}%"))
    ax.set_xlabel("Share of postings within source group (%)")
    ax.set_ylabel("")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower right", frameon=True)
    add_title(
        ax,
        "Industry Mix by Source Group",
        "Share of postings · Other / Unknown excluded from bars",
    )
    add_footnote(
        fig,
        f"Stapply accounts for {(d.source == 'stapply').mean() * 100:.1f}% of non-manual data; excluding it leaves only {len(no_stapply):,} postings.",
    )
    fig.tight_layout()
    save(fig, "07_source_sensitivity.png")
    summary["charts"].append(
        {
            "file": "07_source_sensitivity.png",
            "title": "Industry Mix by Source Group",
            "n_all": n_all,
            "n_excluding_stapply": len(no_stapply),
        }
    )
    summary["source_sensitivity"] = {
        "all_non_manual": {ind: round(float(all_industry_share.get(ind, 0)), 2) for ind in sensitivity_industries},
        "excluding_stapply": {
            ind: round(float(no_stapply_industry_share.get(ind, 0)), 2) for ind in sensitivity_industries
        },
        "unknown_industry_share_all": round(float(all_industry_share.get("Other / Unknown", 0)), 2),
        "unknown_industry_share_excluding_stapply": round(
            float(no_stapply_industry_share.get("Other / Unknown", 0)), 2
        ),
    }

    # ------------------------------------------------------------------
    # 7. Country x industry composition
    # ------------------------------------------------------------------
    single_country = d[(d.country != "Unknown") & (d.country != "Multiple countries")].copy()
    country_known_industry = single_country[single_country.industry_name != "Other / Unknown"].copy()
    top_countries = country_known_industry.country.value_counts().head(9).index.tolist()
    top_country_industries = (
        country_known_industry.industry_name.value_counts().head(10).index.tolist()
    )

    country_ct = pd.crosstab(country_known_industry.country, country_known_industry.industry_name)
    country_ct = country_ct.loc[top_countries]
    other_industry_cols = [col for col in country_ct.columns if col not in top_country_industries]
    country_ct["Other industries"] = country_ct[other_industry_cols].sum(axis=1)
    country_ct = country_ct[top_country_industries + ["Other industries"]]
    country_pct = country_ct.div(country_ct.sum(axis=1), axis=0) * 100

    fig, ax = plt.subplots(figsize=(14, 7.8))
    sns.heatmap(
        country_pct,
        annot=True,
        fmt=".1f",
        cmap="YlGnBu",
        linewidths=0.5,
        linecolor="white",
        cbar_kws={"label": "Share within country (%)"},
        annot_kws={"fontsize": 7.7},
        ax=ax,
    )
    ax.set_xlabel("Industry")
    ax.set_ylabel("Country")
    ax.set_xticklabels(ax.get_xticklabels(), rotation=35, ha="right")
    ax.set_yticklabels(
        [f"{country} (n={int(country_ct.loc[country].sum()):,})" for country in country_ct.index],
        rotation=0,
    )
    add_title(
        ax,
        "Industry Mix by Country",
        f"Share of known-industry postings within each country · top 9 single-country markets · n = {int(country_ct.values.sum()):,}",
        pad=34,
    )
    add_footnote(
        fig,
        "Rows sum to 100% across all known industries; 'Other industries' aggregates industries outside the top 10. Unknown and multiple-country postings are excluded.",
    )
    fig.tight_layout()
    save(fig, "08_country_industry_heatmap.png")
    summary["charts"].append(
        {
            "file": "08_country_industry_heatmap.png",
            "title": "Industry Mix by Country",
            "n": int(country_ct.values.sum()),
            "countries": top_countries,
        }
    )
    summary["country_industry"] = {
        "countries": top_countries,
        "industries": top_country_industries + ["Other industries"],
        "shares_pct": {
            country: {industry: round(float(country_pct.loc[country, industry]), 2) for industry in country_pct.columns}
            for country in country_pct.index
        },
    }

    # ------------------------------------------------------------------
    # 8. Data completeness by source
    # ------------------------------------------------------------------
    field_masks = {
        "Industry": d.industry_name.ne("Other / Unknown"),
        "Country": d.country.ne("Unknown"),
        "Work mode": d.work_mode.ne("Unknown"),
        "Seniority": d.seniority.ne("Unknown"),
        "Salary": d.salary_min.notna() | d.salary_max.notna(),
        "Posted date": d.posted_date.notna(),
    }
    completeness_rows = []
    for source, group in d.groupby("source"):
        row = {"source": source, "n": len(group)}
        for field, mask in field_masks.items():
            row[field] = float(mask.loc[group.index].mean() * 100)
        completeness_rows.append(row)
    completeness = pd.DataFrame(completeness_rows).sort_values("n", ascending=False)
    completeness_matrix = completeness.set_index("source")[list(field_masks)]

    fig, ax = plt.subplots(figsize=(10.5, 5.5))
    sns.heatmap(
        completeness_matrix,
        annot=True,
        fmt=".1f",
        cmap="YlGnBu",
        vmin=0,
        vmax=100,
        linewidths=0.5,
        linecolor="white",
        cbar_kws={"label": "Coverage (%)"},
        annot_kws={"fontsize": 9},
        ax=ax,
    )
    source_labels = {
        "stapply": "Stapply",
        "himalayas": "Himalayas",
        "arbeitnow": "Arbeitnow",
        "jobicy": "Jobicy",
        "remoteok": "RemoteOK",
    }
    ax.set_xlabel("")
    ax.set_ylabel("")
    ax.set_yticklabels(
        [
            f"{source_labels.get(source, source.title())} (n={int(n):,})"
            for source, n in zip(completeness["source"], completeness["n"])
        ],
        rotation=0,
    )
    add_title(
        ax,
        "Data Completeness by Source",
        "Share of postings with non-missing values · non-manual sources",
        pad=30,
    )
    add_footnote(
        fig,
        "Salary is included only as a data-quality check; salary analysis is excluded from this EDA because coverage is low and currencies differ.",
    )
    fig.tight_layout()
    save(fig, "09_data_completeness_by_source.png")
    summary["charts"].append(
        {
            "file": "09_data_completeness_by_source.png",
            "title": "Data Completeness by Source",
            "n": n_all,
        }
    )
    summary["data_completeness"] = {
        row["source"]: {
            "n": int(row["n"]),
            **{field: round(float(row[field]), 2) for field in field_masks},
        }
        for _, row in completeness.iterrows()
    }

    with open(OUT_DIR / "eda_v3_summary.json", "w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2, ensure_ascii=False)

    print(f"Generated {len(summary['charts'])} charts in {OUT_DIR}")
    for chart in summary["charts"]:
        print(f"- {chart['file']}")


if __name__ == "__main__":
    main()
