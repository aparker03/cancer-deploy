from pathlib import Path

import pandas as pd
import streamlit as st

DATA_PATH = Path("data/surgeries.csv")
REQUIRED_COLUMNS = {"year", "county", "hospital", "surgery", "cases"}


@st.cache_data
def load_cancer_data():
    """Load, validate, and normalize the cancer surgeries dataset."""
    if not DATA_PATH.exists():
        st.error(f"Dataset not found at {DATA_PATH}.")
        st.stop()

    df = pd.read_csv(DATA_PATH, encoding="latin1")

    df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")
    df.rename(columns={"#_of_cases": "cases"}, inplace=True)

    missing_columns = REQUIRED_COLUMNS.difference(df.columns)
    if missing_columns:
        st.error(
            "The surgeries dataset is missing required columns: "
            + ", ".join(sorted(missing_columns))
        )
        st.stop()

    df = df.dropna(subset=["surgery", "year", "cases"]).copy()
    df["cases"] = pd.to_numeric(df["cases"], errors="coerce")
    df["year"] = pd.to_numeric(df["year"], errors="coerce")
    df = df.dropna(subset=["cases", "year"])

    df["cases"] = df["cases"].astype(int)
    df["year"] = df["year"].astype(int)

    df["surgery"] = df["surgery"].astype(str).str.strip().str.title()
    df["hospital"] = df["hospital"].fillna("Unknown").astype(str).str.strip().str.title()
    df["county"] = (
        df["county"]
        .fillna("California (Statewide)")
        .replace({"Statewide": "California (Statewide)"})
        .astype(str)
        .str.strip()
        .str.title()
        .replace({"California (Statewide)": "California (Statewide)"})
    )

    for column in ["longitude", "latitude"]:
        if column in df.columns:
            df[column] = pd.to_numeric(df[column], errors="coerce")

    return df
