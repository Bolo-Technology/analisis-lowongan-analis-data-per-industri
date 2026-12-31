"""Dashboard Streamlit interaktif: Lowongan Analis Data per Industri.

Jalankan secara lokal:
    .\\.venv\\Scripts\\python.exe -m streamlit run dashboard/app.py

Aplikasi membaca ``data/clean/postings.parquet`` secara langsung. Aplikasi ini
tidak pernah terhubung ke MySQL, sehingga snapshot yang sama dapat dijalankan
secara lokal maupun di Streamlit Community Cloud.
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
    ALL_COUNTRIES,
    SOURCE_LABELS,
    UNKNOWN_INDUSTRY,
    country_label,
    data_completeness,
    employer_concentration,
    filter_postings,
    industry_distribution,
    industry_label,
    industry_role_comparison,
    industry_summary,
    kpi_metrics,
    load_postings,
    role_label,
    role_lift,
    role_mix,
    source_mix,
    source_sensitivity,
)

st.set_page_config(
    page_title="Lowongan Analis Data per Industri",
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
        label.replace("Konsultan & Layanan Profesional", "Konsultan & Layanan Prof.")
        .replace("Pemerintahan & Sektor Publik", "Pemerintahan & Publik")
        .replace("Logistik & Transportasi", "Logistik & Transportasi")
        .replace("Manufaktur & Industri", "Manufaktur & Industri")
    )


df = get_data()

# ---------------------------------------------------------------------------
# Filter sidebar
# ---------------------------------------------------------------------------
st.sidebar.title("Filter")
st.sidebar.caption("Filter berlaku untuk semua visual di halaman ini.")

source_options = sorted(df["source"].unique())
selected_sources = st.sidebar.multiselect(
    "Sumber data",
    source_options,
    default=[],
    placeholder="Semua sumber",
    format_func=lambda s: SOURCE_LABELS.get(s, s.title()),
    help="Biarkan kosong untuk menampilkan semua sumber.",
)

industry_options = sorted(df["industry_name"].unique())
selected_industries = st.sidebar.multiselect(
    "Industri",
    industry_options,
    default=[],
    placeholder="Semua industri",
    format_func=industry_label,
    help="Biarkan kosong untuk menampilkan semua industri.",
)

country_order = df["country"].value_counts().index.tolist()
selected_country = st.sidebar.selectbox(
    "Negara",
    [ALL_COUNTRIES] + country_order,
    index=0,
    format_func=country_label,
)

unique_only = st.sidebar.toggle(
    "Tampilan terdeduplikasi",
    value=False,
    help="Kecualikan baris yang ditandai duplikat (is_duplicate = True).",
)

st.sidebar.divider()
st.sidebar.markdown("**Snapshot dataset**")
st.sidebar.markdown(
    "- 24.919 lowongan non-manual\n"
    "- 21.255 lowongan unik\n"
    "- 5 sumber publik\n"
    "- Diposting Jan–Nov 2026\n"
    "- Snapshot Stapply: masih terbuka per 2026-11-23"
)
st.sidebar.divider()
st.sidebar.caption(
    "Dibuat dengan Streamlit + Plotly. Aplikasi membaca `data/clean/postings.parquet` dan tidak pernah mengakses MySQL."
)

filtered = filter_postings(
    df,
    sources=selected_sources or None,
    countries=[selected_country] if selected_country != ALL_COUNTRIES else None,
    industries=selected_industries or None,
    unique_only=unique_only,
)

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
st.title("Industri Apa yang Paling Banyak Membuka Lowongan Analis Data?")
st.markdown(
    '<p class="hero-note"><b>24.919 lowongan kerja non-manual</b> dari 5 sumber publik · '
    "Snapshot Jan–Nov 2026 · Peran Analis Data dibandingkan dengan peran data lainnya</p>",
    unsafe_allow_html=True,
)
st.caption(
    "Hanya analisis deskriptif. API lowongan publik dan snapshot Stapply bukan sensus representatif pasar kerja global. "
    "Hitungan bulanan Stapply bukan tren perekrutan (snapshot lowongan yang masih terbuka per 2026-11-23)."
)

if filtered.empty:
    st.warning("Tidak ada lowongan yang cocok dengan filter saat ini. Coba pilih lebih banyak sumber, industri, atau negara.")
    st.stop()

kpi = kpi_metrics(filtered)

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric(
    "Total lowongan",
    f"{kpi['postings']:,}",
    help=f"{kpi['postings'] / len(df) * 100:.1f}% dari seluruh snapshot 24.919 lowongan.",
)
k2.metric(
    "Lowongan unik",
    f"{kpi['unique_postings']:,}",
    help=f"{kpi['unique_postings'] / kpi['postings'] * 100:.1f}% lowongan dalam tampilan tidak ditandai duplikat.",
)
k3.metric("Perusahaan", f"{kpi['companies']:,}", help="Jumlah perusahaan unik dalam tampilan saat ini.")
k4.metric(
    "Analis Data",
    f"{kpi['data_analyst']:,}",
    help=f"{kpi['data_analyst_share_pct']:.1f}% lowongan dalam tampilan adalah peran Analis Data.",
)
k5.metric(
    "Tanpa industri",
    f"{kpi['unknown_industry']:,}",
    help=f"{kpi['unknown_industry_pct']:.1f}% lowongan dalam tampilan tetap Lainnya / Tidak Diketahui setelah pemetaan industri.",
)

if unique_only:
    st.info("Tampilan terdeduplikasi aktif: baris yang ditandai duplikat dikecualikan. Duplikat tetap ada di dataset dan hanya ditandai, tidak dihapus.")

# ---------------------------------------------------------------------------
# Baris 1: distribusi industri Analis Data + komposisi peran
# ---------------------------------------------------------------------------
left, right = st.columns([1.45, 1], gap="large")

with left:
    dist = industry_distribution(filtered, role="Data Analyst")
    st.markdown("#### Distribusi Industri — Peran Analis Data")
    if dist.empty:
        st.info("Tidak ada lowongan Analis Data yang cocok dengan filter saat ini.")
    else:
        da_total = int((filtered["role_family"] == "Data Analyst").sum())
        unknown_da = int(
            ((filtered["role_family"] == "Data Analyst") & (filtered["industry_name"] == UNKNOWN_INDUSTRY)).sum()
        )
        plot_df = dist.sort_values("postings", ascending=True)
        fig = go.Figure(
            go.Bar(
                x=plot_df["postings"],
                y=[industry_label(i) for i in plot_df["industry"]],
                orientation="h",
                marker_color=BLUE,
                text=[f"{p:,} ({s:.1f}%)" for p, s in zip(plot_df["postings"], plot_df["share_pct"])],
                textposition="outside",
                cliponaxis=False,
                hovertemplate="%{y}<br>Lowongan: %{x:,}<extra></extra>",
            )
        )
        base_layout(fig, 500, right=130)
        fig.update_layout(title="Pangsa dari seluruh lowongan Analis Data")
        fig.update_xaxes(title="Jumlah lowongan", tickformat=",")
        style_axes(fig, xgrid=True)
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        st.caption(
            f"n = {da_total:,} lowongan Analis Data dalam tampilan · Lainnya / Tidak Diketahui ada di penyebut "
            f"tetapi tidak ditampilkan di batang: {unknown_da:,} ({unknown_da / da_total * 100:.1f}%)."
        )

with right:
    st.markdown("#### Komposisi Peran per Industri")
    available_industries = sorted(filtered["industry_name"].unique())
    default_industry = "Technology" if "Technology" in available_industries else available_industries[0]
    mix_industry = st.selectbox(
        "Pilih industri untuk diperiksa",
        available_industries,
        index=available_industries.index(default_industry),
        format_func=industry_label,
        key="role_mix_industry",
    )
    mix = role_mix(filtered, mix_industry)
    if mix.empty:
        st.info("Tidak ada data keluarga peran untuk industri ini pada pilihan saat ini.")
    else:
        fig = go.Figure(
            go.Pie(
                labels=[role_label(r) for r in mix["role_family"]],
                values=mix["postings"],
                hole=0.45,
                sort=False,
                marker=dict(colors=["#2563eb", "#f97316", "#0f766e", "#7c3aed", "#db2777", "#64748b"]),
                textinfo="percent",
                hovertemplate="%{label}<br>Lowongan: %{value:,}<br>Pangsa: %{percent}<extra></extra>",
            )
        )
        base_layout(fig, 500, right=15, bottom=45)
        fig.update_layout(
            title=f"Komposisi peran — {industry_label(mix_industry)}",
            legend=dict(orientation="h", yanchor="top", y=-0.06, xanchor="center", x=0.5),
        )
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        st.caption(f"n = {int(mix['postings'].sum()):,} lowongan di {industry_label(mix_industry)} (semua keluarga peran, Tidak Diketahui dikecualikan).")

# ---------------------------------------------------------------------------
# Baris 2: semua peran vs Analis Data + lift peran
# ---------------------------------------------------------------------------
left, right = st.columns([1.15, 1.25], gap="large")

with left:
    st.markdown("#### Semua Peran vs Analis Data — Pangsa Industri")
    comp = industry_role_comparison(filtered, top_n=10)
    if comp.empty:
        st.info("Tidak ada lowongan dengan industri diketahui yang cocok dengan filter saat ini.")
    else:
        plot_comp = comp.sort_values("all_roles_share_pct", ascending=True)
        fig = go.Figure()
        fig.add_trace(
            go.Bar(
                x=plot_comp["all_roles_share_pct"],
                y=[industry_label(i) for i in plot_comp["industry"]],
                name="Semua peran data",
                orientation="h",
                marker_color=BLUE,
                text=[f"{v:.1f}%" for v in plot_comp["all_roles_share_pct"]],
                textposition="outside",
                cliponaxis=False,
                hovertemplate="%{y}<br>Pangsa semua peran: %{x:.2f}%<extra></extra>",
            )
        )
        fig.add_trace(
            go.Bar(
                x=plot_comp["da_share_pct"],
                y=[industry_label(i) for i in plot_comp["industry"]],
                name="Hanya Analis Data",
                orientation="h",
                marker_color=ORANGE,
                text=[f"{v:.1f}%" for v in plot_comp["da_share_pct"]],
                textposition="outside",
                cliponaxis=False,
                hovertemplate="%{y}<br>Pangsa Analis Data: %{x:.2f}%<extra></extra>",
            )
        )
        base_layout(fig, 480, right=55, top=85)
        fig.update_layout(
            title="Pangsa semua peran vs pangsa Analis Data",
            barmode="group",
            bargap=0.25,
            legend=dict(orientation="h", yanchor="bottom", y=1.12, xanchor="right", x=1),
        )
        fig.update_xaxes(title="Pangsa lowongan (%)", ticksuffix="%")
        style_axes(fig, xgrid=True)
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        st.caption(
            "Penyebutnya memang berbeda: pangsa semua peran membagi dengan seluruh lowongan dalam tampilan; "
            "pangsa Analis Data membagi dengan seluruh lowongan Analis Data dalam tampilan. Lainnya / Tidak Diketahui dikecualikan dari batang."
        )

with right:
    st.markdown("#### Representasi Berlebih Peran (Lift)")
    lift = role_lift(filtered, min_cell_n=25)
    if lift.empty:
        st.info("Data industri yang diketahui belum cukup untuk heatmap lift.")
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
                    h_row.append(
                        f"{role_label(role)}<br>{industry_label(industry)}<br>Lift: {cell['lift']:.2f}x<br>n = {int(cell['n']):,}"
                    )
                else:
                    z_row.append(None)
                    t_row.append("")
                    h_row.append(
                        f"{role_label(role)}<br>{industry_label(industry)}<br>n = {int(cell['n']):,} (di bawah minimum n=25)"
                    )
            z.append(z_row)
            text.append(t_row)
            hover.append(h_row)

        fig = go.Figure(
            go.Heatmap(
                z=z,
                x=[short_industry(industry_label(i)) for i in industries],
                y=[role_label(r) for r in roles],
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
        fig.update_layout(title="Lift peran per industri (sel dengan n < 25 dikosongkan)")
        fig.update_xaxes(tickangle=-30)
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        st.caption("Lift > 1 = representasi berlebih di industri tersebut; lift < 1 = kurang terwakili. Deskriptif, bukan kausal.")

# ---------------------------------------------------------------------------
# Baris 3: sensitivitas sumber + kelengkapan data
# ---------------------------------------------------------------------------
left, right = st.columns([1.1, 1.25], gap="large")

with left:
    st.markdown("#### Komposisi Industri — Semua Sumber vs Tanpa Stapply")
    sens, n_all, n_no_st = source_sensitivity(filtered, top_n=10)
    if sens.empty:
        st.info("Pilih minimal satu sumber selain Stapply untuk dibandingkan dengan seluruh pilihan.")
    else:
        plot_sens = sens.sort_values("all_pct", ascending=True)
        fig = go.Figure()
        fig.add_trace(
            go.Bar(
                x=plot_sens["all_pct"],
                y=[industry_label(i) for i in plot_sens["industry"]],
                name=f"Semua lowongan (n={n_all:,})",
                orientation="h",
                marker_color=BLUE,
                hovertemplate="%{y}<br>Semua: %{x:.2f}%<extra></extra>",
            )
        )
        fig.add_trace(
            go.Bar(
                x=plot_sens["excluding_stapply_pct"],
                y=[industry_label(i) for i in plot_sens["industry"]],
                name=f"Tanpa Stapply (n={n_no_st:,})",
                orientation="h",
                marker_color=ORANGE,
                hovertemplate="%{y}<br>Tanpa Stapply: %{x:.2f}%<extra></extra>",
            )
        )
        base_layout(fig, 460, right=25, top=65)
        fig.update_layout(title="Stapply vs sumber lain", barmode="group", bargap=0.25)
        fig.update_xaxes(title="Pangsa lowongan dalam kelompok (%)", ticksuffix="%")
        style_axes(fig, xgrid=True)
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        st.caption(
            f"Stapply memasok {(filtered['source'] == 'stapply').mean() * 100:.1f}% lowongan dalam tampilan. "
            "Lainnya / Tidak Diketahui hanya dikecualikan dari batang. Mengeluarkan Stapply mengubah komposisi, jadi bias sumber harus dilaporkan."
        )

with right:
    st.markdown("#### Kelengkapan Data per Sumber")
    comp_df = data_completeness(filtered)
    if comp_df.empty:
        st.info("Tidak ada data kelengkapan untuk pilihan saat ini.")
    else:
        fields = ["Industry", "Country", "Work mode", "Seniority", "Salary", "Posted date"]
        field_labels = ["Industri", "Negara", "Mode kerja", "Senioritas", "Gaji", "Tanggal diposting"]
        z = comp_df[fields].values.tolist()
        text = [[f"{v:.1f}%" for v in row] for row in z]
        y_labels = [f"{label} (n={n:,})" for label, n in zip(comp_df["source_label"], comp_df["n"])]
        fig = go.Figure(
            go.Heatmap(
                z=z,
                x=field_labels,
                y=y_labels,
                text=text,
                texttemplate="%{text}",
                hoverongaps=False,
                colorscale="YlGnBu",
                zmin=0,
                zmax=100,
                colorbar=dict(title="Cakupan (%)", thickness=12),
                xgap=2,
                ygap=2,
            )
        )
        base_layout(fig, 460, right=25, top=70)
        fig.update_layout(title="Pangsa lowongan dengan nilai terisi")
        fig.update_xaxes(side="top")
        fig.update_yaxes(autorange="reversed")
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        st.caption(
            "Gaji hanya ditampilkan sebagai cek kualitas data: cakupannya rendah dan mata uangnya berbeda, sehingga analisis gaji dikecualikan. "
            "Mode kerja dan senioritas belum cukup lengkap untuk klaim populasi."
        )

# ---------------------------------------------------------------------------
# Baris 4: konsentrasi pemberi kerja + komposisi sumber
# ---------------------------------------------------------------------------
left, right = st.columns([1.3, 1], gap="large")

with left:
    st.markdown("#### Konsentrasi Pemberi Kerja — Pangsa 5 Teratas per Industri")
    conc, overall_top5 = employer_concentration(filtered)
    if conc.empty:
        st.info("Tidak ada lowongan dengan industri diketahui yang cocok dengan filter saat ini.")
    else:
        plot_conc = conc.sort_values("top5_share_pct", ascending=True)
        fig = go.Figure(
            go.Bar(
                x=plot_conc["top5_share_pct"],
                y=[industry_label(i) for i in plot_conc["industry"]],
                orientation="h",
                marker_color=TEAL,
                text=[f"{v:.1f}%  (n={p:,})" for v, p in zip(plot_conc["top5_share_pct"], plot_conc["postings"])],
                textposition="outside",
                cliponaxis=False,
                customdata=plot_conc[["postings", "companies"]].values,
                hovertemplate="%{y}<br>Pangsa 5 teratas: %{x:.2f}%<br>Lowongan: %{customdata[0]:,}<br>Perusahaan: %{customdata[1]:,}<extra></extra>",
            )
        )
        base_layout(fig, 470, right=140)
        fig.update_layout(title=f"Pangsa 5 pemberi kerja teratas (semua industri diketahui: {overall_top5:.1f}%)")
        fig.update_xaxes(title="Pangsa lowongan industri dari 5 pemberi kerja teratas (%)", ticksuffix="%")
        style_axes(fig, xgrid=True)
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        st.caption("Pangsa tinggi berarti sedikit pemberi kerja menyumbang sebagian besar lowongan suatu industri; ini bukan pernyataan kausal.")

with right:
    st.markdown("#### Lowongan per Sumber")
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
            hovertemplate="%{y}<br>Lowongan: %{x:,}<extra></extra>",
        )
    )
    base_layout(fig, 470, right=135)
    fig.update_layout(title="Stapply mendominasi sampel terkumpul")
    fig.update_xaxes(title="Jumlah lowongan", tickformat=",")
    style_axes(fig, xgrid=True)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    st.caption("Sumber kecil (mis. Remote OK: 2 lowongan) tidak cukup untuk perbandingan tingkat sumber.")

# ---------------------------------------------------------------------------
# Tabel detail + catatan metodologi
# ---------------------------------------------------------------------------
with st.expander("Tabel ringkasan industri (filter saat ini)"):
    summary_table = industry_summary(filtered).copy()
    if "Industry" in summary_table.columns:
        summary_table["Industry"] = summary_table["Industry"].map(industry_label)
    summary_table = summary_table.rename(
        columns={
            "Industry": "Industri",
            "Postings": "Lowongan",
            "Unique": "Unik",
            "Companies": "Perusahaan",
            "Data Analyst": "Analis Data",
            "DA share of DA (%)": "Pangsa Analis Data (%)",
            "Top-5 share (%)": "Pangsa 5 Teratas (%)",
        }
    )
    st.dataframe(
        summary_table,
        width="stretch",
        hide_index=True,
        column_config={
            "Lowongan": st.column_config.NumberColumn(format="%d"),
            "Unik": st.column_config.NumberColumn(format="%d"),
            "Perusahaan": st.column_config.NumberColumn(format="%d"),
            "Analis Data": st.column_config.NumberColumn(format="%d"),
            "Pangsa Analis Data (%)": st.column_config.NumberColumn(format="%.2f%%"),
            "Pangsa 5 Teratas (%)": st.column_config.NumberColumn(format="%.2f%%"),
        },
    )

with st.expander("Metodologi, kualitas data & keterbatasan"):
    st.markdown(
        """
- **Cakupan.** Lowongan peran data (Analis Data, Insinyur Data, Ilmuwan Data, Analis Bisnis, Insinyur Analitik, Analis Business Intelligence) dari lima sumber publik: Stapply (snapshot CC0), Himalayas, Arbeitnow, Jobicy, Remote OK.
- **Hanya non-manual.** Dataset bersih final berisi 24.919 lowongan. Sampel capture manual 150 baris sebelumnya sudah dihapus dari dataset analisis; dokumentasi capture manual disimpan hanya sebagai riwayat proyek.
- **Duplikat ditandai, bukan dihapus.** 3.664 baris ditandai dengan `is_duplicate`. Gunakan tombol di sidebar untuk tampilan terdeduplikasi.
- **Label industri diinferensi.** Tidak ada portal yang menyediakan industri pemberi kerja. Pemetaan empat lapis (override perusahaan, aturan nama, skor kata kunci, fallback) menyisakan 4.356 lowongan (17,48%) sebagai `Other / Unknown` (Lainnya / Tidak Diketahui); tetap masuk penyebut kecuali grafik menyatakan lain.
- **Stapply adalah snapshot, bukan tren.** Berisi lowongan yang masih terbuka per 2026-11-23; bulan lama kurang terwakili. Hitungan bulanan bukan tren perekrutan.
- **Bias sumber.** Stapply 95,87% data. Tanpa Stapply komposisi industri berubah (Teknologi 42,1% → 31,0%), jadi ranking menggambarkan sampel terkumpul, bukan pasar kerja global.
- **Analisis yang dikecualikan.** Analisis gaji dikecualikan (cakupan 11,3%, mata uang berbeda). Cakupan mode kerja dan senioritas terlalu rendah untuk klaim populasi. Tidak ada klaim kausal.
- **Privasi & etika.** Hanya sumber yang robots.txt/ketentuannya mengizinkan yang dikumpulkan; PII dalam deskripsi diredaksi; tidak ada logo portal yang digunakan.
"""
    )

st.divider()
st.caption(
    "Atribusi: data lowongan dari Himalayas (himalayas.app), Arbeitnow (arbeitnow.com), Jobicy (jobicy.com), Remote OK (remoteok.com), "
    "dan Stapply (data.stapply.ai, CC0 1.0). Dibuat dengan Streamlit + Plotly · membaca data/clean/postings.parquet."
)
