"""Unit tests for src.transformation.

These tests use small in-memory DataFrames and temporary CSV files.
They do not read or modify the project's real input/output datasets.
"""

import pandas as pd
import pytest

from src import transformation


@pytest.fixture
def sample_observations():
    """Two months in two consecutive years for one commodity."""
    return pd.DataFrame(
        {
            "Date": [
                "2024-01-05",
                "2024-01-20",
                "2025-01-10",
                "2024-02-03",
            ],
            "commodity": ["Tomatoes", "Tomatoes", "Tomatoes", "Tomatoes"],
            "market": ["National Average"] * 4,
            "price_type": ["RETAIL"] * 4,
            "standard_price": [10.0, 14.0, 18.0, 8.0],
            "standard_unit": ["kg"] * 4,
        }
    )


def test_load_cleaned_data_reads_valid_csv(tmp_path):
    csv_path = tmp_path / "cleaned.csv"
    pd.DataFrame(
        {
            "Date": ["2024-01-01"],
            "commodity": ["Tomatoes"],
            "market": ["National Average"],
            "price_type": ["RETAIL"],
            "standard_price": [10],
            "standard_unit": ["kg"],
        }
    ).to_csv(csv_path, index=False)

    result = transformation.load_cleaned_data(csv_path)

    assert len(result) == 1
    assert "standard_price" in result.columns


def test_load_cleaned_data_rejects_missing_required_columns(tmp_path):
    csv_path = tmp_path / "incomplete.csv"
    pd.DataFrame({"Date": ["2024-01-01"], "commodity": ["Tomatoes"]}).to_csv(
        csv_path, index=False
    )

    with pytest.raises(ValueError, match="Missing required columns"):
        transformation.load_cleaned_data(csv_path)


def test_prepare_dates_normalizes_dates_to_month_start(sample_observations):
    result = transformation.prepare_dates(sample_observations)

    assert result["month"].tolist() == [
        pd.Timestamp("2024-01-01"),
        pd.Timestamp("2024-01-01"),
        pd.Timestamp("2025-01-01"),
        pd.Timestamp("2024-02-01"),
    ]


def test_prepare_dates_converts_numeric_prices(sample_observations):
    sample_observations["standard_price"] = ["10", "14", "18", "8"]

    result = transformation.prepare_dates(sample_observations)

    assert pd.api.types.is_numeric_dtype(result["standard_price"])
    assert result["standard_price"].tolist() == [10, 14, 18, 8]


def test_prepare_dates_rejects_invalid_date(sample_observations):
    sample_observations.loc[0, "Date"] = "not-a-date"

    with pytest.raises(ValueError, match="observation dates are invalid"):
        transformation.prepare_dates(sample_observations)


@pytest.mark.parametrize("bad_price", [None, "not-a-number"])
def test_prepare_dates_rejects_missing_or_invalid_price(
    sample_observations, bad_price
):
    sample_observations["standard_price"] = (
        sample_observations["standard_price"].astype(object)
    )

    sample_observations.loc[0, "standard_price"] = bad_price

    with pytest.raises(
        ValueError,
        match="standardized prices are missing or invalid"
    ):
        transformation.prepare_dates(sample_observations)

def test_calculate_monthly_prices_calculates_median_and_count(sample_observations):
    prepared = transformation.prepare_dates(sample_observations)

    result = transformation.calculate_monthly_prices(prepared)
    january_2024 = result.loc[result["month"] == pd.Timestamp("2024-01-01")].iloc[0]

    assert january_2024["monthly_median_price"] == 12.0
    assert january_2024["observation_count"] == 2


def test_calculate_monthly_prices_keeps_groups_separate(sample_observations):
    prepared = transformation.prepare_dates(sample_observations)
    extra = prepared.iloc[[0]].copy()
    extra["market"] = "Other Market"
    extra["standard_price"] = 100.0
    prepared = pd.concat([prepared, extra], ignore_index=True)

    result = transformation.calculate_monthly_prices(prepared)
    january_2024 = result.loc[result["month"] == pd.Timestamp("2024-01-01")]

    assert len(january_2024) == 2
    assert set(january_2024["market"]) == {"National Average", "Other Market"}


def test_calculate_yoy_change_matches_same_month_previous_year():
    monthly = pd.DataFrame(
        {
            "month": pd.to_datetime(["2024-01-01", "2025-01-01"]),
            "commodity": ["Tomatoes", "Tomatoes"],
            "market": ["National Average", "National Average"],
            "price_type": ["RETAIL", "RETAIL"],
            "standard_unit": ["kg", "kg"],
            "monthly_median_price": [10.0, 15.0],
            "observation_count": [2, 3],
        }
    )

    result = transformation.calculate_yoy_change(monthly)
    current_year = result.loc[result["month"] == pd.Timestamp("2025-01-01")].iloc[0]

    assert current_year["previous_year_price"] == 10.0
    assert current_year["yoy_change_pct"] == 50.0


def test_calculate_yoy_change_is_missing_without_previous_year():
    monthly = pd.DataFrame(
        {
            "month": pd.to_datetime(["2025-01-01"]),
            "commodity": ["Tomatoes"],
            "market": ["National Average"],
            "price_type": ["RETAIL"],
            "standard_unit": ["kg"],
            "monthly_median_price": [15.0],
            "observation_count": [1],
        }
    )

    result = transformation.calculate_yoy_change(monthly)

    assert pd.isna(result.loc[0, "previous_year_price"])
    assert pd.isna(result.loc[0, "yoy_change_pct"])


def test_calculate_yoy_change_handles_zero_previous_price():
    monthly = pd.DataFrame(
        {
            "month": pd.to_datetime(["2024-01-01", "2025-01-01"]),
            "commodity": ["Tomatoes", "Tomatoes"],
            "market": ["National Average", "National Average"],
            "price_type": ["RETAIL", "RETAIL"],
            "standard_unit": ["kg", "kg"],
            "monthly_median_price": [0.0, 15.0],
            "observation_count": [1, 1],
        }
    )

    result = transformation.calculate_yoy_change(monthly)

    assert pd.isna(result.loc[1, "yoy_change_pct"])


def test_calculate_yoy_change_does_not_match_different_commodities():
    monthly = pd.DataFrame(
        {
            "month": pd.to_datetime(["2024-01-01", "2025-01-01"]),
            "commodity": ["Potatoes", "Tomatoes"],
            "market": ["National Average", "National Average"],
            "price_type": ["RETAIL", "RETAIL"],
            "standard_unit": ["kg", "kg"],
            "monthly_median_price": [10.0, 15.0],
            "observation_count": [1, 1],
        }
    )

    result = transformation.calculate_yoy_change(monthly)

    assert result["previous_year_price"].isna().all()
    assert result["yoy_change_pct"].isna().all()


def test_transform_data_writes_monthly_output(tmp_path, monkeypatch):
    input_path = tmp_path / "cleaned_prices.csv"
    output_path = tmp_path / "monthly_prices.csv"

    pd.DataFrame(
        {
            "Date": ["2024-01-05", "2024-01-20", "2025-01-10"],
            "commodity": ["Tomatoes"] * 3,
            "market": ["National Average"] * 3,
            "price_type": ["RETAIL"] * 3,
            "standard_price": [10.0, 14.0, 15.0],
            "standard_unit": ["kg"] * 3,
        }
    ).to_csv(input_path, index=False)

    monkeypatch.setattr(transformation, "INPUT_FILE", input_path)
    monkeypatch.setattr(transformation, "OUTPUT_FILE", output_path)

    transformation.transform_data()

    assert output_path.exists()
    output = pd.read_csv(output_path)
    assert len(output) == 2
    assert "monthly_median_price" in output.columns
    assert "yoy_change_pct" in output.columns

@pytest.mark.parametrize(
    "invalid_price",
    [0, -10, float("inf"), float("-inf")]
)
def test_prepare_dates_rejects_invalid_prices(invalid_price):
    df = pd.DataFrame({
        "Date": ["2025-01-15"],
        "commodity": ["Tomatoes"],
        "market": ["National Average"],
        "price_type": ["RETAIL"],
        "standard_price": [invalid_price],
        "standard_unit": ["kg"],
    })

    with pytest.raises(ValueError, match="invalid standardized prices"):
        transformation.prepare_dates(df)