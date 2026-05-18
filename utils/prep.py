def get_common_surgeries(df, top_n=3):
    """Return the most and least common surgeries based on total volume."""
    totals = df.groupby("surgery")["cases"].sum()
    most_common = totals.nlargest(top_n).index.tolist()
    least_common = totals.nsmallest(top_n).index.tolist()
    return most_common, least_common


def is_plot_ready(series, min_points=3, require_variance=True):
    """
    Determine whether a series is suitable for plotting.

    Args:
        series: Values to evaluate.
        min_points: Minimum number of observations required.
        require_variance: When True, flat-value groups are excluded.
    """
    if len(series) < min_points:
        return False
    if require_variance and series.nunique() == 1:
        return False
    return True


def summarize_yearly_change(df):
    """Return yearly totals with absolute and percent changes."""
    yearly = df.groupby("year", as_index=False)["cases"].sum().sort_values("year")
    yearly["case_change"] = yearly["cases"].diff()
    yearly["pct_change"] = yearly["cases"].pct_change() * 100
    return yearly
