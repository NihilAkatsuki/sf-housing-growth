# Housing Growth, Neighborhood Inequality, and Zoning Capacity in San Francisco - Midterm

**Team Members:** Tanushri Pinjala, Luoqi Wang, Colton Gao

**Group Number:** 24

## Project Structure

- `data/raw/` — Original, unmodified datasets used in the analysis.
- `data/processed/` — Cleaned, filtered, joined, and tract-level datasets generated during analysis.
- `analysis/` — Reusable Python files containing:
  - `data_processing.py` — Data cleaning and processing functions.
  - `visualize.py` — Functions for generating maps, charts, and other visualizations.
  - `comparisons.py` — Functions for summarizing and comparing housing production across income and renter-share groups.
- `notebooks/` — Contains `SF_Housing_Analysis_TrackB.ipynb`, the main notebook that runs the analysis.
- `visualizations/` — Generated figures and maps referenced in the Midterm PDF.
- `Group_24_midterm.pdf` — Written report for the midterm.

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

Open Jupyter Notebook from the project's  `notebooks/` directory:

```bash
cd notebooks
jupyter notebook
```
Open `SF_Housing_Analysis_TrackB.ipynb` and select Kernel → Restart & Run All.

The first notebook cell uses `%cd ..` to switch to the repository root, allowing all relative paths to `data/` and imports from `analysis/` to work correctly.
The notebook imports and calls functions from the Python modules in `analysis/` to perform the full analysis.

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

- `annual_normalized_net_units_by_income.png`
- `annual_normalized_net_units_by_renter_share.png`
- `area_normalized_housing_change.png`
- `historical_net_additions_map.png`
- `historical_normalized_net_additions_map.png`
- `housing_additions_by_acs_groups.png`
- `housing_density_2010_2020.png`
- `net_housing_additions_distribution.png`
- `normalized_housing_additions_by_acs_groups.png`
- `population_normalized_housing_2010_2020.png`
- `population_normalized_housing_change.png`
- `top_10_net_housing_additions_tracts.png`
