"""Date normalization for source observations."""

import pandas as pd

from src.cleaning_modules.auditing import CleaningAudit


def standardize_dates(df, audit: CleaningAudit):
    df = df.copy()
    before_example = audit.first_example(df)
    df["Date"] = pd.to_datetime(
        df["Date"],
        format="%m/%d/%Y",
        errors="coerce",
    )
    audit.log_change(
        operation="standardize_dates",
        affected_rows=df["Date"].notna().sum(),
        description="Converted dates to datetime",
        before_count=len(df),
        after_count=len(df),
        before_value="MM/DD/YYYY",
        after_value="YYYY-MM-DD",
        before_example=before_example,
        after_example=audit.first_example(df),
    )
    return df
