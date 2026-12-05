"""Unit tests for src.visualization.

All tests use temporary files or in-memory data. They do not modify the
project's real monthly dataset or existing report figures.
"""

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
import pytest

from src import visualization


@pytest.fixture
def monthly_data():
    """Small monthly dataset with two commodities and a YoY comparison."""
    rows = [
        # Tomatoes: 2024 and 2025, including a missing month in 2024.
        ("2024-01-01", "Tomatoes", "kg", 10.0, None),
        ("2024-03-01", "Tomatoes", "kg", 12.0, None),
        ("2025-01-01", "Tomatoes", "kg", 15.0, 50.0),
        ("2025-03-01", "Tomatoes", "kg", 18.0, 50.0),
        # Milk: liters.
        ("2024-01-01", "Milk", "liter", 20.0, None),
        ("2024-02-01", "Milk", "liter", 21.0, None),
        ("2025-01-01", "Milk", "liter", 22.0, 10.0),
        ("2025-02-01", "Milk", "liter", 23.0, 9.5238),
    ]
    return pd.DataFrame(
        rows,
        columns=[
            "month",
            "commodity",
            "standard_unit",
            "monthly_median_price",
            "yoy_change_pct",
        ],
    ).assign(
        month=lambda frame: pd.to_datetime(frame["month"]),
        market="National Average",
        price_type="RETAIL",
        observation_count=1,
    )


def test_load_monthly_data_reads_csv_and_parses_month(tmp_path, monkeypatch):
    csv_path = tmp_path / "monthly_prices.csv"
    pd.DataFrame(
        {
            "month": ["2025-01-01"],
            "commodity": ["Tomatoes"],
            "standard_unit": ["kg"],
            "monthly_median_price": [15.0],
            "yoy_change_pct": [50.0],
        }
    ).to_csv(csv_path, index=False)
    monkeypatch.setattr(visualization, "INPUT_FILE", csv_path)

    result = visualization.load_monthly_data()

    assert result.loc[0, "month"] == pd.Timestamp("2025-01-01")
    assert pd.api.types.is_datetime64_any_dtype(result["month"])


def test_monthly_series_sorts_months_and_preserves_gaps():
    data = pd.DataFrame(
        {
            "month": pd.to_datetime(
                ["2025-03-01", "2025-01-01"]
            ),
            "price": [30.0, 10.0],
        }
    )

    result = visualization.monthly_series(data, "price")

    assert result.index.tolist() == [
        pd.Timestamp("2025-01-01"),
        pd.Timestamp("2025-02-01"),
        pd.Timestamp("2025-03-01"),
    ]
    assert pd.isna(result.loc[pd.Timestamp("2025-02-01")])


def test_period_note_uses_last_available_month(monthly_data):
    assert visualization.period_note(monthly_data) == "2025: data through Mar"


def test_trend_adjusted_index_returns_expected_columns(monthly_data):
    result = visualization.trend_adjusted_index(monthly_data)

    assert set(result.columns) == {
        "commodity",
        "calendar_month",
        "price_index",
    }
    assert set(result["commodity"]) == {"Tomatoes", "Milk"}
    assert result["calendar_month"].between(1, 12).all()


def test_trend_adjusted_index_does_not_modify_input(monthly_data):
    original = monthly_data.copy(deep=True)

    visualization.trend_adjusted_index(monthly_data)

    pd.testing.assert_frame_equal(monthly_data, original)


def test_save_figure_writes_file_and_closes_figure(tmp_path, monkeypatch):
    monkeypatch.setattr(visualization, "FIGURES_DIR", tmp_path)
    fig, ax = plt.subplots()
    ax.plot([1, 2], [3, 4])

    visualization.save_figure(fig, "test_figure.png")

    assert (tmp_path / "test_figure.png").exists()
    assert not plt.fignum_exists(fig.number)


@pytest.mark.parametrize(
    "function_name, expected_filename",
    [
        ("create_monthly_price_trends", "01_monthly_price_trends.png"),
        ("create_yoy_trends", "02_yoy_price_trends.png"),
        ("create_annual_price_trends", "03_annual_price_trends.png"),
        ("create_yoy_heatmap", "04_yoy_heatmap.png"),
        ("create_seasonal_patterns", "05_seasonal_price_patterns.png"),
        ("create_latest_prices", "06_latest_commodity_prices.png"),
    ],
)
def test_each_visualization_creates_its_figure(
    monthly_data, tmp_path, monkeypatch, function_name, expected_filename
):
    monkeypatch.setattr(visualization, "FIGURES_DIR", tmp_path)

    if function_name == "create_annual_price_trends":
        extra_rows = []

        for commodity, unit, price in [
            ("Tomatoes", "kg", 12.0),
            ("Milk", "liter", 21.0),
        ]:
            for month in [2, 3, 4, 5, 6]:
                if not (
                    (monthly_data["commodity"] == commodity)
                    & (monthly_data["month"] == pd.Timestamp(2024, month, 1))
                ).any():
                    extra_rows.append({
                        "month": pd.Timestamp(2024, month, 1),
                        "commodity": commodity,
                        "standard_unit": unit,
                        "monthly_median_price": price,
                        "yoy_change_pct": None,
                        "market": "National Average",
                        "price_type": "RETAIL",
                        "observation_count": 1,
                    })

        monthly_data = pd.concat(
            [monthly_data, pd.DataFrame(extra_rows)],
            ignore_index=True
        )
    elif function_name == "create_seasonal_patterns":
        extra_rows = []

        for month in range(1, 13):
            if not (
                (monthly_data["commodity"] == "Tomatoes")
                & (monthly_data["month"] == pd.Timestamp(2024, month, 1))
            ).any():
                extra_rows.append({
                    "month": pd.Timestamp(2024, month, 1),
                    "commodity": "Tomatoes",
                    "standard_unit": "kg",
                    "monthly_median_price": 10.0 + month,
                    "yoy_change_pct": None,
                    "market": "National Average",
                    "price_type": "RETAIL",
                    "observation_count": 1,
                })

        monthly_data = pd.concat(
            [monthly_data, pd.DataFrame(extra_rows)],
            ignore_index=True
        )

    function = getattr(visualization, function_name)
    function(monthly_data)

    output_file = tmp_path / expected_filename
    assert output_file.exists()
    assert output_file.stat().st_size > 0


def test_generate_visualizations_runs_all_twelve_functions(
    monthly_data, tmp_path, monkeypatch
):
    calls = []

    monkeypatch.setattr(visualization, "FIGURES_DIR", tmp_path)
    monkeypatch.setattr(
        visualization, "load_monthly_data", lambda: monthly_data.copy()
    )
    monkeypatch.setattr(
        visualization, "load_preclean_long_data", pd.DataFrame
    )

    visualization_functions = [
        ("create_monthly_price_trends", "01_monthly_price_trends.png"),
        ("create_yoy_trends", "02_yoy_price_trends.png"),
        ("create_annual_price_trends", "03_annual_price_trends.png"),
        ("create_yoy_heatmap", "04_yoy_heatmap.png"),
        ("create_seasonal_patterns", "05_seasonal_price_patterns.png"),
        ("create_latest_prices", "06_latest_commodity_prices.png"),
        ("create_missing_value_comparison", "07_missing_values_before_after.png"),
        ("create_price_distribution_comparison", "08_price_distribution_before_after.png"),
        ("create_merge_match_status", "09_main_merge_match_status.png"),
        ("create_wheat_rice_retail_trends", "10_wheat_flour_rice_retail_trends.png"),
        ("create_unit_conversion_comparison", "11_prices_before_after_unit_conversion.png"),
        ("create_latest_month_yoy", "12_latest_month_yoy_by_commodity.png"),
    ]
    for function_name, filename in visualization_functions:
        def record_call(*args, name=function_name, output=filename, **kwargs):
            calls.append(name)
            (tmp_path / output).write_bytes(b"mock figure")

        monkeypatch.setattr(visualization, function_name, record_call)

    result = visualization.generate_visualizations(
        cleaned_df=pd.DataFrame(),
        integration_report={},
    )

    expected_functions = [name for name, _ in visualization_functions]
    expected_paths = [tmp_path / filename for _, filename in visualization_functions]
    assert calls == expected_functions
    assert [calls.count(name) for name in expected_functions] == [1] * 12
    assert result == expected_paths

def test_monthly_price_trends_handles_empty_data(capsys):
    empty_data = pd.DataFrame()

    visualization.create_monthly_price_trends(empty_data)

    captured = capsys.readouterr()

    assert "No data available" in captured.out

@pytest.mark.parametrize(
    "data",
    [
        pd.DataFrame(),
        pd.DataFrame({"yoy_change_pct": [None, None]}),
    ],
)
def test_yoy_trends_handles_missing_data(data, capsys):
    visualization.create_yoy_trends(data)

    captured = capsys.readouterr()

    assert "No valid YoY data available" in captured.out

def test_annual_price_trends_handles_insufficient_data(capsys):
    data = pd.DataFrame({
        "month": pd.to_datetime([
            "2025-01-01",
            "2025-02-01",
            "2025-03-01",
        ]),
        "commodity": ["Tomatoes", "Tomatoes", "Tomatoes"],
        "standard_unit": ["kg", "kg", "kg"],
        "monthly_median_price": [10.0, 12.0, 15.0],
    })

    visualization.create_annual_price_trends(data)

    captured = capsys.readouterr()

    assert "No annual data meets the minimum observation requirement" in captured.out

@pytest.mark.parametrize(
    "data",
    [
        pd.DataFrame(),
        pd.DataFrame({
            "month": pd.to_datetime(["2025-01-01", "2025-02-01"]),
            "commodity": ["Tomatoes", "Milk"],
            "yoy_change_pct": [None, None],
        }),
    ],
)
def test_yoy_heatmap_handles_missing_data(data, capsys):
    visualization.create_yoy_heatmap(data)

    captured = capsys.readouterr()

    assert "No valid YoY data available for heatmap" in captured.out

def test_trend_adjusted_index_handles_empty_data():
    empty_data = pd.DataFrame(
        columns=["month", "commodity", "monthly_median_price"]
    )

    result = visualization.trend_adjusted_index(empty_data)

    assert result.empty
    assert list(result.columns) == [
        "commodity",
        "calendar_month",
        "price_index",
    ]

def test_trend_adjusted_index_handles_missing_commodities():
    data = pd.DataFrame({
        "month": pd.to_datetime([
            "2025-01-01",
            "2025-02-01",
        ]),
        "commodity": [None, None],
        "monthly_median_price": [10.0, 12.0],
    })

    result = visualization.trend_adjusted_index(data)

    assert result.empty
    assert list(result.columns) == [
        "commodity",
        "calendar_month",
        "price_index",
    ]

@pytest.mark.parametrize(
    "data",
    [
        pd.DataFrame(),
        pd.DataFrame({
            "month": pd.to_datetime([
                "2025-01-01",
                "2025-02-01",
            ]),
            "commodity": ["Tomatoes", "Tomatoes"],
            "monthly_median_price": [10.0, 12.0],
        }),
    ],
)
def test_seasonal_patterns_handles_missing_data(data, capsys):
    visualization.create_seasonal_patterns(data)

    captured = capsys.readouterr()

    assert (
        "No data available for seasonal patterns" in captured.out
        or "No valid seasonal data available" in captured.out
    )

def test_latest_prices_handles_empty_data(capsys):
    empty_data = pd.DataFrame()

    visualization.create_latest_prices(empty_data)

    captured = capsys.readouterr()

    assert "No data available for latest prices" in captured.out

def test_monthly_series_rejects_duplicate_months():
    data = pd.DataFrame({
        "month": pd.to_datetime([
            "2025-01-01",
            "2025-01-01",
            "2025-02-01",
        ]),
        "price": [10.0, 12.0, 15.0],
    })

    with pytest.raises(ValueError, match="Duplicate monthly records found"):
        visualization.monthly_series(data, "price")
