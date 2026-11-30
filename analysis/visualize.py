"""Figures used by the original production workflow, Census comparison and RQ4."""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.colors import BoundaryNorm
from matplotlib.patches import Patch
from matplotlib.ticker import StrMethodFormatter

# Original production plots (original names and arguments)

def plot_housing_map(tract_production):
    """Figure 1: Net housing additions map."""
    fig, ax = plt.subplots(figsize=(9, 10))
    
    tract_production.plot(
        column="net_units_added_2005_2025",
        cmap="Blues",
        vmin=0,
        legend=True,
        legend_kwds={"shrink": 0.6, "label": "Net Housing Units"},
        ax=ax,
        edgecolor="lightgray",
        linewidth=0.4
    )

    tract_production[tract_production["net_units_added_2005_2025"] < 0 ].plot(ax=ax, color="indianred", edgecolor="lightgray")

    ax.set_xlim(-122.53, -122.34)
    ax.set_ylim(37.69, 37.84)

    ax.set_title("Net Housing Additions by Census Tract (2005-2025)\nRed = Net Housing Losses",fontsize=14)
    ax.set_axis_off()

    plt.figtext(0.5, -0.02, "Figure 1. Net housing additions were concentrated in eastern San Francisco during 2005–2025. Darker blue represents larger net increases in housing units, while red identifies census tracts with net housing losses.",
                ha="center", fontsize=9)
    plt.tight_layout()
    plt.savefig("historical_net_additions_map.png", dpi=300, bbox_inches="tight")
    plt.show()


def plot_group_comparison(group_comparison, unassigned_net_units):
    """Figure 2: Net housing additions by recent income and renter-share groups."""
    fig, axes = plt.subplots(1, 2, figsize=(13, 6), sharey=True)

    for ax, dimension, order, title in [
        (axes[0], "income", ["low", "middle", "high", "unclassified"], "By income"),
        (axes[1], "renter", ["low_renter", "middle_renter", "high_renter", "unclassified"], "By renter share")
    ]:
        subset = group_comparison.loc[group_comparison["dimension"] == dimension].set_index("group").reindex(order)
        bars = ax.bar([0, 1, 2, 3], subset["net_units"], color=["lightgray", "lightgray", "steelblue", "whitesmoke"], edgecolor="gray")
        ax.set_xticks([0, 1, 2, 3], ["Low", "Middle", "High", "Unclassified"])
        ax.set_title(title)
        ax.set_ylabel("Net housing units" if dimension == "income" else "")

        for bar, units, share in zip(bars, subset["net_units"], subset["share_city_net_pct"]):
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height(),
                    f"{units:,.0f}\n{share:.1f}%", ha="center", va="bottom", fontsize=9)

    fig.suptitle("Net Housing Additions by 2020-2024 ACS Groups (2005-2025)", fontsize=14)
    fig.text(0.5, 0.01, f"Figure 2.Net housing additions during 2005–2025 were highest in the highest-income and highest-renter-share tract groups, classified using 2020–2024 ACS estimates.\nUnassigned to any tract: {unassigned_net_units:,.0f} signed net units (not shown in bars).", ha="center", fontsize=9)
    plt.tight_layout(rect=[0, 0.05, 1, 0.94])
    plt.savefig("housing_additions_by_acs_groups.png", dpi=300, bbox_inches="tight")
    plt.show()


def plot_net_additions_distribution(tract_production):
    """Figure 3: Distribution of 2005-2025 net housing additions across tracts"""
    sns.set_theme(style="whitegrid")
    plt.figure(figsize=(10, 6))
    sns.histplot(tract_production["net_units_added_2005_2025"],bins=30, kde=True, color="steelblue", edgecolor="black")

    plt.title("Distribution of Net Housing Additions Across SF Census Tracts (2005-2025)", fontsize=14, fontweight="bold", pad=15)
    plt.xlabel("Net Housing Additions per Tract (Units)", fontsize=12)
    plt.ylabel("Number of Census Tracts (Count)", fontsize=12)

    plt.figtext(0.5, -0.03,
        "Figure 3. Net housing additions across San Francisco census tracts, 2005–2025, were strongly right-skewed: most tracts recorded small increases, while a few experienced much larger additions.",
        wrap=True, horizontalalignment="center", fontsize=10, fontstyle="italic")

    plt.tight_layout()
    plt.savefig("net_housing_additions_distribution.png", dpi=300, bbox_inches="tight")
    plt.show()


def plot_top_tracts(tract_production):
    """Figure 4: Top 10 Tracts by Net Housing Additions"""
    top_growth = tract_production.nlargest(10, "net_units_added_2005_2025")
    plt.figure(figsize=(11, 6))
    plt.barh(
        y=top_growth["GEOID"].astype(str),
        width=top_growth["net_units_added_2005_2025"],
        color="darkorange", edgecolor="black"
    )
    plt.gca().invert_yaxis()
    plt.title("Top 10 San Francisco Census Tracts by Net Housing Additions (2005-2025)", fontsize=14, fontweight="bold", pad=15)
    plt.xlabel("Net Housing Additions (Units)", fontsize=12)
    plt.ylabel("Census Tract GEOID", fontsize=12)
    plt.figtext(0.5, -0.04,
        "Figure 4. Top ten San Francisco census tracts by net housing additions, 2005–2025. Tract 06075060701 recorded the largest net increase, with 4,251 units.",
        wrap=True, horizontalalignment="center", fontsize=10, fontstyle="italic")
    plt.tight_layout()
    plt.savefig("top_10_net_housing_additions_tracts.png", dpi=300, bbox_inches="tight")
    plt.show()


def plot_annual_group_comparison(annual, group_column, filename):
    """Three annual trends using the same income or renter-share groups as Step 7."""
    if group_column == "income_group":
        groups = ["low", "middle", "high"]
        labels = ["Low income", "Middle income", "High income"]
        title = "Annual net housing additions by neighborhood income"
    else:
        groups = ["low_renter", "middle_renter", "high_renter"]
        labels = ["Low renter share", "Middle renter share", "High renter share"]
        title = "Annual net housing additions by neighborhood renter share"

    fig, ax = plt.subplots(figsize=(11, 6))
    colors = ["#2474A8", "#218477", "#D47A36"]
    for group, label, color in zip(groups, labels, colors):
        ax.plot(annual.index, annual[group], marker="o", markersize=4.5,
                linewidth=2, color=color, label=label)

    ax.set_xticks(range(2005, 2026, 2))
    ax.set_xlim(2004.7, 2025.3)
    ax.set_xlabel("Completion year")
    ax.set_ylabel("Net housing units completed")
    ax.set_title(title + "\nSan Francisco, 2005–2025", loc="left", fontsize=15)
    ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    ax.grid(False)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.axhline(0, color="gray", linewidth=0.8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=3, frameon=False)
    fig.text(0.5, 0.025, "Groups use 2020–2024 ACS estimates for all years; unclassified and unassigned records are excluded from the three lines.",
             ha="center", fontsize=9)
    fig.tight_layout(rect=[0, 0.14, 1, 1])
    fig.savefig(filename, dpi=200, bbox_inches="tight")
    plt.show()

# Census plots (separate names where the original arguments differ)

def plot_census_housing_map(tracts_2010, tracts_2020, column, label, filename, title="San Francisco housing density: 2010 vs. 2020"):
    # Use each year's original geometry and the same color breaks for both maps.
    values = pd.concat([tracts_2010[column], tracts_2020[column]]).dropna()
    positive = values[values > 0]
    breaks = [0] + positive.quantile([0.2, 0.4, 0.6, 0.8, 1]).tolist()
    breaks = sorted(set(breaks))
    cmap = plt.get_cmap("OrRd", len(breaks) - 1)
    norm = BoundaryNorm(breaks, cmap.N)
    fig, axes = plt.subplots(1, 2, figsize=(13, 6.5))
    for ax, tracts, year in [(axes[0], tracts_2010, 2010), (axes[1], tracts_2020, 2020)]:
        tracts.plot(ax=ax, column=column, cmap=cmap, norm=norm, edgecolor="gray", linewidth=0.3,
                    missing_kwds={"color": "lightgray"})
        ax.set_xlim(-122.52, -122.35)
        ax.set_ylim(37.70, 37.82)
        ax.set_title(str(year))
        ax.set_axis_off()

    colorbar = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap), ax=axes, orientation="horizontal",
                            fraction=0.06, pad=0.06, ticks=breaks, format=StrMethodFormatter("{x:,.0f}"))
    colorbar.set_label(label)
    fig.suptitle(title, fontsize=16)
    fig.text(0.5, 0.02, "Each year's shoreline-clipped tract map; common color breaks; mainland view. Gray = no valid denominator.", ha="center", fontsize=9)
    fig.subplots_adjust(top=0.90, bottom=0.17, wspace=0.08)
    fig.savefig(filename, dpi=200, bbox_inches="tight")
    plt.show()


def plot_census_group_comparison(income, renter, column, title, ylabel, filename, decimals=1):
    # Compare fixed 2010 income and renter-share groups using the same y scale.
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), sharey=True)
    for ax, table, field, order, name in [
        (axes[0], income, "income_group", ["low", "middle", "high"], "By income"),
        (axes[1], renter, "renter_group", ["low_renter", "middle_renter", "high_renter"], "By renter share")]:
        table = table.set_index(field).reindex(order)
        bars = ax.bar(["Low", "Middle", "High"], table[column], color="#4982a7")
        for bar, value in zip(bars, table[column]):
            if pd.notna(value):
                ax.text(bar.get_x() + bar.get_width() / 2, value, f"{value:,.{decimals}f}", ha="center", va="bottom" if value >= 0 else "top")
        ax.axhline(0, color="black", linewidth=0.7)
        ax.set_title(name)
        ax.set_ylabel(ylabel)
        ax.margins(y=0.2)
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle(title, fontsize=15)
    fig.text(0.5, 0.025, "2010–2020 comparable areas; groups defined by 2006–2010 ACS. Ratios use aggregated housing and population totals. Unclassified areas are in the tables only.", ha="center", fontsize=9)
    fig.tight_layout(rect=[0, 0.08, 1, 0.92])
    fig.savefig(filename, dpi=200, bbox_inches="tight")
    plt.show()


def plot_snapshot_comparison(income, renter, column, ylabel, filename):
    # Compare native-year snapshots; the groups do not contain the same areas.
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), sharey=True)
    for ax, table, field, order, title in [
        (axes[0], income, "income_group", ["low", "middle", "high"], "By income"),
        (axes[1], renter, "renter_group", ["low_renter", "middle_renter", "high_renter"], "By renter share")]:
        table = table.pivot(index=field, columns="year", values=column).reindex(order)
        table.index = ["Low", "Middle", "High"]
        table.plot(kind="bar", ax=ax, color=["#6a9bc2", "#c96a40"], rot=0)
        ax.set_xlabel("")
        ax.set_ylabel(ylabel)
        ax.set_title(title)
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle(ylabel + " by year-specific ACS groups", fontsize=15)
    fig.text(0.5, 0.025, "Each year uses its own boundaries and ACS groups. These are snapshots, not growth rates. Unclassified areas are in the tables only.", ha="center", fontsize=9)
    fig.tight_layout(rect=[0, 0.08, 1, 0.92])
    fig.savefig(filename, dpi=200, bbox_inches="tight")
    plt.show()


def plot_growth_map(tracts_2010, master, filename, column="net_units_per_km2",
                    title="Net housing change per land km², 2010–2020",
                    label="Net units / 2010 land km²"):
    # Use original 2010 polygons only to display the comparable-area change.
    change = master[["GEOID_2010", column]].rename(columns={"GEOID_2010": "GEOID"})
    mapped = tracts_2010.merge(change, on="GEOID", how="left")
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
    ax.set_xlim(-122.52, -122.35)
    ax.set_ylim(37.70, 37.82)
    ax.set_axis_off()
    ax.set_title(title, fontsize=15)
    ax.legend(handles=legend, loc="upper center", bbox_to_anchor=(0.5, 0), ncol=2, title=label, frameon=False)
    fig.text(0.5, 0.015, "Comparable 2010 areas; full 2020 successor counts; positive values in five quantile groups; blue = net loss.", ha="center", fontsize=9)
    fig.tight_layout(rect=[0, 0.12, 1, 0.97])
    fig.savefig(filename, dpi=200, bbox_inches="tight")
    plt.show()


def plot_growth_distribution(master, column, xlabel, filename):
    # Keep the full distribution and preserve negative growth.
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.hist(master[column].dropna(), bins=25, color="#4982a7", edgecolor="white")
    ax.set_xlabel(xlabel)
    ax.set_ylabel("Number of comparable 2010 areas")
    ax.set_title("Distribution of housing growth, 2010–2020")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(filename, dpi=200, bbox_inches="tight")
    plt.show()


def plot_census_top_tracts(top, bottom, column, xlabel, filename):
    # Show both groups on one scale. Keep the signed values and common zero line.
    table = pd.concat([top, bottom]).drop_duplicates(subset="GEOID_2010").sort_values(column)
    colors = []
    for value in table[column]:
        if value >= 0:
            colors.append("#4982a7")
        else:
            colors.append("#c96a40")
    fig, ax = plt.subplots(figsize=(11, 8))
    bars = ax.barh(table["tract_name"], table[column], color=colors)
    ax.axvline(0, color="black", linewidth=0.7)
    ax.bar_label(bars, fmt="%.1f", padding=3)
    ax.margins(x=0.14)
    ax.set_xlabel(xlabel)
    ax.set_title("Highest and lowest housing growth rates, 2010–2020", fontsize=14)
    ax.spines[["top", "right"]].set_visible(False)
    fig.text(0.5, 0.02, "Comparable areas with positive initial housing stock. Small initial stocks can produce extreme rates.", ha="center", fontsize=9)
    fig.tight_layout(rect=[0, 0.06, 1, 1])
    fig.savefig(filename, dpi=200, bbox_inches="tight")
    plt.show()

# RQ4: land-use plots

def plot_landuse_composition(summary, filename):
    ax = summary[["share_2004", "share_2023"]].rename(columns={"share_2004": "2004", "share_2023": "2023"}).plot.bar(figsize=(12, 5), rot=30)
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
    for i in range(len(matrix.index)):
        for j in range(len(matrix.columns)):
            value = matrix.iloc[i, j]
            ax.text(j, i, f"{value:,}", ha="center", va="center", color="white" if value > matrix.values.max()/2 else "black")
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
