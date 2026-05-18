## Surgical Scope: Cancer Procedure Trends in California

[![Streamlit App](https://img.shields.io/badge/launch-app-brightgreen)](https://surgical-scope.streamlit.app)

Surgical Scope is a Streamlit analytics dashboard for exploring cancer surgery volumes across California hospitals from 2013 to 2022. The app combines filterable metrics, narrative insights, procedure trend analysis, hospital rankings, and geographic maps to make statewide and regional procedure patterns easier to interpret.

## Launch the App

Access the deployed version here: [surgical-scope.streamlit.app](https://surgical-scope.streamlit.app)

> **Note:** The live version of this app is optimized for performance using a streamlined dataset. For full functionality and complete data access, clone the repository and run the app locally using the instructions below.

## Key Features

- **Executive Summary:** KPI cards and auto-generated plain-language insights for the active filter scope.
- **Dynamic Filtering:** Sidebar controls for year range, procedure presets, surgery types, and regions.
- **Trend Analysis:** Procedure-level line charts and year-over-year percentage change.
- **Procedure Mix:** Ranking bars, stacked share-over-time charts, heatmaps, and distribution plots.
- **Geographic View:** County rankings, county choropleth map, and hospital bubble map.
- **Hospital Leaderboard:** Top hospitals by selected volume with an inspectable record table.
- **CSV Download:** Export the filtered dataset for offline analysis.
- **Deployment Hygiene:** Explicit runtime and dependency guidance for reproducible deployment.

All visualizations are designed for accessibility, interpretability, and ethical presentation of public healthcare data.

## Local Setup

1. **Clone the repository:**

    ```bash
    git clone https://github.com/your-username/cancer-deploy.git
    cd cancer-deploy
    ```

2. **Create and activate a virtual environment:**

    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows use: venv\Scripts\activate
    ```

3. **Install required dependencies:**

    ```bash
    pip install -r requirements.txt
    ```

4. **Run the app:**

    ```bash
    streamlit run cancer_app.py
    ```

Once launched, the app will open automatically in your browser at `http://localhost:8501`.

## App Usage

The app is organized into six tabs:

### Executive Summary
- Review total volume, average annual volume, peak year, procedure concentration, and hospital/region coverage.
- Read auto-generated insights that summarize the current filter selection.
- Preview the filtered dataset.

### Trends
- Compare selected surgery types over time.
- Toggle an aggregate filtered-total line.
- Review year-over-year percentage changes.

### Procedure Mix
- Rank procedures by total selected volume.
- View procedure share over time.
- Compare procedure/year intensity in a heatmap.
- Explore KDE distributions for the most or least common procedures.

### Geography
- Rank counties by selected case volume.
- Display county-level volume on a choropleth map.
- Display hospitals on a bubble map when latitude/longitude data is available.

### Hospitals
- Identify top hospitals by selected case volume.
- Inspect hospital-level records after filtering.

### Export & Notes
- Download the active filtered dataset as a CSV file.
- Review methodology and interpretation notes, including the 2015 ICD coding transition caveat.

## Repository Structure

```text
cancer-deploy/
├── cancer_app.py            # Main Streamlit app script
├── data/
│   ├── surgeries.csv        # Cleaned cancer surgeries dataset
│   └── ca_counties.geojson  # California county boundaries for mapping
├── utils/
│   ├── __init__.py
│   ├── load.py              # Data loading, normalization, and validation
│   ├── filters.py           # Sidebar controls
│   ├── prep.py              # Data preparation helpers
│   └── viz.py               # Visualization and mapping functions
├── requirements.txt         # Python dependencies
├── runtime.txt              # Deployment Python runtime
└── README.md
```

## Deployment Notes

- The app is configured for Python 3.11 via `runtime.txt`.
- Add `MAPBOX_API_KEY` to Streamlit secrets if you want Mapbox-backed map styles.
- Without a Mapbox key, PyDeck will use its available default basemap behavior.
- Keep `data/surgeries.csv` in the expected schema or update `utils/load.py` if the source dataset changes.

## Data Notes

This dataset comes from California's HCAI open data portal and includes 11 surgery types from 2013–2022. Use caution when comparing 2015 with adjacent years because ICD coding changes may affect comparability. Statewide records are best for aggregate trends, while county and hospital records are best for local comparisons.
