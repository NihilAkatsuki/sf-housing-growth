"""Figures used by the original production workflow, Census comparison and RQ4."""

import pandas as pd
import numpy as np
import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm
from matplotlib.patches import Patch
from matplotlib.ticker import StrMethodFormatter
from shapely.geometry import box
from .comparisons import classify_fzp_height_gain
from .data_processing import ANALYSIS_CRS


def projected_bounds(west, south, east, north):
    # Convert the mainland map extent to the same CRS as the displayed polygons.
    extent = gpd.GeoSeries([box(west, south, east, north)], crs="EPSG:4326")
    return extent.to_crs(epsg=ANALYSIS_CRS).total_bounds

# Normalized historical production plots: cumulative signed net completions, not Census stock.
def plot_normalized_production_map(tracts, filename):
    # Draw shoreline-clipped display geometry in a projected CRS.
    local = tracts.to_crs(epsg=ANALYSIS_CRS)
    bounds = projected_bounds(-122.525, 37.695, -122.35, 37.84)
    fig, axes = plt.subplots(1, 2, figsize=(13, 8))
    for ax, column, title, unit in [
        (axes[0], "net_additions_per_km2", "Area-normalized", "net units / land km²"),
        (axes[1], "net_additions_per_1000_residents", "Population-normalized", "net units / 1,000 residents (2020)"),
    ]:
        values = local[column]
        positive = values[values > 0]
        classes, breaks = pd.qcut(positive, 5, labels=False, retbins=True, duplicates="drop")
        colors = plt.get_cmap("OrRd")(np.linspace(.22, .95, len(breaks)-1))
        handles = []
        for mask, color, label in [(values < 0, "#477fbd", "Negative (net loss)"),
                                   (values == 0, "#e9e9e9", "Zero")]:
            if mask.any():
                local.loc[mask].plot(ax=ax, color=color, edgecolor="#9b9b9b", linewidth=.25)
            handles.append(Patch(facecolor=color, label=label))
        for i, color in enumerate(colors):
            local.loc[classes[classes == i].index].plot(ax=ax, color=color, edgecolor="#9b9b9b", linewidth=.25)
            label = f"{breaks[i]:,.1f}–{breaks[i + 1]:,.1f}"
            if i > 0:
                label = ">" + label
            handles.append(Patch(facecolor=color, label=label))
        if values.isna().any():
            local.loc[values.isna()].plot(ax=ax, color="#bcbcbc", hatch="///", edgecolor="#787878", linewidth=.25)
            handles.append(Patch(facecolor="#bcbcbc", edgecolor="#787878", hatch="///", label="No valid denominator"))
        ax.set_xlim(bounds[0], bounds[2])
        ax.set_ylim(bounds[1], bounds[3])
        ax.set_axis_off()
        ax.set_title(title, fontsize=15)
        ax.legend(handles=handles, title=unit, loc="upper center", bbox_to_anchor=(.5, -.01), ncol=2, frameon=False, fontsize=9)
    fig.suptitle("San Francisco net housing additions, 2005–2025", fontsize=17)
    fig.text(.5, .025, "Fixed 2020 Census Tracts. Positive values use five quantile classes calculated separately; zero and net losses are separate.\nMainland view (EPSG:3310). The population denominator is 2020 Census population. Invalid denominators remain missing.",
             ha="center", fontsize=9)
    fig.subplots_adjust(top=.89, bottom=.21, wspace=.025)
    fig.savefig(filename, dpi=210, bbox_inches="tight")
    plt.show()


def plot_normalized_production_groups(summary, filename):
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), sharey="row")
    for row, column, ylabel in [(0, "net_additions_per_km2", "Net units / land km²"),
                                (1, "net_additions_per_1000_residents", "Net units / 1,000 residents (2020)")]:
        for col, dimension, order, title in [(0, "income", ["low", "middle", "high", "unclassified"], "By income"),
                                            (1, "renter", ["low_renter", "middle_renter", "high_renter", "unclassified"], "By renter share")]:
            ax = axes[row, col]
            table = summary[summary["dimension"] == dimension].set_index("group").reindex(order)
            bars = ax.bar(["Low", "Middle", "High", "Unclassified"], table[column],
                          color=["lightgray", "lightgray", "steelblue", "whitesmoke"],
                          edgecolor="gray")
            ax.bar_label(bars, fmt="%.1f", padding=3, fontsize=9)
            ax.axhline(0, color="gray", linewidth=.7)
            ax.set_title(title)
            if col == 0:
                ax.set_ylabel(ylabel)
            ax.margins(y=.17)
            ax.spines[["top", "right"]].set_visible(False)
            ax.grid(axis="x", visible=False)
    fig.suptitle("Normalized net housing additions by 2020–2024 ACS groups (2005–2025)", fontsize=16)
    fig.text(.5, .025, "Group rates use summed signed net units divided by summed valid land area or 2020 population.\nUnassigned housing records cannot be normalized and are excluded.", ha="center", fontsize=9)
    fig.tight_layout(rect=[0, .07, 1, .95])
    fig.savefig(filename, dpi=180, bbox_inches="tight")
    plt.show()


def plot_normalized_annual_production(area_annual, population_annual, group_column, filename):
    if group_column == "income_group":
        groups = ["low", "middle", "high"]
        labels = ["Low income", "Middle income", "High income"]
        title = "By neighborhood income"
    else:
        groups = ["low_renter", "middle_renter", "high_renter"]
        labels = ["Low renter share", "Middle renter share", "High renter share"]
        title = "By neighborhood renter share"
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), sharex=True)
    for ax, annual, ylabel in [(axes[0], area_annual, "Net units / land km²"),
                               (axes[1], population_annual, "Net units / 1,000 residents (2020)")]:
        for group, label, color in zip(groups, labels, ["#2474A8", "#218477", "#D47A36"]):
            ax.plot(annual.index, annual[group], marker="o", markersize=3.8, linewidth=1.8, color=color, label=label)
        ax.set_xticks(range(2005, 2026, 4))
        ax.set_xlabel("Completion year")
        ax.set_ylabel(ylabel)
        ax.axhline(0, color="gray", linewidth=.7)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="x", visible=False)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", bbox_to_anchor=(.5, .055), ncol=3, frameon=False)
    fig.suptitle("Area- and population-normalized net housing additions, 2005–2025\n" + title, fontsize=15)
    fig.text(.5, .015, "Fixed 2020 land/population denominators and 2020–2024 ACS groups for every year. Unclassified and unassigned records are omitted from these lines.", ha="center", fontsize=9)
    fig.tight_layout(rect=[0, .15, 1, .9])
    fig.savefig(filename, dpi=180, bbox_inches="tight")
    plt.show()

# Census plots

def plot_census_housing_map(tracts_2010, tracts_2020, column, label, filename, title="San Francisco housing density: 2010 vs. 2020"):
    # Use each year's original geometry and the same color breaks for both maps.
    values = pd.concat([tracts_2010[column], tracts_2020[column]]).dropna()
    positive = values[values > 0]
    breaks = [0] + positive.quantile([0.2, 0.4, 0.6, 0.8, 1]).tolist()
    breaks = sorted(set(breaks))
    cmap = plt.get_cmap("OrRd", len(breaks) - 1)
    norm = BoundaryNorm(breaks, cmap.N)
    bounds = projected_bounds(-122.52, 37.70, -122.35, 37.82)
    fig, axes = plt.subplots(1, 2, figsize=(13, 6.5))
    for ax, tracts, year in [(axes[0], tracts_2010, 2010), (axes[1], tracts_2020, 2020)]:
        tracts = tracts.to_crs(epsg=ANALYSIS_CRS)
        tracts.plot(ax=ax, column=column, cmap=cmap, norm=norm, edgecolor="gray", linewidth=0.3,
                    missing_kwds={"color": "lightgray"})
        ax.set_xlim(bounds[0], bounds[2])
        ax.set_ylim(bounds[1], bounds[3])
        ax.set_title(str(year))
        ax.set_axis_off()

    colorbar = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap), ax=axes, orientation="horizontal",
                            fraction=0.06, pad=0.06, ticks=breaks, format=StrMethodFormatter("{x:,.0f}"))
    colorbar.set_label(label)
    fig.suptitle(title, fontsize=16)
    fig.text(0.5, 0.02, "Shoreline-clipped tracts in EPSG:3310. Common color breaks. Gray = no valid denominator.", ha="center", fontsize=9)
    fig.subplots_adjust(top=0.90, bottom=0.17, wspace=0.08)
    fig.savefig(filename, dpi=200, bbox_inches="tight")
    plt.show()


def plot_growth_map(tracts_2010, master, filename, column="net_units_per_km2",
                    title="Net housing change per land km², 2010–2020",
                    label="Net units / 2010 land km²"):
    # Use original 2010 polygons only to display the comparable-area change.
    change = master[["GEOID_2010", column]].rename(columns={"GEOID_2010": "GEOID"})
    mapped = tracts_2010.merge(change, on="GEOID", how="left")
    mapped = mapped.to_crs(epsg=ANALYSIS_CRS)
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
    ax = shares.plot.bar(figsize=(12, 5), rot=30)
    ax.set(ylabel="Share of parcel IDs (%)", xlabel="Land-use category", title="Land-use composition: 2004 vs. 2023")
    ax.figure.tight_layout()
    ax.figure.savefig(filename, dpi=200)
    plt.show()


def plot_landuse_transitions(matrix, filename):
    if matrix.empty:
        print("No known same-ID transitions to plot.")
        return
    fig, ax = plt.subplots(figsize=(10, 7))
    im = ax.imshow(matrix.values, cmap="Blues")
    ax.set_xticks(range(len(matrix.columns)), matrix.columns, rotation=35, ha="right")
    ax.set_yticks(range(len(matrix.index)), matrix.index)
    light_text_threshold = matrix.values.max() / 2
    for i in range(len(matrix.index)):
        for j in range(len(matrix.columns)):
            value = matrix.iloc[i, j]
            color = "black"
            if value > light_text_threshold:
                color = "white"
            ax.text(j, i, f"{value:,}", ha="center", va="center", color=color)
    ax.set(xlabel="2023 category", ylabel="2004 category", title="Land-use transitions: known same-ID parcels")
    fig.colorbar(im, ax=ax, label="Parcel IDs")
    fig.tight_layout()
    fig.savefig(filename, dpi=200)
    plt.show()


def plot_landuse_housing(summary, filename):
    table = summary.pivot(index="category", columns="snapshot", values="net_units").fillna(0)
    ax = table.plot.bar(figsize=(12, 5), rot=30)
    ax.axhline(0, color="black", linewidth=.7)
    ax.set(xlabel="Land-use classification", ylabel="Signed net housing additions", title="2005–2025 housing production: identical common sample")
    ax.legend(title="Land-use snapshot")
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


def plot_fzp_interactive_map(display_tracts, policy_tracts, low_break, high_break, figures):
    """Show 3D FZP height-gain intensity and export the interactive map."""
    from IPython.display import HTML, display
    from ipywidgets import Checkbox, VBox, jslink
    from lonboard import Map, PolygonLayer

    fields = [
        "GEOID", "tract_name", "production_group", "net_units_per_km2",
        "base_height_intensity_ft", "local_height_intensity_ft",
    ]
    tracts = display_tracts[["GEOID", "geometry"]].merge(
        policy_tracts[fields], on="GEOID", validate="one_to_one"
    )
    tracts = tracts.to_crs(epsg=4326)

    history_colors = {
        "Low": [250, 220, 148],
        "Middle": [232, 143, 65],
        "High": [151, 43, 46],
        "Zero": [220, 220, 220],
        "Net loss": [120, 163, 203],
        "No land": [170, 170, 170],
    }
    height_colors = {
        "0": [220, 220, 220],
        ">0–2": [204, 225, 242],
        ">2–5": [137, 188, 222],
        ">5–10": [65, 137, 189],
        ">10": [25, 65, 120],
        "No land": [170, 170, 170],
    }

    history_groups = tracts["production_group"]
    height_groups = classify_fzp_height_gain(tracts)
    history_rgb = np.array(history_groups.map(history_colors).tolist(), dtype="uint8")
    height_rgb = np.array(height_groups.map(height_colors).tolist(), dtype="uint8")

    # Scale the index for display and cap the tallest shapes.
    display_scale = 35
    max_display_height = 700
    height_index = tracts["local_height_intensity_ft"].fillna(0)
    display_height = (height_index * display_scale).clip(upper=max_display_height).to_numpy()

    # Round the tooltip text only, after calculating colors and display heights.
    for column in ["net_units_per_km2", "base_height_intensity_ft", "local_height_intensity_ft"]:
        tracts[column] = tracts[column].map("{:.2f}".format, na_action="ignore").fillna("N/A")

    tracts = tracts.drop(columns="GEOID")
    tracts = tracts.rename(columns={
        "tract_name": "Census Tract",
        "production_group": "Historical group",
        "net_units_per_km2": "Net additions / km²",
        "base_height_intensity_ft": "Base height gain (ft-equiv.)",
        "local_height_intensity_ft": "Local Program gain (ft-equiv.)",
    })

    history_layer = PolygonLayer.from_geopandas(
        tracts,
        get_fill_color=history_rgb,
        get_line_color=[65, 65, 65, 155],
        line_width_min_pixels=0.7,
        opacity=0.85,
        pickable=True,
        auto_highlight=True,
    )
    height_layer = PolygonLayer.from_geopandas(
        tracts,
        get_fill_color=height_rgb,
        extruded=True,
        get_elevation=display_height,
        visible=True,
        pickable=True,
        auto_highlight=True,
    )

    map_object = Map(
        [history_layer, height_layer],
        view_state={
            "longitude": -122.456,
            "latitude": 37.765,
            "zoom": 11.6,
            "pitch": 50,
            "bearing": -15,
        },
        height=620,
        show_tooltip=True,
    )

    show_height = Checkbox(value=True, description="Show 3D FZP height gains", indent=False)
    jslink((show_height, "value"), (height_layer, "visible"))
    controls = VBox([show_height])
    controls.add_class("fzp-layer-controls")
    controls.add_class("fzp-policy-color-toggle")

    legend = historical_group_legend(
        history_colors, history_groups.value_counts(), low_break, high_break,
        height_colors, height_groups.value_counts(),
    )
    legend += (
        f"<small>3D display: {display_scale} m per ft-equivalent, capped at "
        f"{max_display_height} m. Extrusion represents the policy index, not building height.</small>"
    )

    display(HTML(legend), controls, map_object)
    save_family_zoning_map(map_object, legend, controls, figures)
    return map_object


def historical_group_legend(colors, counts, low_break, high_break, height_colors, height_counts):
    # Show a separate legend for each of the two mutually exclusive color views.
    labels = {"Low": f"Low: >0–{low_break:.1f}", "Middle": f"Middle: >{low_break:.1f}–{high_break:.1f}",
              "High": f"High: >{high_break:.1f}", "Zero": "Zero net additions", "Net loss": "Net loss", "No land": "No valid land area"}
    legend = ('<style>@supports selector(body:has(input:checked)) {'
              '.fzp-height-key{display:none}'
              'body:has(.fzp-policy-color-toggle input:checked) .fzp-height-key{display:block}'
              'body:has(.fzp-policy-color-toggle input:checked) .fzp-history-key{display:none}'
              '}</style><div style="font:13px Arial,sans-serif;color:#243449;max-width:320px">')
    legend += '<div class="fzp-history-key"><strong style="font-size:15px">Historical housing production groups</strong><br>2005–2025 net units per land km²<br>'
    for group, color in colors.items():
        if counts.get(group, 0) == 0:
            continue
        rgb = f'rgb({color[0]},{color[1]},{color[2]})'
        legend += (f'<div style="margin:5px 0"><span style="display:inline-block;width:12px;height:12px;'
                   f'background:{rgb};margin-right:7px"></span>{labels[group]} ({counts[group]:,} tracts)</div>')
    legend += '<small>Check the FZP switch to view policy height gains.<br>Hover over a tract for details.</small></div>'
    legend += '<div class="fzp-height-key"><strong style="font-size:15px">FZP added-height intensity</strong><br>Local Program scenario (ft-equivalent)<br>'
    for group, color in height_colors.items():
        if height_counts.get(group, 0) == 0:
            continue
        rgb = f'rgb({color[0]},{color[1]},{color[2]})'
        label = '0 (no confirmed positive gain)' if group == '0' else group
        legend += (f'<div style="margin:5px 0"><span style="display:inline-block;width:12px;height:12px;'
                   f'background:{rgb};margin-right:7px"></span>{label} ({height_counts[group]:,} tracts)</div>')
    legend += '<small>Same 2020 Census Tracts. Uncheck to return to historical production.<br>Hover for details.</small></div></div>'
    return legend


def save_family_zoning_map(map_object, legend, controls, figures):
    # Embed the map and its checkbox in the same standalone HTML.
    import base64
    from io import StringIO
    from pathlib import Path
    from ipywidgets.embed import dependency_state, embed_minimal_html

    figures = Path(figures)
    template = Path(__file__).with_name("fzp_map_template.html").read_text(encoding="utf-8")
    widgets = [map_object, controls]
    original_height = map_object.height
    try:
        map_object.height = "100%"
        with StringIO() as buffer:
            embed_minimal_html(
                buffer, views=widgets, title="San Francisco Family Zoning Plan",
                template=template, drop_defaults=False,
                state=dependency_state(widgets, drop_defaults=False),
            )
            html = buffer.getvalue()
    finally:
        map_object.height = original_height

    charts = ""
    for name in ["fzp_height_gain_by_history.png", "fzp_coverage_by_history.png"]:
        image = (figures / name).read_bytes()
        encoded = base64.b64encode(image).decode("ascii")
        charts += f'<img src="data:image/png;base64,{encoded}" alt="FZP policy group comparison chart">'
    html = html.replace("<!-- legend -->", legend)
    html = html.replace("<!-- charts -->", charts)
    (figures / "fzp_historical_production_comparison.html").write_text(html, encoding="utf-8")
