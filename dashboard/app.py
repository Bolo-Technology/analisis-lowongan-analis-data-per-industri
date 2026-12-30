"""Interactive Streamlit dashboard: Data Analyst Jobs by Industry.

Run locally:
    .\\.venv\\Scripts\\python.exe -m streamlit run dashboard/app.py

The app reads ``data/clean/postings.parquet`` directly. It never connects to
MySQL, so the same snapshot works locally and on Streamlit Community Cloud.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.data import (
    SOURCE_LABELS,
    UNKNOWN_INDUSTRY,
    data_completeness,
    employer_concentration,
    filter_postings,
    industry_distribution,
    industry_role_comparison,
    industry_summary,
    kpi_metrics,
    load_postings,
    role_lift,
    role_mix,
    source_mix,
    source_sensitivity,
)

st.set_page_config(
    page_title="Data Analyst Jobs by Industry",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

BLUE = "#2563eb"
ORANGE = "#f97316"
TEAL = "#0f766e"
GRID = "#e2e8f0"

st.markdown(
    """
    <style>
    .block-container { padding-top: 1.8rem; padding-bottom: 2.5rem; max-width: 1500px; }
    div[data-testid="stMetric"] {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 14px 16px;
    }
    h1 { letter-spacing: -0.02em; }
    .hero-note { color: #475569; font-size: 0.95rem; margin-top: -0.4rem; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def get_data() -> pd.DataFrame:
    return load_postings()


def base_layout(
    fig: go.Figure,
    height: int,
    *,
    left: int = 10,
    right: int = 20,
    top: int = 55,
    bottom: int = 30,
) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=left, r=right, t=top, b=bottom),
        title=dict(x=0, xanchor="left", font=dict(size=16, color="#0f172a")),
        font=dict(family="Segoe UI, sans-serif", color="#1e293b", size=12),
        hoverlabel=dict(bgcolor="white", font_size=12),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return fig


def style_axes(fig: go.Figure, *, xgrid: bool = True, ygrid: bool = False) -> None:
    fig.update_xaxes(showgrid=xgrid, gridcolor=GRID, zeroline=False)
    fig.update_yaxes(showgrid=ygrid, gridcolor=GRID, zeroline=False)


def short_industry(label: str) -> str:
    return (
        label.replace("Consulting & Professional Services", "Consulting & Prof. Services")
        .replace("Logistics & Transportation", "Logistics & Transport")
        .replace("Government & Public Sector", "Government & Public")
        .replace("Manufacturing & Industrial", "Manufacturing & Industrial")
    )


df = get_data()

# ---------------------------------------------------------------------------
# Sidebar filters
# ---------------------------------------------------------------------------
st.sidebar.title("Filters")
st.sidebar.caption("Filters apply to every visual on the page.")

source_options = sorted(df["source"].unique())
selected_sources = st.sidebar.multiselect(
    "Source",
    source_options,
    default=[],
    placeholder="All sources",
    format_func=lambda s: SOURCE_LABELS.get(s, s.title()),
    help="Leave empty to include all sources.",
)

industry_options = sorted(df["industry_name"].unique())
selected_industries = st.sidebar.multiselect(
    "Industry",
    industry_options,
    default=[],
    placeholder="All industries",
    help="Leave empty to include all industries.",
)

country_order = df["country"].value_counts().index.tolist()
selected_country = st.sidebar.selectbox("Country", ["All countries"] + country_order, index=0)

unique_only = st.sidebar.toggle("Deduplicated view", value=False, help="Exclude rows flagged as duplicates (is_duplicate = True).")

st.sidebar.divider()
st.sidebar.markdown("**Dataset snapshot**")
st.sidebar.markdown(
    "- 24,919 non-manual postings\n"
    "- 21,255 unique postings\n"
    "- 5 public sources\n"
    "- Posted Jan–Nov 2026\n"
    "- Stapply snapshot: still open on 2026-11-23"
)
st.sidebar.divider()
st.sidebar.caption(
    "Built with Streamlit + Plotly. The app reads `data/clean/postings.parquet` and never queries MySQL."
)

filtered = filter_postings(
    df,
    sources=selected_sources or None,
    countries=[selected_country] if selected_country != "All countries" else None,
    industries=selected_industries or None,
    unique_only=unique_only,
)

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
st.title("Which Industries Hire the Most Data Analysts?")
st.markdown(
    '<p class="hero-note"><b>24,919 non-manual job postings</b> from 5 public sources · '
    "Jan–Nov 2026 snapshot · Data Analyst roles compared with other data roles</p>",
    unsafe_allow_html=True,
)
st.caption(
    "Descriptive analysis only. Public job APIs and the Stapply snapshot are not a representative census of the global labour market. "
    "Stapply monthly counts are not hiring trends (snapshot of jobs still open on 2026-11-23)."
)

if filtered.empty:
    st.warning("No postings match the current filters. Try selecting more sources, industries, or countries.")
    st.stop()

kpi = kpi_metrics(filtered)

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric(
    "Postings in view",
    f"{kpi['postings']:,}",
    help=f"{kpi['postings'] / len(df) * 100:.1f}% of the full 24,919-posting snapshot.",
)
k2.metric(
    "Unique postings",
    f"{kpi['unique_postings']:,}",
    help=f"{kpi['unique_postings'] / kpi['postings'] * 100:.1f}% of postings in view are not flagged as duplicates.",
)
k3.metric("Companies", f"{kpi['companies']:,}", help="Distinct companies in the current view.")
k4.metric(
    "Data Analyst postings",
    f"{kpi['data_analyst']:,}",
    help=f"{kpi['data_analyst_share_pct']:.1f}% of postings in view are Data Analyst roles.",
)
k5.metric(
    "Unknown industry",
    f"{kpi['unknown_industry']:,}",
    help=f"{kpi['unknown_industry_pct']:.1f}% of postings in view remain Other / Unknown after industry mapping.",
)

if unique_only:
    st.info("Deduplicated view is on: rows flagged as duplicates are excluded. Duplicates remain in the dataset and are flagged, not deleted.")

# ---------------------------------------------------------------------------
# Row 1: Data Analyst industry distribution + role mix
# ---------------------------------------------------------------------------
left, right = st.columns([1.45, 1], gap="large")

with left:
    dist = industry_distribution(filtered, role="Data Analyst")
    st.markdown("#### Industry Distribution — Data Analyst Roles")
    if dist.empty:
        st.info("No Data Analyst postings match the current filters.")
    else:
        da_total = int((filtered["role_family"] == "Data Analyst").sum())
        unknown_da = int(
            ((filtered["role_family"] == "Data Analyst") & (filtered["industry_name"] == UNKNOWN_INDUSTRY)).sum()
        )
        plot_df = dist.sort_values("postings", ascending=True)
        fig = go.Figure(
            go.Bar(
                x=plot_df["postings"],
                y=plot_df["industry"],
                orientation="h",
                marker_color=BLUE,
                text=[f"{p:,} ({s:.1f}%)" for p, s in zip(plot_df["postings"], plot_df["share_pct"])],
                textposition="outside",
                cliponaxis=False,
                hovertemplate="%{y}<br>Postings: %{x:,}<extra></extra>",
            )
        )
        base_layout(fig, 500, right=130)
        fig.update_layout(title="Share of all Data Analyst postings")
        fig.update_xaxes(title="Postings", tickformat=",")
        style_axes(fig, xgrid=True)
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        st.caption(
            f"n = {da_total:,} Data Analyst postings in view · Other / Unknown is in the denominator "
            f"but excluded from the bars: {unknown_da:,} ({unknown_da / da_total * 100:.1f}%)."
        )

with right:
    st.markdown("#### Role Mix by Industry")
    available_industries = sorted(filtered["industry_name"].unique())
    default_industry = "Technology" if "Technology" in available_industries else available_industries[0]
    mix_industry = st.selectbox(
        "Inspect an industry",
        available_industries,
        index=available_industries.index(default_industry),
        key="role_mix_industry",
    )
    mix = role_mix(filtered, mix_industry)
    if mix.empty:
        st.info("No role-family data for this industry in the current selection.")
    else:
        fig = go.Figure(
            go.Pie(
                labels=mix["role_family"],
                values=mix["postings"],
                hole=0.45,
                sort=False,
                marker=dict(colors=["#2563eb", "#f97316", "#0f766e", "#7c3aed", "#db2777", "#64748b"]),
                textinfo="percent",
                hovertemplate="%{label}<br>Postings: %{value:,}<br>Share: %{percent}<extra></extra>",
            )
        )
        base_layout(fig, 500, right=15, bottom=45)
        fig.update_layout(
            title=f"Role composition — {mix_industry}",
            legend=dict(orientation="h", yanchor="top", y=-0.06, xanchor="center", x=0.5),
        )
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        st.caption(f"n = {int(mix['postings'].sum()):,} postings in {mix_industry} (all role families, Unknown excluded).")

# ---------------------------------------------------------------------------
# Row 2: All roles vs Data Analyst + role lift
# ---------------------------------------------------------------------------
left, right = st.columns([1.15, 1.25], gap="large")

with left:
    st.markdown("#### All Roles vs Data Analyst — Industry Share")
    comp = industry_role_comparison(filtered, top_n=10)
    if comp.empty:
        st.info("No known-industry postings match the current filters.")
    else:
        plot_comp = comp.sort_values("all_roles_share_pct", ascending=True)
        fig = go.Figure()
        fig.add_trace(
            go.Bar(
                x=plot_comp["all_roles_share_pct"],
                y=plot_comp["industry"],
                name="All data roles",
                orientation="h",
                marker_color=BLUE,
                text=[f"{v:.1f}%" for v in plot_comp["all_roles_share_pct"]],
                textposition="outside",
                cliponaxis=False,
                hovertemplate="%{y}<br>All roles share: %{x:.2f}%<extra></extra>",
            )
        )
        fig.add_trace(
            go.Bar(
                x=plot_comp["da_share_pct"],
                y=plot_comp["industry"],
                name="Data Analyst only",
                orientation="h",
                marker_color=ORANGE,
                text=[f"{v:.1f}%" for v in plot_comp["da_share_pct"]],
                textposition="outside",
                cliponaxis=False,
                hovertemplate="%{y}<br>Data Analyst share: %{x:.2f}%<extra></extra>",
            )
        )
        base_layout(fig, 480, right=55, top=65)
        fig.update_layout(title="All-role share vs Data Analyst share", barmode="group", bargap=0.25)
        fig.update_xaxes(title="Share of postings (%)", ticksuffix="%")
        style_axes(fig, xgrid=True)
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        st.caption(
            "Different denominators by design: all-roles share divides by all postings in view; "
            "Data Analyst share divides by all Data Analyst postings in view. Other / Unknown is excluded from bars."
        )

with right:
    st.markdown("#### Role Over-Representation (Lift)")
    lift = role_lift(filtered, min_cell_n=25)
    if lift.empty:
        st.info("Not enough known-industry data for a lift heatmap.")
    else:
        industries = lift["industry"].drop_duplicates().tolist()[::-1]
        roles = lift["role"].drop_duplicates().tolist()
        z, text, hover = [], [], []
        for role in roles:
            z_row, t_row, h_row = [], [], []
            for industry in industries:
                cell = lift[(lift["role"] == role) & (lift["industry"] == industry)].iloc[0]
                if cell["shown"]:
                    z_row.append(float(cell["lift"]))
                    t_row.append(f"{cell['lift']:.2f}x")
                    h_row.append(f"{role}<br>{industry}<br>Lift: {cell['lift']:.2f}x<br>n = {int(cell['n']):,}")
                else:
                    z_row.append(None)
                    t_row.append("")
                    h_row.append(f"{role}<br>{industry}<br>n = {int(cell['n']):,} (below minimum n=25)")
            z.append(z_row)
            text.append(t_row)
            hover.append(h_row)

        fig = go.Figure(
            go.Heatmap(
                z=z,
                x=[short_industry(i) for i in industries],
                y=roles,
                text=text,
                texttemplate="%{text}",
                hovertext=hover,
                hoverinfo="text",
                colorscale="RdBu",
                zmid=1,
                zmin=0.25,
                zmax=2.8,
                colorbar=dict(title="Lift", thickness=12),
                xgap=2,
                ygap=2,
            )
        )
        base_layout(fig, 480, right=25, top=55)
        fig.update_layout(title="Role lift by industry (cells with n < 25 blank)")
        fig.update_xaxes(tickangle=-30)
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        st.caption("Lift > 1 = over-represented in that industry; lift < 1 = under-represented. Descriptive, not causal.")

# ---------------------------------------------------------------------------
# Row 3: source sensitivity + data completeness
# ---------------------------------------------------------------------------
left, right = st.columns([1.1, 1.25], gap="large")

with left:
    st.markdown("#### Industry Mix — All Sources vs Excluding Stapply")
    sens, n_all, n_no_st = source_sensitivity(filtered, top_n=10)
    if sens.empty:
        st.info("Select at least one non-Stapply source to compare against the full selection.")
    else:
        plot_sens = sens.sort_values("all_pct", ascending=True)
        fig = go.Figure()
        fig.add_trace(
            go.Bar(
                x=plot_sens["all_pct"],
                y=plot_sens["industry"],
                name=f"All postings (n={n_all:,})",
                orientation="h",
                marker_color=BLUE,
                hovertemplate="%{y}<br>All: %{x:.2f}%<extra></extra>",
            )
        )
        fig.add_trace(
            go.Bar(
                x=plot_sens["excluding_stapply_pct"],
                y=plot_sens["industry"],
                name=f"Excl. Stapply (n={n_no_st:,})",
                orientation="h",
                marker_color=ORANGE,
                hovertemplate="%{y}<br>Excl. Stapply: %{x:.2f}%<extra></extra>",
            )
        )
        base_layout(fig, 460, right=25, top=65)
        fig.update_layout(title="Stapply vs other sources", barmode="group", bargap=0.25)
        fig.update_xaxes(title="Share of postings within group (%)", ticksuffix="%")
        style_axes(fig, xgrid=True)
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        st.caption(
            f"Stapply supplies {(filtered['source'] == 'stapply').mean() * 100:.1f}% of postings in view. "
            "Other / Unknown is excluded from bars only. Excluding Stapply changes the mix, so source bias must be reported."
        )

with right:
    st.markdown("#### Data Completeness by Source")
    comp_df = data_completeness(filtered)
    if comp_df.empty:
        st.info("No completeness data for the current selection.")
    else:
        fields = ["Industry", "Country", "Work mode", "Seniority", "Salary", "Posted date"]
        z = comp_df[fields].values.tolist()
        text = [[f"{v:.1f}%" for v in row] for row in z]
        y_labels = [f"{label} (n={n:,})" for label, n in zip(comp_df["source_label"], comp_df["n"])]
        fig = go.Figure(
            go.Heatmap(
                z=z,
                x=fields,
                y=y_labels,
                text=text,
                texttemplate="%{text}",
                hoverongaps=False,
                colorscale="YlGnBu",
                zmin=0,
                zmax=100,
                colorbar=dict(title="Coverage (%)", thickness=12),
                xgap=2,
                ygap=2,
            )
        )
        base_layout(fig, 460, right=25, top=70)
        fig.update_layout(title="Share of postings with a populated value")
        fig.update_xaxes(side="top")
        fig.update_yaxes(autorange="reversed")
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        st.caption(
            "Salary is shown only as a data-quality check: coverage is low and currencies differ, so salary analysis is excluded. "
            "Work mode and seniority are not complete enough for population claims."
        )

# ---------------------------------------------------------------------------
# Row 4: employer concentration + source mix
# ---------------------------------------------------------------------------
left, right = st.columns([1.3, 1], gap="large")

with left:
    st.markdown("#### Employer Concentration — Top-5 Share by Industry")
    conc, overall_top5 = employer_concentration(filtered)
    if conc.empty:
        st.info("No known-industry postings match the current filters.")
    else:
        plot_conc = conc.sort_values("top5_share_pct", ascending=True)
        fig = go.Figure(
            go.Bar(
                x=plot_conc["top5_share_pct"],
                y=plot_conc["industry"],
                orientation="h",
                marker_color=TEAL,
                text=[f"{v:.1f}%  (n={p:,})" for v, p in zip(plot_conc["top5_share_pct"], plot_conc["postings"])],
                textposition="outside",
                cliponaxis=False,
                customdata=plot_conc[["postings", "companies"]].values,
                hovertemplate="%{y}<br>Top-5 share: %{x:.2f}%<br>Postings: %{customdata[0]:,}<br>Companies: %{customdata[1]:,}<extra></extra>",
            )
        )
        base_layout(fig, 470, right=140)
        fig.update_layout(title=f"Top-5 employer share (all known industries: {overall_top5:.1f}%)")
        fig.update_xaxes(title="Share of industry postings from top 5 employers (%)", ticksuffix="%")
        style_axes(fig, xgrid=True)
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        st.caption("A high share means a few employers account for much of an industry's postings; it is not a causal statement.")

with right:
    st.markdown("#### Postings by Source")
    sources = source_mix(filtered)
    plot_src = sources.sort_values("postings", ascending=True)
    fig = go.Figure(
        go.Bar(
            x=plot_src["postings"],
            y=plot_src["source_label"],
            orientation="h",
            marker_color=[ORANGE if s == "stapply" else BLUE for s in plot_src["source"]],
            text=[f"{p:,} ({s:.2f}%)" for p, s in zip(plot_src["postings"], plot_src["share_pct"])],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{y}<br>Postings: %{x:,}<extra></extra>",
        )
    )
    base_layout(fig, 470, right=135)
    fig.update_layout(title="Stapply dominates the collected sample")
    fig.update_xaxes(title="Postings", tickformat=",")
    style_axes(fig, xgrid=True)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    st.caption("Small sources (e.g. Remote OK: 2 postings) cannot support source-level comparisons.")

# ---------------------------------------------------------------------------
# Detail table + methodology notes
# ---------------------------------------------------------------------------
with st.expander("Industry summary table (current filters)"):
    summary_table = industry_summary(filtered)
    st.dataframe(
        summary_table,
        width="stretch",
        hide_index=True,
        column_config={
            "Postings": st.column_config.NumberColumn(format="%d"),
            "Unique": st.column_config.NumberColumn(format="%d"),
            "Companies": st.column_config.NumberColumn(format="%d"),
            "Data Analyst": st.column_config.NumberColumn(format="%d"),
            "DA share of DA (%)": st.column_config.NumberColumn(format="%.2f%%"),
            "Top-5 share (%)": st.column_config.NumberColumn(format="%.2f%%"),
        },
    )

with st.expander("Methodology, data quality & limitations"):
    st.markdown(
        """
- **Scope.** Data-role postings (Data Analyst, Data Engineer, Data Scientist, Business Analyst, Analytics Engineer, Business Intelligence Analyst) from five public sources: Stapply (CC0 snapshot), Himalayas, Arbeitnow, Jobicy, Remote OK.
- **Non-manual only.** The final clean dataset contains 24,919 postings. The earlier 150-row manual capture sample was removed from the analysis dataset; manual-capture documentation is kept as project history only.
- **Duplicates are flagged, not deleted.** 3,664 rows are flagged with `is_duplicate`. Use the sidebar toggle for the deduplicated view.
- **Industry labels are inferred.** No portal provides the employer's industry. A four-layer mapping (company overrides, name rules, keyword scoring, fallback) leaves 4,356 postings (17.48%) as `Other / Unknown`; they stay in denominators unless a chart says otherwise.
- **Stapply is a snapshot, not a trend.** It contains jobs still open on 2026-11-23; older months are under-represented. Monthly counts are not hiring trends.
- **Source bias.** Stapply is 95.87% of the data. Excluding Stapply changes the industry mix (Technology 42.1% → 31.0%), so rankings describe the collected sample, not the global labour market.
- **Excluded analyses.** Salary analysis is excluded (coverage 11.3%, mixed currencies). Work mode and seniority coverage are too low for population claims. No causal claims are made.
- **Privacy & ethics.** Only sources whose robots.txt/terms allow access were collected; PII in descriptions was redacted; no portal logos are used.
"""
    )

st.divider()
st.caption(
    "Attribution: job data from Himalayas (himalayas.app), Arbeitnow (arbeitnow.com), Jobicy (jobicy.com), Remote OK (remoteok.com), "
    "and Stapply (data.stapply.ai, CC0 1.0). Built with Streamlit + Plotly · reads data/clean/postings.parquet."
)
