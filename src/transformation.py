
"""
Transformation module for Egyptian Food Price Monitor.

Responsibilities:
1. Parse observation dates.
2. Create a consistent monthly date field.
3. Calculate monthly median food prices.
4. Calculate year-over-year percentage changes.
5. Export the monthly dataset.
"""

from pathlib import Path
import numpy as np
import pandas as pd


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = PROJECT_ROOT / "data" / "interim" / "cleaned_prices.csv"
OUTPUT_FILE = PROJECT_ROOT / "data" / "interim" / "monthly_prices.csv"


def load_cleaned_data(file_path):
    """Load the cleaned food-price dataset."""
    df = pd.read_csv(file_path)

    required_columns = [
        "Date",
        "commodity",
        "market",
        "price_type",
        "standard_price",
        "standard_unit",
    ]

    missing_columns = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    return df


def prepare_dates(df):
    """Convert observation dates into consistent monthly dates."""
    df = df.copy()

    df["Date"] = pd.to_datetime(
        df["Date"],
        format="%Y-%m-%d",
        errors="coerce"
    )

    if df["Date"].isna().any():
        raise ValueError("Some observation dates are invalid.")

    # Represent every observation by the first day of its month.
    df["month"] = df["Date"].dt.to_period("M").dt.to_timestamp()

    df["standard_price"] = pd.to_numeric(
        df["standard_price"],
        errors="coerce"
    )

    if df["standard_price"].isna().any():
        raise ValueError("Some standardized prices are missing or invalid.")
    # Validate that all standardized prices are finite and positive.
    invalid_prices = (
        ~np.isfinite(df["standard_price"])
        | (df["standard_price"] <= 0)
    )

    if invalid_prices.any():
        raise ValueError(
            f"Found {invalid_prices.sum()} invalid standardized prices. "
            "Prices must be finite and greater than zero."
        )
    return df


def calculate_monthly_prices(df):
    """Calculate the monthly median price for each commodity group."""

    # Keep different commodities, markets, price types,
    # currencies, and standardized units separate.
    group_columns = [
        "month",
        "commodity",
        "market",
        "price_type",
        "standard_unit",
    ]

    # Preserve additional useful dimensions when available.
    for column in ["country", "currency"]:
        if column in df.columns:
            group_columns.append(column)

    monthly = (
        df.groupby(
            group_columns,
            as_index=False,
            dropna=False
        )
        .agg(
            monthly_median_price=("standard_price", "median"),
            observation_count=("standard_price", "count"),
        )
    )

    return monthly


def calculate_yoy_change(monthly):
    """Calculate year-over-year percentage change."""

    group_columns = [
        column for column in monthly.columns
        if column not in [
            "month",
            "monthly_median_price",
            "observation_count",
        ]
    ]

    # Prepare the corresponding month from the previous year.
    previous_year = monthly[
        group_columns + ["month", "monthly_median_price"]
    ].copy()

    previous_year["month"] = (
        previous_year["month"] + pd.DateOffset(years=1)
    )

    previous_year = previous_year.rename(
        columns={
            "monthly_median_price": "previous_year_price"
        }
    )

    # Match each month with the same month in the previous year.
    monthly = monthly.merge(
        previous_year,
        on=group_columns + ["month"],
        how="left",
        validate="one_to_one",
    )

    # Calculate percentage change.
    monthly["yoy_change_pct"] = (
        (
            monthly["monthly_median_price"]
            - monthly["previous_year_price"]
        )
        / monthly["previous_year_price"]
        * 100
    ).where(
        monthly["previous_year_price"].notna()
        & monthly["previous_year_price"].ne(0)
    )

    return monthly


def transform_data(cleaned_df=None):
    """Run the complete transformation process."""

    if cleaned_df is None:
        print("Loading cleaned food-price data...")
        df = load_cleaned_data(INPUT_FILE)
    else:
        print("Using cleaned food-price data from the current pipeline run...")
        df = cleaned_df.copy()

    print(f"Loaded {len(df)} records.")

    print("Preparing observation dates...")

    df = prepare_dates(df)

    print("Calculating monthly median prices...")

    monthly = calculate_monthly_prices(df)

    print("Calculating year-over-year changes...")

    monthly = calculate_yoy_change(monthly)

    monthly = monthly.sort_values(
        ["commodity", "month"]
    ).reset_index(drop=True)

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    monthly.to_csv(
        OUTPUT_FILE,
        index=False
    )

    print("\nTransformation completed successfully!")
    print(f"Monthly records generated: {len(monthly)}")
    print(f"Output saved to: {OUTPUT_FILE}")
    return monthly


if __name__ == "__main__":
    transform_data()
