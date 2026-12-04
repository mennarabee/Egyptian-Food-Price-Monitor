import pandas as pd
import numpy as np

def run_validation_check(
    check_name,
    condition,
    description,
):
    """
    Run one validation check and return its results.
    """

    failing_rows = int((~condition).sum())

    return {
        "check_name": check_name,
        "description": description,
        "status": "PASS" if failing_rows == 0 else "FAIL",
        "failing_rows": failing_rows,
        "total_rows": len(condition),
    }
def validate_prices(df, config):
    """
    Validate food price values using configuration settings.
    """

    checks = []

    validation_config = config["validation"]

    if validation_config["require_positive_prices"]:
        checks.append(
            run_validation_check(
                "Positive Prices",
                df["monthly_median_price"] > 0,
                "All food prices must be greater than zero.",
            )
        )

    checks.append(
        run_validation_check(
            "No Missing Prices",
            df["monthly_median_price"].notna(),
            "Food prices must not contain missing values.",
        )
    )

    checks.append(
        run_validation_check(
            "No Missing Price Types",
            df["price_type"].notna(),
            "Every record must have a price type.",
        )
    )

    allowed_price_types = validation_config["allowed_price_types"]

    checks.append(
        run_validation_check(
            "Valid Price Types",
            df["price_type"].isin(allowed_price_types),
            f"Price types must be one of: {', '.join(allowed_price_types)}.",
        )
    )

    return checks
def validate_dates(df, config):
    """
    Validate monthly price dates using configuration settings.
    """

    dates = pd.to_datetime(df["month"], errors="coerce")

    checks = []

    checks.append(
        run_validation_check(
            "Valid Dates",
            dates.notna(),
            "All dates must be valid and non-missing.",
        )
    )

    date_config = config["validation"]["date_range"]

    start_date = pd.Timestamp(date_config["start"])
    end_date = pd.Timestamp(date_config["end"])

    checks.append(
        run_validation_check(
            "Configured Date Range",
            dates.between(start_date, end_date),
            f"Dates must be between {start_date.date()} and {end_date.date()}.",
        )
    )

    return checks

def validate_geography(df, config):
    """
    Validate market and geographic information using configuration settings.
    """

    checks = []

    checks.append(
        run_validation_check(
            "No Missing Markets",
            df["market"].notna(),
            "Every record must have a market.",
        )
    )

    allowed_levels = config["validation"]["allowed_geographic_levels"]

    checks.append(
        run_validation_check(
            "Valid Geographic Levels",
            df["geographic_level"].isin(allowed_levels),
            f"Geographic level must be one of: {', '.join(allowed_levels)}.",
        )
    )

    national_records = df["geographic_level"] == "national"

    checks.append(
        run_validation_check(
            "National Records Without Governorate",
            ~(
                national_records
                & df["governorate"].notna()
            ),
            "National records must not be assigned to a governorate.",
        )
    )

    governorate_records = df["geographic_level"] == "governorate"

    checks.append(
        run_validation_check(
            "Governorate Records With Governorate",
            (
                ~governorate_records
                | df["governorate"].notna()
            ),
            "Governorate-level records must have a governorate assigned.",
        )
    )

    return checks
def validate_world_bank(df, config):
    """
    Validate World Bank annual indicators.
    Missing values are allowed only for configured years.
    """

    checks = []

    expected_missing_years = set(
        config["validation"]["expected_missing_indicator_years"]
    )

    expected_missing = df["year"].isin(expected_missing_years)

    inflation_available = df["inflation_rate"].notna()

    valid_inflation = (
        (
            inflation_available
            & np.isfinite(df["inflation_rate"])
        )
        | (
            ~inflation_available
            & expected_missing
        )
    )

    checks.append(
        run_validation_check(
            "Valid Inflation Values",
            valid_inflation,
            "Inflation values must be finite. Missing values are allowed only for configured years.",
        )
    )

    exchange_available = df["exchange_rate"].notna()

    valid_exchange_rate = (
        (
            exchange_available
            & (df["exchange_rate"] > 0)
            & np.isfinite(df["exchange_rate"])
        )
        | (
            ~exchange_available
            & expected_missing
        )
    )

    checks.append(
        run_validation_check(
            "Positive Exchange Rates",
            valid_exchange_rate,
            "Exchange rates must be finite and positive. Missing values are allowed only for configured years.",
        )
    )

    return checks

def validate_dataset(df, config):
    """
    Run all dataset validation checks.
    """

    all_checks = []

    all_checks.extend(validate_prices(df, config))
    all_checks.extend(validate_dates(df, config))
    all_checks.extend(validate_geography(df, config))
    all_checks.extend(validate_world_bank(df, config))
    report = pd.DataFrame(all_checks)

    return report

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPORTS_DIR = PROJECT_ROOT / "reports"


def save_validation_report(report, config):
    """
    Save validation results as a Markdown report.
    """

    reports_dir = PROJECT_ROOT / config["paths"]["reports"]
    reports_dir.mkdir(parents=True, exist_ok=True)

    total_checks = len(report)
    passed = (report["status"] == "PASS").sum()
    failed = (report["status"] == "FAIL").sum()

    report_path = reports_dir / "validation_report.md"

    with open(report_path, "w", encoding="utf-8") as file:
        file.write("# Data Validation Report\n\n")

        file.write(f"- Total Checks: {total_checks}\n")
        file.write(f"- Passed: {passed}\n")
        file.write(f"- Failed: {failed}\n\n")

        file.write("## Validation Results\n\n")

        headers = report.columns.tolist()

        file.write("| " + " | ".join(headers) + " |\n")
        file.write("| " + " | ".join(["---"] * len(headers)) + " |\n")

        for _, row in report.iterrows():
            values = [str(value) for value in row.tolist()]
            file.write("| " + " | ".join(values) + " |\n")

    return report_path