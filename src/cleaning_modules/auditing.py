import json
from dataclasses import dataclass, field

import pandas as pd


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
    ):
        self.changelog.append({
            "operation": operation,
            "affected_rows": int(affected_rows),
            "before_count": before_count,
            "after_count": after_count,
            "before_value": before_value,
            "after_value": after_value,
            "description": description,
            "before_example": self._serialize_example(before_example),
            "after_example": self._serialize_example(after_example),
            "details": "",
        })

    def changelog_for_export(self):
        entries = []
        zero_affected_rules = []
        for entry in self.changelog:
            if entry["operation"] == "reject_rows" and entry["affected_rows"] == 0:
                zero_affected_rules.append({
                    "rule": entry["description"],
                    "before_count": entry["before_count"],
                    "after_count": entry["after_count"],
                })
            else:
                entries.append(entry.copy())

        if zero_affected_rules:
            entries.append({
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
        return entries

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
