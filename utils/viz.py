import json
import os

import altair as alt
import matplotlib.pyplot as plt
import pandas as pd
import pydeck as pdk
import seaborn as sns
import streamlit as st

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
    MAP_STYLE = "mapbox://styles/mapbox/light-v9"
else:
    MAP_STYLE = None


# -----------------------------
# Shared helpers
# -----------------------------
def _empty_warning(message="No data available for this chart."):
    st.warning(message)


def _non_statewide(df):
    return df[df["county"].str.lower() != "california (statewide)"].copy()


# -----------------------------
# KDE Plot
# -----------------------------
def plot_kde_by_surgery(df, surgery_group="most", remove_outliers=False, top_n=3):
    if df.empty:
        _empty_warning("No data available to plot.")
        return

    grouped = df.groupby("surgery")["cases"].sum()
    top_surgeries = (
        grouped.nlargest(top_n) if surgery_group == "most" else grouped.nsmallest(top_n)
    ).index.tolist()

    plot_df = df[df["surgery"].isin(top_surgeries)].copy()

    if remove_outliers:
        q1 = plot_df["cases"].quantile(0.25)
        q3 = plot_df["cases"].quantile(0.75)
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        plot_df = plot_df[(plot_df["cases"] >= lower) & (plot_df["cases"] <= upper)]

    if plot_df.empty:
        _empty_warning("No data available after filtering and outlier removal.")
        return

    fig, ax = plt.subplots(figsize=(10, 5))
    plotted = False
    for surgery in plot_df["surgery"].unique():
        subset = plot_df[plot_df["surgery"] == surgery]
        if subset["cases"].nunique() > 1:
            sns.kdeplot(subset["cases"], fill=True, label=surgery, ax=ax)
            plotted = True

    if not plotted:
        _empty_warning("Not enough variation to render a KDE distribution for this selection.")
        plt.close(fig)
        return

    ax.set_title("Distribution by Surgery Type")
    ax.set_xlabel("Number of Cases")
    ax.set_ylabel("Density")
    ax.grid(True, linestyle="--", alpha=0.6)
    ax.legend()
    st.pyplot(fig)
    plt.close(fig)


# -----------------------------
# Trend Plot
# -----------------------------
def plot_surgery_trends(df, selected_surgeries=None, include_total=True):
    if df.empty:
        _empty_warning("No data available for trend analysis.")
        return

    trends = df.copy()

    if selected_surgeries:
        trends = trends[trends["surgery"].isin(selected_surgeries)]

    if trends.empty:
        _empty_warning("No matching surgeries found in selected filters.")
        return

    trends_by_year = trends.groupby(["year", "surgery"], as_index=False)["cases"].sum()
    chart_data = trends_by_year.pivot(index="year", columns="surgery", values="cases").fillna(0)

    if include_total:
        chart_data["Filtered Total"] = chart_data.sum(axis=1)

    st.line_chart(chart_data, width="stretch")


def plot_yoy_change(df):
    if df.empty:
        _empty_warning("No data available for year-over-year change.")
        return

    yearly = df.groupby("year", as_index=False)["cases"].sum().sort_values("year")
    yearly["YoY % change"] = yearly["cases"].pct_change() * 100
    yearly = yearly.dropna(subset=["YoY % change"])

    if yearly.empty:
        st.info("Select at least two years to calculate year-over-year change.")
        return

    chart = (
        alt.Chart(yearly)
        .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
        .encode(
            x=alt.X("year:O", title="Year"),
            y=alt.Y("YoY % change:Q", title="YoY % change"),
            color=alt.condition(
                alt.datum["YoY % change"] >= 0,
                alt.value("#0f766e"),
                alt.value("#dc2626"),
            ),
            tooltip=["year:O", alt.Tooltip("YoY % change:Q", format=".1f")],
        )
        .properties(height=330)
    )
    st.altair_chart(chart, width="stretch")


# -----------------------------
# Procedure charts
# -----------------------------
def plot_procedure_ranking(df, top_n=12):
    if df.empty:
        _empty_warning("No procedure data available.")
        return

    procedure_totals = (
        df.groupby("surgery", as_index=False)["cases"]
        .sum()
        .sort_values("cases", ascending=False)
        .head(top_n)
    )

    chart = (
        alt.Chart(procedure_totals)
        .mark_bar(cornerRadiusTopRight=5, cornerRadiusBottomRight=5)
        .encode(
            x=alt.X("cases:Q", title="Cases"),
            y=alt.Y("surgery:N", sort="-x", title="Procedure"),
            color=alt.Color("cases:Q", scale=alt.Scale(scheme="oranges"), legend=None),
            tooltip=["surgery:N", alt.Tooltip("cases:Q", format=",.0f")],
        )
        .properties(title="Top procedures by volume", height=360)
    )
    st.altair_chart(chart, width="stretch")


def plot_procedure_mix(df):
    if df.empty:
        _empty_warning("No procedure mix data available.")
        return

    mix = df.groupby(["year", "surgery"], as_index=False)["cases"].sum()
    yearly_totals = mix.groupby("year")["cases"].transform("sum")
    mix["share"] = mix["cases"] / yearly_totals

    chart = (
        alt.Chart(mix)
        .mark_area(opacity=0.86)
        .encode(
            x=alt.X("year:O", title="Year"),
            y=alt.Y("share:Q", title="Share of selected cases", stack="normalize", axis=alt.Axis(format="%")),
            color=alt.Color("surgery:N", title="Procedure"),
            tooltip=["year:O", "surgery:N", alt.Tooltip("cases:Q", format=",.0f"), alt.Tooltip("share:Q", format=".1%")],
        )
        .properties(title="Procedure share over time", height=360)
    )
    st.altair_chart(chart, width="stretch")


def plot_surgery_heatmap(df):
    if df.empty:
        _empty_warning("No heatmap data available.")
        return

    heatmap_df = df.groupby(["surgery", "year"], as_index=False)["cases"].sum()
    chart = (
        alt.Chart(heatmap_df)
        .mark_rect()
        .encode(
            x=alt.X("year:O", title="Year"),
            y=alt.Y("surgery:N", title="Procedure"),
            color=alt.Color("cases:Q", scale=alt.Scale(scheme="orangered"), title="Cases"),
            tooltip=["year:O", "surgery:N", alt.Tooltip("cases:Q", format=",.0f")],
        )
        .properties(height=max(280, 28 * heatmap_df["surgery"].nunique()))
    )
    st.altair_chart(chart, width="stretch")


# -----------------------------
# Geography charts and maps
# -----------------------------
def plot_county_ranking(df, top_n=15):
    if df.empty:
        _empty_warning("No county data available.")
        return

    county_df = _non_statewide(df)
    if county_df.empty:
        st.info("Select county-level regions to view county rankings.")
        return

    county_totals = (
        county_df.groupby("county", as_index=False)["cases"]
        .sum()
        .sort_values("cases", ascending=False)
        .head(top_n)
    )

    chart = (
        alt.Chart(county_totals)
        .mark_bar(cornerRadiusTopRight=5, cornerRadiusBottomRight=5)
        .encode(
            x=alt.X("cases:Q", title="Cases"),
            y=alt.Y("county:N", sort="-x", title="County"),
            color=alt.Color("cases:Q", scale=alt.Scale(scheme="tealblues"), legend=None),
            tooltip=["county:N", alt.Tooltip("cases:Q", format=",.0f")],
        )
        .properties(title="County ranking", height=420)
    )
    st.altair_chart(chart, width="stretch")


def plot_hospital_bubble_map(df):
    if "longitude" not in df.columns or "latitude" not in df.columns:
        _empty_warning("Location columns are missing from this dataset.")
        return

    map_df = df[
        (df["county"].str.lower() != "california (statewide)")
        & (df["hospital"].str.lower() != "statewide")
        & df["longitude"].notna()
        & df["latitude"].notna()
    ].copy()

    if map_df.empty:
        _empty_warning("Location data is not available for the current selection.")
        return

    map_df = (
        map_df.groupby(["hospital", "county", "longitude", "latitude"], as_index=False)["cases"]
        .sum()
        .sort_values("cases", ascending=False)
    )
    max_cases = max(map_df["cases"].max(), 1)
    map_df["radius"] = 1200 + (map_df["cases"] / max_cases) * 18000

    st.pydeck_chart(
        pdk.Deck(
            map_style=MAP_STYLE,
            initial_view_state=pdk.ViewState(
                latitude=36.7783,
                longitude=-119.4179,
                zoom=5.5,
                pitch=0,
            ),
            layers=[
                pdk.Layer(
                    "ScatterplotLayer",
                    data=map_df,
                    get_position="[longitude, latitude]",
                    get_radius="radius",
                    get_fill_color=[194, 65, 12, 155],
                    get_line_color=[124, 45, 18, 220],
                    line_width_min_pixels=1,
                    pickable=True,
                )
            ],
            tooltip={"text": "Hospital: {hospital}\nCounty: {county}\nCases: {cases}"},
        ),
        width="stretch",
    )


def plot_county_choropleth(df, geojson_path="data/ca_counties.geojson"):
    df = df.copy()
    if df.empty:
        _empty_warning("No data available for county-level map.")
        return

    county_df = _non_statewide(df)
    if county_df.empty:
        st.info("Select county-level regions to view the choropleth map.")
        return

    county_data = county_df.groupby("county", as_index=False)["cases"].sum()
    county_data["name"] = county_data["county"].str.lower()

    try:
        with open(geojson_path, "r", encoding="utf-8") as f:
            geojson = json.load(f)
    except FileNotFoundError:
        st.error("GeoJSON file not found.")
        return

    cases_by_county = dict(zip(county_data["name"], county_data["cases"]))
    max_cases = max(cases_by_county.values()) if cases_by_county else 1

    for feature in geojson["features"]:
        name = feature["properties"]["name"].lower()
        cases = int(cases_by_county.get(name, 0))
        intensity = int(60 + 180 * (cases / max_cases)) if max_cases else 60
        feature["properties"]["name"] = feature["properties"]["name"].title()
        feature["properties"]["cases"] = cases
        feature["properties"]["fill_color"] = [255, 245 - min(intensity, 180), 180 - min(intensity // 2, 120), 170]

    st.pydeck_chart(
        pdk.Deck(
            map_style=MAP_STYLE,
            initial_view_state=pdk.ViewState(latitude=36.5, longitude=-119.5, zoom=5.5),
            layers=[
                pdk.Layer(
                    "GeoJsonLayer",
                    data=geojson,
                    pickable=True,
                    stroked=True,
                    filled=True,
                    get_fill_color="properties.fill_color",
                    get_line_color=[75, 85, 99, 180],
                    get_line_width=1,
                )
            ],
            tooltip={"text": "{name}\nCases: {cases}"},
        ),
        width="stretch",
    )


# -----------------------------
# Hospital charts
# -----------------------------
def plot_hospital_leaderboard(df, top_n=20):
    if df.empty:
        _empty_warning("No hospital data available.")
        return

    hospital_df = df[df["hospital"].str.lower() != "statewide"].copy()
    if hospital_df.empty:
        st.info("Select county-level records to view hospital rankings.")
        return

    hospital_totals = (
        hospital_df.groupby(["hospital", "county"], as_index=False)["cases"]
        .sum()
        .sort_values("cases", ascending=False)
        .head(top_n)
    )

    chart = (
        alt.Chart(hospital_totals)
        .mark_bar(cornerRadiusTopRight=5, cornerRadiusBottomRight=5)
        .encode(
            x=alt.X("cases:Q", title="Cases"),
            y=alt.Y("hospital:N", sort="-x", title="Hospital"),
            color=alt.Color("county:N", title="County"),
            tooltip=["hospital:N", "county:N", alt.Tooltip("cases:Q", format=",.0f")],
        )
        .properties(title="Top hospitals by selected volume", height=max(420, top_n * 24))
    )
    st.altair_chart(chart, width="stretch")
