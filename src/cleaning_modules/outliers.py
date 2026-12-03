from src.cleaning_modules.auditing import CleaningAudit


def detect_outliers(df, audit: CleaningAudit):
    df = df.copy()
    source_df = df.copy()
    df["is_outlier"] = False
    df["outlier_checked"] = False
    df["outlier_lower_bound"] = float("nan")
    df["outlier_upper_bound"] = float("nan")
    group_columns = [
        "iso3_country_code",
        "commodity",
        "market",
        "price_type",
        "currency",
        "unit",
    ]
    eligible = df.loc[~df["duplicate_conflict"]]
    for _, group in eligible.groupby(group_columns):
        if len(group) < 4:
            continue
        q1 = group["price"].quantile(0.25)
        q3 = group["price"].quantile(0.75)
        iqr = q3 - q1
        if iqr == 0:
            continue

        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr
        outliers = (
            (group["price"] < lower_bound)
            | (group["price"] > upper_bound)
        )
        df.loc[group.index, "is_outlier"] = outliers
        df.loc[group.index, "outlier_checked"] = True
        df.loc[group.index, "outlier_lower_bound"] = lower_bound
        df.loc[group.index, "outlier_upper_bound"] = upper_bound

    outlier_rows = df.loc[df["is_outlier"]]
    audit.log_change(
        operation="outlier_detection",
        affected_rows=df["is_outlier"].sum(),
        description="Flagged potential outliers using 1.5 IQR",
        before_count=len(df),
        after_count=len(df),
        before_value="unflagged",
        after_value="flagged",
        before_example=(
            source_df.loc[outlier_rows.index[0]]
            if not outlier_rows.empty
            else None
        ),
        after_example=audit.first_example(outlier_rows),
    )
    return df
