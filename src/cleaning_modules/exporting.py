import pandas as pd

from src.cleaning_modules.auditing import CHANGELOG_COLUMNS, CleaningAudit
from src.cleaning_modules.config import (
    COMMODITY_UNITS,
    INTERIM_DIR,
    REPORTS_DIR,
    REJECTED_DIR,
    ROOT,
    TRACE_COLUMNS,
    UNIT_CONVERSIONS,
)
from src.cleaning_modules.validation import validate_results


def export_unit_conversion_table():
    rows = []
    for commodity, expected_unit in COMMODITY_UNITS.items():
        for original_unit, conversion in UNIT_CONVERSIONS.items():
            standard_unit, factor = conversion
            if standard_unit != expected_unit:
                continue
            rows.append({
                "commodity": commodity,
                "original_unit": original_unit,
                "standard_unit": standard_unit,
                "conversion_factor": factor,
                "formula": "standard_price = raw_price * conversion_factor",
            })

    pd.DataFrame(rows).to_csv(ROOT / "unit_conversion_table.csv", index=False)


def export_results(df, original_df, audit: CleaningAudit):
    INTERIM_DIR.mkdir(parents=True, exist_ok=True)
    REJECTED_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    cleaned_df = df.copy().drop(
        columns=["_merge", "missing_type"],
        errors="ignore",
    )
    cleaned_df = cleaned_df.sort_values(
        by=["commodity", "market", "price_type", "Date"]
    ).reset_index(drop=True)

    if audit.rejected_rows:
        rejected_df = pd.concat(audit.rejected_rows, ignore_index=True)
    else:
        rejected_df = pd.DataFrame(
            columns=list(df.columns) + ["reject_reason"]
        )

    validate_results(cleaned_df, rejected_df, original_df)

    cleaned_df.to_csv(
        INTERIM_DIR / "cleaned_prices.csv",
        index=False,
        date_format="%Y-%m-%d",
    )
    rejected_df.to_csv(
        REJECTED_DIR / "rejected_rows.csv",
        index=False,
        date_format="%Y-%m-%d",
    )

    retail_df = cleaned_df[cleaned_df["price_type"] == "RETAIL"]
    wholesale_df = cleaned_df[cleaned_df["price_type"] == "WHOLESALE"]
    retail_df.to_csv(
        INTERIM_DIR / "retail_prices.csv",
        index=False,
        date_format="%Y-%m-%d",
    )
    wholesale_df.to_csv(
        INTERIM_DIR / "wholesale_prices.csv",
        index=False,
        date_format="%Y-%m-%d",
    )

    outlier_df = cleaned_df[cleaned_df["is_outlier"]]
    outlier_df.to_csv(
        REPORTS_DIR / "outlier_review.csv",
        index=False,
        date_format="%Y-%m-%d",
    )
    conflict_df = cleaned_df[cleaned_df["duplicate_conflict"]]
    conflict_df.to_csv(
        REPORTS_DIR / "duplicate_conflict_review.csv",
        index=False,
        date_format="%Y-%m-%d",
    )

    def source_example(record):
        if record is None:
            return None
        mask = pd.Series(True, index=original_df.index)
        for column in TRACE_COLUMNS:
            mask &= original_df[column].eq(record[column])
        return audit.first_example(original_df.loc[mask])

    audit.log_change(
        operation="final_cleaned_records",
        affected_rows=len(cleaned_df),
        description="Total retained records",
        before_count=len(original_df),
        after_count=len(cleaned_df),
        before_example=(
            source_example(cleaned_df.iloc[0]) if not cleaned_df.empty else None
        ),
        after_example=audit.first_example(cleaned_df),
    )
    audit.log_change(
        operation="final_rejected_records",
        affected_rows=len(rejected_df),
        description="Total rejected records",
        before_count=len(original_df),
        after_count=len(cleaned_df),
        before_example=(
            source_example(rejected_df.iloc[0]) if not rejected_df.empty else None
        ),
        after_example=audit.first_example(rejected_df),
    )
    pd.DataFrame(
        audit.changelog_for_export(),
        columns=CHANGELOG_COLUMNS,
    ).to_csv(
        REPORTS_DIR / "cleaning_changelog.csv",
        index=False,
    )
    export_unit_conversion_table()

    print("\n" + "=" * 50)
    print("DATA CLEANING COMPLETED")
    print("=" * 50)
    print("Original records:", len(original_df))
    print("Cleaned records:", len(cleaned_df))
    print("Rejected records:", len(rejected_df))
    print("Retail records:", len(retail_df))
    print("Wholesale records:", len(wholesale_df))
    print("Outliers:", len(outlier_df))
    print("Duplicate conflicts:", len(conflict_df))
    print("Outlier checked records:", cleaned_df["outlier_checked"].sum())
    print("\nRejected reasons:")
    print(rejected_df["reject_reason"].value_counts())
    print("\nStandardized units:")
    print(cleaned_df["unit"].value_counts())
    print("\nOutput files exported successfully.")
    return cleaned_df
