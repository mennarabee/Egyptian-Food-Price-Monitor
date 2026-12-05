"""Entry point for the FAO price-data cleaning pipeline."""

from src.cleaning_modules.auditing import CleaningAudit
from src.cleaning_modules.data_loading import (
    attach_series_metadata,
    convert_to_long,
    load_price_files,
)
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


def main():
    audit = CleaningAudit()
    print("Starting data cleaning pipeline...")

    datasets = load_price_files()
    print("1. Raw files loaded.")

    long_df = convert_to_long(datasets, audit)
    print("2. Wide to long transformation completed.")

    merged_df = attach_series_metadata(long_df, audit)
    print("3. Series metadata attached.")

    dated_df = standardize_dates(merged_df, audit)
    print("4. Dates standardized.")

    classified_df = classify_missing_prices(dated_df, audit)
    print("5. Missing prices classified.")

    cleaned_df = handle_missing_values(classified_df, audit)
    print("6. Missing and invalid values handled.")

    cleaned_df = standardize_units(cleaned_df, audit)
    print("7. Units standardized.")

    cleaned_df = standardize_price_types(cleaned_df, audit)
    print("8. Price types standardized.")

    cleaned_df = handle_duplicates(cleaned_df, audit)
    print("9. Duplicates handled.")

    cleaned_df = detect_outliers(cleaned_df, audit)
    print("10. Outliers detected.")

    return export_results(cleaned_df, long_df, audit)


if __name__ == "__main__":
    main()
