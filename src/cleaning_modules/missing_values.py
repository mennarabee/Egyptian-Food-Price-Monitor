import pandas as pd

from src.cleaning_modules.auditing import CleaningAudit
from src.cleaning_modules.config import SERIES_KEYS


def classify_missing_prices(df, audit: CleaningAudit):
    df = df.copy()
    missing_rows = df.loc[df["price"].isna()]
    before_example = audit.first_example(missing_rows)
    df["missing_type"] = pd.NA
    numeric_prices = pd.to_numeric(df["price"], errors="coerce")

    for _, group in df.groupby(SERIES_KEYS):
        group_prices = numeric_prices.loc[group.index]
        valid_rows = group[
            group_prices.notna()
            & group_prices.gt(0)
            & ~group_prices.isin([float("inf"), float("-inf")])
            & group["Date"].notna()
        ]
        missing_rows = group[group["price"].isna()]

        if valid_rows.empty:
            df.loc[missing_rows.index, "missing_type"] = "no_valid_prices"
            continue

        first_date = valid_rows["Date"].min()
        last_date = valid_rows["Date"].max()
        for index, row in missing_rows.iterrows():
            if pd.isna(row["Date"]):
                missing_type = "invalid_date"
            elif row["Date"] < first_date or row["Date"] > last_date:
                missing_type = "outside_coverage"
            else:
                missing_type = "internal_gap"
            df.loc[index, "missing_type"] = missing_type

    audit.log_change(
        operation="classify_missing_prices",
        affected_rows=df["price"].isna().sum(),
        description="Classified missing prices by coverage",
        before_count=len(df),
        after_count=len(df),
        before_example=before_example,
        after_example=audit.first_example(df.loc[df["price"].isna()]),
    )
    return df


def handle_missing_values(df, audit: CleaningAudit):
    df = df.copy()
    df = audit.reject_rows(
        df,
        df["_merge"] != "both",
        "unmatched_series_metadata",
    )
    df = audit.reject_rows(df, df["Date"].isna(), "invalid_date")

    for reason in ["outside_coverage", "internal_gap", "no_valid_prices"]:
        df = audit.reject_rows(df, df["missing_type"].eq(reason), reason)

    df = audit.reject_rows(df, df["price"].isna(), "missing_price")
    df["price"] = pd.to_numeric(df["price"], errors="coerce")
    df = audit.reject_rows(df, df["price"].isna(), "invalid_numeric_price")
    df = audit.reject_rows(
        df,
        df["price"].isin([float("inf"), float("-inf")]),
        "non_finite_price",
    )
    df = audit.reject_rows(df, df["price"] <= 0, "non_positive_price")

    df["iso3_country_code"] = (
        df["iso3_country_code"].astype("string").str.strip().str.upper()
    )
    country_mask = (
        (
            df["iso3_country_code"].isna()
            | df["iso3_country_code"].eq("")
        )
        & df["country"].eq("Egypt")
    ).fillna(False)
    before_country_example = audit.first_example(df.loc[country_mask])
    df.loc[country_mask, "iso3_country_code"] = "EGY"
    audit.log_change(
        operation="fill_country_code",
        affected_rows=country_mask.sum(),
        description="Filled country code using Egypt metadata",
        before_count=len(df),
        after_count=len(df),
        before_value="missing",
        after_value="EGY",
        before_example=before_country_example,
        after_example=audit.first_example(df.loc[country_mask]),
    )

    required_columns = [
        "iso3_country_code",
        "country",
        "commodity",
        "market",
        "currency",
        "unit",
        "price_type",
    ]
    for column in required_columns:
        mask = (
            df[column].isna()
            | df[column].astype("string").str.strip().eq("")
        )
        df = audit.reject_rows(df, mask, f"missing_{column}")
    return df
