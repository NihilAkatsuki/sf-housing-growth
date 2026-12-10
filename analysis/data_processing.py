"""Cleaning and matching functions for the original production, Census and RQ4 workflows."""

from pathlib import Path
import pandas as pd
import geopandas as gpd
import numpy as np
from shapely.validation import make_valid

# NAD83 / California Albers. Coordinates are in meters.
ANALYSIS_CRS = 3310

# Step 1–6: Original housing production and ACS 2020–2024

def clean_housing_data(housing):
    """Keep nonzero net housing changes completed from 2005 through 2025."""
    housing = housing.copy()

    housing["First Completion Date"] = pd.to_datetime(housing["First Completion Date"], errors="coerce")
    housing["Net Units Completed"] = pd.to_numeric(housing["Net Units Completed"], errors="coerce")
    dates = housing["First Completion Date"]
    units = housing["Net Units Completed"]
    in_period = (dates >= "2005-01-01") & (dates < "2026-01-01")
    valid_units = units.notna() & (units != 0)
    return housing.loc[in_period & valid_units].copy()


def clean_land_use(land):
    """Step 1b: Keep the original missing-value and parcel-conflict rules."""
    land["missing_parcel_id"] = land["mapblklot"].isna()
    land["missing_residential_units"] = land["residential_units"].isna()
    land = land.loc[~land["missing_parcel_id"]].copy()
    land["residential_units"] = land["residential_units"].fillna("0")
    
    clean_unit_values = []
    
    for value in land["residential_units"]:
        clean_unit_values.append(int(value.replace(",", "")))
    land["residential_units"] = clean_unit_values

    AUDIT_RETAIN = {
        "1761053": 2, "3180214": 71, "6310010": 69, "6310011": 108,
        "6311014": 4, "6311016": 170, "6311026": 4, "7138055": 1,
        "4285B003": 1, "4285B004": 157
    }
    for parcel_id, retained_units in AUDIT_RETAIN.items():
        remove = (land["mapblklot"] == parcel_id) & (land["residential_units"] != retained_units)
        land = land.loc[~remove].copy()
        
    land = land.drop_duplicates(subset="mapblklot", keep="first")
    land = land[["mapblklot", "centroid_latitude", "centroid_longitude", "residential_units","geography_type", "missing_parcel_id", "missing_residential_units"]]
    return land


def clean_dbi_coordinates(dbi_records):
    """Step 2c: Keep primary located records and remove duplicate or ambiguous points."""
    rows = []
    
    for record in dbi_records:
        if record.get("primary_address_flag") == "Y" and record.get("location") is not None:
            coordinates = record["location"].get("coordinates")
            if coordinates is not None and len(coordinates) >= 2:
                rows.append([
                    str(record["permit_number"]),  # Building Permit Application number (BPA)
                    coordinates[1],               # Latitude (second value)
                    coordinates[0]                # Longitude (first value)
                ])

    dbi = pd.DataFrame(rows, columns=["BPA", "dbi_latitude", "dbi_longitude"])
    dbi = dbi.drop_duplicates()
    dbi = dbi.drop_duplicates(subset="BPA", keep=False)
    print("Unique DBI permit coordinates:", len(dbi))
    return dbi


def select_sf_tracts(table):
    """Shared ACS cleaning: select SF tracts, extract GEOID, and deduplicate."""
    table = table.loc[table["GEO_ID"].str.startswith("1400000US06075")].copy()
    table["GEOID"] = table["GEO_ID"].str[-11:]
    table = table.drop_duplicates(subset="GEOID")
    return table


def clean_tenure_data(tenure):
    """Step 6a: Clean ACS IDs and numeric counts and keep valid occupied/renter totals."""
    tenure = select_sf_tracts(tenure)
    tenure["total"] = pd.to_numeric(tenure["B25003_001E"], errors="coerce")
    tenure["renter"] = pd.to_numeric(tenure["B25003_003E"], errors="coerce")
    tenure = tenure.loc[(tenure["total"] > 0) & tenure["renter"].between(0, tenure["total"])].copy()
    return tenure


def clean_income_data(income):
    """Step 6b: Clean ACS IDs and income strings and retain usable estimates."""
    income = select_sf_tracts(income)
    estimates = income["B19013_001E"].str.replace(",", "", regex=False)
    estimates = estimates.str.replace("+", "", regex=False)
    income["median_income"] = pd.to_numeric(estimates, errors="coerce")
    income_clean = income.loc[income["median_income"].notna(), ["GEOID", "median_income"]].copy()
    print("Valid income tracts:", len(income_clean))
    return income_clean

# Census 2010 and 2020 counts and matching rules

def load_census_tracts(path):
    """Read the tract geometry and counts for one Census year."""
    tracts = gpd.read_file(path)
    tracts = tracts.rename(columns={
        "NAME": "tract_name",
        "POP100": "population",
        "HU100": "housing_units",
        "AREALAND": "land_area_m2",
    })
    counts = ["population", "housing_units", "land_area_m2"]
    tracts = tracts[["GEOID", "tract_name"] + counts + ["geometry"]]
    tracts["GEOID"] = tracts["GEOID"].astype(str)
    for column in counts:
        tracts[column] = pd.to_numeric(tracts[column], errors="coerce")

    if tracts["GEOID"].duplicated().any():
        raise ValueError("Duplicate Census tract GEOIDs.")
    if tracts[counts].isna().any().any():
        raise ValueError("Missing Census population, housing or land area.")
    if (tracts[counts] < 0).any().any():
        raise ValueError("Negative values in Census stock or area data.")
    tracts["land_area_km2"] = tracts["land_area_m2"] / 1000000
    return tracts.to_crs(epsg=4326)


def attach_display_geometry(tracts, path):
    # Use the same year's shoreline-clipped cartographic shapes for maps only.
    shapes = gpd.read_file(path)
    display_tracts = shapes[["GEOID", "geometry"]].to_crs(epsg=4326)
    return display_tracts.merge(tracts.drop(columns="geometry"), on="GEOID", how="left", validate="one_to_one")


def load_tract_relationships(path):
    # Official Census 2010–2020 tract relationship file (California).
    relationships = pd.read_csv(path, sep="|", dtype={"GEOID_TRACT_10": str, "GEOID_TRACT_20": str})
    relationships = relationships.rename(columns={"GEOID_TRACT_10": "GEOID_2010", "GEOID_TRACT_20": "GEOID_2020"})
    sf_2010 = relationships["GEOID_2010"].str.startswith("06075", na=False)
    sf_2020 = relationships["GEOID_2020"].str.startswith("06075", na=False)
    land_overlap = relationships["AREALAND_PART"] > 0
    relationships = relationships[sf_2010 & sf_2020 & land_overlap].copy()
    return relationships[["GEOID_2010", "GEOID_2020", "AREALAND_TRACT_10", "AREALAND_TRACT_20", "AREALAND_PART"]]


def match_comparable_tracts(relationships, min_overlap=0.99):
    # Keep an entire 2020 tract if at least 99% of its land is inside a 2010 tract.
    # This allows a 2010 tract to have multiple complete successors in 2020.
    relationships = relationships.copy()
    relationships["share_2020"] = relationships["AREALAND_PART"] / relationships["AREALAND_TRACT_20"]
    matches = relationships[relationships["share_2020"] >= min_overlap].copy()

    # Check how much of each 2010 tract is covered by its candidate successors.
    coverage = matches.groupby("GEOID_2010", as_index=False).agg(
        overlap_land_m2=("AREALAND_PART", "sum"),
        old_land_m2=("AREALAND_TRACT_10", "first"))
    coverage["share_2010"] = coverage["overlap_land_m2"] / coverage["old_land_m2"]
    coverage = coverage[coverage["share_2010"] >= min_overlap]
    matches = matches.merge(coverage[["GEOID_2010", "share_2010"]], on="GEOID_2010", how="inner")

    # No 2020 tract may contribute its counts to more than one 2010 area.
    if matches["GEOID_2020"].duplicated().any():
        raise ValueError("Ambiguous tract relationship.")
    return matches[["GEOID_2010", "GEOID_2020", "share_2010", "share_2020"]]


def build_growth_table(tracts_2010, tracts_2020, matches):
    # Sum whole successor tracts. Do not allocate or interpolate counts by area.
    before = tracts_2010.rename(columns={"GEOID": "GEOID_2010", "housing_units": "housing_2010",
                                         "population": "population_2010", "land_area_km2": "land_area_2010_km2"})
    after = tracts_2020[["GEOID", "housing_units", "population"]].rename(columns={"GEOID": "GEOID_2020",
                                                                        "housing_units": "housing_2020", "population": "population_2020"})
    after = matches.merge(after, on="GEOID_2020", how="left", validate="one_to_one")
    if after[["housing_2020", "population_2020"]].isna().any().any():
        raise ValueError("A matched 2020 tract is missing from the Census counts.")
    after = after.groupby("GEOID_2010", as_index=False).agg(
        housing_2020=("housing_2020", "sum"),
        population_2020=("population_2020", "sum"),
        tracts_2020=("GEOID_2020", "size"),
        share_2010=("share_2010", "first"),
        min_share_2020=("share_2020", "min"))
    master = before.merge(after, on="GEOID_2010", how="inner", validate="one_to_one")
    if len(master) != len(after):
        raise ValueError("A matched 2010 tract is missing from the Census counts.")
    return master[["GEOID_2010", "tract_name", "housing_2010", "housing_2020", "population_2010", "population_2020",
                   "land_area_2010_km2",
                   "tracts_2020", "share_2010", "min_share_2020", "geometry"]]

# RQ4: Land-use categories (not the legacy land-use centroid cleaner)

CATEGORY_MAP = {
    "RESIDENT": "Residential", "MIXRES": "Mixed Residential",
    "MIXED": "Mixed Nonresidential", "MIPS": "Nonresidential",
    "RETAIL/ENT": "Nonresidential", "PDR": "Nonresidential",
    "CIE": "Nonresidential", "MED": "Nonresidential",
    "VISITOR": "Nonresidential", "VACANT": "Vacant",
    "OPENSPACE": "Open Space", "ROW": "Right-of-Way",
    "UNKNOWN": "Unknown",
}
EXCLUDED = {"Unknown", "Unmatched"}

def clean_landuse(raw, year, parcel_col, use_col):
    """One land-use category per parcel; reject conflicting duplicate classifications."""
    df = raw[[parcel_col, use_col]].rename(
        columns={parcel_col: "mapblklot", use_col: "landuse"}
    ).copy()
    df["mapblklot"] = df["mapblklot"].astype("string").str.strip()
    df["landuse"] = df["landuse"].astype("string").str.strip().str.upper()
    df["mapblklot"] = df["mapblklot"].replace("", pd.NA)
    df["landuse"] = df["landuse"].replace({"": pd.NA, "NONE": pd.NA})
    df = df.dropna(subset=["mapblklot"])

    conflicts = df.groupby("mapblklot")["landuse"].nunique(dropna=False)
    if (conflicts > 1).any():
        raise ValueError(f"{year}: {(conflicts > 1).sum()} parcels have conflicting uses")

    df = df.drop_duplicates("mapblklot").copy()
    df["landuse"] = df["landuse"].fillna("UNKNOWN")
    unexpected = set(df["landuse"]) - set(CATEGORY_MAP)
    if unexpected:
        raise ValueError(f"{year}: unexpected LANDUSE codes: {unexpected}")
    df["category"] = df["landuse"].map(CATEGORY_MAP)
    df["year"] = year
    return df[["year", "mapblklot", "landuse", "category"]].reset_index(drop=True)


def prepare_polygons(raw, parcel_col, use_col):
    """Normalize geometry categories, keep duplicated geometries, repair if invalid."""
    polygons = raw[[parcel_col, use_col, "geometry"]].rename(
        columns={parcel_col: "mapblklot", use_col: "landuse"}
    ).copy()
    polygons["category"] = (
        polygons["landuse"].astype("string").str.strip().str.upper()
        .map(CATEGORY_MAP).fillna("Unknown")
    )
    # Check empty geometries before missing values to avoid GeoPandas warnings.
    polygons = polygons.loc[~polygons.geometry.is_empty].copy()
    polygons = polygons.loc[polygons.geometry.notna()].copy()
    bad = ~polygons.geometry.is_valid
    if bad.any():
        polygons.loc[bad, "geometry"] = polygons.loc[bad, "geometry"].apply(make_valid)
    if not polygons.geometry.is_valid.all():
        raise ValueError("Polygon geometry repair failed")
    return polygons[["mapblklot", "category", "geometry"]]


def match_housing(housing, land, polygons, year):
    """Parcel-ID match first; spatial fallback for unmatched records only."""
    result = housing.merge(
        land[["mapblklot", "category"]], left_on="BlockLot", right_on="mapblklot",
        how="left", validate="many_to_one", indicator=True,
    )
    exact = result["_merge"].eq("both")
    cat_col = f"landuse_{year}_category"
    method_col = f"landuse_{year}_match_method"
    result[cat_col] = result["category"].fillna("Unmatched")
    result[method_col] = "unmatched"
    result.loc[exact, method_col] = "parcel_id"

    can_locate = (
        ~exact & result["latitude"].between(-90, 90)
        & result["longitude"].between(-180, 180)
    )
    candidates = result.loc[can_locate]
    if not candidates.empty:
        points = gpd.points_from_xy(candidates["longitude"], candidates["latitude"])
        pts = gpd.GeoDataFrame(
            candidates[["housing_row_id"]].copy(),
            geometry=points,
            crs="EPSG:4326",
        )
        pts = pts.to_crs(epsg=ANALYSIS_CRS)
        projected_polygons = polygons.to_crs(epsg=ANALYSIS_CRS)
        hits = gpd.sjoin(pts, projected_polygons, how="inner", predicate="within")
        if not hits.empty:
            stats = hits.groupby("housing_row_id")["category"].agg(["size", "nunique"])
            # 2004 has multiple polygons per parcel; accept only if categories agree.
            if year == 2004:
                accepted = stats["nunique"] == 1
            else:
                accepted = stats["size"] == 1
            accepted_ids = stats.index[accepted]
            chosen = hits.loc[hits["housing_row_id"].isin(accepted_ids)]
            chosen = chosen.drop_duplicates("housing_row_id").set_index("housing_row_id")
            spatial = result["housing_row_id"].isin(accepted_ids)
            ambiguous = result["housing_row_id"].isin(stats.index[~accepted])
            result.loc[spatial, cat_col] = result.loc[spatial, "housing_row_id"].map(chosen["category"])
            result.loc[spatial, method_col] = "spatial"
            result.loc[ambiguous, method_col] = "ambiguous_spatial"

    assert len(result) == len(housing)
    assert result["Net Units Completed"].sum() == housing["Net Units Completed"].sum()
    return result.drop(columns=["mapblklot", "category", "_merge"])


def load_landuse_inputs(raw, housing_path):
    raw = Path(raw)
    housing_path = Path(housing_path)
    required = [raw / f"planning_landuse.{ext}" for ext in ("shp", "shx", "dbf", "prj")]
    required += [raw / "land_use_2023.csv", housing_path]
    missing = [str(path) for path in required if not path.is_file()]
    if missing:
        raise FileNotFoundError("Missing RQ4 inputs: " + ", ".join(missing))
    old = gpd.read_file(raw / "planning_landuse.shp")
    new = pd.read_csv(
        raw / "land_use_2023.csv",
        usecols=["mapblklot", "landuse", "the_geom"],
        dtype={"mapblklot": "string"},
        low_memory=False,
    )
    land04 = clean_landuse(old, 2004, "MAPBLKLOT", "LANDUSE")
    land23 = clean_landuse(new, 2023, "mapblklot", "landuse")
    old_poly = prepare_polygons(old, "MAPBLKLOT", "LANDUSE")
    geometry = gpd.GeoSeries.from_wkt(new["the_geom"], crs="EPSG:4326")
    new_poly = gpd.GeoDataFrame(new[["mapblklot", "landuse"]].copy(), geometry=geometry)
    new_poly = prepare_polygons(new_poly, "mapblklot", "landuse")
    housing = pd.read_csv(housing_path, dtype={"BPA": "string", "BlockLot": "string"}, low_memory=False).reset_index(drop=True)
    housing["BlockLot"] = housing["BlockLot"].str.strip()
    for col in ("latitude", "longitude", "Net Units Completed"):
        housing[col] = pd.to_numeric(housing[col], errors="coerce")
    if not np.isfinite(housing["Net Units Completed"]).all():
        raise ValueError("Missing or non-finite net housing units")
    dates = pd.to_datetime(housing["First Completion Date"].astype("string").str.strip(), format="mixed", errors="coerce")
    valid = dates.notna() & dates.dt.year.between(2005, 2025)
    excluded_records = (~valid).sum()
    excluded_units = housing.loc[~valid, "Net Units Completed"].sum()
    print(f"Excluded {excluded_records:,} records outside 2005–2025 ({excluded_units:,.0f} net units).")
    housing = housing.loc[valid].reset_index(drop=True)
    housing["housing_row_id"] = np.arange(len(housing))
    return housing, land04, land23, old_poly, new_poly


def prepare_family_zoning_plan(fzp):
    """Prepare parcel-level mapped height changes; keep split/complex codes separate."""
    fzp = fzp.copy().to_crs(4326)

    # Old codes such as 40-X contain a single mapped height in feet.
    old = fzp["height_district_superseded"].str.extract(r"^(\d+)-[A-Z](?:-\d+)?$")[0]
    fzp["height_before_ft"] = pd.to_numeric(old, errors="coerce")

    # SF Planning Bulletin 11: 50//85-R-4 means 50 ft base and 85 ft HC-SF height.
    heights = fzp["height_district_approved"].str.extract(r"^(\d+)//(\d+)-R-4$")
    fzp["base_height_after_ft"] = pd.to_numeric(heights[0], errors="coerce")
    fzp["comparison_height_after_ft"] = pd.to_numeric(heights[1], errors="coerce")

    # A literal "No change" retains the old mapped height, not a new HC-SF entitlement.
    unchanged = fzp["height_district_approved"] == "No change"
    fzp.loc[unchanged, "base_height_after_ft"] = fzp.loc[unchanged, "height_before_ft"]
    fzp.loc[unchanged, "comparison_height_after_ft"] = fzp.loc[unchanged, "height_before_ft"]

    # Do not reduce split, podium/tower, or otherwise complex codes to one height.
    valid = (fzp["height_district_split_info"].isna()
             & fzp["height_before_ft"].notna()
             & fzp["comparison_height_after_ft"].notna())
    fzp["height_change_ft"] = np.nan
    fzp.loc[valid, "height_change_ft"] = (fzp.loc[valid, "comparison_height_after_ft"]
                                          - fzp.loc[valid, "height_before_ft"])

    groups = []
    for change in fzp["height_change_ft"]:
        if pd.isna(change):
            groups.append("Split / complex")
        elif change < 0:
            groups.append("Decrease")
        elif change == 0:
            groups.append("0 ft")
        elif change <= 20:
            groups.append("+1-20 ft")
        elif change <= 45:
            groups.append("+21-45 ft")
        elif change <= 100:
            groups.append("+46-100 ft")
        else:
            groups.append(">+100 ft")
    fzp["height_change_group"] = groups
    return fzp


def assign_fzp_tracts(fzp, tracts):
    # Create one inside point per parcel in California Albers before matching.
    points = fzp[["mapblklot", "geometry"]].to_crs(epsg=ANALYSIS_CRS)
    points["geometry"] = points.geometry.representative_point()
    boundaries = tracts[["GEOID", "geometry"]].to_crs(epsg=ANALYSIS_CRS)
    joined = gpd.sjoin(points, boundaries, how="left", predicate="within")
    if joined["mapblklot"].duplicated().any():
        raise ValueError("A parcel point matched multiple tracts.")
    return fzp.merge(joined[["mapblklot", "GEOID"]], on="mapblklot", how="left", validate="one_to_one")


def summarize_fzp_tracts(fzp, production_normalized):
    # Count every assigned parcel, but exclude complex codes from the height denominator.
    parcels = fzp.copy()
    parcels["comparable"] = parcels["height_change_ft"].notna()
    parcels["increased"] = parcels["height_change_ft"] > 0
    summary = parcels.groupby("GEOID", as_index=False).agg(
        fzp_parcels=("mapblklot", "size"),
        comparable_parcels=("comparable", "sum"),
        increased_parcels=("increased", "sum"),
        mean_height_change_ft=("height_change_ft", "mean"))

    # Reuse the official area and normalized production from Step 5.
    columns = [
        "GEOID", "tract_name", "net_units_added_2005_2025", "geometry",
        "land_area_km2", "net_additions_per_km2",
    ]
    tracts = production_normalized[columns].rename(
        columns={"net_additions_per_km2": "net_units_per_km2"}
    )
    tracts = tracts.merge(summary, on="GEOID", how="left", validate="one_to_one")
    counts = ["fzp_parcels", "comparable_parcels", "increased_parcels"]
    tracts[counts] = tracts[counts].fillna(0).astype(int)
    tracts["complex_parcels"] = tracts["fzp_parcels"] - tracts["comparable_parcels"]
    tracts["share_increased_pct"] = np.nan
    valid = tracts["comparable_parcels"] > 0
    tracts.loc[valid, "share_increased_pct"] = (tracts.loc[valid, "increased_parcels"] / tracts.loc[valid, "comparable_parcels"]) * 100
    return tracts


def intersect_fzp_parcels(fzp, tracts):
    """Intersect parcels and 2020 tracts in California Albers and measure area."""
    parcels = fzp.copy()
    valid = parcels["height_change_ft"].notna()
    parcels["base_change_ft"] = (parcels["base_height_after_ft"] - parcels["height_before_ft"]).where(valid)
    parcels["local_change_ft"] = parcels["height_change_ft"]
    parcels = parcels[["mapblklot", "base_change_ft", "local_change_ft", "geometry"]]
    parcels = parcels.to_crs(epsg=ANALYSIS_CRS)
    boundaries = tracts[["GEOID", "geometry"]].to_crs(epsg=ANALYSIS_CRS)
    parts = gpd.overlay(parcels, boundaries, how="intersection", keep_geom_type=True)
    # The projected area is in square meters.
    parts["area_km2"] = parts.geometry.area / 1000000
    return parts


def classify_historical_production(tracts):
    # Divide positive historical net additions per land km2 into three groups.
    tracts = tracts.copy()
    history = tracts["net_units_per_km2"]
    positive = history[history > 0]
    low_break = positive.quantile(1/3)
    high_break = positive.quantile(2/3)
    tracts["production_group"] = "No land"
    tracts.loc[history < 0, "production_group"] = "Net loss"
    tracts.loc[history == 0, "production_group"] = "Zero"
    tracts.loc[(history > 0) & (history <= low_break), "production_group"] = "Low"
    tracts.loc[(history > low_break) & (history <= high_break), "production_group"] = "Middle"
    tracts.loc[history > high_break, "production_group"] = "High"
    return tracts, low_break, high_break
