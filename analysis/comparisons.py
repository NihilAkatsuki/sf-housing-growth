"""Group comparisons, housing-stock growth, normalization and land-use comparisons."""

import numpy as np
import pandas as pd
from .data_processing import EXCLUDED

# Original production comparison

def summarize_group(master, group_column, dimension):
    """Apply the original aggregation to either income or renter-share groups."""
    summary = master.groupby(group_column, as_index=False).agg(
        tracts=("GEOID", "size"),
        production_records=("production_records", "sum"),
        net_units=("net_units_added_2005_2025", "sum")
    ).rename(columns={group_column: "group"})
    summary["dimension"] = dimension
    return summary


def annual_group_comparison(detailed, master, group_column):
    """Annual signed net housing additions by fixed 2020-2024 ACS groups."""
    records = detailed[["GEOID", "First Completion Date", "Net Units Completed"]].copy()
    records["year"] = pd.to_datetime(records["First Completion Date"]).dt.year
    records = records.merge(master[["GEOID", group_column]], on="GEOID", how="left", validate="many_to_one")
    records[group_column] = records[group_column].fillna("unassigned_to_tract")

    # Keep every year and all categories, including those not shown in the chart.
    annual = records.groupby(["year", group_column])["Net Units Completed"].sum().unstack(fill_value=0)
    annual = annual.reindex(range(2005, 2026), fill_value=0)
    annual.index.name = "year"
    assert annual.sum().sum() == records["Net Units Completed"].sum()
    return annual

# Census comparisons

def area_normalization(df, housing_column, area_column, result_column):
    # Housing units per square kilometer of land. Exclude invalid denominators.
    df = df.copy()
    valid = (df[area_column] > 0) & np.isfinite(df[area_column])
    df[result_column] = np.nan
    df.loc[valid, result_column] = df.loc[valid, housing_column] / df.loc[valid, area_column]
    return df


def population_normalization(df, housing_column, population_column, result_column):
    # Housing units per 1,000 residents.
    df = df.copy()
    valid = (df[population_column] > 0) & np.isfinite(df[population_column])
    df[result_column] = np.nan
    df.loc[valid, result_column] = df.loc[valid, housing_column] / df.loc[valid, population_column] * 1000
    return df


def net_housing_change(housing_2010, housing_2020):
    # Net change in the original housing counts.
    return housing_2020 - housing_2010


def net_housing_growth_rate(housing_2010, housing_2020):
    # Percentage change relative to the initial housing stock.
    if housing_2010 <= 0:
        return np.nan
    return (net_housing_change(housing_2010, housing_2020) / housing_2010) * 100


def calculate_original_growth(df):
    # Keep the original stock counts and leave a zero starting stock undefined.
    df = df.copy()
    df["net_housing_change"] = net_housing_change(df["housing_2010"], df["housing_2020"])
    df["housing_growth_rate"] = np.nan
    valid = df["housing_2010"] > 0
    df.loc[valid, "housing_growth_rate"] = df.loc[valid, "net_housing_change"] / df.loc[valid, "housing_2010"] * 100
    return df


def calculate_housing_growth(df):
    # Compare housing stock at the two dates, keeping signed changes.
    df = calculate_original_growth(df)

    # The 2010 land area and population are reference denominators for growth.
    df = area_normalization(df, "net_housing_change", "land_area_2010_km2", "net_units_per_km2")
    df = population_normalization(df, "net_housing_change", "population_2010", "net_units_per_1000_initial_residents")

    # Housing availability per resident at each date uses that year's population.
    df = population_normalization(df, "housing_2010", "population_2010", "housing_per_1000_2010")
    df = population_normalization(df, "housing_2020", "population_2020", "housing_per_1000_2020")
    df["housing_per_1000_growth_rate"] = np.nan
    valid = df["housing_per_1000_2010"] > 0
    df.loc[valid, "housing_per_1000_growth_rate"] = (df.loc[valid, "housing_per_1000_2020"] - df.loc[valid, "housing_per_1000_2010"]) / df.loc[valid, "housing_per_1000_2010"] * 100
    return df


def compare_housing_growth(df, group_column):
    # Keep 2010 groups fixed; aggregate counts before computing ratios.
    summary = df.groupby(group_column, as_index=False).agg(
        tracts_2010=("GEOID_2010", "size"),
        tracts_2020=("tracts_2020", "sum"),
        housing_2010=("housing_2010", "sum"),
        housing_2020=("housing_2020", "sum"),
        population_2010=("population_2010", "sum"),
        population_2020=("population_2020", "sum"),
        land_area_2010_km2=("land_area_2010_km2", "sum"))
    return calculate_housing_growth(summary)


def compare_snapshot_groups(df, group_column, year):
    # Describe each year's own tract groups. Membership may change over time.
    summary = df.groupby(group_column, as_index=False).agg(
        tracts=("GEOID", "size"),
        housing_units=("housing_units", "sum"),
        population=("population", "sum"),
        land_area_km2=("land_area_km2", "sum"))
    summary["year"] = year
    summary = area_normalization(summary, "housing_units", "land_area_km2", "housing_units_per_km2")
    return population_normalization(summary, "housing_units", "population", "housing_units_per_1000")


def compare_citywide(tracts_2010, tracts_2020):
    # The county is the reference; no tract matching is necessary for county totals.
    summary = pd.DataFrame({"area": ["San Francisco County"],
                            "housing_2010": [tracts_2010["housing_units"].sum()],
                            "housing_2020": [tracts_2020["housing_units"].sum()],
                            "population_2010": [tracts_2010["population"].sum()],
                            "population_2020": [tracts_2020["population"].sum()],
                            "land_area_2010_km2": [tracts_2010["land_area_km2"].sum()]})
    return calculate_housing_growth(summary)


def summarize_coverage(master, tracts_2010, tracts_2020):
    # Report coverage so results from the matched areas are not called citywide.
    summary = pd.DataFrame({"year": [2010, 2020],
                            "total_tracts": [len(tracts_2010), len(tracts_2020)],
                            "included_tracts": [len(master), master["tracts_2020"].sum()],
                            "total_housing": [tracts_2010["housing_units"].sum(), tracts_2020["housing_units"].sum()],
                            "included_housing": [master["housing_2010"].sum(), master["housing_2020"].sum()],
                            "total_population": [tracts_2010["population"].sum(), tracts_2020["population"].sum()],
                            "included_population": [master["population_2010"].sum(), master["population_2020"].sum()]})
    summary["housing_coverage_pct"] = summary["included_housing"] / summary["total_housing"] * 100
    summary["population_coverage_pct"] = summary["included_population"] / summary["total_population"] * 100
    return summary


def rank_tracts(df, column, n=10):
    # Return the largest and smallest valid values, without separate rank columns.
    columns = ["GEOID_2010", "tract_name", "housing_2010", "housing_2020", "net_housing_change", column]
    valid = df[df[column].notna()]
    top = valid.nlargest(n, column)[columns]
    bottom = valid.nsmallest(n, column)[columns]
    return top, bottom


def explain_map_comparison(tracts_2010, tracts_2020, column, denominator, label):
    # County ratios use total counts; invalid tract ratios are reported separately.
    for year, tracts in [(2010, tracts_2010), (2020, tracts_2020)]:
        valid = tracts[tracts[column].notna()]
        highest = valid.loc[valid[column].idxmax()]
        scale = 1000 if denominator == "population" else 1
        total = tracts["housing_units"].sum() / tracts[denominator].sum() * scale
        print(f"{year}: county ratio = {total:,.1f} {label}; "
              f"highest tract = {highest['tract_name']} ({highest[column]:,.1f}); "
              f"{tracts[column].isna().sum()} undefined tract ratios.")


def explain_growth_map(master, column, label):
    # Describe the observed range without treating ratios as causal evidence.
    valid = master[master[column].notna()]
    highest = valid.loc[valid[column].idxmax()]
    lowest = valid.loc[valid[column].idxmin()]
    print(f"Highest: {highest['tract_name']} ({highest[column]:,.1f} {label}).")
    print(f"Lowest: {lowest['tract_name']} ({lowest[column]:,.1f} {label}).")
    print(f"Positive: {(valid[column] > 0).sum()}; negative: {(valid[column] < 0).sum()}; "
          f"zero: {(valid[column] == 0).sum()}; undefined: {master[column].isna().sum()}.")


def explain_group_comparison(summary, group_column):
    # Identify the groups with the largest and smallest observed changes.
    groups = summary[summary[group_column] != "unclassified"]
    for column, label, suffix in [("net_housing_change", "net change", " units"),
                                  ("housing_growth_rate", "growth rate", "%")]:
        valid = groups.dropna(subset=[column])
        high = valid.loc[valid[column].idxmax()]
        low = valid.loc[valid[column].idxmin()]
        print(f"{label.capitalize()}: highest = {high[group_column]} ({high[column]:,.2f}{suffix}); "
              f"lowest = {low[group_column]} ({low[column]:,.2f}{suffix}).")


def explain_snapshot_comparison(summary, group_column):
    # These are separate cross-sections; group members can change between years.
    for year, table in summary.groupby("year"):
        table = table[table[group_column] != "unclassified"]
        highest = table.loc[table["housing_units"].idxmax()]
        print(f"{year}: {highest[group_column]} has the largest housing stock "
              f"({highest['housing_units']:,.0f} units).")

# RQ4: same-period land-use comparisons

def compare_landuse(a, b):
    """Entire-city composition and same-parcel transition matrix."""
    combined = pd.concat([a, b], ignore_index=True)
    counts = pd.crosstab(combined["category"], combined["year"])
    summary = pd.DataFrame({
        "count_2004": counts[2004], "count_2023": counts[2023],
    })
    summary["share_2004"] = summary["count_2004"] / len(a) * 100
    summary["share_2023"] = summary["count_2023"] / len(b) * 100
    summary["count_change"] = summary["count_2023"] - summary["count_2004"]
    summary["share_change_pp"] = summary["share_2023"] - summary["share_2004"]

    paired = a[["mapblklot", "landuse", "category"]].merge(
        b[["mapblklot", "landuse", "category"]], on="mapblklot",
        suffixes=("_2004", "_2023"), validate="one_to_one",
    )
    valid = paired.loc[
        ~paired["category_2004"].isin(EXCLUDED)
        & ~paired["category_2023"].isin(EXCLUDED)
    ].copy()
    valid["category_changed"] = valid["category_2004"] != valid["category_2023"]
    valid["detailed_use_changed"] = valid["landuse_2004"] != valid["landuse_2023"]
    transitions = pd.crosstab(valid["category_2004"], valid["category_2023"])
    return summary.round(2), valid, transitions, len(paired)


def compare_full_period(housing, matched_2004, matched_2023):
    """Compare the SAME 2005–2025 housing records using both land-use snapshots.

    2004/2023 are land-use snapshot years, NOT housing-growth periods.
    There is only one housing completion period: 2005–2025.
    """
    paired = housing[[
        "housing_row_id", "BPA", "BlockLot", "First Completion Date", "Net Units Completed"
    ]].merge(
        matched_2004[["housing_row_id", "landuse_2004_category"]],
        on="housing_row_id", validate="one_to_one",
    ).merge(
        matched_2023[["housing_row_id", "landuse_2023_category"]],
        on="housing_row_id", validate="one_to_one",
    )
    assert len(paired) == len(housing)

    paired = paired.loc[
        ~paired["landuse_2004_category"].isin(EXCLUDED)
        & ~paired["landuse_2023_category"].isin(EXCLUDED)
    ].copy()

    dates = pd.to_datetime(
        paired["First Completion Date"].astype("string").str.strip(),
        format="mixed", errors="coerce",
    )
    valid_dates = dates.notna() & dates.dt.year.between(2005, 2025)
    if (~valid_dates).any():
        problematic = paired.loc[~valid_dates]
        print(f"WARNING: {len(problematic):,} records "
              f"({problematic['Net Units Completed'].sum():,.0f} net units) "
              "excluded because completion dates are invalid or outside 2005–2025.")
        paired = paired.loc[valid_dates].copy()
    if paired.empty:
        raise ValueError("No records in common sample with valid 2005–2025 completion dates")

    # Same housing projects and net units, once under each snapshot's categories.
    blocks = []
    for year in (2004, 2023):
        tmp = paired[["Net Units Completed", f"landuse_{year}_category"]].copy()
        tmp.columns = ["net_units", "category"]
        tmp["period"] = "2005-2025"
        tmp["snapshot"] = year
        tmp["positive_net_units"] = tmp["net_units"].clip(lower=0)
        tmp["negative_net_units_abs"] = -tmp["net_units"].clip(upper=0)
        blocks.append(tmp)

    summary = pd.concat(blocks, ignore_index=True).groupby(
        ["period", "snapshot", "category"], as_index=False
    ).agg(
        records=("net_units", "size"),
        positive_net_units=("positive_net_units", "sum"),
        negative_net_units_abs=("negative_net_units_abs", "sum"),
        net_units=("net_units", "sum"),
    )
    common_net = paired["Net Units Completed"].sum()
    city_net = housing["Net Units Completed"].sum()
    summary["share_common_sample_pct"] = (summary["net_units"] / (common_net if common_net != 0 else np.nan) * 100).round(2)
    summary["share_citywide_pct"] = (summary["net_units"] / (city_net if city_net != 0 else np.nan) * 100).round(2)

    for year in (2004, 2023):
        rows = summary.loc[summary["snapshot"] == year]
        assert rows["records"].sum() == len(paired)
        assert rows["net_units"].sum() == common_net
        assert (rows["positive_net_units"] - rows["negative_net_units_abs"] == rows["net_units"]).all()
    return paired, summary


def landuse_coverage(housing, matched_2004, matched_2023, common):
    rows = []
    for label, subset in [("2004", matched_2004.loc[~matched_2004["landuse_2004_category"].isin(EXCLUDED)]), ("2023", matched_2023.loc[~matched_2023["landuse_2023_category"].isin(EXCLUDED)]), ("Both", common)]:
        net = subset["Net Units Completed"].sum()
        rows.append({"sample": label, "records": len(subset), "record_coverage_pct": len(subset)/len(housing)*100 if len(housing) else np.nan, "net_units": net, "net_unit_coverage_pct": net/housing["Net Units Completed"].sum()*100 if housing["Net Units Completed"].sum() else np.nan})
    return pd.DataFrame(rows)
