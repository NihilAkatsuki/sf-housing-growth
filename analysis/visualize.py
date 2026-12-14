"""Figures used by the original production workflow, Census comparison and RQ4."""

import pandas as pd
import numpy as np
import geopandas as gpd
import matplotlib.pyplot as plt
import ipywidgets as widgets
from ipywidgets.embed import dependency_state, embed_minimal_html
from lonboard import Map, PolygonLayer
from lonboard.basemap import MaplibreBasemap
from matplotlib.patches import Patch
from matplotlib.ticker import StrMethodFormatter
from shapely.geometry import box
from .data_processing import ANALYSIS_CRS


def projected_bounds(west, south, east, north):
    # Convert the mainland map extent to the same CRS as the displayed polygons.
    extent = gpd.GeoSeries([box(west, south, east, north)], crs="EPSG:4326")
    return extent.to_crs(epsg=ANALYSIS_CRS).total_bounds

# Normalized historical production plots: cumulative signed net completions, not Census stock.
def plot_normalized_production_map(tracts, filename):
    # Draw shoreline-clipped display geometry in a projected CRS.
    bounds = projected_bounds(-122.525, 37.695, -122.35, 37.84)
    fig, ax = plt.subplots(figsize=(7, 8))
    values = tracts["net_additions_per_1000_residents"]
    positive = values[values > 0]
    classes, breaks = pd.qcut(positive, 5, labels=False, retbins=True, duplicates="drop")
    colors = plt.get_cmap("OrRd")(np.linspace(.22, .95, len(breaks)-1))

    handles = []
    for mask, color, label in [(values < 0, "#477fbd", "Negative (net loss)"),
                               (values == 0, "#e9e9e9", "Zero")]:
        if mask.any():
            tracts.loc[mask].plot(ax=ax, color=color, edgecolor="#9b9b9b", linewidth=.25)
        handles.append(Patch(facecolor=color, label=label))
    for i, color in enumerate(colors):
        tracts.loc[classes[classes == i].index].plot(ax=ax, color=color, edgecolor="#9b9b9b", linewidth=.25)
        label = f"{breaks[i]:,.1f}–{breaks[i + 1]:,.1f}"
        if i > 0:
            label = ">" + label
        handles.append(Patch(facecolor=color, label=label))
    if values.isna().any():
        tracts.loc[values.isna()].plot(ax=ax, color="#bcbcbc", hatch="///", edgecolor="#787878", linewidth=.25)
        handles.append(Patch(facecolor="#bcbcbc", hatch="///", label="No valid population"))

    ax.set_xlim(bounds[0], bounds[2])
    ax.set_ylim(bounds[1], bounds[3])
    ax.set_axis_off()
    ax.legend(handles=handles, title="Net units / 1,000 residents (2020)", loc="upper center",
              bbox_to_anchor=(.5, -.01), ncol=2, frameon=False, fontsize=9)
    fig.suptitle("San Francisco net housing additions, 2005–2025", fontsize=16)
    fig.text(.5, .025, "Fixed 2020 Census tracts and population. Positive values use five quantile classes.\n"
             "Mainland view (EPSG:3310).", ha="center", fontsize=9)
    fig.subplots_adjust(top=.92, bottom=.23)
    fig.savefig(filename, dpi=210, bbox_inches="tight")
    plt.show()


def plot_production_groups(summary, filename):
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), sharey=True)
    for ax, dimension, order, title in [
        (axes[0], "income", ["low", "middle", "high", "unclassified"], "By income"),
        (axes[1], "renter", ["low_renter", "middle_renter", "high_renter", "unclassified"], "By renter share"),
    ]:
        table = summary[summary["dimension"] == dimension].set_index("group").reindex(order)
        bars = ax.bar(["Low", "Middle", "High", "Unclassified"], table["net_units"],
                      color=["lightgray", "lightgray", "steelblue", "whitesmoke"], edgecolor="gray")
        ax.bar_label(bars, fmt="{:,.0f}", padding=3, fontsize=9)
        ax.axhline(0, color="gray", linewidth=.7)
        ax.set_title(title)
        ax.margins(y=.17)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="x", visible=False)
    axes[0].set_ylabel("Net housing units added")
    axes[0].yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    fig.suptitle("Net housing additions by 2020–2024 ACS groups (2005–2025)", fontsize=16)
    fig.text(.5, .03, "Totals are signed net additions for housing records assigned to a Census tract.",
             ha="center", fontsize=9)
    fig.tight_layout(rect=[0, .075, 1, .94])
    fig.savefig(filename, dpi=180, bbox_inches="tight")
    plt.show()


# Census plots

def plot_growth_map(tracts_2010, master, filename, column="net_units_per_1000_initial_residents",
                    title="Net housing change per 1,000 initial residents, 2010–2020",
                    label="Net units / 1,000 residents (2010)"):
    # Use original 2010 polygons only to display the comparable-area change.
    change = master[["GEOID_2010", column]].rename(columns={"GEOID_2010": "GEOID"})
    mapped = tracts_2010.merge(change, on="GEOID", how="left")
    bounds = projected_bounds(-122.52, 37.70, -122.35, 37.82)
    values = mapped[column]
    breaks = sorted(set([0] + values[values > 0].quantile([0.2, 0.4, 0.6, 0.8, 1]).tolist()))
    colors = ["#fee5d9", "#fcae91", "#fb6a4a", "#de2d26", "#a50f15"]
    mapped["color"] = "#d7d7d7"
    mapped.loc[values == 0, "color"] = "#ffffff"
    mapped.loc[values < 0, "color"] = "#3182bd"
    legend = [Patch(facecolor="#d7d7d7", label="No comparable data / undefined ratio"),
              Patch(facecolor="#ffffff", edgecolor="gray", label="Zero"),
              Patch(facecolor="#3182bd", label="Net loss")]
    for i in range(len(breaks) - 1):
        selected = (values > breaks[i]) & (values <= breaks[i + 1])
        mapped.loc[selected, "color"] = colors[i]
        legend.append(Patch(facecolor=colors[i], label=f">{breaks[i]:,.0f}–{breaks[i + 1]:,.0f}"))

    fig, ax = plt.subplots(figsize=(9, 7.5))
    mapped.plot(ax=ax, color=mapped["color"], edgecolor="gray", linewidth=0.3)
    ax.set_xlim(bounds[0], bounds[2])
    ax.set_ylim(bounds[1], bounds[3])
    ax.set_axis_off()
    ax.set_title(title, fontsize=15)
    ax.legend(handles=legend, loc="upper center", bbox_to_anchor=(0.5, 0), ncol=2, title=label, frameon=False)
    fig.text(0.5, 0.015, "Comparable 2010 areas (EPSG:3310). Full 2020 successor counts. Five positive quantile groups. Blue = net loss.", ha="center", fontsize=9)
    fig.tight_layout(rect=[0, 0.12, 1, 0.97])
    fig.savefig(filename, dpi=200, bbox_inches="tight")
    plt.show()


# RQ4: land-use plots

def plot_landuse_composition(summary, filename):
    shares = summary[["share_2004", "share_2023"]].rename(
        columns={"share_2004": "2004", "share_2023": "2023"}
    )
    ax = shares.plot.barh(figsize=(8, 8), rot=0)
    ax.set(xlabel="Share of parcel IDs (%)", ylabel="Land-use category", title="Land-use composition: 2004 vs. 2023")
    ax.invert_yaxis()
    ax.figure.tight_layout()
    ax.figure.savefig(filename, dpi=200)
    plt.show()


def plot_fzp_group_metrics(summary, columns, labels, ylabel, title, filename):
    # Compare one policy outcome across the three positive historical-production groups.
    groups = summary.set_index("production_group").loc[["Low", "Middle", "High"]]
    chart = groups[columns].copy()
    chart.columns = labels
    chart.index = [f"{name}\n(n={int(groups.loc[name, 'tracts'])})" for name in chart.index]
    fig, ax = plt.subplots(figsize=(9, 5))
    colors = {"affected_pct": "#9ba5b1", "base_gain_pct": "#527eaf", "local_gain_pct": "#e09447",
              "base_height_intensity_ft": "#527eaf", "local_height_intensity_ft": "#e09447"}
    chart.plot.bar(ax=ax, color=[colors[column] for column in columns], rot=0)
    for bars in ax.containers:
        ax.bar_label(bars, fmt="%.2f", padding=3, fontsize=10)
    ax.set_xlabel("Historical housing production group (2005–2025)")
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", visible=False)
    ax.margins(y=0.14)
    fig.text(.5, .015, "Positive-production groups only. Ratios use summed land area; zero and net-loss groups are reported separately.", ha="center", fontsize=9)
    fig.tight_layout(rect=[0, .06, 1, 1])
    fig.savefig(filename, dpi=170, bbox_inches="tight")
    plt.show()


def plot_fzp_parcel_3d_map(fzp, filename):
    """Export the mapped zoning heights for individual FZP parcels."""
    from base64 import b64encode
    from gzip import compress
    from pathlib import Path

    columns = [
        "mapblklot", "height_before_ft", "base_height_after_ft",
        "comparison_height_after_ft", "height_change_ft", "height_change_group",
        "geometry",
    ]
    if "GEOID" in fzp.columns:
        columns.insert(1, "GEOID")
    parcels = fzp[columns].copy().to_crs(epsg=4326)

    # Missing or complex height codes are drawn flat and called out in the key.
    comparable = parcels["height_change_ft"].notna()
    parcels["fzp_ft"] = parcels["comparison_height_after_ft"].where(comparable, 0)

    template_path = Path(__file__).with_name("fzp_parcel_3d_template.html")
    template = template_path.read_text(encoding="utf-8")
    # Compress the parcel data so the map can travel as one smaller HTML file.
    geojson = parcels.to_json(drop_id=True, separators=(",", ":"))
    encoded = b64encode(compress(geojson.encode("utf-8"), compresslevel=5)).decode("ascii")
    html = template.replace("__FZP_PARCELS__", encoded)
    filename = Path(filename)
    filename.write_text(html, encoding="utf-8")
    print(f"Saved 3D map: {filename}")
    return filename



def plot_housing_map_lonboard(tracts_2010, tracts_2020, column, label, filename):
    """Display 2010 and 2020 housing stock with one shared color scale."""
    from pathlib import Path

    palette = ["#fff7ec", "#fee8c8", "#fdbb84", "#e34a33", "#b30000"]
    colors = np.array([
        [255, 247, 236], [254, 232, 200], [253, 187, 132], [227, 74, 51], [179, 0, 0],
    ], dtype="uint8")
    values = pd.concat([tracts_2010[column], tracts_2020[column]])
    positive = values[(values > 0) & np.isfinite(values)]
    if positive.empty:
        raise ValueError("The housing stock map requires at least one positive value.")
    breaks = sorted({0, *positive.quantile([.2, .4, .6, .8, 1])})

    maps = []
    for tracts in (tracts_2010, tracts_2020):
        # The analysis uses EPSG:3310. Lonboard displays longitude and latitude.
        display_tracts = tracts[["tract_name", "GEOID", column, "geometry"]].to_crs(epsg=4326)
        display_tracts = display_tracts[display_tracts.geometry.notna() & ~display_tracts.geometry.is_empty]
        values = display_tracts[column].to_numpy()
        bins = np.searchsorted(breaks, values, side="right") - 1
        fills = colors[np.clip(bins, 0, len(breaks) - 2)].copy()
        fills[~np.isfinite(values)] = [217, 217, 217]

        display_tracts = display_tracts.rename(columns={"tract_name": "Tract", column: label})
        display_tracts[label] = display_tracts[label].round(1)
        layer = PolygonLayer.from_geopandas(
            display_tracts, get_fill_color=fills, get_line_color=[119, 119, 119],
            line_width_min_pixels=0.5, opacity=0.8, pickable=True, auto_highlight=True,
        )
        maps.append(Map(
            [layer], height=420, show_tooltip=True,
            view_state={"longitude": -122.43, "latitude": 37.76, "zoom": 11},
            basemap=MaplibreBasemap(style="https://tiles.openfreemap.org/styles/positron"),
        ))

    ranges = [f"{low:,.0f}–{high:,.0f}" for low, high in zip(breaks, breaks[1:])]
    legend_rows = []
    for color, caption in zip(palette[:len(ranges)] + ["#d9d9d9"], ranges + ["No data"]):
        legend_rows.append(
            '<div style="display:flex;align-items:center;gap:6px;margin-top:3px">'
            f'<span style="width:11px;height:11px;border:1px solid #957e72;'
            f'box-sizing:border-box;background:{color}"></span>{caption}</div>'
        )
    legend_html = (
        '<div style="position:relative;z-index:2;pointer-events:none;'
        'padding:9px 10px;max-width:144px;background:#fff;color:#222;'
        'border:1px solid #d1cdc9;border-radius:6px;'
        'box-shadow:0 1px 5px #0002;font:12px/1.25 Arial,sans-serif">'
        f'<div style="font-weight:600;margin-bottom:5px">{label}</div>'
        f'{"".join(legend_rows)}</div>'
    )

    panels = []
    for m in maps:
        # The map and legend share a grid cell, with the legend drawn on top.
        m.layout.grid_area = "1 / 1"
        legend = widgets.HTML(
            legend_html,
            layout=widgets.Layout(
                grid_area="1 / 1", align_self="flex-start", width="max-content", margin="10px",
            ),
        )
        panels.append(widgets.GridBox(
            [m, legend],
            layout=widgets.Layout(grid_template_columns="minmax(0, 1fr)", grid_template_rows="420px"),
        ))

    housing_map = widgets.Tab(children=panels, titles=("2010", "2020"), selected_index=0)
    # Fill the page in the HTML export while keeping a compact notebook view.
    template = Path(__file__).with_name("housing_stock_map_template.html").read_text(encoding="utf-8")
    with Path(filename).open("w", encoding="utf-8") as html_file:
        embed_minimal_html(
            html_file, views=[housing_map], template=template,
            state=dependency_state([housing_map], drop_defaults=False),
            drop_defaults=False, title="Housing stock per 1,000 residents: 2010 vs. 2020",
        )
    return housing_map
