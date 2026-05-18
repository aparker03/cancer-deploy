import streamlit as st


def _default_surgeries(df, limit=6):
    """Choose high-volume surgeries as a useful default view."""
    if df.empty:
        return []
    return (
        df.groupby("surgery")["cases"]
        .sum()
        .sort_values(ascending=False)
        .head(limit)
        .index.tolist()
    )


def get_filter_controls(df):
    """Render dashboard filters and return the selected values."""
    st.sidebar.markdown("## 🎛️ Dashboard Controls")
    st.sidebar.caption("Refine the dashboard by year, procedure, and geography.")

    all_years = sorted(df["year"].dropna().unique().tolist())
    all_surgeries = sorted(df["surgery"].dropna().unique().tolist())

    all_regions = sorted(df["county"].dropna().unique().tolist())
    if "California (Statewide)" in all_regions:
        all_regions.remove("California (Statewide)")
        all_regions = ["California (Statewide)"] + all_regions

    year_min, year_max = min(all_years), max(all_years)
    selected_year_range = st.sidebar.slider(
        "Year range",
        min_value=year_min,
        max_value=year_max,
        value=(year_min, year_max),
        help="Choose the inclusive year range to analyze.",
    )
    selected_years = [
        year for year in all_years if selected_year_range[0] <= year <= selected_year_range[1]
    ]

    surgery_mode = st.sidebar.radio(
        "Procedure preset",
        options=["Top procedures", "All procedures", "Custom"],
        horizontal=False,
    )
    if surgery_mode == "All procedures":
        default_surgeries = all_surgeries
    elif surgery_mode == "Custom":
        default_surgeries = _default_surgeries(df, limit=4)
    else:
        default_surgeries = _default_surgeries(df, limit=6)

    selected_surgeries = st.sidebar.multiselect(
        "Surgery type(s)",
        options=all_surgeries,
        default=default_surgeries,
        help="Select one or more cancer surgery categories.",
    )

    region_mode = st.sidebar.radio(
        "Region preset",
        options=["Los Angeles", "Statewide", "All regions", "Custom"],
        horizontal=False,
    )
    if region_mode == "All regions":
        default_regions = all_regions
    elif region_mode == "Statewide":
        default_regions = ["California (Statewide)"] if "California (Statewide)" in all_regions else all_regions[:1]
    elif region_mode == "Custom":
        default_regions = ["Los Angeles"] if "Los Angeles" in all_regions else all_regions[:1]
    else:
        default_regions = ["Los Angeles"] if "Los Angeles" in all_regions else all_regions[:1]

    selected_regions = st.sidebar.multiselect(
        "Region(s)",
        options=all_regions,
        default=default_regions,
        help="Includes counties and California-wide aggregate records.",
    )

    st.sidebar.markdown("---")
    st.sidebar.caption(
        f"Selected {len(selected_years)} year(s), {len(selected_surgeries)} procedure(s), "
        f"and {len(selected_regions)} region(s)."
    )

    return {
        "years": selected_years,
        "surgeries": selected_surgeries,
        "regions": selected_regions,
    }
