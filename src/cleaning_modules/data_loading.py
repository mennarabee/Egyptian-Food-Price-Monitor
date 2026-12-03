"""Load source prices and reshape them with series metadata."""

import pandas as pd

from src.cleaning_modules.auditing import CleaningAudit
from src.cleaning_modules.config import INTERIM_DIR, RAW_DIR, RAW_FILES, SERIES_KEYS
from src.fao_extraction import load_raw


def load_price_files():
    datasets = {}
    for file_name in RAW_FILES:
        file_path = RAW_DIR / file_name
        if not file_path.exists():
            raise FileNotFoundError(file_path)
        datasets[file_name] = load_raw(file_path)
    return datasets


def convert_to_long(datasets, audit: CleaningAudit):
    long_datasets = []
    for file_name, df in datasets.items():
        df = df.copy().reset_index(drop=True)
        df["raw_row_id"] = df.index + 1
        long_df = df.melt(
            id_vars=["raw_row_id", "iso3_country_code", "Date"],
            var_name="source_column",
            value_name="price",
        )
        long_df["source_file"] = file_name
        long_datasets.append(long_df)
        after_example = audit.first_example(long_df)
        before_example = None
        if after_example is not None:
            raw_row_id = after_example["raw_row_id"]
            source_column = after_example["source_column"]
            before_example = df.iloc[int(raw_row_id) - 1].copy()
            before_example["source_file"] = file_name
            before_example["source_column"] = source_column
            before_example["selected_value"] = after_example["price"]
        audit.log_change(
            operation="wide_to_long",
            affected_rows=len(long_df),
            description=file_name,
            before_count=len(df),
            after_count=len(long_df),
            before_value="wide",
            after_value="long",
            before_example=before_example,
            after_example=after_example,
        )

    result = pd.concat(long_datasets, ignore_index=True)
    result["raw_price"] = result["price"]
    result["raw_date"] = result["Date"]
    result["raw_country_code"] = result["iso3_country_code"]
    return result


def attach_series_metadata(long_df, audit: CleaningAudit):
    metadata = pd.read_csv(INTERIM_DIR / "series_breakdown.csv")
    merged_df = long_df.merge(
        metadata,
        on=SERIES_KEYS,
        how="left",
        validate="many_to_one",
        indicator=True,
    )
    assert len(merged_df) == len(long_df)
    matched = merged_df["_merge"].eq("both")
    audit.log_change(
        operation="attach_metadata",
        affected_rows=matched.sum(),
        description="Attached series metadata",
        before_count=len(long_df),
        after_count=len(merged_df),
        before_example=(
            long_df.iloc[matched.to_numpy().nonzero()[0][0]]
            if matched.any()
            else None
        ),
        after_example=audit.first_example(merged_df.loc[matched]),
    )
    return merged_df
