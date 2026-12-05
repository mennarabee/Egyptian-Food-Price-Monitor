from pathlib import Path

import pandas as pd


# Project directories
PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = PROJECT_ROOT / "data"
INTERIM_DIR = DATA_DIR / "interim"
FINAL_DIR = DATA_DIR / "final"

REPORTS_DIR = PROJECT_ROOT / "reports"


# Input files
MONTHLY_PRICES_FILE = INTERIM_DIR / "monthly_prices.csv"
CLEANED_PRICES_FILE = INTERIM_DIR / "cleaned_prices.csv"
GOVERNORATES_FILE = INTERIM_DIR / "governorates.csv"
MARKET_MATCH_FILE = INTERIM_DIR / "market_governorate_match_review.csv"
INFLATION_FILE = INTERIM_DIR / "inflation.csv"
EXCHANGE_RATE_FILE = INTERIM_DIR / "exchange_rate.csv"


def load_integration_data(config, generated_data=None):
    """
    Load configured datasets, using current-run DataFrames when supplied.
    """

    interim_dir = PROJECT_ROOT / config["paths"]["interim_data"]

    input_files = {
        "monthly_prices": interim_dir / config["input_files"]["monthly_prices"],
        "cleaned_prices": interim_dir / config["input_files"]["cleaned_prices"],
        "governorates": interim_dir / config["input_files"]["governorates"],
        "market_review": interim_dir / config["input_files"]["market_governorate_matches"],
        "inflation": interim_dir / config["input_files"]["inflation"],
        "exchange_rate": interim_dir / config["input_files"]["exchange_rate"],
    }

    datasets = {}
    generated_data = generated_data or {}

    for name, file_path in input_files.items():
        if name in generated_data:
            dataframe = generated_data[name]
            if not isinstance(dataframe, pd.DataFrame):
                raise TypeError(
                    f"Generated integration input {name} must be a DataFrame."
                )
            datasets[name] = dataframe.copy()
            continue

        if not file_path.exists():
            raise FileNotFoundError(
                f"Required input file not found: {file_path}"
            )

        datasets[name] = pd.read_csv(file_path)

    return datasets

def validate_input_schemas(datasets):
    """
    Validate that all input datasets contain the required columns.
    """

    required_columns = {
        "monthly_prices": [
            "month", "commodity", "market", "price_type",
            "standard_unit", "country", "currency",
            "monthly_median_price", "observation_count",
            "previous_year_price", "yoy_change_pct",
        ],
        "cleaned_prices": [
            "Date", "raw_row_id", "source_file", "source_column",
            "raw_price", "raw_date", "commodity",
            "price_type", "market", "standard_unit",
            "conversion_factor",
        ],
        "governorates": [
            "governorate", "population",
        ],
        "market_review": [
            "market_name", "normalized_name",
            "matched_governorate", "status",
        ],
        "inflation": [
            "year", "indicator_code", "value",
        ],
        "exchange_rate": [
            "year", "indicator_code", "value",
        ],
    }

    for dataset_name, columns in required_columns.items():
        actual_columns = datasets[dataset_name].columns

        missing_columns = [
            column for column in columns
            if column not in actual_columns
        ]

        if missing_columns:
            raise ValueError(
                f"{dataset_name} is missing required columns: "
                f"{missing_columns}"
            )

    return True

def validate_integration_keys(datasets):
    """
    Validate the uniqueness of integration keys.
    """

    monthly_prices = datasets["monthly_prices"]
    cleaned_prices = datasets["cleaned_prices"]

    monthly_key = [
        "month", "commodity", "market",
        "price_type", "standard_unit",
    ]

    cleaned_key = [
        "Date", "commodity", "market",
        "price_type", "standard_unit",
    ]

    if monthly_prices.duplicated(subset=monthly_key).any():
        raise ValueError(
            "Duplicate integration keys found in monthly_prices."
        )

    if cleaned_prices.duplicated(subset=cleaned_key).any():
        raise ValueError(
            "Duplicate integration keys found in cleaned_prices."
        )

    return True

def merge_monthly_and_cleaned(datasets):
    """
    Merge monthly prices with cleaned prices using verified keys.
    """

    monthly_prices = datasets["monthly_prices"].copy()
    cleaned_prices = datasets["cleaned_prices"].copy()

    monthly_prices["month"] = pd.to_datetime(
        monthly_prices["month"]
    )

    cleaned_prices["Date"] = pd.to_datetime(
        cleaned_prices["Date"]
    )

    merge_keys = [
        "commodity",
        "market",
        "price_type",
        "standard_unit",
    ]

    merged = monthly_prices.merge(
        cleaned_prices,
        left_on=["month"] + merge_keys,
        right_on=["Date"] + merge_keys,
        how="outer",
        validate="one_to_one",
        indicator=True,
        suffixes=("", "_cleaned"),
    )

    matched = (merged["_merge"] == "both").sum()
    left_only = (merged["_merge"] == "left_only").sum()
    right_only = (merged["_merge"] == "right_only").sum()

    report = {
        "monthly_rows_before": len(monthly_prices),
        "cleaned_rows_before": len(cleaned_prices),
        "rows_after_merge": len(merged),
        "matched_records": int(matched),
        "monthly_only_records": int(left_only),
        "cleaned_only_records": int(right_only),
    }

    merged = merged.drop(columns=["_merge", "Date"])

    return merged, report

def merge_market_governorates(merged, datasets):
    """
    Attach governorate information to each market.
    Preserve national-level markets without governorate assignment.
    """

    result = merged.copy()
    market_review = datasets["market_review"].copy()
    market_review["matched_governorate"] = (
        market_review["matched_governorate"]
        .astype("string")
        .str.strip()
        .replace("", pd.NA)
    )

    governorate_names = set(
        datasets["governorates"]["governorate"]
        .dropna()
        .astype(str)
        .str.strip()
    )

    matched_names = set(
        market_review["matched_governorate"]
        .dropna()
        .astype(str)
        .str.strip()
    )

    invalid_names = matched_names - governorate_names

    if invalid_names:
        raise ValueError(
            f"Invalid governorate matches found: {sorted(invalid_names)}"
        )

    market_review = market_review.rename(
        columns={"market_name": "market"}
    )

    result = result.merge(
        market_review[
            ["market", "matched_governorate", "status"]
        ],
        on="market",
        how="left",
        validate="many_to_one",
        indicator=True,
    )

    result["geographic_level"] = result["status"].apply(
        lambda status: (
            "national"
            if status == "National level - no governorate match"
            else "governorate"
            if status == "Matched"
            else "unresolved"
        )
    )

    result = result.rename(
        columns={"matched_governorate": "governorate"}
    )

    report = {
        "rows_before_merge": len(merged),
        "rows_after_merge": len(result),
        "matched_records": int(
            (result["_merge"] == "both").sum()
        ),
        "unmatched_records": int(
            (result["_merge"] == "left_only").sum()
        ),
        "unresolved_market_records": int(
            (result["geographic_level"] == "unresolved").sum()
        ),
        "national_records": int(
            (result["geographic_level"] == "national").sum()
        ),
    }

    result = result.drop(columns="_merge")

    return result, report

def merge_inflation(merged, datasets):
    """
    Attach annual World Bank inflation values to monthly food prices.
    """

    result = merged.copy()
    inflation = datasets["inflation"].copy()

    result["year"] = pd.to_datetime(
        result["month"]
    ).dt.year

    inflation = inflation.rename(
        columns={"value": "inflation_rate"}
    )

    inflation = inflation[["year", "inflation_rate"]]

    result = result.merge(
        inflation,
        on="year",
        how="left",
        validate="many_to_one",
        indicator=True,
    )

    report = {
        "rows_before_merge": len(merged),
        "rows_after_merge": len(result),
        "matched_records": int(
            (result["_merge"] == "both").sum()
        ),
        "unmatched_records": int(
            (result["_merge"] == "left_only").sum()
        ),
        "years_without_inflation": sorted(
            result.loc[
                result["_merge"] == "left_only", "year"
            ].unique().tolist()
        ),
    }

    result = result.drop(columns="_merge")

    return result, report

def merge_exchange_rate(merged, datasets):
    """
    Attach annual World Bank exchange rates to monthly food prices.
    """

    result = merged.copy()
    exchange_rate = datasets["exchange_rate"].copy()

    exchange_rate = exchange_rate.rename(
        columns={"value": "exchange_rate"}
    )

    exchange_rate = exchange_rate[["year", "exchange_rate"]]

    result = result.merge(
        exchange_rate,
        on="year",
        how="left",
        validate="many_to_one",
        indicator=True,
    )

    report = {
        "rows_before_merge": len(merged),
        "rows_after_merge": len(result),
        "matched_records": int(
            (result["_merge"] == "both").sum()
        ),
        "unmatched_records": int(
            (result["_merge"] == "left_only").sum()
        ),
        "years_without_exchange_rate": sorted(
            result.loc[
                result["_merge"] == "left_only", "year"
            ].unique().tolist()
        ),
    }

    result = result.drop(columns="_merge")

    return result, report

def integrate_datasets(datasets):
    """
    Run the complete integration process and collect merge reports.
    """

    merged, price_report = merge_monthly_and_cleaned(datasets)

    merged, geography_report = merge_market_governorates(
        merged, datasets
    )

    merged, inflation_report = merge_inflation(
        merged, datasets
    )

    merged, exchange_report = merge_exchange_rate(
        merged, datasets
    )

    integration_report = {
        "price_integration": price_report,
        "geography_integration": geography_report,
        "inflation_integration": inflation_report,
        "exchange_rate_integration": exchange_report,
        "final_rows": len(merged),
        "final_columns": len(merged.columns),
    }

    return merged, integration_report

def save_integration_report(report, config):
    """
    Save integration results as a Markdown report.
    """

    reports_dir = PROJECT_ROOT / config["paths"]["reports"]
    reports_dir.mkdir(parents=True, exist_ok=True)

    report_path = reports_dir / "integration_report.md"
    
    with open(report_path, "w", encoding="utf-8") as file:
        file.write("# Data Integration Report\n\n")

        file.write("## Integration Summary\n\n")
        file.write(f"- Final Rows: {report['final_rows']}\n")
        file.write(f"- Final Columns: {report['final_columns']}\n\n")

        sections = {
            "Price Integration": "price_integration",
            "Geography Integration": "geography_integration",
            "Inflation Integration": "inflation_integration",
            "Exchange Rate Integration": "exchange_rate_integration",
        }

        for section_title, key in sections.items():
            file.write(f"## {section_title}\n\n")

            for metric, value in report[key].items():
                file.write(f"- {metric.replace('_', ' ').title()}: {value}\n")

            file.write("\n")

        file.write("## Important Notes\n\n")
        file.write(
            "- World Bank inflation and exchange-rate indicators "
            "are annual values attached to monthly food-price records "
            "using the year.\n"
        )
        file.write(
            "- Annual indicator values are repeated across the "
            "corresponding months.\n"
        )
        file.write(
            "- World Bank values for 2026 are missing because the "
            "available source files end in 2025.\n"
        )
        file.write(
            "- National Average records are preserved as national-level "
            "records without governorate assignment.\n"
        )

    return report_path

def save_final_dataset(df, config):
    """
    Save the integrated final dataset using configured paths.
    """

    final_dir = PROJECT_ROOT / config["paths"]["final_data"]
    final_dir.mkdir(parents=True, exist_ok=True)

    output_path = final_dir / "final_dataset.csv"

    df.to_csv(output_path, index=False, encoding="utf-8-sig")

    return output_path

def save_data_dictionary(df, config):
    """
    Generate and save the final dataset data dictionary.
    """

    metadata = {
        "month": (
            "date",
            "Monthly observation date.",
            "monthly_prices",
            "No",
        ),
        "commodity": (
            "string",
            "Food commodity name.",
            "monthly_prices",
            "No",
        ),
        "market": (
            "string",
            "Market or geographic market name.",
            "monthly_prices",
            "No",
        ),
        "price_type": (
            "string",
            "Type of food price (RETAIL or WHOLESALE).",
            "monthly_prices",
            "No",
        ),
        "standard_unit": (
            "string",
            "Standardized measurement unit.",
            "monthly_prices",
            "No",
        ),
        "country": (
            "string",
            "Country name.",
            "monthly_prices",
            "No",
        ),
        "currency": (
            "string",
            "Currency used for the food price.",
            "monthly_prices",
            "No",
        ),
        "monthly_median_price": (
            "float",
            "Median standardized food price for the month.",
            "monthly_prices",
            "No",
        ),
        "observation_count": (
            "integer",
            "Number of observations used in monthly aggregation.",
            "monthly_prices",
            "No",
        ),
        "previous_year_price": (
            "float",
            "Price for the corresponding period in the previous year.",
            "monthly_prices",
            "Yes",
        ),
        "yoy_change_pct": (
            "float",
            "Year-over-year percentage price change.",
            "monthly_prices",
            "Yes",
        ),
        "raw_row_id": (
            "integer",
            "Original source row identifier.",
            "cleaned_prices",
            "No",
        ),
        "iso3_country_code": (
            "string",
            "Three-letter country code.",
            "cleaned_prices",
            "No",
        ),
        "source_column": (
            "string",
            "Original source column containing the price series.",
            "cleaned_prices",
            "No",
        ),
        "price": (
            "float",
            "Price value retained in the cleaned dataset.",
            "cleaned_prices",
            "No",
        ),
        "source_file": (
            "string",
            "Name of the original source file.",
            "cleaned_prices",
            "No",
        ),
        "raw_price": (
            "float",
            "Original price value before standardization.",
            "cleaned_prices",
            "No",
        ),
        "raw_date": (
            "string",
            "Original date value from the source.",
            "cleaned_prices",
            "No",
        ),
        "raw_country_code": (
            "string",
            "Original country code from the source.",
            "cleaned_prices",
            "Yes",
        ),
        "country_cleaned": (
            "string",
            "Cleaned country name.",
            "cleaned_prices",
            "No",
        ),
        "currency_cleaned": (
            "string",
            "Cleaned currency value.",
            "cleaned_prices",
            "No",
        ),
        "unit": (
            "string",
            "Original or cleaned measurement unit.",
            "cleaned_prices",
            "No",
        ),
        "raw_unit": (
            "string",
            "Original measurement unit before standardization.",
            "cleaned_prices",
            "No",
        ),
        "conversion_factor": (
            "float",
            "Factor used to convert the original unit to the standard unit.",
            "cleaned_prices",
            "No",
        ),
        "standard_price": (
            "float",
            "Price after unit standardization.",
            "cleaned_prices",
            "No",
        ),
        "raw_price_type": (
            "string",
            "Original price type from the source.",
            "cleaned_prices",
            "No",
        ),
        "duplicate_conflict": (
            "boolean",
            "Indicates whether a duplicate-price conflict was detected.",
            "cleaned_prices",
            "No",
        ),
        "is_outlier": (
            "boolean",
            "Indicates whether the price was classified as an outlier.",
            "cleaned_prices",
            "No",
        ),
        "outlier_checked": (
            "boolean",
            "Indicates whether the observation was checked for outliers.",
            "cleaned_prices",
            "No",
        ),
        "outlier_lower_bound": (
            "float",
            "Lower statistical boundary used for outlier detection.",
            "cleaned_prices",
            "Yes",
        ),
        "outlier_upper_bound": (
            "float",
            "Upper statistical boundary used for outlier detection.",
            "cleaned_prices",
            "Yes",
        ),
        "governorate": (
            "string",
            "Matched governorate name; null for national-level records.",
            "market_review",
            "Yes",
        ),
        "status": (
            "string",
            "Result of the market-to-governorate matching process.",
            "market_review",
            "No",
        ),
        "geographic_level": (
            "string",
            "Geographic classification: national or governorate.",
            "market_review",
            "No",
        ),
        "year": (
            "integer",
            "Year extracted from the monthly observation date.",
            "Derived from month",
            "No",
        ),
        "inflation_rate": (
            "float",
            "Annual inflation rate from the World Bank.",
            "World Bank inflation",
            "Yes",
        ),
        "exchange_rate": (
            "float",
            "Annual official exchange rate (EGP per USD).",
            "World Bank exchange rate",
            "Yes",
        ),
    }

    missing_metadata = set(df.columns) - set(metadata.keys())

    if missing_metadata:
        raise ValueError(
            f"Missing metadata for columns: {missing_metadata}"
        )

    dictionary_records = []

    for column in df.columns:
        data_type, description, source, missing_expected = metadata[column]

        dictionary_records.append({
            "column_name": column,
            "data_type": data_type,
            "description": description,
            "source": source,
            "missing_values_expected": missing_expected,
            "missing_count": int(df[column].isna().sum()),
        })

    dictionary_df = pd.DataFrame(dictionary_records)

    final_dir = PROJECT_ROOT / config["paths"]["final_data"]
    final_dir.mkdir(parents=True, exist_ok=True)

    output_path = final_dir / "data_dictionary.csv"

    dictionary_df.to_csv(
        output_path,
        index=False,
        encoding="utf-8-sig",
    )

    return output_path
