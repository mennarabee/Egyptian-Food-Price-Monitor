# Egyptian Food Price Monitor

## Project Overview

**Egyptian Food Price Monitor** is a data discovery and analysis project that monitors food prices in Egypt and explores their relationship with key economic indicators.

The project collects data from multiple sources, processes and integrates the datasets, and provides insights into food price trends over time.

## Project Objectives

- Collect and analyze food price data from the FAO.
- Extract inflation and exchange rate data from the World Bank API.
- Scrape governorate and population information from Wikipedia.
- Process FAO series metadata and prepare market-to-governorate matching reviews.
- Clean and standardize the collected datasets.
- Handle missing values, invalid records, duplicates, and potential outliers.
- Transform the data to identify food price trends and patterns.
- Visualize the results through meaningful charts and reports.
- Integrate datasets and validate the final output.

## Team Structure

The project is developed by a team of six members:

1. **FAO Data Collection & Profiling** -- Collecting FAO food price data and performing initial data profiling.
2. **World Bank API & Data Extraction** -- Extracting Egypt's inflation and official exchange-rate indicators from the World Bank API, and saving raw and interim datasets.
3. **Wikipedia Scraping & Text Processing** -- Extracting Egypt's governorate names and population figures, parsing FAO series metadata, and preparing a review of market-to-governorate matching.
4. **Data Cleaning & Standardization** -- Cleaning FAO price observations, handling missing and invalid values, standardizing dates, units, and price types, handling duplicates, detecting potential outliers, and generating cleaning audit reports.
5. **Transformation & Visualization** -- Transforming the data and creating visualizations.
6. **Integration, Validation & Publishing** -- Integrating datasets, validating results, and preparing the final deliverables.

## Project Structure

```text
Egyptian-Food-Price-Monitor/
├── data/
│   ├── raw/
│   │   ├── fao_raw_kg.csv
│   │   ├── fao_raw_liter.csv
│   │   ├── fao_raw_unit.csv
│   │   ├── fao_series_catalog.csv
│   │   ├── MANIFEST.csv
│   │   ├── wikipedia_governorates.html
│   │   ├── world_bank_exchange_rate.json
│   │   └── world_bank_inflation.json
│   ├── interim/
│   │   ├── cleaned_prices.csv
│   │   ├── exchange_rate.csv
│   │   ├── governorates.csv
│   │   ├── inflation.csv
│   │   ├── market_governorate_match_review.csv
│   │   ├── monthly_prices.csv
│   │   ├── retail_prices.csv
│   │   ├── series_breakdown.csv
│   │   └── wholesale_prices.csv
│   ├── rejected/
│   │   └── rejected_rows.csv
│   └── final/
│       ├── final_dataset.csv
│       └── data_dictionary.csv
├── src/
│   ├── cleaning.py
│   ├── fao_extraction.py
│   ├── fao_profiling.py
│   ├── integration.py
│   ├── pipeline.py
│   ├── text_processing.py
│   ├── transformation.py
│   ├── validation.py
│   ├── visualization.py
│   ├── wikipedia_scraper.py
│   ├── world_bank_api.py
│   ├── __init__.py
│   ├── cleaning_modules/
│   │   ├── auditing.py
│   │   ├── config.py
│   │   ├── data_loading.py
│   │   ├── dates.py
│   │   ├── duplicates.py
│   │   ├── exporting.py
│   │   ├── missing_values.py
│   │   ├── outliers.py
│   │   ├── price_types.py
│   │   ├── units.py
│   │   └── validation.py
│   ├── cleaning/
│   ├── extraction/
│   ├── integration/
│   ├── scraping/
│   ├── transformation/
│   └── validation/
├── tests/
│   ├── test_cleaning_modules.py
│   ├── test_fao_extraction.py
│   ├── test_text_processing.py
│   ├── test_transformation.py
│   ├── test_visualization.py
│   ├── test_wikipedia_scraper.py
│   └── test_world_bank_api.py
├── docs/
│   └── scrapping_README.md
├── notebooks/
├── reports/
│   ├── cleaning_changelog.csv
│   ├── cleaning_policies.md
│   ├── column_dtypes.csv
│   ├── data_quality_report.md
│   ├── duplicate_conflict_review.csv
│   ├── file_profile.csv
│   ├── integration_report.md
│   ├── outlier_review.csv
│   ├── series_profile.csv
│   ├── source_evaluation.md
│   ├── validation_report.md
│   ├── visualization_notes.md
│   └── figures/
│       ├── 01_monthly_price_trends.png
│       ├── 02_yoy_price_trends.png
│       ├── 03_annual_price_trends.png
│       ├── 04_yoy_heatmap.png
│       ├── 05_seasonal_price_patterns.png
│       └── 06_latest_commodity_prices.png
├── logs/
│   ├── api_extraction.log
│   └── pipeline.log
├── config.yaml
├── schedule.md
├── API_Extraction_Report.md
├── unit_conversion_table.csv
├── requirements.txt
├── .gitignore
├── .gitattributes
└── README.md
```

The structure highlights the main modules and folders used by the data collection and processing stages. Additional files and folders may be added as the remaining project stages are implemented.

## Technologies

- **Python** -- Main programming language used across the project.
- **Pandas** -- Data manipulation, integration, transformation, and cleaning.
- **Requests** -- Sending HTTP requests to external APIs and web pages.
- **BeautifulSoup4** -- HTML parsing and web scraping.
- **PyYAML** -- Loading and managing pipeline configuration from YAML files.
- **Pytest** -- Automated testing and validation of project components.
- **Matplotlib** -- Generating data visualizations and analytical charts.
- **Git & GitHub** -- Version control, code management, and team collaboration.

## Data Sources and Pipeline

### Member 1 -- FAO Data Collection & Profiling

FAO food-price data is extracted and organized into raw CSV files. The extraction stage also produces a series catalog and profiling outputs to document the available data and its quality.

Main raw outputs:

- `data/raw/fao_raw_kg.csv`
- `data/raw/fao_raw_unit.csv`
- `data/raw/fao_raw_liter.csv`
- `data/raw/fao_series_catalog.csv`
- `data/raw/MANIFEST.csv`

Main profiling reports include source evaluation, data quality, file profiles, column data types, and series profiles under `reports/`.

The extracted FAO series currently represent **RETAIL / National Average** observations. They do not provide governorate-level or wholesale observations.

### Member 2 -- World Bank API & Data Extraction

The World Bank module retrieves economic indicators for Egypt through the World Bank API.

| Indicator | World Bank indicator code | Description |
|---|---|---|
| Inflation | `FP.CPI.TOTL.ZG` | Inflation, consumer prices (annual %) |
| Official exchange rate | `PA.NUS.FCRF` | Official exchange rate (LCU per US$, period average) |

Main files:

- `src/world_bank_api.py` -- API extraction logic.
- `data/raw/world_bank_inflation.json` -- Raw inflation API response.
- `data/raw/world_bank_exchange_rate.json` -- Raw exchange-rate API response.
- `data/interim/inflation.csv` -- Structured inflation data.
- `data/interim/exchange_rate.csv` -- Structured exchange-rate data.
- `API_Extraction_Report.md` -- Extraction and data summary report.

The extraction module handles paginated API responses and retries temporary request failures. Raw JSON responses are retained separately from the interim CSV files to support traceability.

### Member 3 -- Wikipedia Scraping & Text Processing

This stage extracts Egypt's governorate names and population figures from the governorates table on Wikipedia. It also processes the FAO series catalog and prepares a review file for matching FAO market names to governorates.

Main code files:

- `src/wikipedia_scraper.py` -- Downloads or reuses cached Wikipedia HTML, identifies the governorates table, extracts governorate names and population values, validates the extracted data, and saves the result.
- `src/text_processing.py` -- Parses FAO series metadata, creates a structured series breakdown, normalizes market names, and prepares the matching review.

Main outputs:

- `data/raw/wikipedia_governorates.html` -- Cached source HTML used by the scraper.
- `data/interim/governorates.csv` -- Extracted governorate names and population values.
- `data/interim/series_breakdown.csv` -- Structured FAO series metadata, including source file and source column information.
- `data/interim/market_governorate_match_review.csv` -- Review of normalized market names and their governorate matching status.

The scraper validates that the extracted dataset contains 27 governorates, with unique names and positive integer population values.

**Matching note:** The current FAO series use `National Average` as the market value. This is a national-level label, not a governorate, so it is expected to have no governorate match. The matching review records this status rather than treating it as a failed governorate match.

If the review file already contains `manual_decision` values, the text-processing step carries them forward by market name when regenerating the review file. Preserve this column when making manual review decisions.

### Member 4 -- Data Cleaning & Standardization

This stage processes the raw FAO price datasets and prepares standardized, validated datasets for subsequent analysis and integration.

The cleaning pipeline is implemented in `src/cleaning.py` and uses dedicated modules under `src/cleaning_modules/`.

#### Cleaning Pipeline

The pipeline performs the following operations:

1. **Data Loading:** Loads the raw FAO price files and preserves source references.
2. **Wide-to-Long Transformation:** Converts the original wide-format price datasets into a long-format structure.
3. **Metadata Integration:** Attaches FAO series metadata using source file and source column identifiers.
4. **Date Standardization:** Converts dates from `MM/DD/YYYY` into standardized datetime values.
5. **Missing-Value Classification:** Classifies missing prices as:
   - `outside_coverage`
   - `internal_gap`
   - `no_valid_prices`
   - `invalid_date`
6. **Missing and Invalid Value Handling:** Rejects missing or invalid observations, handles missing Egypt country codes using verified country metadata, and validates required fields.
7. **Unit Standardization:** Standardizes prices into `EGP/kg`, `EGP/liter`, or `EGP/unit` using the configured conversion factors.
8. **Price-Type Standardization:** Normalizes supported price types into `RETAIL` and `WHOLESALE`.
9. **Duplicate Handling:** Removes exact duplicate observations while retaining conflicting price records for manual review.
10. **Outlier Detection:** Detects potential outliers using the Interquartile Range (IQR) method.
11. **Export and Validation:** Validates the final cleaned and rejected records before exporting datasets and reports.

#### Cleaning Policies

The cleaning process follows these policies:

- Original raw datasets are preserved and are not overwritten.
- Missing prices are not imputed.
- Missing observations outside the valid coverage period are classified separately from internal gaps.
- Invalid dates and non-positive prices are rejected.
- Original prices, units, dates, and source references are retained for traceability.
- Unit conversions are applied only when supported by the configured conversion mapping.
- Retail and wholesale observations are handled separately.
- Exact duplicates are rejected while conflicting prices are flagged for manual review.
- Potential outliers are flagged rather than automatically removed.
- Rejected observations are retained with their rejection reasons.

#### Main Code Files

- `src/cleaning.py` -- Main entry point for the complete cleaning pipeline.
- `src/cleaning_modules/config.py` -- Defines project paths, raw input files, observation keys, traceability columns, unit conversions, and expected commodity units.
- `src/cleaning_modules/data_loading.py` -- Loads raw price files, converts wide-format datasets into long format, and attaches series metadata.
- `src/cleaning_modules/auditing.py` -- Records rejected observations and maintains the cleaning changelog with before-and-after examples.
- `src/cleaning_modules/dates.py` -- Standardizes observation dates.
- `src/cleaning_modules/missing_values.py` -- Classifies missing prices and handles missing or invalid records.
- `src/cleaning_modules/units.py` -- Validates and standardizes measurement units and converts prices.
- `src/cleaning_modules/price_types.py` -- Standardizes and validates retail and wholesale labels.
- `src/cleaning_modules/duplicates.py` -- Identifies exact duplicates and flags conflicting observations.
- `src/cleaning_modules/outliers.py` -- Detects potential outliers using IQR bounds.
- `src/cleaning_modules/exporting.py` -- Exports cleaned datasets, rejected records, and quality reports.
- `src/cleaning_modules/validation.py` -- Validates record counts, prices, dates, units, price types, duplicate records, and source traceability.

#### Main Outputs

| Output file | Location | Description |
|---|---|---|
| `cleaned_prices.csv` | `data/interim/` | Standardized cleaned price observations |
| `retail_prices.csv` | `data/interim/` | Cleaned retail price observations |
| `wholesale_prices.csv` | `data/interim/` | Cleaned wholesale price observations |
| `rejected_rows.csv` | `data/rejected/` | Rejected records with rejection reasons |
| `cleaning_changelog.csv` | `reports/` | Cleaning operations, affected record counts, and audit examples |
| `outlier_review.csv` | `reports/` | Potential outliers flagged for review |
| `duplicate_conflict_review.csv` | `reports/` | Conflicting duplicate observations requiring manual review |
| `unit_conversion_table.csv` | Project root | Supported unit conversion mappings and conversion factors |

**Traceability:** Each observation retains its original `source_file`, `raw_row_id`, and `source_column` references. Original values are also preserved in fields such as `raw_price`, `raw_date`, and `raw_unit`.

**Current dataset note:** The available FAO observations are RETAIL / National Average records. Therefore, the current cleaning run produces retail observations only, while the pipeline supports both retail and wholesale price types.

#### Cleaning Execution

Run the complete cleaning pipeline from the project root:

```bash
python -m src.cleaning
```

The pipeline validates the results before exporting the generated datasets and reports.

#### Cleaning Validation

The validation module checks:

- The total number of cleaned and rejected records matches the original record count.
- Cleaned prices are present, positive, and finite.
- Cleaned dates are valid.
- Measurement units are standardized.
- Price types are supported.
- Country codes are present.
- Exact duplicate observations are not retained.
- Rejected records have rejection reasons.
- Source references are unique and match the original records.

The cleaning module tests are located in `tests/test_cleaning_modules.py`.

Run only the Member 4 tests:

```bash
python -m pytest -v tests/test_cleaning_modules.py
```

### Member 5 -- Transformation & Visualization

This stage transforms the cleaned datasets and creates visualizations to explore food price trends and relationships between food prices and economic indicators.

### Member 6 -- Integration, Validation & Publishing


This stage integrates the processed datasets, validates the final outputs, and prepares the project's final deliverables.

#### Integration Process

The integration module combines the following datasets:

- `monthly_prices.csv` -- Monthly food-price observations.
- `cleaned_prices.csv` -- Cleaned observations and source traceability.
- `governorates.csv` -- Egyptian governorate information.
- `market_governorate_match_review.csv` -- Market-to-governorate matching results.
- `inflation.csv` -- Annual World Bank inflation indicators.
- `exchange_rate.csv` -- Annual World Bank exchange-rate indicators.

The integration process performs the following operations:

1. Validates input schemas and integration keys.
2. Integrates monthly prices with cleaned observations.
3. Preserves national-level markets without assigning them to individual governorates.
4. Attaches annual World Bank inflation and exchange-rate indicators using the observation year.
5. Tracks matched, unmatched, and unresolved records.
6. Generates an integration report containing merge statistics.

**Geographic limitation:** The current FAO dataset contains National Average observations only. Therefore, all current records remain national-level records without governorate assignments.

**Economic indicators:** World Bank indicators are annual values repeated across the corresponding monthly food-price records. The available World Bank data ends in 2025, so 2026 observations have missing annual indicator values.

#### Data Validation

The validation module performs 11 checks covering:

- Positive food prices.
- Missing food prices.
- Missing price types.
- Allowed price types.
- Valid observation dates.
- Configured date range.
- Missing market information.
- Valid geographic levels.
- National records without governorate assignments.
- Valid inflation values.
- Positive exchange rates.

Validation results are classified as PASS or FAIL and saved in `reports/validation_report.md`, including the failing-row count for each check.

#### Offline Integration Pipeline

The complete integration and publishing pipeline can be executed from the project root:

```bash
python -m src.pipeline
```

The pipeline:

1. Loads locally stored intermediate datasets.
2. Integrates the datasets.
3. Runs all validation checks.
4. Generates integration and validation reports.
5. Exports the final integrated dataset.
6. Generates the data dictionary.
7. Records execution events in the pipeline log.

The pipeline runs offline and does not require external API requests.

#### Configuration and Logging

- `config.yaml` -- Central configuration for input files, output directories, validation rules, pipeline behavior, and logging.
- `logs/pipeline.log` -- Records pipeline execution messages, warnings, and errors.
- `schedule.md` -- Documents the recommended execution schedule and retry plan.

#### Main Outputs

| Output | Location | Description |
|---|---|---|
| `final_dataset.csv` | `data/final/` | Integrated and validated food-price dataset |
| `data_dictionary.csv` | `data/final/` | Column descriptions, data types, sources, and missing-value information |
| `integration_report.md` | `reports/` | Merge statistics and integration results |
| `validation_report.md` | `reports/` | Validation checks and their results |
| `pipeline.log` | `logs/` | Pipeline execution log |


## Getting Started

### 1. Clone the Repository

```bash
git clone https://github.com/mennarabee/Egyptian-Food-Price-Monitor.git
cd Egyptian-Food-Price-Monitor
```

### 2. Create and Activate a Virtual Environment

```bash
python -m venv venv
```

**Windows PowerShell:**

```powershell
.\venv\Scripts\Activate.ps1
```

To deactivate the environment:

```powershell
deactivate
```

### 3. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Run the Data Collection and Processing Modules

Run commands from the project root directory.

**FAO extraction and profiling:**

```bash
python -m src.fao_extraction
python -m src.fao_profiling
```

**World Bank API extraction:**

```bash
python -m src.world_bank_api
```

**Wikipedia scraping:**

```bash
python -m src.wikipedia_scraper
```

**FAO text processing:**

```bash
python -m src.text_processing
```

**Data cleaning:**

```bash
python -m src.cleaning
```
**Integrated Offline Pipeline (Member 6):**

Run the complete integration and validation pipeline using the previously saved interim datasets. This command does not require external API calls or web scraping.

```bash
python -m src.pipeline
```

The Wikipedia scraper may use the cached HTML file in `data/raw/`. If the cache is missing or invalid, it attempts to download a fresh page, so a network connection is required in that case.

### 5. Run Tests

Each team member can run tests for their assigned project component independently.

**Member 1 -- FAO Data Collection & Profiling**

```bash
python -m pytest -v tests/test_fao_extraction.py 
```

**Member 2 -- World Bank API & Data Extraction**

```bash
python -m pytest -v tests/test_world_bank_api.py
```

**Member 3 -- Wikipedia Scraping & Text Processing**

```bash
python -m pytest -v tests/test_wikipedia_scraper.py tests/test_text_processing.py
```

**Member 4 -- Data Cleaning & Standardization**

```bash
python -m pytest -v tests/test_cleaning_modules.py
```

**Member 5 -- Transformation & Visualization**

Run the tests assigned to the transformation and visualization modules:

```bash
python -m pytest -v tests/test_transformation.py tests/test_visualization.py
```
**Member 6 -- Integration, Validation & Publishing**

The integration and validation pipeline can be executed using the saved interim datasets:

```bash
python -m src.pipeline
```
the pipeline performs data integration, runs 12 validation checks, and generates the final dataset, data dictionary, and reports.

**Run All Project Tests**

To run the complete test suite:

```bash
python -m pytest tests -v
```

## Data Management and Traceability

- **Raw Data:** Original source responses, extracted source files, and cached source HTML are preserved under `data/raw/`.
- **Interim Data:** Intermediate datasets generated during extraction and processing are stored under `data/interim/`.
- **Rejected Data:** Records rejected during cleaning are stored under `data/rejected/`.
- **Final Data:** Final processed and integrated datasets are stored under `data/final/`.
- **Reports:** Data quality, extraction, cleaning, and processing reports are stored under `reports/`.

Processing stages should not overwrite original raw source data. Where applicable, generated outputs retain source file, original row ID, and source column information so processed records can be traced back to their inputs.

## Team

**Egyptian Food Price Monitor Team**