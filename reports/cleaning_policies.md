# Data Cleaning and Standardization Policies

## 1. Missing Values Policy

Missing prices outside the observed coverage period are classified as `outside_coverage`. Missing prices within the observed coverage period are classified as `internal_gap`.

Both categories are excluded from the cleaned dataset and preserved in the rejected records file. No artificial prices are generated through imputation.

Missing Egyptian country codes are filled with EGY using verified country metadata.

Internal missing months may leave an incomplete monthly series and affect downstream year-over-year (YoY) calculations. YoY analyses should verify that both comparison months are present; the cleaning pipeline does not impute missing observations.

## 2. Date Standardization

Original dates are preserved in the `raw_date` column. Dates are converted from MM/DD/YYYY to a standardized datetime representation and exported in YYYY-MM-DD format.

Invalid dates are rejected.

## 3. Unit Standardization

Prices are standardized into EGP/kg, EGP/liter, or EGP/unit for the current Egyptian dataset.

Original prices and units are preserved. Conversion factors are documented in `unit_conversion_table.csv`.

Weight, volume, and item-based units are not converted across measurement categories without verified conversion information.

In the current dataset, every conversion factor actually applied is 1.0; the standardized unit labels do not imply that any recorded prices were numerically rescaled.

## 4. Retail and Wholesale Separation

Price types are standardized into RETAIL and WHOLESALE. Both categories are kept separate during duplicate detection and outlier analysis.

Separate retail and wholesale datasets are exported.

The current raw dataset contains RETAIL observations only. The pipeline supports WHOLESALE records, but none are present in this dataset snapshot.

## 5. Duplicate Handling

Exact duplicate observations are removed while retaining one representative record.

Conflicting prices with identical observation keys are flagged and exported for manual review.

## 6. Outlier Detection

Potential outliers are detected using the Interquartile Range (IQR) method.

Lower bound = Q1 − 1.5 × IQR

Upper bound = Q3 + 1.5 × IQR

Detection is performed separately for comparable commodity, market, currency, unit, and price-type groups.

Groups with fewer than four observations or zero IQR are not evaluated.

Potential outliers are flagged rather than automatically removed because they may represent genuine market price changes.

IQR is a distribution-based rule, not a model of market fundamentals. Sustained inflation-driven price increases can shift a series over time and may cause genuine observations to be flagged as outliers; conversely, changes within an inflationary trend may not be identified as unusual. Interpret flags in temporal and economic context, and do not treat them as proof of data errors.

## 7. Rejected Records

Rejected observations are preserved in `data/rejected/rejected_rows.csv` with their rejection reasons and original source references.

## 8. Cleaning Changelog

All cleaning operations are summarized in `reports/cleaning_changelog.csv`, including the operation name, affected record count, description, and programmatically generated before/after examples where records are affected. Examples include `source_file`, `raw_row_id`, and `source_column`. Zero-affected rejection rules are summarized in one entry, with each rule and its before/after counts retained in its details.

## 9. Data Traceability

Each observation is traceable through its source file, original data row identifier, and source column.

Original source files remain unchanged.

## 10. Validation

The cleaning pipeline validates record counts, positive prices, valid dates, standardized units, supported price types, and unique source references before exporting the final results.