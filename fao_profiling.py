"""Profile the raw FAO FPMA price files and write the data-quality report.

Reads only data/raw/*.csv and writes into reports/. Nothing is cleaned,
imputed, converted or deleted here; that belongs to the cleaning stage.

Run from the project root:
    python -m src.fao_profiling
"""
from __future__ import annotations

import re

import pandas as pd

from src.fao_extraction import (DATE_COL, DATE_FORMAT, HEADER_MARKER, RAW_DIR,
                                RAW_FILES, ROOT, detect_skiprows, load_raw)

REPORTS = ROOT / "reports"
SERIES_PATTERN = re.compile(
    r"^(?P<country>[^,]+), (?P<price_type>[^,]+), (?P<market>[^,]+), "
    r"(?P<commodity>.+), (?P<currency>[A-Z]{3})/(?P<unit>.+)$"
)


def parse_series_name(column: str) -> dict:
    match = SERIES_PATTERN.match(column)
    return match.groupdict() if match else {}


def profile_file(file_name: str) -> dict:
    path = RAW_DIR / file_name
    df = load_raw(path)
    dates = pd.to_datetime(df[DATE_COL], format=DATE_FORMAT, errors="coerce")
    value_cols = [c for c in df.columns if c not in (HEADER_MARKER, DATE_COL)]
    values = df[value_cols].apply(pd.to_numeric, errors="coerce")

    full_range = pd.date_range(dates.min(), dates.max(), freq="MS")
    series_rows = []
    for col in value_cols:
        s = values[col]
        valid_dates = dates[s.notna()]
        meta = parse_series_name(col)
        series_rows.append({
            "source_file": file_name,
            "series_column": col,
            **meta,
            "rows": len(s),
            "non_missing": int(s.notna().sum()),
            "missing": int(s.isna().sum()),
            "missing_pct": round(s.isna().mean() * 100, 2),
            "first_valid_date": valid_dates.min().date().isoformat() if s.notna().any() else None,
            "last_valid_date": valid_dates.max().date().isoformat() if s.notna().any() else None,
            "min": s.min(), "median": s.median(), "max": s.max(),
            "non_positive": int((s <= 0).sum()),
            # missing values located between the first and last valid month
            "internal_gaps": int(s.loc[s.first_valid_index():s.last_valid_index()].isna().sum())
            if s.notna().any() else 0,
        })

    all_empty = values.isna().all(axis=1)
    return {
        "file": file_name,
        "skiprows": detect_skiprows(path),
        "rows": len(df), "columns": df.shape[1],
        "date_min": dates.min(), "date_max": dates.max(),
        "invalid_dates": int(dates.isna().sum()),
        "duplicate_dates": int(dates.duplicated().sum()),
        "exact_duplicate_rows": int(df.duplicated().sum()),
        "months_missing_in_range": len(full_range.difference(pd.DatetimeIndex(dates.dropna()))),
        "all_empty_rows": int(all_empty.sum()),
        "all_empty_dates": [d.date().isoformat() for d in dates[all_empty]],
        "iso3_non_null": int(df[HEADER_MARKER].notna().sum()),
        "dtypes": [
            {"source_file": file_name, "column": c, "dtype": str(t)}
            for c, t in df.dtypes.items()
        ],
        "series": series_rows,
    }


def md_table(frame: pd.DataFrame) -> str:
    cols = list(frame.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, row in frame.iterrows():
        lines.append("| " + " | ".join("" if pd.isna(v) else str(v) for v in row) + " |")
    return "\n".join(lines)


def main() -> None:
    REPORTS.mkdir(parents=True, exist_ok=True)
    price_files = [f["file"] for f in RAW_FILES if f["kind"] == "prices"]
    profiles = [profile_file(f) for f in price_files]

    series = pd.DataFrame([row for p in profiles for row in p["series"]])
    series.to_csv(REPORTS / "series_profile.csv", index=False, encoding="utf-8-sig")

    file_summary = pd.DataFrame([{
        "file": p["file"], "skiprows": p["skiprows"], "rows": p["rows"], "columns": p["columns"],
        "date_min": p["date_min"].date(), "date_max": p["date_max"].date(),
        "invalid_dates": p["invalid_dates"], "duplicate_dates": p["duplicate_dates"],
        "exact_duplicate_rows": p["exact_duplicate_rows"],
        "months_missing_in_range": p["months_missing_in_range"],
        "all_empty_rows": p["all_empty_rows"],
        "iso3_non_null": p["iso3_non_null"],
    } for p in profiles])
    file_summary.to_csv(REPORTS / "file_profile.csv", index=False, encoding="utf-8-sig")

    dtypes = pd.DataFrame([row for p in profiles for row in p["dtypes"]])
    dtypes.to_csv(REPORTS / "column_dtypes.csv", index=False, encoding="utf-8-sig")
    dtype_counts = (dtypes.groupby(["source_file", "dtype"]).size()
                    .reset_index(name="columns"))

    show = series[["commodity", "currency", "unit", "price_type", "market", "non_missing",
                   "missing", "missing_pct", "internal_gaps", "first_valid_date", "last_valid_date",
                   "min", "median", "max"]]
    empty_dates = sorted({d for p in profiles for d in p["all_empty_dates"]})
    total_missing = int(series["missing"].sum())
    total_cells = int(series["rows"].sum())

    report = f"""# FAO Data Quality Report

Generated by `python -m src.fao_profiling` from the raw files in `data/raw/`.
Every number below is computed from the current files; none is typed by hand.

## 1. Files profiled
{md_table(file_summary)}

- `skiprows` is detected automatically (the line that starts with `{HEADER_MARKER}`). The current exports have no descriptive lines above the header, so it is 0.
- Layout is **wide**: one row per month, one column per series. Country, price type, market, commodity, currency and unit are encoded inside each column name, not in separate columns.
- `iso3_country_code` is empty in every row of every file ({sum(p['iso3_non_null'] for p in profiles)} non-null values).
- Dates use the `MM/DD/YYYY` format (always the 1st of the month) and each file is sorted newest first.

### Column data types (as read by pandas, no conversion)
{md_table(dtype_counts)}

`Date` is read as text and parsed with `%m/%d/%Y` for the checks below; price columns are numeric (`float64`). The full column list with types is in `reports/column_dtypes.csv`.

## 2. Date coverage
- Earliest date: {min(p['date_min'] for p in profiles).date()}
- Latest date: {max(p['date_max'] for p in profiles).date()}
- Invalid or unparseable dates: {sum(p['invalid_dates'] for p in profiles)}
- Duplicate dates within a file: {sum(p['duplicate_dates'] for p in profiles)}
- Months missing inside each file's range: {sum(p['months_missing_in_range'] for p in profiles)}

## 3. Missing values
- Series (columns) profiled: {len(series)}
- Missing price cells: {total_missing:,} of {total_cells:,} ({total_missing / total_cells * 100:.1f}%)
- Rows where every series is empty: {sum(p['all_empty_rows'] for p in profiles)} ({', '.join(empty_dates) if empty_dates else 'none'})

- Missing cells that are leading or trailing (the series starts later or ends earlier than the file's date range): {total_missing - int(series['internal_gaps'].sum()):,}
- Missing cells that are internal gaps (between a series' first and last valid month): {int(series['internal_gaps'].sum())}

Internal gaps are the ones that need a missing-value policy; leading gaps only mean the series is shorter.

## 4. Duplicates
- Exact duplicate rows: {sum(p['exact_duplicate_rows'] for p in profiles)}
- Duplicate dates: {sum(p['duplicate_dates'] for p in profiles)}

## 5. Price ranges per series (raw values, no unit conversion)
{md_table(show)}

- Non-positive prices (zero or negative): {int(series['non_positive'].sum())}

## 6. Limitations and handoff
- Nothing was imputed, converted, flagged as an outlier or removed. Those decisions belong to the cleaning owner (Member 4).
- Series have different units (Kg, 1 unit, Liter), so prices across commodities are not directly comparable.
- Only RETAIL / National Average series exist for Egypt in this export. There are no wholesale series and no governorate-level markets.
- The wide-to-long reshape and the split of series names into market, commodity and price type belong to Member 3 and Member 4.
"""
    (REPORTS / "data_quality_report.md").write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
