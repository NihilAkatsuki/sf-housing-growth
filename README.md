# Housing Growth, Neighborhood Inequality, and Zoning Capacity in San Francisco

**Team Members:** Tanushri Pinjala, Luoqi Wang, Colton Gao

**Group Number:** 24

**Track:** B — GitHub Pages Website

**Project Website:** [Housing Growth, Neighborhood Inequality, and Zoning Capacity in San Francisco](https://nihilakatsuki.github.io/sf-housing-growth/)

## Project Structure

- `data/raw/` — Original, unmodified datasets used in the analysis.
- `data/processed/` — Cleaned, filtered, joined, and tract-level datasets generated during analysis.
- `analysis/` — Reusable Python files containing:
  - `data_processing.py` — Data cleaning and processing functions.
  - `visualize.py` — Functions for generating maps, charts, and other visualizations.
  - `comparisons.py` — Functions for summarizing and comparing housing production across income and renter-share groups.
- `main.ipynb` — The main notebook in the project root that runs the complete analysis from data cleaning to visualization.
- `visualizations/` — Generated figures and interactive HTML maps embedded in the final project website.
- `index.html` — The main GitHub Pages report containing our research questions, methods, results, and conclusions.
- `style.css` — Styling and layout for the project website.

## Setup

### 1. Clone the repository

Clone the repository and navigate to its root directory:

```bash
git clone https://github.com/NihilAkatsuki/sf-housing-growth.git
cd sf-housing-growth
```

### 2. Install dependencies

Install the required Python dependencies:

```bash
pip install -r requirements.txt
```

### 3. Download the raw datasets
Download the raw datasets using the link below. These datasets are in `data/raw/`.

[Download Raw Data (ZIP)](https://pub-7accb6becb5d446e8d98976537649e3e.r2.dev/group_24_data.zip)

## Running the Analysis

### 1. Run the analysis notebook

From the project root directory, launch Jupyter Notebook:

```bash
jupyter notebook main.ipynb
```

Select Kernel → Restart & Run All to execute the entire analysis.

The notebook uses relative file paths to access `data/` and imports reusable functions from `analysis/`. It performs data cleaning, spatial joins, statistical comparisons, and visualization generation.

### 2. View the outputs

The processed datasets are available in `data/processed/`, and the generated figures are saved in `visualizations/`.

## Outputs

### Processed datasets

- `acs_income_clean.csv`
- `acs_tenure_clean.csv`
- `cartographic_tracts_2010_clean.gpkg`
- `cartographic_tracts_2020_clean.gpkg`
- `dbi_coordinates_clean.csv`
- `family_zoning_plan_parcels_clean.gpkg`
- `housing_production_filtered.csv`
- `housing_production_located_recovered.csv`
- `landuse_2004_clean.csv`
- `landuse_2023_clean.csv`
- `sf_land_use_clean.csv`
- `tract_relationships_sf_clean.csv`
- `tracts_2010.csv`
- `tracts_2020.csv`

### Generated visualizations

- `fzp_coverage_by_history.png`
- `fzp_height_gain_by_history.png`
- `fzp_parcel_3d_map.html`
- `historical_normalized_net_additions_map.png`
- `landuse_composition.png`
- `net_housing_additions_by_acs_groups.png`
- `population_normalized_housing_change.png`
- `san_francisco_housing_2010_2020_lonboard.html`
