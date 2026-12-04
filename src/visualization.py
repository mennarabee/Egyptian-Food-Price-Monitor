
"""
Visualization module for Egyptian Food Price Monitor.

Generates six figures from the transformed monthly dataset.
All figures are saved automatically in reports/figures/.
"""

from pathlib import Path
import math

import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = (
    PROJECT_ROOT / "data" / "interim" / "monthly_prices.csv"
)

FIGURES_DIR = PROJECT_ROOT / "reports" / "figures"

# Minimum observed months for a year to appear in the annual chart.
MIN_MONTHS_PER_YEAR = 6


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


def monthly_series(data, column):
    """Return one column on a complete monthly index.

    Missing months become NaN, so plotted lines show a real break
    instead of a straight line drawn across the gap.
    """

    if data["month"].duplicated().any():
        raise ValueError(
            "Duplicate monthly records found. "
            "Expected one record per month."
        )
    series = data.set_index("month")[column].sort_index().asfreq("MS")

    # Start the line at the first real value.
    first = series.first_valid_index()

    return series.loc[first:]


def period_note(df):
    """Text such as '2026: data through Oct' for partial last years."""
    last = df["month"].max()

    return f"{last.year}: data through {last:%b}"


def create_monthly_price_trends(df):
    """Figure 1: Monthly price trends for each commodity."""

    if df.empty:
        print("No data available for monthly price trends. Skipping chart.")
        return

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

            monthly_series(
                unit_data, "monthly_median_price"
            ).plot(ax=ax, label=unit, legend=False)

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

    fig.tight_layout(rect=[0, 0, 1, 0.97])

    save_figure(fig, "01_monthly_price_trends.png")


def create_yoy_trends(df):
    """Figure 2: Monthly year-over-year percentage changes."""

    if df.empty or df["yoy_change_pct"].notna().sum() == 0:
        print("No valid YoY data available. Skipping chart.")
        return

    # Keep missing YoY months so gaps show as breaks, not straight lines.
    yoy_data = df

    commodities = sorted(
        df.loc[df["yoy_change_pct"].notna(), "commodity"].unique()
    )

    columns = 3
    rows = math.ceil(len(commodities) / columns)

    fig, axes = plt.subplots(
        rows,
        columns,
        figsize=(17, rows * 3.5),
        squeeze=False
    )

    for ax, commodity in zip(axes.flat, commodities):

        subset = yoy_data[yoy_data["commodity"] == commodity]

        monthly_series(
            subset, "yoy_change_pct"
        ).plot(ax=ax, legend=False)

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

    fig.tight_layout(rect=[0, 0, 1, 0.97])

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
            annual_median_price=("monthly_median_price", "median"),
            months_observed=("monthly_median_price", "count"),
        )
    )

    # Skip commodity-years with too few months to be representative.
    annual = annual[annual["months_observed"] >= MIN_MONTHS_PER_YEAR]

    if annual.empty:
        print("No annual data meets the minimum observation requirement. Skipping chart.")
        return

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
        ax.set_xlabel(f"Year ({period_note(df)})")

        # Beef is ~10x the other kg items, so use a log scale there.
        if unit == "kg":
            ax.set_yscale("log")
            ax.set_ylabel("Median Price (EGP, log scale)")
        else:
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

    fig.tight_layout(rect=[0, 0, 1, 0.95])

    save_figure(fig, "03_annual_price_trends.png")


def create_yoy_heatmap(df):
    """Figure 4: Heatmap of average YoY changes by year."""

    if df.empty or df["yoy_change_pct"].notna().sum() == 0:
        print("No valid YoY data available for heatmap. Skipping chart.")
        return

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

    # Fixed colour range with 0% in the middle, so one extreme cell
    # (Onions 2023) does not wash out every other cell.
    norm = TwoSlopeNorm(vmin=-50, vcenter=0, vmax=150)

    image = ax.imshow(
        yearly_yoy,
        aspect="auto",
        cmap="RdYlGn_r",
        norm=norm
    )

    # Mark an incomplete last year on the axis.
    last_month = df["month"].max()

    year_labels = [
        f"{year}\n(to {last_month:%b})"
        if year == last_month.year and last_month.month < 12
        else str(year)
        for year in yearly_yoy.columns
    ]

    ax.set_xticks(range(len(yearly_yoy.columns)))
    ax.set_xticklabels(year_labels)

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
        label="Average YoY Change (%)  (colour scale capped at 150%)",
        extend="max"
    )

    fig.tight_layout()

    save_figure(fig, "04_yoy_heatmap.png")


def trend_adjusted_index(df):
    """Monthly price relative to its own 12-month moving average.

    Dividing by the moving average removes the long-term price trend,
    so what remains is the repeating month-to-month pattern.
    """
    if df.empty:
        return pd.DataFrame(
            columns=["commodity", "calendar_month", "price_index"]
        )

    parts = []

    for commodity, group in df.groupby("commodity"):

        series = (
            group.set_index("month")["monthly_median_price"]
            .sort_index()
            .asfreq("MS")
        )

        trend = series.rolling(
            12, center=True, min_periods=9
        ).mean()

        parts.append(
            pd.DataFrame({
                "commodity": commodity,
                "calendar_month": series.index.month,
                "price_index": (series / trend * 100).to_numpy(),
            })
        )
    if not parts:
        return pd.DataFrame(
        columns=["commodity", "calendar_month", "price_index"]
    )

    return pd.concat(parts, ignore_index=True)


def create_seasonal_patterns(df):
    """Figure 5: Monthly seasonal price patterns (trend removed)."""

    if df.empty:
        print("No data available for seasonal patterns. Skipping chart.")
        return

    data = trend_adjusted_index(df)

    if data.empty or data["price_index"].notna().sum() == 0:
        print("No valid seasonal data available. Skipping chart.")
        return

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

    # tab20 has enough distinct colours for 13 commodities.
    seasonal.plot(
        ax=ax,
        marker="o",
        colormap="tab20"
    )

    ax.axhline(100, linestyle="--", linewidth=1)

    ax.set_title("Seasonal Food Price Patterns (trend removed)")
    ax.set_xlabel("Calendar Month")
    ax.set_ylabel("Price Index (12-month moving average = 100)")
    ax.set_xticks(range(12))
    ax.set_xticklabels(seasonal.index)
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

    if df.empty:
        print("No data available for latest prices. Skipping chart.")
        return

    latest = (
        df.sort_values("month")
        .groupby("commodity", as_index=False)
        .tail(1)
    )

    # State which month(s) "latest" refers to.
    dates = latest["month"].drop_duplicates().sort_values()

    if len(dates) == 1:
        date_label = f"{dates.iloc[0]:%b %Y}"
    else:
        date_label = f"{dates.iloc[0]:%b %Y} to {dates.iloc[-1]:%b %Y}"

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
        f"Latest Available Food Prices by Commodity ({date_label})",
        fontsize=17
    )

    fig.tight_layout(rect=[0, 0, 1, 0.95])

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