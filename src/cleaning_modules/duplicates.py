from src.cleaning_modules.auditing import CleaningAudit
from src.cleaning_modules.config import OBSERVATION_KEYS, TRACE_COLUMNS


def handle_duplicates(df, audit: CleaningAudit):
    df = df.copy().sort_values(TRACE_COLUMNS)
    exact_duplicates = df.duplicated(
        subset=OBSERVATION_KEYS + ["price"],
        keep="first",
    )
    df = audit.reject_rows(df, exact_duplicates, "exact_duplicate")

    conflict_before = df.copy()
    conflicting_duplicates = df.duplicated(
        subset=OBSERVATION_KEYS,
        keep=False,
    )
    df["duplicate_conflict"] = conflicting_duplicates
    audit.log_change(
        operation="conflicting_duplicates",
        affected_rows=conflicting_duplicates.sum(),
        description="Flagged conflicting prices for manual review",
        before_count=len(df),
        after_count=len(df),
        before_value="unflagged",
        after_value="flagged",
        before_example=(
            conflict_before.loc[conflicting_duplicates].iloc[0]
            if conflicting_duplicates.any()
            else None
        ),
        after_example=(
            df.loc[conflicting_duplicates].iloc[0]
            if conflicting_duplicates.any()
            else None
        ),
    )
    return df
