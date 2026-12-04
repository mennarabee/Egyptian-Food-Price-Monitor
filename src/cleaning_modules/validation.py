import pandas as pd

from src.cleaning_modules.config import OBSERVATION_KEYS, TRACE_COLUMNS


def validate_results(cleaned_df, rejected_df, original_df):
    assert (
        len(cleaned_df) + len(rejected_df) == len(original_df)
    ), "Record count mismatch"
    assert cleaned_df["price"].notna().all(), "Missing prices found"
    assert cleaned_df["price"].gt(0).all(), "Non-positive prices found"
    assert not cleaned_df["price"].isin([
        float("inf"),
        float("-inf"),
    ]).any(), "Non-finite prices found"
    assert cleaned_df["Date"].notna().all(), "Invalid dates found"
    assert cleaned_df["unit"].isin(["kg", "liter", "unit"]).all(), \
        "Invalid units found"
    assert cleaned_df["price_type"].isin(["RETAIL", "WHOLESALE"]).all(), \
        "Invalid price types found"
    assert cleaned_df["iso3_country_code"].notna().all(), \
        "Missing country codes found"
    assert not cleaned_df.duplicated(
        subset=OBSERVATION_KEYS + ["price"]
    ).any(), "Exact duplicates found"
    assert rejected_df["reject_reason"].notna().all(), \
        "Missing rejection reasons"

    if rejected_df.empty:
        all_records = cleaned_df
    else:
        all_records = pd.concat([cleaned_df, rejected_df], ignore_index=True)
    assert not all_records.duplicated(
        subset=TRACE_COLUMNS
    ).any(), "Duplicate source reference"

    original_references = set(
        original_df[TRACE_COLUMNS].itertuples(index=False, name=None)
    )
    final_references = set(
        all_records[TRACE_COLUMNS].itertuples(index=False, name=None)
    )
    assert original_references == final_references, \
        "Source references do not match"
    print("\nAll validation checks passed.")
