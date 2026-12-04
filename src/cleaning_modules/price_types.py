"""Normalize and validate retail and wholesale price labels."""

from src.cleaning_modules.auditing import CleaningAudit


def standardize_price_types(df, audit: CleaningAudit):
    df = df.copy()
    df["raw_price_type"] = df["price_type"]
    source_df = df.copy()
    df["price_type"] = (
        df["price_type"].astype("string").str.strip().str.upper()
    )
    df = audit.reject_rows(
        df,
        ~df["price_type"].isin(["RETAIL", "WHOLESALE"]),
        "invalid_price_type",
    )

    changed = df["raw_price_type"].ne(df["price_type"])
    audit.log_change(
        operation="price_type_standardization",
        affected_rows=changed.sum(),
        description="Standardized price type labels",
        before_count=len(df),
        after_count=len(df),
        before_example=(
            source_df.loc[changed[changed].index[0]]
            if changed.any()
            else None
        ),
        after_example=(
            df.loc[changed[changed].index[0]]
            if changed.any()
            else None
        ),
    )
    for price_type in ["RETAIL", "WHOLESALE"]:
        classified = df.loc[df["price_type"].eq(price_type)]
        count = len(classified)
        first_index = classified.index[0] if count else None
        audit.log_change(
            operation="price_type_classification",
            affected_rows=count,
            description=f"{price_type} records",
            before_count=len(df),
            after_count=len(df),
            before_example=(
                source_df.loc[first_index] if first_index is not None else None
            ),
            after_example=(
                classified.loc[first_index] if first_index is not None else None
            ),
        )
    return df
