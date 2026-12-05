
"""
Visualization module for Egyptian Food Price Monitor.

Generates six figures from the transformed monthly dataset.
All figures are saved automatically in reports/figures/.
"""

from pathlib import Path
import math

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.patches import Patch


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = (
    PROJECT_ROOT / "data" / "interim" / "monthly_prices.csv"
)
RAW_DIR = PROJECT_ROOT / "data" / "raw"
CLEANED_FILE = PROJECT_ROOT / "data" / "interim" / "cleaned_prices.csv"
SERIES_BREAKDOWN_FILE = (
    PROJECT_ROOT / "data" / "interim" / "series_breakdown.csv"
)
RAW_PRICE_FILES = (
    "fao_raw_kg.csv",
    "fao_raw_unit.csv",
    "fao_raw_liter.csv",
)

FIGURES_DIR = PROJECT_ROOT / "reports" / "figures"

# Minimum observed months for a year to appear in the annual chart.
MIN_MONTHS_PER_YEAR = 6


def load_monthly_data():
    """Load the transformed monthly dataset."""

    df = pd.read_csv(INPUT_FILE)

    df["month"] = pd.to_datetime(df["month"])

    return df


def _prepare_monthly_data(df):
    """Return a validated copy of a monthly price frame."""
    required = [
        "month", "commodity", "market", "price_type", "standard_unit",
        "monthly_median_price", "yoy_change_pct",
    ]
    missing = [column for column in required if column not in df.columns]
    if missing:
        raise ValueError(f"Monthly price data is missing columns: {missing}")

    result = df.copy()
    result["month"] = pd.to_datetime(result["month"], errors="coerce")
    if result["month"].isna().any():
        raise ValueError("Monthly price data contains invalid month values.")
    return result


def load_preclean_long_data():
    """Rebuild the raw FAO observations as a long table, without writing files."""
    metadata = pd.read_csv(SERIES_BREAKDOWN_FILE)
    metadata_keys = ["source_file", "source_column"]
    if metadata.duplicated(metadata_keys).any():
        raise ValueError("Series metadata contains duplicate source keys.")

    long_frames = []
    for file_name in RAW_PRICE_FILES:
        file_path = RAW_DIR / file_name
        if not file_path.exists():
            raise FileNotFoundError(file_path)

        raw = pd.read_csv(file_path).reset_index(drop=True)
        required_ids = ["iso3_country_code", "Date"]
        missing_ids = [column for column in required_ids if column not in raw]
        if missing_ids:
            raise ValueError(f"{file_name} is missing columns: {missing_ids}")

        price_columns = [
            column for column in raw.columns
            if column not in required_ids
        ]
        raw["raw_row_id"] = np.arange(1, len(raw) + 1)
        long = raw.melt(
            id_vars=["raw_row_id", "iso3_country_code", "Date"],
            value_vars=price_columns,
            var_name="source_column",
            value_name="price",
        )
        long["source_file"] = file_name
        long["raw_price"] = long["price"]
        long["raw_date"] = long["Date"]
        long["raw_country_code"] = long["iso3_country_code"]
        long_frames.append(long)

    preclean = pd.concat(long_frames, ignore_index=True)
    preclean = preclean.merge(
        metadata,
        on=metadata_keys,
        how="left",
        validate="many_to_one",
        indicator=True,
    )
    unmatched = preclean["_merge"].ne("both")
    if unmatched.any():
        examples = preclean.loc[unmatched, metadata_keys].head().to_dict("records")
        raise ValueError(f"Raw series lack metadata: {examples}")
    return preclean.drop(columns="_merge")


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


def create_missing_value_comparison(preclean_df, cleaned_df):
    """Compare missing percentages for fields shared by both cleaning stages."""
    common_columns = [
        column for column in preclean_df.columns
        if column in cleaned_df.columns and column != "_merge"
    ]
    if not common_columns:
        raise ValueError("No common columns are available for missingness comparison.")

    before_pct = preclean_df[common_columns].isna().mean().mul(100)
    after_pct = cleaned_df[common_columns].isna().mean().mul(100)
    y = np.arange(len(common_columns))
    height = 0.36

    fig_height = max(6, 0.38 * len(common_columns))
    fig, ax = plt.subplots(figsize=(12, fig_height))
    ax.barh(
        y - height / 2,
        before_pct.to_numpy(),
        height=height,
        label=f"Before cleaning (n={len(preclean_df):,})",
        color="#4C78A8",
    )
    ax.barh(
        y + height / 2,
        after_pct.to_numpy(),
        height=height,
        label=f"After cleaning (n={len(cleaned_df):,})",
        color="#F58518",
    )
    ax.set_yticks(y)
    ax.set_yticklabels(common_columns)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel("Missing values (%)")
    ax.set_ylabel("Shared data column")
    ax.set_title("Missing-Value Percentage Before and After Cleaning")
    ax.grid(axis="x", alpha=0.3)
    ax.legend()
    fig.text(
        0.5,
        0.01,
        "Missing-price rows are excluded, not imputed; iso3_country_code is filled as EGY from country metadata, while raw_country_code preserves the original source value.",
        ha="center",
        fontsize=9,
    )
    fig.tight_layout(rect=[0, 0.035, 1, 1])
    save_figure(fig, "07_missing_values_before_after.png")


def _normalized_units(values):
    """Normalize source unit labels to the output unit labels."""
    return (
        values.astype("string")
        .str.strip()
        .str.lower()
        .replace({"1 unit": "unit"})
    )


def create_price_distribution_comparison(preclean_df, cleaned_df):
    """Compare raw and cleaned price distributions within standard units."""
    required_preclean = ["price", "unit"]
    required_cleaned = ["standard_price", "standard_unit"]
    for frame, required, label in [
        (preclean_df, required_preclean, "Pre-cleaning data"),
        (cleaned_df, required_cleaned, "Cleaned data"),
    ]:
        missing = [column for column in required if column not in frame.columns]
        if missing:
            raise ValueError(f"{label} is missing columns: {missing}")

    pre_units = _normalized_units(preclean_df["unit"])
    cleaned_units = _normalized_units(cleaned_df["standard_unit"])
    units = sorted(
        set(pre_units.dropna().astype(str))
        | set(cleaned_units.dropna().astype(str))
    )
    if not units:
        raise ValueError("No standard units are available for price distributions.")

    fig, axes = plt.subplots(
        1,
        len(units),
        figsize=(6 * len(units), 5),
        squeeze=False,
    )
    axes = axes.flat

    for ax, unit in zip(axes, units):
        before = pd.to_numeric(
            preclean_df.loc[pre_units.eq(unit), "price"], errors="coerce"
        ).replace([np.inf, -np.inf], np.nan).dropna().to_numpy()
        after = pd.to_numeric(
            cleaned_df.loc[cleaned_units.eq(unit), "standard_price"], errors="coerce"
        ).replace([np.inf, -np.inf], np.nan).dropna().to_numpy()

        valid_arrays = [values for values in (before, after) if len(values)]
        if not valid_arrays:
            ax.set_visible(False)
            continue
        combined = np.concatenate(valid_arrays)

        bins = np.histogram_bin_edges(combined, bins="auto")
        if len(bins) < 2:
            value = float(combined[0])
            padding = max(abs(value) * 0.05, np.finfo(float).eps)
            bins = np.array([value - padding, value + padding])

        if len(before):
            ax.hist(
                before,
                bins=bins,
                histtype="step",
                linewidth=1.8,
                linestyle="--",
                color="#4C78A8",
                label=f"Before cleaning (n={len(before):,})",
            )
        if len(after):
            ax.hist(
                after,
                bins=bins,
                histtype="step",
                linewidth=1.8,
                color="#F58518",
                label=f"After cleaning (n={len(after):,})",
            )

        ax.set_title(unit.capitalize())
        ax.set_xlabel(f"Price (EGP / {unit})")
        ax.set_ylabel("Observation count")
        ax.grid(True, alpha=0.3)
        ax.legend()

    fig.suptitle("Price Distribution Before and After Cleaning by Unit", fontsize=15)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    save_figure(fig, "08_price_distribution_before_after.png")


def create_merge_match_status(integration_report):
    """Plot the main monthly-to-cleaned merge outcomes from its report."""
    try:
        report = integration_report["price_integration"]
        labels = ["Matched", "Monthly only", "Cleaned only"]
        keys = ["matched_records", "monthly_only_records", "cleaned_only_records"]
        values = [int(report[key]) for key in keys]
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError("Integration report lacks the main merge counts.") from error

    if any(value < 0 for value in values):
        raise ValueError("Merge counts cannot be negative.")

    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.bar(labels, values, color=["#59A14F", "#E15759", "#F28E2B"])
    ax.set_ylabel("Rows")
    ax.set_title("Main Merge: Matched and One-Side-Only Rows")
    ax.grid(axis="y", alpha=0.3)
    for bar, value in zip(bars, values):
        ax.annotate(
            f"{value:,}",
            (bar.get_x() + bar.get_width() / 2, bar.get_height()),
            xytext=(0, 3),
            textcoords="offset points",
            ha="center",
            va="bottom",
        )
    fig.tight_layout()
    save_figure(fig, "09_main_merge_match_status.png")


def create_wheat_rice_retail_trends(monthly_df):
    """Plot retail monthly prices for wheat flour and both rice series."""
    required = [
        "month", "commodity", "price_type", "market",
        "standard_unit", "monthly_median_price",
    ]
    missing = [column for column in required if column not in monthly_df.columns]
    if missing:
        raise ValueError(f"Monthly price data is missing columns: {missing}")

    target_commodities = {
        "Wheat (flour)",
        "Rice (packaged)",
        "Rice (unpackaged)",
    }
    data = monthly_df.loc[
        monthly_df["price_type"].astype("string").str.upper().eq("RETAIL")
        & monthly_df["commodity"].isin(target_commodities)
    ].copy()
    found = set(data["commodity"].dropna().unique())
    missing_commodities = sorted(target_commodities - found)
    if missing_commodities:
        raise ValueError(
            f"No retail observations found for required series: {missing_commodities}"
        )

    fig, ax = plt.subplots(figsize=(12, 6))
    for (commodity, market, unit), group in data.groupby(
        ["commodity", "market", "standard_unit"], dropna=False
    ):
        series = monthly_series(group, "monthly_median_price")
        label = f"{commodity} — {market} ({unit})"
        series.plot(ax=ax, label=label)

    ax.set_title("Wheat Flour and Rice Retail Prices Over Time")
    ax.set_xlabel("Month")
    ax.set_ylabel("Monthly median price (EGP per standard unit)")
    ax.tick_params(axis="x", rotation=35)
    ax.grid(True, alpha=0.3)
    ax.legend(title="Commodity — market (unit)", bbox_to_anchor=(1.02, 1), loc="upper left")
    fig.tight_layout()
    save_figure(fig, "10_wheat_flour_rice_retail_trends.png")


def create_unit_conversion_comparison(cleaned_df):
    """Overlay raw and standardized price box plots without mixing units."""
    required = [
        "commodity", "market", "price_type", "raw_price", "standard_price",
        "standard_unit", "conversion_factor",
    ]
    missing = [column for column in required if column not in cleaned_df.columns]
    if missing:
        raise ValueError(f"Cleaned data is missing columns: {missing}")

    data = cleaned_df.copy()
    for column in ["raw_price", "standard_price", "conversion_factor"]:
        data[column] = pd.to_numeric(data[column], errors="coerce")
    data = data.replace([np.inf, -np.inf], np.nan)
    group_columns = ["price_type", "market", "standard_unit"]
    panels = list(data.groupby(group_columns, dropna=False))
    if not panels:
        raise ValueError("No cleaned observations are available for unit comparison.")

    fig, axes = plt.subplots(
        len(panels),
        1,
        figsize=(max(12, min(18, 0.9 * data["commodity"].nunique() + 6)), 4.6 * len(panels)),
        squeeze=False,
    )
    legend_handles = [
        Patch(facecolor="white", edgecolor="#4C566A", linestyle="--", label="Raw price"),
        Patch(facecolor="#4C78A8", edgecolor="#4C78A8", alpha=0.35, label="Standard price"),
    ]

    for ax, (keys, panel) in zip(axes.flat, panels):
        price_type, market, unit = keys
        commodities = sorted(panel["commodity"].dropna().unique())
        raw_values = []
        standard_values = []
        labels = []
        for commodity in commodities:
            group = panel.loc[panel["commodity"].eq(commodity)]
            raw = group["raw_price"].dropna().to_numpy()
            standard = group["standard_price"].dropna().to_numpy()
            if len(raw) or len(standard):
                raw_values.append(raw)
                standard_values.append(standard)
                labels.append(commodity)

        positions = np.arange(1, len(labels) + 1)
        if len(positions):
            standard_boxes = ax.boxplot(
                standard_values,
                positions=positions,
                widths=0.42,
                patch_artist=True,
                showfliers=False,
            )
            for box in standard_boxes["boxes"]:
                box.set_facecolor("#4C78A8")
                box.set_edgecolor("#2F5597")
                box.set_alpha(0.35)

            raw_boxes = ax.boxplot(
                raw_values,
                positions=positions,
                widths=0.62,
                patch_artist=True,
                showfliers=False,
            )
            for box in raw_boxes["boxes"]:
                box.set_facecolor("none")
                box.set_edgecolor("#4C566A")
                box.set_linestyle("--")
                box.set_linewidth(1.4)
            for median in raw_boxes["medians"]:
                median.set_color("#4C566A")
                median.set_linestyle("--")

            ax.set_xticks(positions)
            ax.set_xticklabels(labels, rotation=40, ha="right")

        ax.set_title(f"{price_type} — {market} — {unit}")
        ax.set_ylabel(f"Price (EGP / {unit})")
        ax.grid(axis="y", alpha=0.3)
        ax.legend(handles=legend_handles, loc="best")

    factors = data["conversion_factor"].dropna().unique()
    if len(factors) == 1 and np.isclose(factors[0], 1.0):
        fig.text(
            0.5,
            0.005,
            f"Observed conversion factor is {factors[0]:g}; raw and standardized distributions overlap.",
            ha="center",
            fontsize=9,
        )
    fig.suptitle("Prices by Commodity Before and After Unit Conversion", fontsize=15)
    fig.tight_layout(rect=[0, 0.025, 1, 0.97])
    save_figure(fig, "11_prices_before_after_unit_conversion.png")


def create_latest_month_yoy(monthly_df):
    """Plot latest-month retail YoY changes, leaving unavailable values missing."""
    required = ["month", "commodity", "market", "price_type", "yoy_change_pct"]
    missing = [column for column in required if column not in monthly_df.columns]
    if missing:
        raise ValueError(f"Monthly price data is missing columns: {missing}")

    data = monthly_df.loc[
        monthly_df["price_type"].astype("string").str.upper().eq("RETAIL")
    ].copy()
    if data.empty:
        raise ValueError("No retail data is available for the latest-month YoY chart.")

    latest_month = data["month"].max()
    latest = data.loc[data["month"].eq(latest_month)].copy()
    latest["yoy_change_pct"] = pd.to_numeric(
        latest["yoy_change_pct"], errors="coerce"
    )
    latest["chart_label"] = latest["commodity"].astype(str)
    if latest["market"].nunique(dropna=False) > 1:
        latest["chart_label"] += " — " + latest["market"].fillna("Unknown market").astype(str)
    if latest["chart_label"].duplicated().any() and "standard_unit" in latest.columns:
        latest["chart_label"] += " (" + latest["standard_unit"].fillna("unknown unit").astype(str) + ")"
    if latest["chart_label"].duplicated().any():
        raise ValueError("Latest-month YoY data has duplicate commodity labels.")

    available = latest.loc[latest["yoy_change_pct"].notna()].sort_values(
        "yoy_change_pct", ascending=True
    )
    unavailable = latest.loc[latest["yoy_change_pct"].isna()].sort_values(
        "chart_label"
    )
    ordered = pd.concat([available, unavailable], ignore_index=True)

    values = available["yoy_change_pct"].to_numpy(dtype=float)
    low = min(0.0, float(values.min())) if len(values) else 0.0
    high = max(0.0, float(values.max())) if len(values) else 0.0
    span = max(high - low, 1.0)
    x_min = low - 0.08 * span
    x_max = high + 0.18 * span

    fig_height = max(5, 0.38 * len(ordered))
    fig, ax = plt.subplots(figsize=(11, fig_height))
    positions = np.arange(len(ordered))
    available_labels = set(available["chart_label"])
    valid_mask = ordered["chart_label"].isin(available_labels)
    valid_positions = positions[valid_mask.to_numpy()]
    valid_values = ordered.loc[valid_mask, "yoy_change_pct"].to_numpy(dtype=float)
    bars = ax.barh(valid_positions, valid_values, color="#4C78A8")
    for bar, value in zip(bars, valid_values):
        offset = 3 if value >= 0 else -3
        ax.annotate(
            f"{value:.1f}%",
            (value, bar.get_y() + bar.get_height() / 2),
            xytext=(offset, 0),
            textcoords="offset points",
            ha="left" if value >= 0 else "right",
            va="center",
            fontsize=8,
        )

    for position, is_valid in zip(positions, valid_mask.to_numpy()):
        if not is_valid:
            ax.text(x_min + 0.01 * span, position, "N/A", va="center", fontsize=8)

    ax.set_yticks(positions)
    ax.set_yticklabels(ordered["chart_label"])
    ax.axvline(0, color="#555555", linewidth=0.9)
    ax.set_xlim(x_min, x_max)
    ax.set_xlabel("Year-over-year price change (%)")
    ax.set_ylabel("Commodity")
    ax.set_title(f"Retail YoY Price Change by Commodity — {latest_month:%B %Y}")
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    save_figure(fig, "12_latest_month_yoy_by_commodity.png")


def _load_integration_report():
    """Build merge counts for standalone visualization runs."""
    import yaml

    from src.integration import integrate_datasets, load_integration_data

    with open(PROJECT_ROOT / "config.yaml", "r", encoding="utf-8") as file:
        config = yaml.safe_load(file)
    datasets = load_integration_data(config)
    _, report = integrate_datasets(datasets)
    return report


def generate_visualizations(
    monthly_df=None,
    cleaned_df=None,
    integration_report=None,
):
    """Generate the original six figures and the six assignment figures."""
    if monthly_df is None:
        print("Loading monthly price data...")
        monthly_df = load_monthly_data()
    monthly_df = _prepare_monthly_data(monthly_df)

    if cleaned_df is None:
        cleaned_df = pd.read_csv(CLEANED_FILE)
    if integration_report is None:
        integration_report = _load_integration_report()

    print("Rebuilding raw FAO observations in memory...")
    preclean_df = load_preclean_long_data()
    print("Generating twelve visualizations...")

    # Preserve the existing figures and their filenames.
    create_monthly_price_trends(monthly_df)
    create_yoy_trends(monthly_df)
    create_annual_price_trends(monthly_df)
    create_yoy_heatmap(monthly_df)
    create_seasonal_patterns(monthly_df)
    create_latest_prices(monthly_df)

    # Required assignment figures.
    create_missing_value_comparison(preclean_df, cleaned_df)
    create_price_distribution_comparison(preclean_df, cleaned_df)
    create_merge_match_status(integration_report)
    create_wheat_rice_retail_trends(monthly_df)
    create_unit_conversion_comparison(cleaned_df)
    create_latest_month_yoy(monthly_df)

    expected_files = [
        "01_monthly_price_trends.png",
        "02_yoy_price_trends.png",
        "03_annual_price_trends.png",
        "04_yoy_heatmap.png",
        "05_seasonal_price_patterns.png",
        "06_latest_commodity_prices.png",
        "07_missing_values_before_after.png",
        "08_price_distribution_before_after.png",
        "09_main_merge_match_status.png",
        "10_wheat_flour_rice_retail_trends.png",
        "11_prices_before_after_unit_conversion.png",
        "12_latest_month_yoy_by_commodity.png",
    ]
    missing_files = [
        name for name in expected_files
        if not (FIGURES_DIR / name).is_file()
        or (FIGURES_DIR / name).stat().st_size == 0
    ]
    if missing_files:
        raise RuntimeError(f"Visualization outputs are missing or empty: {missing_files}")

    print("\nAll twelve visualizations generated successfully!")
    print(f"Figures saved in: {FIGURES_DIR}")
    return [FIGURES_DIR / name for name in expected_files]


if __name__ == "__main__":
    generate_visualizations()
