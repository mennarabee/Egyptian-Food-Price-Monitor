import json

import pandas as pd

from src.cleaning_modules.auditing import CleaningAudit
from src.cleaning_modules.dates import standardize_dates
from src.cleaning_modules.duplicates import handle_duplicates
from src.cleaning_modules.exporting import export_results
from src.cleaning_modules.missing_values import (
    classify_missing_prices,
    handle_missing_values,
)
from src.cleaning_modules.outliers import detect_outliers
from src.cleaning_modules.price_types import standardize_price_types
from src.cleaning_modules.units import standardize_units


def _trace_rows(count):
    return {
        "source_file": ["prices.csv"] * count,
        "raw_row_id": list(range(1, count + 1)),
        "source_column": ["series"] * count,
    }


def test_missing_prices_are_classified_and_rejected_with_country_fill():
    df = pd.DataFrame({
        **_trace_rows(4),
        "Date": pd.to_datetime([
            "2024-01-01",
            "2024-02-01",
            "2024-03-01",
            "2024-04-01",
        ]),
        "price": [10, None, 12, None],
        "_merge": ["both"] * 4,
        "country": ["Egypt"] * 4,
        "iso3_country_code": [None, "EGY", "EGY", "EGY"],
        "commodity": ["Bananas"] * 4,
        "market": ["National Average"] * 4,
        "currency": ["EGP"] * 4,
        "unit": ["kg"] * 4,
        "price_type": ["RETAIL"] * 4,
    })
    audit = CleaningAudit()

    classified = classify_missing_prices(df, audit)
    assert pd.isna(classified.loc[0, "missing_type"])
    assert classified.loc[1, "missing_type"] == "internal_gap"
    assert pd.isna(classified.loc[2, "missing_type"])
    assert classified.loc[3, "missing_type"] == "outside_coverage"

    retained = handle_missing_values(classified, audit)
    assert retained["iso3_country_code"].tolist() == ["EGY", "EGY"]
    rejected = pd.concat(audit.rejected_rows, ignore_index=True)
    assert rejected["reject_reason"].tolist() == [
        "outside_coverage",
        "internal_gap",
    ]
    assert rejected[["source_file", "raw_row_id", "source_column"]].notna().all().all()


def test_unit_conversion_standardizes_measurement_and_price():
    df = pd.DataFrame({
        **_trace_rows(1),
        "commodity": ["Bananas"],
        "unit": ["5 kg"],
        "price": [10.0],
    })
    audit = CleaningAudit()

    result = standardize_units(df, audit)

    assert result.loc[0, "unit"] == "kg"
    assert result.loc[0, "conversion_factor"] == 0.2
    assert result.loc[0, "price"] == 2.0
    conversion_log = next(
        entry for entry in audit.changelog
        if entry["operation"] == "unit_standardization"
    )
    assert json.loads(conversion_log["before_example"])["unit"] == "5 kg"
    assert json.loads(conversion_log["after_example"])["unit"] == "kg"


def test_retail_and_wholesale_are_exported_separately(tmp_path, monkeypatch):
    from src.cleaning_modules import exporting

    original_df = pd.DataFrame({
        **_trace_rows(2),
        "source_column": ["retail", "wholesale"],
        "Date": pd.to_datetime(["2024-01-01", "2024-01-01"]),
        "commodity": ["Bananas", "Bananas"],
        "market": ["National Average", "National Average"],
        "price_type": ["retail", " wholesale "],
        "currency": ["EGP", "EGP"],
        "unit": ["kg", "kg"],
        "iso3_country_code": ["EGY", "EGY"],
        "price": [10.0, 12.0],
        "is_outlier": [False, False],
        "outlier_checked": [True, True],
        "duplicate_conflict": [False, False],
    })
    standardized = standardize_price_types(original_df, CleaningAudit())
    monkeypatch.setattr(exporting, "INTERIM_DIR", tmp_path / "interim")
    monkeypatch.setattr(exporting, "REJECTED_DIR", tmp_path / "rejected")
    monkeypatch.setattr(exporting, "REPORTS_DIR", tmp_path / "reports")
    monkeypatch.setattr(exporting, "ROOT", tmp_path)

    export_results(standardized, original_df, CleaningAudit())

    retail = pd.read_csv(tmp_path / "interim" / "retail_prices.csv")
    wholesale = pd.read_csv(tmp_path / "interim" / "wholesale_prices.csv")
    assert retail["price_type"].tolist() == ["RETAIL"]
    assert wholesale["price_type"].tolist() == ["WHOLESALE"]
    assert len(retail) + len(wholesale) == 2


def test_exact_duplicates_are_rejected_and_conflicts_are_flagged():
    df = pd.DataFrame({
        "source_file": ["prices.csv"] * 3,
        "raw_row_id": [1, 2, 3],
        "source_column": ["series"] * 3,
        "iso3_country_code": ["EGY"] * 3,
        "Date": pd.to_datetime(["2024-01-01"] * 3),
        "commodity": ["Bananas"] * 3,
        "market": ["National Average"] * 3,
        "price_type": ["RETAIL"] * 3,
        "currency": ["EGP"] * 3,
        "unit": ["kg"] * 3,
        "price": [10.0, 10.0, 12.0],
    })
    audit = CleaningAudit()

    result = handle_duplicates(df, audit)

    assert result["raw_row_id"].tolist() == [1, 3]
    assert result["duplicate_conflict"].tolist() == [True, True]
    assert audit.rejected_rows[0]["raw_row_id"].tolist() == [2]
    assert audit.rejected_rows[0]["reject_reason"].tolist() == ["exact_duplicate"]


def test_outlier_detection_flags_extreme_value_and_logs_examples():
    df = pd.DataFrame({
        **_trace_rows(5),
        "raw_row_id": [1, 2, 3, 4, 5],
        "iso3_country_code": ["EGY"] * 5,
        "commodity": ["Bananas"] * 5,
        "market": ["National Average"] * 5,
        "price_type": ["RETAIL"] * 5,
        "currency": ["EGP"] * 5,
        "unit": ["kg"] * 5,
        "price": [10.0, 11.0, 12.0, 13.0, 100.0],
        "duplicate_conflict": [False] * 5,
    })
    audit = CleaningAudit()

    result = detect_outliers(df, audit)

    assert result.loc[result["is_outlier"], "raw_row_id"].tolist() == [5]
    log_entry = next(
        entry for entry in audit.changelog
        if entry["operation"] == "outlier_detection"
    )
    assert json.loads(log_entry["before_example"])["raw_row_id"] == 5
    assert json.loads(log_entry["after_example"])["is_outlier"] is True


def test_changelog_examples_are_traceable_and_zero_rules_are_summarized():
    df = pd.DataFrame({
        **_trace_rows(2),
        "raw_row_id": [10, 11],
        "Date": ["01/01/2024", "02/01/2024"],
        "price": [10.0, 11.0],
    })
    audit = CleaningAudit()
    standardized_df = standardize_dates(df, audit)
    remaining = audit.reject_rows(
        standardized_df,
        standardized_df["raw_row_id"].eq(10),
        "test_rejection",
    )
    audit.reject_rows(
        remaining,
        remaining["raw_row_id"].eq(99),
        "zero_match_one",
    )
    audit.reject_rows(
        remaining,
        remaining["raw_row_id"].eq(98),
        "zero_match_two",
    )

    changelog = audit.changelog_for_export()
    date_log = next(
        entry for entry in changelog
        if entry["operation"] == "standardize_dates"
    )
    before_example = json.loads(date_log["before_example"])
    after_example = json.loads(date_log["after_example"])
    for example in [before_example, after_example]:
        assert example["source_file"] == "prices.csv"
        assert example["raw_row_id"] == 10
        assert example["source_column"] == "series"
    assert before_example["Date"] == "01/01/2024"
    assert after_example["Date"].startswith("2024-01-01")

    summary = next(
        entry for entry in changelog
        if entry["operation"] == "zero_affected_rejection_rules"
    )
    details = json.loads(summary["details"])
    assert [detail["rule"] for detail in details] == [
        "zero_match_one",
        "zero_match_two",
    ]
    assert all(
        detail["before_count"] == detail["after_count"] == 1
        for detail in details
    )
    assert not any(
        entry["operation"] == "reject_rows" and entry["affected_rows"] == 0
        for entry in changelog
    )
