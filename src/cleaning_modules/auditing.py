import json
from dataclasses import dataclass, field

import pandas as pd


CHANGELOG_COLUMNS = [
    "step",
    "column",
    "rule",
    "rows_affected",
    "before_example",
    "after_example",
    "operation",
    "affected_rows",
    "before_count",
    "after_count",
    "before_value",
    "after_value",
    "description",
    "details",
]

OPERATION_METADATA = {
    "wide_to_long": (
        "Data loading and reshaping",
        "source columns, price",
        "Melt monthly price series columns from wide to long format.",
    ),
    "attach_metadata": (
        "Series metadata matching",
        "source_file, source_column",
        "Join series metadata on source_file and source_column.",
    ),
    "standardize_dates": (
        "Date standardization",
        "Date",
        "Parse source dates as MM/DD/YYYY; invalid parses are rejected.",
    ),
    "classify_missing_prices": (
        "Missing-value classification",
        "price, missing_type",
        "Classify missing prices by coverage and internal-gap status.",
    ),
    "fill_country_code": (
        "Country-code handling",
        "iso3_country_code",
        "Fill missing Egypt ISO3 values from country metadata.",
    ),
    "unit_standardization": (
        "Unit standardization",
        "unit, price, standard_unit",
        "Apply the configured unit mapping and price multiplier.",
    ),
    "price_type_standardization": (
        "Price-type standardization",
        "price_type",
        "Normalize supported RETAIL and WHOLESALE labels.",
    ),
    "price_type_classification": (
        "Price-type classification",
        "price_type",
        "Record the number of records in each standardized price type.",
    ),
    "conflicting_duplicates": (
        "Duplicate review",
        "observation keys, price",
        "Flag conflicting prices for manual review without removing them.",
    ),
    "outlier_detection": (
        "Outlier detection",
        "standard_price, is_outlier",
        "Flag potential outliers using 1.5 × IQR without removing them.",
    ),
    "final_cleaned_records": (
        "Output export",
        "",
        "Record the total number of retained cleaned records.",
    ),
    "final_rejected_records": (
        "Output export",
        "reject_reason",
        "Record the total number of rejected records and their reasons.",
    ),
}

REJECTION_METADATA = {
    "unmatched_series_metadata": (
        "Series metadata matching",
        "source_file, source_column",
        "Reject rows without a matching source-file and source-column metadata key.",
    ),
    "invalid_date": (
        "Date validation",
        "Date",
        "Reject rows whose source date cannot be parsed.",
    ),
    "outside_coverage": (
        "Missing-value handling",
        "price, Date",
        "Reject missing-price observations outside the series coverage period.",
    ),
    "internal_gap": (
        "Missing-value handling",
        "price, Date",
        "Reject missing-price observations between valid observations.",
    ),
    "no_valid_prices": (
        "Missing-value handling",
        "price",
        "Reject observations from a series with no valid prices.",
    ),
    "missing_price": (
        "Missing-value handling",
        "price",
        "Reject rows with no observed price; do not impute.",
    ),
    "invalid_numeric_price": (
        "Price validation",
        "price",
        "Reject prices that cannot be parsed as numeric values.",
    ),
    "non_finite_price": (
        "Price validation",
        "price",
        "Reject infinite price values.",
    ),
    "non_positive_price": (
        "Price validation",
        "price",
        "Reject prices less than or equal to zero.",
    ),
    "unsupported_unit": (
        "Unit validation",
        "unit",
        "Reject units that are not present in the configured conversion table.",
    ),
    "unknown_commodity_unit": (
        "Unit validation",
        "commodity",
        "Reject commodities without a configured expected unit.",
    ),
    "incompatible_commodity_unit": (
        "Unit validation",
        "commodity, unit",
        "Reject units incompatible with the commodity's configured standard unit.",
    ),
    "invalid_converted_price": (
        "Unit validation",
        "standard_price",
        "Reject non-finite prices after applying the configured conversion factor.",
    ),
    "invalid_price_type": (
        "Price-type validation",
        "price_type",
        "Reject price types other than RETAIL or WHOLESALE.",
    ),
    "exact_duplicate": (
        "Duplicate handling",
        "observation keys, price",
        "Reject duplicate observations with the same key and price.",
    ),
}


@dataclass
class CleaningAudit:
    rejected_rows: list[pd.DataFrame] = field(default_factory=list)
    changelog: list[dict] = field(default_factory=list)

    @staticmethod
    def first_example(df):
        return df.iloc[0].copy() if not df.empty else None

    @staticmethod
    def _serialize_example(example):
        if example is None:
            return ""
        if isinstance(example, pd.Series):
            return example.to_json(date_format="iso", default_handler=str)
        return pd.Series(example).to_json(date_format="iso", default_handler=str)

    @staticmethod
    def _metadata_for(operation, description):
        if operation != "reject_rows":
            return OPERATION_METADATA.get(
                operation,
                (
                    operation.replace("_", " ").capitalize(),
                    "",
                    str(description),
                ),
            )

        reason = str(description)
        metadata = REJECTION_METADATA.get(reason)
        if metadata is None and reason.startswith("missing_"):
            column = reason[len("missing_"):]
            metadata = (
                "Required-field validation",
                column,
                f"Reject rows with a missing {column} value.",
            )
        if metadata is None:
            metadata = (
                "Row validation and rejection",
                "",
                f"Reject rows matching the {reason} rule.",
            )
        return metadata

    def log_change(
        self,
        operation,
        affected_rows,
        description,
        before_count=None,
        after_count=None,
        before_value=None,
        after_value=None,
        before_example=None,
        after_example=None,
        step=None,
        column=None,
        rule=None,
    ):
        default_step, default_column, default_rule = self._metadata_for(
            operation,
            description,
        )
        if operation == "unit_standardization":
            default_rule = f"{default_rule} {description}."
        elif operation == "price_type_classification":
            default_rule = f"Count standardized {description}."

        self.changelog.append({
            "step": step or default_step,
            "column": column if column is not None else default_column,
            "rule": rule or default_rule,
            "rows_affected": int(affected_rows),
            "before_example": self._serialize_example(before_example),
            "after_example": self._serialize_example(after_example),
            "operation": operation,
            "affected_rows": int(affected_rows),
            "before_count": before_count,
            "after_count": after_count,
            "before_value": before_value,
            "after_value": after_value,
            "description": description,
            "details": "",
        })

    def changelog_for_export(self):
        entries = []
        zero_affected_rules = []
        for entry in self.changelog:
            if entry["operation"] == "reject_rows" and entry["affected_rows"] == 0:
                step, column, rule = self._metadata_for(
                    entry["operation"],
                    entry["description"],
                )
                zero_affected_rules.append({
                    "step": step,
                    "column": column,
                    "rule": entry["description"],
                    "rows_affected": 0,
                    "before_count": entry["before_count"],
                    "after_count": entry["after_count"],
                })
            else:
                entries.append(entry.copy())

        if zero_affected_rules:
            entries.append({
                "step": "Row validation and rejection",
                "column": "",
                "rule": (
                    f"No rows matched {len(zero_affected_rules)} rejection rules; "
                    "see details."
                ),
                "rows_affected": 0,
                "before_example": "",
                "after_example": "",
                "operation": "zero_affected_rejection_rules",
                "affected_rows": 0,
                "before_count": None,
                "after_count": None,
                "before_value": None,
                "after_value": None,
                "description": (
                    f"No records rejected by {len(zero_affected_rules)} rules"
                ),
                "before_example": "",
                "after_example": "",
                "details": json.dumps(zero_affected_rules),
            })
        return [
            {column: entry.get(column, "") for column in CHANGELOG_COLUMNS}
            for entry in entries
        ]

    def reject_rows(self, df, mask, reason):
        mask = mask.fillna(False).astype(bool)
        rejected = df.loc[mask].copy()
        rejected["reject_reason"] = reason
        remaining = df.loc[~mask].copy()

        if not rejected.empty:
            self.rejected_rows.append(rejected)

        self.log_change(
            operation="reject_rows",
            affected_rows=len(rejected),
            description=reason,
            before_count=len(df),
            after_count=len(remaining),
            before_value="included",
            after_value="rejected",
            before_example=self.first_example(df.loc[mask]),
            after_example=self.first_example(rejected),
        )
        return remaining
