from src.cleaning_modules.auditing import CleaningAudit
from src.cleaning_modules.config import COMMODITY_UNITS, UNIT_CONVERSIONS


def standardize_units(df, audit: CleaningAudit):
    df = df.copy()
    source_df = df.copy()
    df["raw_unit"] = df["unit"]
    df["unit_key"] = df["unit"].astype("string").str.strip().str.lower()

    df = audit.reject_rows(
        df,
        ~df["unit_key"].isin(UNIT_CONVERSIONS),
        "unsupported_unit",
    )
    df["standard_unit"] = df["unit_key"].map(
        lambda unit: UNIT_CONVERSIONS[unit][0]
    )
    df["conversion_factor"] = df["unit_key"].map(
        lambda unit: UNIT_CONVERSIONS[unit][1]
    )
    df["expected_unit"] = df["commodity"].map(COMMODITY_UNITS)

    df = audit.reject_rows(
        df,
        df["expected_unit"].isna(),
        "unknown_commodity_unit",
    )
    df = audit.reject_rows(
        df,
        df["standard_unit"].ne(df["expected_unit"]),
        "incompatible_commodity_unit",
    )
    df["standard_price"] = df["price"] * df["conversion_factor"]
    df = audit.reject_rows(
        df,
        df["standard_price"].isin([float("inf"), float("-inf")]),
        "invalid_converted_price",
    )

    conversion_groups = df.groupby([
        "commodity",
        "raw_unit",
        "standard_unit",
        "conversion_factor",
    ])
    for keys, group in conversion_groups:
        commodity, raw_unit, standard_unit, factor = keys
        changed = raw_unit != standard_unit or factor != 1.0
        audit.log_change(
            operation="unit_standardization",
            affected_rows=len(group) if changed else 0,
            description=f"{commodity}: price multiplier = {factor}",
            before_count=len(df),
            after_count=len(df),
            before_value=raw_unit,
            after_value=standard_unit,
            before_example=(
                source_df.loc[group.index[0]]
                if changed and not group.empty
                else None
            ),
            after_example=(
                _standardized_example(df.loc[group.index[0]])
                if changed and not group.empty
                else None
            ),
        )

    df["unit"] = df["standard_unit"]
    df["price"] = df["standard_price"]
    return df.drop(columns=["unit_key", "expected_unit"])


def _standardized_example(row):
    example = row.copy()
    example["unit"] = row["standard_unit"]
    example["price"] = row["standard_price"]
    return example
