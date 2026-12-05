# Egyptian Food Price Monitor

### Project overview

Egyptian Food Price Monitor is a data discovery and analysis project about reported food prices in Egypt. It combines monthly FAO food-price observations with annual World Bank inflation and exchange-rate indicators and a reference table of governorates. The project describes observed trends and their economic context; it does not estimate causal effects.

### Research question

How have reported prices for selected foods in Egypt changed over time, and what annual inflation and exchange-rate context accompanies those changes?

### Objectives

- Profile the available source data and document source quality.
- Prepare and clean FAO monthly food-price observations while preserving source traceability.
- Summarize prices by month and calculate year-over-year changes where a comparable prior-year month exists.
- Integrate annual economic indicators and geographic reference data without assigning national observations to governorates.
- Validate the integrated output and publish reports, a data dictionary, and figures.

## Sources

| Source | Data used | Collection and scope |
|---|---|---|
| FAO FPMA | Monthly domestic food prices and series metadata | Downloadable CSV exports are collected manually from FPMA. The three price files contain 13 Egyptian RETAIL / National Average series split across kg, liter, and unit files. `src.fao_extraction.py` profiles the saved exports and maintains manifest details; it does not download FAO prices. |
| World Bank Indicators API | Egypt annual CPI inflation (`FP.CPI.TOTL.ZG`) and official exchange rate (`PA.NUS.FCRF`) | `src.world_bank_api.py` retrieves paginated API responses with a 30-second timeout and up to three retries. It saves versioned raw JSON snapshots and interim CSVs. A failed indicator is logged and makes the refresh exit unsuccessfully. No API key is required. |
| Wikipedia — Subdivisions of Egypt | Governorate names and population values | `src.wikipedia_scraper.py` parses the saved or fetched page and validates 27 unique rows with positive integer population values. When it requests a page, it checks `robots.txt`, uses a descriptive User-Agent containing the project repository URL, applies at least one second between requests (and respects a longer crawl delay), and caches downloaded content. |

FAO observations in the current dataset are national averages. The Wikipedia table cannot localize those prices to governorates. The separate source evaluation reports assess their corresponding sources: `reports/source_evaluation.md` evaluates FAO, `reports/world_bank_source_evaluation.md` evaluates the World Bank, and `reports/wikipedia_source_evaluation.md` evaluates Wikipedia.

### Key project structure

~~~text
data/
  raw/          Source files, versioned snapshots, and MANIFEST.csv
  interim/      Series metadata, cleaned prices, monthly prices, and indicators
  rejected/     Rejected observations with reasons
  final/        final_dataset.csv and data_dictionary.csv
src/
  cleaning.py, cleaning_modules/
  fao_extraction.py, fao_profiling.py
  integration.py, pipeline.py, validation.py
  text_processing.py, transformation.py, visualization.py
  wikipedia_scraper.py, world_bank_api.py
tests/           Component tests
reports/         Profiling, cleaning, integration, validation, and source reports
reports/figures/ Twelve generated PNG figures
logs/            API and pipeline logs
config.yaml       Pipeline paths, dates, allowed values, and switches
requirements.txt  Pinned Python dependencies
schedule.md       Monthly refresh trigger, owners, execution order, and retry plan
~~~

## How to Run

### Technologies

- Python for extraction, cleaning, transformation, integration, and reporting.
- pandas for tabular data processing.
- Requests and BeautifulSoup4 for API access and HTML parsing.
- PyYAML for configuration.
- Matplotlib for figures.
- pytest for component tests.
- Git and GitHub for version control and collaboration.

The six existing runtime and test dependencies are pinned in `requirements.txt`: pandas 3.1.1, pytest 9.2.0, beautifulsoup4 4.15.0, requests 2.34.2, matplotlib 3.11.2, and PyYAML 6.0.4.

### Get started

Run these commands from the repository root:

~~~bash
python -m venv .venv
~~~

Windows PowerShell:

~~~powershell
.\.venv\Scripts\Activate.ps1
~~~

POSIX shell:

~~~bash
source .venv/bin/activate
~~~

Install the pinned dependencies:

~~~bash
python -m pip install -r requirements.txt
~~~

### Collect and prepare source data

Only source collection is separate from the offline pipeline. FAO exports are manual. If replacing the current FAO files, archive them first; then export the newest available files from FPMA.

~~~bash
python -m src.fao_extraction --archive-current
# Manually export the current FPMA CSVs into the configured data/raw/ paths.
python -m src.fao_extraction
python -m src.world_bank_api
python -m src.wikipedia_scraper
~~~

The archive command is for use before replacing FAO snapshots. World Bank and Wikipedia refresh commands may access the network; the offline pipeline below does not call either network refresh path. The World Bank refresh logs indicator failures and exits nonzero. The Wikipedia refresh checks robots.txt, applies request pacing, and can reuse its saved page.

### Run the offline integration and publishing pipeline

~~~bash
python -m src.pipeline
~~~

This command starts from the saved raw FAO CSVs, World Bank JSON snapshots, and Wikipedia HTML. It regenerates FAO profiles, governorates, series metadata and match review, World Bank interim indicators, cleaned prices, and monthly prices; it then integrates the current-run DataFrames, validates them, generates figures after successful validation, and exports the final dataset and data dictionary. It does not collect or refresh external sources. No previously generated interim dataset is used as a substitute for executing cleaning or transformation.

The pipeline log is `logs/pipeline.log`; its timestamps are formatted explicitly in UTC. Observation dates are calendar dates without time zones.

### Test the components

Run the full test suite with:

~~~bash
python -m pytest -v tests
~~~

Or run tests for a component:

~~~bash
python -m pytest -v tests/test_fao_extraction.py
python -m pytest -v tests/test_world_bank_api.py
python -m pytest -v tests/test_wikipedia_scraper.py tests/test_text_processing.py
python -m pytest -v tests/test_cleaning_modules.py
python -m pytest -v tests/test_transformation.py tests/test_visualization.py
~~~

The latest full test-suite run recorded 87 passed and 1 warning. The visualization orchestration test was updated to cover all twelve figure functions. The integration/publishing command is an end-to-end run over saved inputs, not a replacement for the component test suite.

### Data management and traceability

- Raw source files and snapshots are kept under `data/raw/`; FAO files can be archived before replacement, and API and Wikipedia captures use versioned snapshots.
- `data/raw/MANIFEST.csv` covers seven current FAO, World Bank, and Wikipedia source snapshots and records source URLs, retrieval-time status/timestamps, SHA256 hashes, row counts, and notes. Historical retrieval timestamps that cannot be verified remain marked unknown; filesystem modification times are not presented as actual retrieval times.
- Cleaned and monthly data are stored under `data/interim/`. Rejected observations and `reject_reason` values are stored under `data/rejected/`.
- Cleaned observations retain `source_file`, `raw_row_id`, and `source_column`, along with original values such as `raw_price`, `raw_date`, and `raw_unit`.
- Reports and outputs are under `reports/` and `data/final/`. Raw source content is not edited by the offline integration pipeline.

`config.yaml` contains local paths, input files, date bounds, allowed labels, the expected missing year, and pipeline switches. Some operational values—including source URLs, retry and timeout settings, unit mappings, and IQR settings—remain defined in code.

The monthly refresh begins on the first business day of each month at 09:00 Africa/Cairo time. Member 6 coordinates the cycle; role owners and the source-to-publishing execution order are in `schedule.md`. Its retry plan recommends up to three retries for temporary failures after the underlying issue is addressed.

## Row Counts

Counts below are from the saved raw CSVs, cleaned/rejected outputs, and final dataset. “Raw observations” means the long-form count after melting each wide source file; wide month rows are shown separately.

| FAO source file | Raw wide rows | Series | Raw long observations | Cleaned | Rejected | Final integrated | Reconciliation |
|---|---:|---:|---:|---:|---:|---:|---|
| `fao_raw_kg.csv` | 142 | 10 | 1,420 | 1,148 | 272 | 1,148 | 1,420 = 1,148 + 272 |
| `fao_raw_unit.csv` | 118 | 2 | 236 | 186 | 50 | 186 | 236 = 186 + 50 |
| `fao_raw_liter.csv` | 118 | 1 | 118 | 118 | 0 | 118 | 118 = 118 + 0 |
| **Total** | **378** | **13** | **1,774** | **1,452** | **322** | **1,452** | **1,774 = 1,452 + 322** |

The 322 rejected observations comprise 292 `outside_coverage` and 30 `internal_gap` rows. The cleaned and final counts are grouped by `source_file`. Both the integrated final dataset and the monthly transformed dataset contain 1,452 rows. The final dataset has 37 columns; the monthly dataset has 11. These counts do not include the separate unit-conversion table, World Bank indicators, or governorate reference data.

Other current source/output counts are 66 annual records per World Bank indicator for 1960–2025 and 27 governorate rows. These are separate reference datasets, not part of the FAO row reconciliation.

## Key Cleaning Decisions

### Cleaning pipeline

`src/cleaning.py` coordinates modules under `src/cleaning_modules/`:

1. Load the raw FAO price files and preserve source references.
2. Reshape wide price columns to long observations.
3. Join series metadata on source file and source column.
4. Parse source dates consistently and retain the original date.
5. Classify missing-price observations by coverage or internal gap.
6. Validate required fields and reject invalid dates or prices.
7. Standardize compatible units and price-type labels.
8. Detect exact duplicates and identify conflicting duplicate prices.
9. Flag potential outliers using IQR bounds.
10. Validate and export cleaned records, rejected rows, and audit reports.

The component responsibilities are separated across `data_loading.py`, `dates.py`, `missing_values.py`, `units.py`, `price_types.py`, `duplicates.py`, `outliers.py`, `auditing.py`, `exporting.py`, and the cleaning `validation.py`.

### Cleaning policies and reasons

- **No price imputation:** Missing prices are excluded from cleaned price observations, not filled with estimates. Missing cells are classified as `outside_coverage`, `internal_gap`, `no_valid_prices`, or `invalid_date` as applicable; rejected rows retain `reject_reason`.
- **Preserve traceability:** Source file, raw row ID, source column, and original values are retained so observations can be traced to the source.
- **Use verified country metadata:** A missing Egyptian ISO3 value is filled as `EGY` from country metadata; the original raw country code is preserved separately.
- **Validate dates and prices:** Invalid dates, missing required fields, and non-finite or non-positive prices do not pass into the cleaned price output.
- **Convert only supported units:** Conversion uses the configured commodity/unit mapping and preserves raw price and unit fields. Every conversion factor applied in the current snapshot is 1.0; no price distribution shift is implied.
- **Keep price types separate:** RETAIL and WHOLESALE labels are standardized but not combined. The current source has retail observations only.
- **Review duplicates:** Exact duplicate observations are rejected; conflicting prices are retained for review rather than silently collapsed.
- **Flag, do not delete, outliers:** Potential outliers are identified with 1.5 × IQR bounds. Small groups and groups with zero IQR are skipped.
- **Aggregate monthly prices with the median:** The median reduces sensitivity to within-month variation. YoY compares the same calendar month one year earlier and remains missing when that month is unavailable.

Key cleaning outputs include `data/interim/cleaned_prices.csv`, `data/interim/retail_prices.csv`, `data/interim/wholesale_prices.csv` (empty for this snapshot), `data/rejected/rejected_rows.csv`, `reports/cleaning_changelog.csv`, `reports/outlier_review.csv`, and `reports/duplicate_conflict_review.csv`. `unit_conversion_table.csv` documents the supported conversion mappings.

The cleaning changelog begins with `step`, `column`, `rule`, `rows_affected`, `before_example`, and `after_example`; it retains the existing operation, counts, descriptions, values, and details for traceability.

### Integration and validation

`src/integration.py` combines monthly prices and cleaned observations, attaches geographic reference and match-review data, and joins annual World Bank indicators by year. Merge keys and cardinalities are checked and merge counts are recorded in `reports/integration_report.md`. National Average observations remain national and are not assigned to governorates.

For the current snapshot, the monthly/cleaned price merge matched 1,452 of 1,452 rows, with zero one-sided rows. Each World Bank indicator matched 1,322 monthly rows; 130 rows for 2026 have no annual indicator value. The current source observations end in October 2026, while the World Bank series end in 2025.

`src/validation.py` runs 12 checks and records PASS/FAIL status and failing-row counts in `reports/validation_report.md`. The checks cover prices, price types, dates and configured range, market/geographic status, and economic indicator values. Validation failures stop the pipeline when `fail_on_validation_errors` is enabled. Cleaning has its own unit checks; the final integration validator does not currently add a standardized-unit check.

## Figures

All twelve PNGs are written under `reports/figures/` by `src/visualization.py` after successful pipeline validation. Figures 07–12 are the six required assignment figures and use saved or pipeline-computed project data.

### Required assignment figures

1. **Figure 07 — `07_missing_values_before_after.png`:** Horizontal missing-value percentages before and after cleaning. Raw FAO price cells are 18.2% missing overall; onions reach 59.9%. Missing-price rows are excluded, not imputed; `iso3_country_code` is filled as EGY from country metadata while `raw_country_code` preserves the original.
2. **Figure 08 — `08_price_distribution_before_after.png`:** Raw price versus cleaned standard-price distributions, separated by unit. Within each unit panel, valid distributions match in the current snapshot.
3. **Figure 09 — `09_main_merge_match_status.png`:** Main merge matched versus one-side-only rows. All 1,452 rows match, with zero one-sided rows.
4. **Figure 10 — `10_wheat_flour_rice_retail_trends.png`:** Monthly EGP/kg retail prices for wheat flour and packaged/unpackaged rice. In October 2026, the respective prices are 24.18, 39.07, and 29.71 EGP/kg.
5. **Figure 11 — `11_prices_before_after_unit_conversion.png`:** Raw and standardized prices by commodity. Applied factors are all 1.0, so the actual distributions overlap.
6. **Figure 12 — `12_latest_month_yoy_by_commodity.png`:** Sorted YoY percentage changes for the latest available month, October 2026. Potatoes are highest at +78.1% and eggs lowest at -19.6%.

### Other retained figures

The six overview figures remain in `reports/figures/`:

- `01_monthly_price_trends.png`
- `02_yoy_price_trends.png`
- `03_annual_price_trends.png`
- `04_yoy_heatmap.png`
- `05_seasonal_price_patterns.png`
- `06_latest_commodity_prices.png`

Findings and figure notes are maintained in `reports/visualization_notes.md`.

## Limitations

### Data limitations

- The available FAO observations are national-average retail prices. There are no wholesale prices or governorate-level food-price observations in the current dataset.
- Coverage varies by series. Missing price cells are not imputed; YoY is unavailable for 159 of 1,452 rows where the matching prior-year month is missing.
- Food-price observations end in October 2026. World Bank indicators are annual and end in 2025, so the 130 monthly rows in 2026 lack both annual indicators.
- Wikipedia population reference years are not retained, and population values cannot be used to localize national-average food prices.
- The analysis is descriptive and does not establish that inflation or exchange-rate movements caused food-price changes.

### Audit status and remaining limitations

The earlier compliance audit findings are retained here with their updated status:

- **Addressed:** Wikipedia refreshes now check robots.txt, send the descriptive project User-Agent, and apply request pacing. World Bank indicator failures are logged and make refresh exit unsuccessfully. Pipeline log timestamps are explicitly UTC. Dependencies are pinned, and `schedule.md` now specifies a monthly trigger, role owners, execution order, and retry plan.
- **Provenance limitation:** The manifest now covers the FAO, World Bank, and Wikipedia source snapshots with source URLs, hashes, row counts, and notes. Historical retrieval times that cannot be verified remain unknown; filesystem modification-time proxies were not reconstructed as retrieval timestamps.
- **Matching:** Matching remains exact. Geographic fuzzy matching is not applicable to the current National Average series, and no governorate assignments are invented. Arabic normalization is not applicable to the current English source names.
- **Configuration:** Some operational settings, including URLs, request retry/timeout values, unit mappings, and IQR settings, remain in code rather than `config.yaml`.
- **Validation:** The 12-check final integration validator does not include a separate standardized-unit check, although the cleaning validator checks units.
- **Data dictionary:** All-null `raw_country_code` and `governorate` columns can be inferred as float64 when the CSV is read back. Their null values are valid and are not replaced just to change type inference.
- **Tests:** The latest full test-suite run recorded 87 passed and 1 warning. The visualization orchestration test now covers all twelve generated figures.

## Team Roles

| Member | Role | Responsibilities and outputs |
|---|---|---|
| 1 | FAO Data Collection & Profiling | Manually collect and preserve FPMA exports; profile the source files and series. Owns `src/fao_extraction.py`, `src/fao_profiling.py`, the raw FAO CSVs and catalog, `data/raw/MANIFEST.csv`, and source profiling reports. |
| 2 | World Bank API & Data Extraction | Retrieve Egypt's annual inflation and exchange-rate series, preserve raw API responses, and prepare indicator CSVs. Owns `src/world_bank_api.py`, versioned raw JSON snapshots, `data/interim/inflation.csv`, `data/interim/exchange_rate.csv`, and API extraction reporting/logging. |
| 3 | Wikipedia Scraping & Text Processing | Refresh and validate the governorate reference table; parse FAO series metadata; maintain market-to-governorate review inputs. Owns `src/wikipedia_scraper.py`, `src/text_processing.py`, governorate source/output files, `series_breakdown.csv`, and `market_governorate_match_review.csv`. National Average is recorded as national, not assigned to a governorate. |
| 4 | Data Cleaning & Standardization | Reshape and validate FAO observations; apply missing-value, date, unit, price-type, duplicate, and outlier policies; retain rejected records and audit evidence. Owns `src/cleaning.py`, `src/cleaning_modules/`, cleaned and rejected datasets, the changelog, and cleaning review reports. |
| 5 | Transformation & Visualization | Calculate monthly medians and YoY changes; generate and document the twelve figures. Owns `src/transformation.py`, `src/visualization.py`, `data/interim/monthly_prices.csv`, `reports/figures/`, and `reports/visualization_notes.md`. |
| 6 | Integration, Validation & Publishing | Integrate prepared local datasets, review merge and validation reports, run the offline pipeline, and publish final outputs. Owns `src/integration.py`, `src/validation.py`, `src/pipeline.py`, `data/final/final_dataset.csv`, `data/final/data_dictionary.csv`, integration/validation reports, `logs/pipeline.log`, and `schedule.md`. |
