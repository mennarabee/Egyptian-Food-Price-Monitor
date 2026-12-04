
"""
Visualization module for Egyptian Food Price Monitor.

Generates six figures from the transformed monthly dataset.
All figures are saved automatically in reports/figures/.
"""

from pathlib import Path
import math

import pandas as pd
import matplotlib.pyplot as plt


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = (
    PROJECT_ROOT / "data" / "interim" / "monthly_prices.csv"
)

FIGURES_DIR = PROJECT_ROOT / "reports" / "figures"


def load_monthly_data():
    """Load the transformed monthly dataset."""

    df = pd.read_csv(INPUT_FILE)

    df["month"] = pd.to_datetime(df["month"])

    return df


def save_figure(fig, filename):
    """Save a figure in the figures directory."""

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    output_path = FIGURES_DIR / filename

    fig.savefig(
        output_path,
        dpi=150,
        bbox_inches="tight"
    )

    plt.close(fig)

    print(f"Saved: {output_path.name}")


def create_monthly_price_trends(df):
    """Figure 1: Monthly price trends for each commodity."""

    commodities = sorted(df["commodity"].unique())

    columns = 3
    rows = math.ceil(len(commodities) / columns)

    fig, axes = plt.subplots(
        rows,
        columns,
        figsize=(17, rows * 3.5),
        squeeze=False
    )

    for ax, commodity in zip(axes.flat, commodities):

        subset = df[df["commodity"] == commodity]

        for unit, unit_data in subset.groupby("standard_unit"):

            unit_data = unit_data.sort_values("month")

            unit_data.plot(
                x="month",
                y="monthly_median_price",
                ax=ax,
                label=unit,
                legend=False
            )

        ax.set_title(commodity)
        ax.set_xlabel("Month")
        units = sorted(subset["standard_unit"].dropna().unique())

        unit_label = ", ".join(units)

        ax.set_ylabel(f"Median Price (EGP / {unit_label})")
        ax.tick_params(axis="x", rotation=45)
        ax.grid(True, alpha=0.3)

    for ax in axes.flat[len(commodities):]:
        ax.set_visible(False)

    fig.suptitle(
        "Monthly Food Price Trends in Egypt",
        fontsize=17
    )

    fig.tight_layout()

    save_figure(fig, "01_monthly_price_trends.png")


def create_yoy_trends(df):
    """Figure 2: Monthly year-over-year percentage changes."""

    yoy_data = df.dropna(subset=["yoy_change_pct"])

    commodities = sorted(yoy_data["commodity"].unique())

    columns = 3
    rows = math.ceil(len(commodities) / columns)

    fig, axes = plt.subplots(
        rows,
        columns,
        figsize=(17, rows * 3.5),
        squeeze=False
    )

    for ax, commodity in zip(axes.flat, commodities):

        subset = yoy_data[
            yoy_data["commodity"] == commodity
        ].sort_values("month")

        subset.plot(
            x="month",
            y="yoy_change_pct",
            ax=ax,
            legend=False
        )

        ax.axhline(0, linewidth=1)
        ax.set_title(commodity)
        ax.set_xlabel("Month")
        ax.set_ylabel("YoY Change (%)")
        ax.tick_params(axis="x", rotation=45)
        ax.grid(True, alpha=0.3)

    for ax in axes.flat[len(commodities):]:
        ax.set_visible(False)

    fig.suptitle(
        "Monthly Year-over-Year Food Price Changes",
        fontsize=17
    )

    fig.tight_layout()

    save_figure(fig, "02_yoy_price_trends.png")


def create_annual_price_trends(df):
    """Figure 3: Annual median price trends, separated by unit."""

    data = df.copy()

    data["year"] = data["month"].dt.year

    annual = (
        data.groupby(
            ["year", "commodity", "standard_unit"],
            as_index=False
        )
        .agg(
            annual_median_price=(
                "monthly_median_price", "median"
            )
        )
    )

    units = sorted(annual["standard_unit"].dropna().unique())

    fig, axes = plt.subplots(
        len(units),
        1,
        figsize=(13, 5 * len(units)),
        squeeze=False
    )

    for ax, unit in zip(axes.flat, units):

        subset = annual[annual["standard_unit"] == unit]

        pivot = subset.pivot(
            index="year",
            columns="commodity",
            values="annual_median_price"
        )

        pivot.plot(ax=ax, marker="o")

        ax.set_title(f"Annual Median Prices - {unit}")
        ax.set_xlabel("Year")
        ax.set_ylabel("Median Price (EGP)")
        ax.grid(True, alpha=0.3)
        ax.legend(
            title="Commodity",
            bbox_to_anchor=(1.02, 1),
            loc="upper left"
        )

    fig.suptitle(
        "Annual Food Price Trends",
        fontsize=17
    )

    fig.tight_layout()

    save_figure(fig, "03_annual_price_trends.png")


def create_yoy_heatmap(df):
    """Figure 4: Heatmap of average YoY changes by year."""

    data = df.dropna(subset=["yoy_change_pct"]).copy()

    data["year"] = data["month"].dt.year

    yearly_yoy = (
        data.groupby(
            ["commodity", "year"]
        )["yoy_change_pct"]
        .mean()
        .unstack()
    )

    fig, ax = plt.subplots(figsize=(15, 8))

    image = ax.imshow(
        yearly_yoy,
        aspect="auto",
        cmap="RdYlGn_r"
    )

    ax.set_xticks(range(len(yearly_yoy.columns)))
    ax.set_xticklabels(yearly_yoy.columns)

    ax.set_yticks(range(len(yearly_yoy.index)))
    ax.set_yticklabels(yearly_yoy.index)

    ax.set_xlabel("Year")
    ax.set_ylabel("Commodity")
    ax.set_title(
        "Average Year-over-Year Price Change by Commodity"
    )

    fig.colorbar(
        image,
        ax=ax,
        label="Average YoY Change (%)"
    )

    fig.tight_layout()

    save_figure(fig, "04_yoy_heatmap.png")


def create_seasonal_patterns(df):
    """Figure 5: Monthly seasonal price patterns."""

    data = df.copy()

    data["calendar_month"] = data["month"].dt.month

    # Normalize each commodity relative to its own average price.
    commodity_average = (
        data.groupby("commodity")["monthly_median_price"]
        .transform("mean")
    )

    data["price_index"] = (
        data["monthly_median_price"]
        / commodity_average
        * 100
    )

    seasonal = (
        data.groupby(
            ["calendar_month", "commodity"]
        )["price_index"]
        .mean()
        .unstack()
    )

    seasonal = seasonal.reindex(range(1, 13))

    seasonal.index = [
        "Jan", "Feb", "Mar", "Apr",
        "May", "Jun", "Jul", "Aug",
        "Sep", "Oct", "Nov", "Dec"
    ]

    fig, ax = plt.subplots(figsize=(14, 7))

    seasonal.plot(
        ax=ax,
        marker="o"
    )

    ax.axhline(100, linestyle="--", linewidth=1)

    ax.set_title("Seasonal Food Price Patterns")
    ax.set_xlabel("Calendar Month")
    ax.set_ylabel("Price Index (Average = 100)")
    ax.grid(True, alpha=0.3)

    ax.legend(
        title="Commodity",
        bbox_to_anchor=(1.02, 1),
        loc="upper left"
    )

    fig.tight_layout()

    save_figure(fig, "05_seasonal_price_patterns.png")


def create_latest_prices(df):
    """Figure 6: Latest available price for each commodity."""

    latest = (
        df.sort_values("month")
        .groupby("commodity", as_index=False)
        .tail(1)
    )

    units = sorted(latest["standard_unit"].dropna().unique())

    fig, axes = plt.subplots(
        len(units),
        1,
        figsize=(12, 4 * len(units)),
        squeeze=False
    )

    for ax, unit in zip(axes.flat, units):

        subset = latest[
            latest["standard_unit"] == unit
        ].sort_values("monthly_median_price")

        subset.plot(
            kind="barh",
            x="commodity",
            y="monthly_median_price",
            ax=ax,
            legend=False
        )

        ax.set_title(f"Latest Prices - {unit}")
        ax.set_xlabel("Median Price (EGP)")
        ax.set_ylabel("Commodity")
        ax.grid(axis="x", alpha=0.3)

    fig.suptitle(
        "Latest Available Food Prices by Commodity",
        fontsize=17
    )

    fig.tight_layout()

    save_figure(fig, "06_latest_commodity_prices.png")


def generate_visualizations():
    """Run all six visualization functions."""

    print("Loading monthly price data...")

    df = load_monthly_data()

    print("Generating six visualizations...")

    create_monthly_price_trends(df)
    create_yoy_trends(df)
    create_annual_price_trends(df)
    create_yoy_heatmap(df)
    create_seasonal_patterns(df)
    create_latest_prices(df)

    print("\nAll six visualizations generated successfully!")
    print(f"Figures saved in: {FIGURES_DIR}")


if __name__ == "__main__":
    generate_visualizations()