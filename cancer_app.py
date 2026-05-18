import os

import pandas as pd
import pydeck as pdk
import streamlit as st

from utils.filters import get_filter_controls
from utils.load import load_cancer_data
from utils.viz import (
    plot_county_choropleth,
    plot_county_ranking,
    plot_hospital_bubble_map,
    plot_hospital_leaderboard,
    plot_kde_by_surgery,
    plot_procedure_mix,
    plot_procedure_ranking,
    plot_surgery_heatmap,
    plot_surgery_trends,
    plot_yoy_change,
)

# --- Page Setup ---
st.set_page_config(
    page_title="Surgical Scope",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Mapbox Token Setup ---
def get_mapbox_key():
    """Read the optional Mapbox key from Streamlit secrets or the environment."""
    try:
        return st.secrets.get("MAPBOX_API_KEY", os.getenv("MAPBOX_API_KEY"))
    except st.errors.StreamlitSecretNotFoundError:
        return os.getenv("MAPBOX_API_KEY")


MAPBOX_KEY = get_mapbox_key()
if MAPBOX_KEY:
    pdk.settings.mapbox_api_key = MAPBOX_KEY

# --- Global Style Block ---
STYLE_BLOCK = """
<style>
    :root {
        --primary: #7c2d12;
        --secondary: #0f766e;
        --muted: #64748b;
        --card-bg: #ffffff;
        --soft-bg: #fff7ed;
        --border: #fed7aa;
    }
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1280px;
    }
    h1, h2, h3 {
        letter-spacing: -0.03em;
    }
    .hero {
        background: linear-gradient(135deg, #7c2d12 0%, #b45309 48%, #0f766e 100%);
        color: white;
        border-radius: 24px;
        padding: 2.2rem 2.4rem;
        margin-bottom: 1.3rem;
        box-shadow: 0 18px 45px rgba(124, 45, 18, 0.18);
    }
    .hero h1 {
        font-size: clamp(2rem, 5vw, 3.6rem) !important;
        margin-bottom: 0.35rem;
    }
    .hero p {
        color: rgba(255,255,255,0.9);
        font-size: 1.08rem;
        max-width: 900px;
        line-height: 1.6;
        margin-bottom: 0;
    }
    .section-note {
        color: var(--muted);
        font-size: 1rem;
        line-height: 1.55;
        max-width: 920px;
    }
    .insight-card {
        border: 1px solid var(--border);
        border-radius: 18px;
        background: var(--soft-bg);
        padding: 1rem 1.15rem;
        min-height: 112px;
        margin-bottom: 0.8rem;
    }
    .insight-card h4 {
        color: var(--primary);
        margin: 0 0 0.35rem 0;
        font-size: 1rem;
    }
    .insight-card p {
        color: #334155;
        margin: 0;
        line-height: 1.5;
    }
    .methodology-box {
        border-left: 5px solid var(--secondary);
        background: #f0fdfa;
        padding: 1rem 1.2rem;
        border-radius: 12px;
        color: #134e4a;
    }
    .footer {
        color: #64748b;
        text-align: center;
        padding-top: 2rem;
        margin-top: 2rem;
        border-top: 1px solid #e2e8f0;
    }
    div[data-testid="stMetric"] {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 18px;
        padding: 1rem;
        box-shadow: 0 8px 26px rgba(15, 23, 42, 0.06);
    }
</style>
"""
st.markdown(STYLE_BLOCK, unsafe_allow_html=True)


@st.cache_data
def prepare_filtered_data(dataframe, years, surgeries, regions):
    """Return the filtered dashboard dataframe without mutating the source data."""
    return dataframe[
        (dataframe["year"].isin(years))
        & (dataframe["surgery"].isin(surgeries))
        & (dataframe["county"].isin(regions))
    ].copy()


def format_number(value):
    """Format numeric values for compact dashboard labels."""
    if pd.isna(value):
        return "N/A"
    return f"{value:,.0f}"


def percent_change(first_value, last_value):
    """Calculate percent change while protecting against division by zero."""
    if first_value in (0, None) or pd.isna(first_value) or pd.isna(last_value):
        return None
    return ((last_value - first_value) / first_value) * 100


def calculate_dashboard_metrics(filtered_df):
    """Build the metric values used by the executive summary."""
    if filtered_df.empty:
        return {
            "total_cases": 0,
            "top_surgery": "N/A",
            "top_surgery_share": None,
            "hospital_count": 0,
            "county_count": 0,
            "peak_year": "N/A",
            "average_per_year": 0,
            "period_change": None,
            "top_county": "N/A",
            "top_hospital": "N/A",
        }

    total_cases = int(filtered_df["cases"].sum())
    surgery_totals = filtered_df.groupby("surgery")["cases"].sum().sort_values(ascending=False)
    county_totals = (
        filtered_df[filtered_df["county"].str.lower() != "california (statewide)"]
        .groupby("county")["cases"]
        .sum()
        .sort_values(ascending=False)
    )
    hospital_totals = (
        filtered_df[filtered_df["hospital"].str.lower() != "statewide"]
        .groupby("hospital")["cases"]
        .sum()
        .sort_values(ascending=False)
    )
    yearly_totals = filtered_df.groupby("year")["cases"].sum().sort_index()

    period_change = None
    if len(yearly_totals) >= 2:
        period_change = percent_change(yearly_totals.iloc[0], yearly_totals.iloc[-1])

    top_surgery = surgery_totals.index[0] if not surgery_totals.empty else "N/A"
    top_surgery_share = (
        surgery_totals.iloc[0] / total_cases * 100 if total_cases and not surgery_totals.empty else None
    )

    return {
        "total_cases": total_cases,
        "top_surgery": top_surgery,
        "top_surgery_share": top_surgery_share,
        "hospital_count": int(filtered_df["hospital"].nunique()),
        "county_count": int(filtered_df["county"].nunique()),
        "peak_year": int(yearly_totals.idxmax()) if not yearly_totals.empty else "N/A",
        "average_per_year": yearly_totals.mean() if not yearly_totals.empty else 0,
        "period_change": period_change,
        "top_county": county_totals.index[0] if not county_totals.empty else "N/A",
        "top_hospital": hospital_totals.index[0] if not hospital_totals.empty else "N/A",
    }


def build_insights(filtered_df, metrics):
    """Generate deterministic narrative insights from the selected data."""
    if filtered_df.empty:
        return [
            (
                "No matching records",
                "The current filter combination does not return any rows. Try broadening years, procedures, or regions.",
            )
        ]

    year_min = int(filtered_df["year"].min())
    year_max = int(filtered_df["year"].max())
    period_text = f"{year_min}" if year_min == year_max else f"{year_min}–{year_max}"

    surgery_share = metrics["top_surgery_share"]
    share_text = f" ({surgery_share:.1f}% of selected volume)" if surgery_share is not None else ""

    change = metrics["period_change"]
    if change is None:
        trend_text = "Select at least two years to calculate period-over-period change."
    else:
        direction = "increased" if change >= 0 else "decreased"
        trend_text = f"Selected volume {direction} by {abs(change):.1f}% from the first selected year to the last."

    return [
        (
            "Selected scope",
            f"The current view includes {format_number(metrics['total_cases'])} surgeries across {metrics['county_count']} region(s) during {period_text}.",
        ),
        (
            "Procedure concentration",
            f"{metrics['top_surgery']} is the highest-volume selected procedure{share_text}.",
        ),
        (
            "Trend signal",
            f"Peak selected volume occurred in {metrics['peak_year']}. {trend_text}",
        ),
        (
            "Geographic footprint",
            f"The leading selected county is {metrics['top_county']}, and the leading non-statewide hospital is {metrics['top_hospital']}.",
        ),
    ]


# --- App Header ---
st.markdown(
    """
    <section class="hero">
        <h1>Surgical Scope</h1>
        <p>
            A polished analytics dashboard for exploring cancer procedure trends across California hospitals.
            Filter by time, region, and surgery type to compare volumes, procedure mix, hospital concentration,
            and geographic patterns from 2013–2022.
        </p>
    </section>
    """,
    unsafe_allow_html=True,
)

# --- Load and Filter Data ---
df = load_cancer_data()
filters = get_filter_controls(df)
filtered_df = prepare_filtered_data(
    df,
    filters["years"],
    filters["surgeries"],
    filters["regions"],
)
metrics = calculate_dashboard_metrics(filtered_df)
insights = build_insights(filtered_df, metrics)

if not MAPBOX_KEY:
    st.caption("ℹ️ Mapbox API key not configured. PyDeck maps will use the available default basemap behavior.")

# --- Filter summary ---
with st.container():
    st.caption(
        f"Showing **{len(filtered_df):,} records** for **{len(filters['years'])} year(s)**, "
        f"**{len(filters['surgeries'])} procedure(s)**, and **{len(filters['regions'])} region(s)**."
    )

# --- Tabbed Layout ---
tab_summary, tab_trends, tab_mix, tab_geo, tab_hospitals, tab_export = st.tabs(
    [
        "🏥 Executive Summary",
        "📈 Trends",
        "🧬 Procedure Mix",
        "🗺️ Geography",
        "🏨 Hospitals",
        "💾 Export & Notes",
    ]
)

# --- Executive Summary ---
with tab_summary:
    st.markdown("### Executive Summary")
    st.markdown(
        "<p class='section-note'>A quick readout of volume, concentration, and trend signals for the current filters.</p>",
        unsafe_allow_html=True,
    )

    kpi1, kpi2, kpi3, kpi4 = st.columns(4)
    kpi1.metric("Total surgeries", format_number(metrics["total_cases"]))
    kpi2.metric("Avg. per selected year", format_number(metrics["average_per_year"]))
    kpi3.metric("Peak year", metrics["peak_year"])
    delta_text = f"{metrics['period_change']:.1f}%" if metrics["period_change"] is not None else None
    kpi4.metric("First-to-last year change", delta_text or "N/A")

    kpi5, kpi6, kpi7, kpi8 = st.columns(4)
    kpi5.metric("Top procedure", metrics["top_surgery"])
    kpi6.metric("Top procedure share", f"{metrics['top_surgery_share']:.1f}%" if metrics["top_surgery_share"] is not None else "N/A")
    kpi7.metric("Hospitals represented", format_number(metrics["hospital_count"]))
    kpi8.metric("Regions represented", format_number(metrics["county_count"]))

    st.markdown("#### Auto-generated insights")
    insight_cols = st.columns(2)
    for index, (title, body) in enumerate(insights):
        with insight_cols[index % 2]:
            st.markdown(
                f"""
                <div class="insight-card">
                    <h4>{title}</h4>
                    <p>{body}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("#### Filtered data preview")
    overview_df = filtered_df.drop(columns=["longitude", "latitude"], errors="ignore")
    st.dataframe(overview_df.head(25), width="stretch", hide_index=True)

# --- Trends ---
with tab_trends:
    st.markdown("### Surgery Volume Trends")
    st.markdown(
        "<p class='section-note'>Compare selected procedures over time and review how total volume changes year over year.</p>",
        unsafe_allow_html=True,
    )

    trend_col, yoy_col = st.columns([1.35, 1])
    with trend_col:
        surgery_options = sorted(filtered_df["surgery"].unique()) if not filtered_df.empty else []
        selected_surgeries = st.multiselect(
            "Select procedures for trend chart",
            options=surgery_options,
            default=surgery_options[: min(4, len(surgery_options))],
            key="trend_surgeries",
        )
        show_total = st.checkbox("Include filtered total", value=True)
        plot_surgery_trends(filtered_df, selected_surgeries, include_total=show_total)

    with yoy_col:
        st.markdown("#### Year-over-year change")
        plot_yoy_change(filtered_df)

# --- Procedure Mix ---
with tab_mix:
    st.markdown("### Procedure Mix")
    st.markdown(
        "<p class='section-note'>See which surgeries drive selected volume and how procedure shares change across time.</p>",
        unsafe_allow_html=True,
    )

    rank_col, mix_col = st.columns(2)
    with rank_col:
        plot_procedure_ranking(filtered_df, top_n=12)
    with mix_col:
        plot_procedure_mix(filtered_df)

    st.markdown("#### Surgery type heatmap")
    plot_surgery_heatmap(filtered_df)

    with st.expander("Distribution options", expanded=False):
        col1, col2, col3 = st.columns(3)
        with col1:
            group_choice = st.radio(
                "Surgery group",
                options=["most", "least"],
                index=0,
                format_func=lambda x: "Most common" if x == "most" else "Least common",
            )
        with col2:
            outlier_toggle = st.checkbox("Remove outliers", value=False)
        with col3:
            top_n = st.slider("Number of surgery types", 1, 5, value=3)
        plot_kde_by_surgery(
            filtered_df,
            surgery_group=group_choice,
            remove_outliers=outlier_toggle,
            top_n=top_n,
        )

# --- Geography ---
with tab_geo:
    st.markdown("### Geography")
    st.markdown(
        "<p class='section-note'>Explore county-level volume patterns and hospital locations for the selected filters.</p>",
        unsafe_allow_html=True,
    )

    county_col, map_col = st.columns([1, 1.25])
    with county_col:
        plot_county_ranking(filtered_df, top_n=15)
    with map_col:
        map_mode = st.radio(
            "Choose map type",
            options=["County Choropleth Map", "Hospital Bubble Map", "None"],
            index=0,
            horizontal=True,
        )
        if map_mode == "Hospital Bubble Map":
            plot_hospital_bubble_map(filtered_df)
        elif map_mode == "County Choropleth Map":
            plot_county_choropleth(filtered_df, geojson_path="data/ca_counties.geojson")

# --- Hospitals ---
with tab_hospitals:
    st.markdown("### Hospital Concentration")
    st.markdown(
        "<p class='section-note'>Identify the hospitals with the highest selected case volumes and review the underlying records.</p>",
        unsafe_allow_html=True,
    )
    plot_hospital_leaderboard(filtered_df, top_n=20)

    hospital_df = filtered_df[filtered_df["hospital"].str.lower() != "statewide"].copy()
    hospital_df = hospital_df.drop(columns=["longitude", "latitude"], errors="ignore")
    st.dataframe(hospital_df.head(100), width="stretch", hide_index=True)

# --- Export ---
with tab_export:
    st.markdown("### Export & Methodology Notes")
    st.markdown(
        "Download the currently filtered data and review caveats that should guide interpretation."
    )

    csv = filtered_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="📥 Download filtered CSV",
        data=csv,
        file_name="filtered_cancer_surgeries.csv",
        mime="text/csv",
    )

    st.markdown("#### Data notes")
    st.markdown(
        """
        <div class="methodology-box">
            <strong>Interpretation guidance:</strong> This dataset comes from California's HCAI open data portal and includes
            11 surgery types from 2013–2022. Use caution when comparing 2015 with adjacent years because ICD coding changes
            may affect comparability. Statewide records are useful for aggregate trends, while county and hospital records are
            more appropriate for local comparisons.
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("#### Current filter details")
    st.json(
        {
            "years": filters["years"],
            "surgeries": filters["surgeries"],
            "regions": filters["regions"],
            "records": len(filtered_df),
        }
    )

# --- Footer ---
st.markdown(
    "<div class='footer'>Built with Streamlit · California cancer surgery trends · Designed for accessible exploratory analysis</div>",
    unsafe_allow_html=True,
)
