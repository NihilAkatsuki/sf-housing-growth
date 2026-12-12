"""Figures used by the original production workflow, Census comparison and RQ4."""

import pandas as pd
import numpy as np
import geopandas as gpd
import folium
import math
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm
from matplotlib.patches import Patch
from matplotlib.ticker import StrMethodFormatter
from branca.element import Element
from shapely.geometry import box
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

def plot_animated_census_housing_map(
   tracts_2010, tracts_2020, column, label,
   filename="san_francisco_housing_2010_2020.html",
   title="San Francisco housing density: 2010 vs. 2020",
   tract_name_column="NAME",
):
   """Create an interactive Folium map with a 2010 / 2020 toggle."""
   years = [(2010, tracts_2010), (2020, tracts_2020)]


   all_values = pd.concat(
       [pd.to_numeric(gdf[column], errors="coerce") for _, gdf in years],
       ignore_index=True,
   ).dropna()
   positive = all_values[all_values > 0]
   if positive.empty:
       raise ValueError(f"No positive values found in {column!r}.")


   breaks = sorted(set(
       [0.0] + positive.quantile([.2, .4, .6, .8, 1.0]).astype(float).tolist()
   ))
   if len(breaks) < 2:
       breaks = [0.0, float(positive.max()) or 1.0]


   palette = ["#fff7ec", "#fee8c8", "#fdbb84", "#e34a33", "#b30000"]
   colors = [
       palette[round(i * (len(palette) - 1) / max(1, len(breaks) - 2))]
       for i in range(len(breaks) - 1)
   ]


   def color_for(value):
       if value is None or not math.isfinite(value):
           return "#d9d9d9"
       idx = int(np.searchsorted(breaks, value, side="right") - 1)
       return colors[max(0, min(idx, len(colors) - 1))]


   geojson_by_year = {}
   for year, source in years:
       gdf = source.copy()
       if gdf.crs is not None and str(gdf.crs).upper() not in ("EPSG:4326", "OGC:CRS84"):
           gdf = gdf.to_crs("EPSG:4326")
       if "GEOID" not in gdf.columns or column not in gdf.columns:
           raise KeyError(f"{year} data must contain GEOID and {column!r}.")


       features = []
       for _, row in gdf.iterrows():
           geom = row.geometry
           if geom is None or geom.is_empty:
               continue
           raw = pd.to_numeric(pd.Series([row[column]]), errors="coerce").iloc[0]
           value = None if pd.isna(raw) else float(raw)
           geoid = str(row["GEOID"])
           name = (
               str(row[tract_name_column])
               if tract_name_column in gdf.columns and pd.notna(row[tract_name_column])
               else f"Census Tract {geoid}"
           )
           features.append({
               "type": "Feature",
               "geometry": geom.__geo_interface__,
               "properties": {
                   "GEOID": geoid,
                   "tract_name": name,
                   "value": value,
                   "display_value": "No data" if value is None else f"{value:,.1f}",
               },
           })
       geojson_by_year[year] = {"type": "FeatureCollection", "features": features}


   m = folium.Map(
       location=[37.76, -122.43],
       zoom_start=12,
       tiles="OpenStreetMap",
   )


   def style(feature):
       return {
           "fillColor": color_for(feature["properties"]["value"]),
           "color": "#777777", "weight": 0.45, "fillOpacity": 0.78,
       }


   def highlight(_feature):
       return {"color": "#111111", "weight": 2, "fillOpacity": 0.9}


   layer_vars = {}
   for year in (2010, 2020):
       layer = folium.GeoJson(
           geojson_by_year[year],
           name=str(year),
           style_function=style,
           highlight_function=highlight,
           show=(year == 2010),
           tooltip=folium.GeoJsonTooltip(
               fields=["tract_name", "GEOID", "display_value"],
               aliases=["Tract:", "GEOID:", f"{label}:"],
               sticky=False,
           ),
       ).add_to(m)
       layer_vars[year] = layer.get_name()


   # ---- Legend ----
   legend = "".join(
       f'<div style="display:flex;align-items:center;margin:3px 0;">'
       f'<span style="display:inline-block;width:17px;height:12px;'
       f'background:{colors[i]};border:1px solid #999;margin-right:7px;"></span>'
       f'{breaks[i]:,.0f} – {breaks[i+1]:,.0f}</div>'
       for i in range(len(colors))
   )
   legend_html = (
       '<div style="position:fixed;bottom:25px;left:18px;z-index:9999;'
       'background:white;padding:10px 12px;border:1px solid #aaa;'
       'border-radius:4px;font:12px Arial;box-shadow:0 1px 4px #999;">'
       f'<b>{label}</b>{legend}<div style="color:#666;margin-top:5px;">'
       'Gray = no valid value</div></div>'
   )
   m.get_root().html.add_child(Element(legend_html))


   # ---- Compact 2010 / 2020 toggle (top-right) ----
   controls = f"""
   <div style="position:fixed;top:10px;right:10px;z-index:9999;
     background:white;padding:6px 8px;border:1px solid #aaa;
     border-radius:5px;width:150px;box-shadow:0 1px 4px #999;font:11px Arial;">
     <div style="font-weight:bold;text-align:center;margin-bottom:5px;
       line-height:1.2;">{title}</div>
     <div style="display:flex;border:1px solid #2b6cb0;border-radius:4px;overflow:hidden;">
       <button type="button" class="year-btn" data-year="2010"
         style="flex:1;padding:3px 0;border:0;cursor:pointer;font:bold 12px Arial;">2010</button>
       <button type="button" class="year-btn" data-year="2020"
         style="flex:1;padding:3px 0;border:0;border-left:1px solid #2b6cb0;
         cursor:pointer;font:bold 12px Arial;">2020</button>
     </div>
   </div>
   """
   m.get_root().html.add_child(Element(controls))


   script = f"""
   <script>
   document.addEventListener('DOMContentLoaded', function() {{
     var mapObject = {m.get_name()};
     var layers = {{ "2010": {layer_vars[2010]}, "2020": {layer_vars[2020]} }};
     var buttons = document.querySelectorAll('.year-btn');


     function showYear(year) {{
       Object.keys(layers).forEach(function(y) {{
         if (mapObject.hasLayer(layers[y])) mapObject.removeLayer(layers[y]);
       }});
       layers[year].addTo(mapObject);
       buttons.forEach(function(b) {{
         var active = b.dataset.year === String(year);
         b.style.background = active ? '#2b6cb0' : '#ffffff';
         b.style.color = active ? '#ffffff' : '#2b6cb0';
       }});
     }}


     buttons.forEach(function(b) {{
       b.addEventListener('click', function() {{ showYear(b.dataset.year); }});
     }});
     showYear("2010");
   }});
   </script>
   """
   m.get_root().html.add_child(Element(script))


   m.fit_bounds([[37.70, -122.52], [37.82, -122.35]])
   return m
