# Egyptian Food Price Monitor

## Question

### Project overview

Egyptian Food Price Monitor is a data discovery, cleaning, integration, and analysis project about reported food prices in Egypt. It combines monthly FAO food-price series with annual World Bank inflation and official exchange-rate indicators and a Wikipedia-based governorate reference. It describes observed trends and their economic context; it does not estimate causal effects.

### Research question

How have reported prices for selected foods in Egypt changed over time, and what annual inflation and exchange-rate context accompanies those changes?

### Objectives

- Profile the available source data and document its quality and limitations.
- Clean monthly FAO prices while retaining links to original source rows and columns.
- Standardize dates and compatible units, retain rejected observations, and document cleaning decisions.
- Summarize monthly prices with medians and calculate year-over-year changes where the corresponding month from the previous year exists.
- Integrate annual economic indicators and geographic reference data without assigning national observations to governorates.
- Validate the integrated dataset and publish reports, a data dictionary, and visualizations.

### System overview

The offline workflow reads saved source snapshots, prepares source-derived metadata, cleans and transforms FAO observations, integrates the current-run datasets, validates the result, generates figures, and exports the final dataset and dictionary. Separate refresh commands collect World Bank and Wikipedia data; FAO exports are manual. The dashboard reads the saved outputs and reports.

## Sources

| Source and evaluation | Data used and collection | Main limitations |
|---|---|---|
| [FAO FPMA](https://fpma.fao.org/giews/fpmat4/#/dashboard/tool/domestic) · [FAO Source Evaluation](reports/source_evaluation.md) | Manually exported monthly domestic prices and metadata. The current export contains 13 Egyptian RETAIL / National Average series in three unit-specific CSVs and a separate 13-series catalog. src/fao_extraction.py detects the CSV header and maintains manifest and extraction-related metadata; src/fao_profiling.py profiles saved exports. | The collected export has no Egyptian wholesale or governorate-level market series. Commodities use different units and price cells include missing observations. Exported files do not identify the national agency for each series or give detailed series-level collection methods. Export collection is manual. |
| World Bank Indicators API: [inflation](https://api.worldbank.org/v2/country/EGY/indicator/FP.CPI.TOTL.ZG?format=json) and [official exchange rate](https://api.worldbank.org/v2/country/EGY/indicator/PA.NUS.FCRF?format=json) · [World Bank Source Evaluation](reports/world_bank_source_evaluation.md) | Annual Egypt CPI inflation (FP.CPI.TOTL.ZG) and official exchange rate (PA.NUS.FCRF). src/world_bank_api.py handles paginated JSON responses, 30-second request timeouts, up to three retries, raw snapshots, and interim CSVs. | Indicators are annual and national, not food-commodity or governorate measurements. Values can be missing or revised. Available data end in 2025, so 2026 monthly food-price rows have no annual indicator values. |
| [Wikipedia — Subdivisions of Egypt](https://en.wikipedia.org/wiki/Subdivisions_of_Egypt) · [Wikipedia Source Evaluation](reports/wikipedia_source_evaluation.md) | Supporting reference for governorate names and population values. src/wikipedia_scraper.py parses cached or explicitly refreshed HTML and validates 27 unique governorates with positive integer population values. | Wikipedia is collaboratively edited and is not an official statistical authority. Extracted population values do not retain their reference years and may become stale. HTML structure changes can affect extraction. National Average food prices cannot be localized with this table. |

Wikipedia refreshes check robots.txt, use a descriptive project User-Agent, and pace requests. The offline pipeline processes the saved HTML cache and makes no network requests. All available FAO prices are national averages; the governorate table is reference data, not governorate-level price data. The source evaluation reports also document source reliability, readability, expected longevity, and licensing/attribution considerations.

### Project structure

| Path | Purpose |
|---|---|
| data/raw/ | FAO exports and series catalog, World Bank JSON snapshots, Wikipedia HTML cache, and MANIFEST.csv. |
| data/interim/ | Series breakdown, cleaned and price-type-specific data, monthly prices, governorates, market review, and economic indicators. |
| data/rejected/ | Rejected FAO observations with reject_reason and source references. |
| data/final/ | final_dataset.csv and data_dictionary.csv. |
| src/ | Extraction, profiling, scraping, text parsing, cleaning modules, transformation, integration, validation, visualization, and pipeline. |
| tests/ | Component tests for source and processing modules. |
| reports/ | Source evaluations, data-quality and cleaning reports, changelog, integration/validation reports, review files, and visualization notes. |
| reports/figures/ | Twelve generated PNG figures. |
| dashboard.py | Dash dashboard for project data, reports, and figures. |
| config.yaml, requirements.txt, unit_conversion_table.csv, schedule.md | Pipeline configuration, pinned dependencies, supported unit mappings, and monthly operating schedule. |

### Main module responsibilities

- src/fao_extraction.py reads FAO exports, detects the header row, builds the manifest, records operator-supplied retrieval information, and can archive current exports before replacement. It does not download FAO data.
- src/fao_profiling.py profiles raw FAO rows, columns, data types, date coverage, missing cells, duplicates, and price ranges; it writes source-profile reports.
- src/world_bank_api.py fetches paginated indicators during refresh, preserves raw JSON snapshots, builds interim CSVs, and reconstructs those CSVs from saved responses during the offline pipeline.
- src/wikipedia_scraper.py parses and validates the governorates table. Its cached-page processing function is used offline; its separate download function handles refreshes.
- src/text_processing.py parses series descriptions into country, price type, market, commodity, currency, and unit fields, normalizes names, and produces an auditable market/governorate review.
- src/cleaning.py coordinates modules under src/cleaning_modules/ for reshaping, metadata attachment, cleaning policies, audits, validation, and exports.
- src/transformation.py creates month-start observations, monthly medians, and YoY changes.
- src/integration.py checks keys and merge cardinality, joins geography and annual indicators, exports the final dataset, and builds its data dictionary.
- src/validation.py runs final dataset checks; src/visualization.py creates all twelve figures; src/pipeline.py orchestrates offline processing and publishing.

## How to Run

### Technologies and setup

The project uses Python, pandas, Requests, BeautifulSoup4, PyYAML, Matplotlib, Dash, and pytest. All seven pinned packages are listed in requirements.txt: pandas 3.1.1, pytest 9.2.0, beautifulsoup4 4.15.0, requests 2.34.2, matplotlib 3.11.2, PyYAML 6.0.4, and Dash 4.5.2.

Run from the repository root:

~~~bash
python -m venv .venv
~~~

Activate in Windows PowerShell:

~~~powershell
.\.venv\Scripts\Activate.ps1
~~~

Or activate in a POSIX shell:

~~~bash
source .venv/bin/activate
~~~

Install dependencies:

~~~bash
python -m pip install -r requirements.txt
~~~

### Source refresh

FAO CSV export is manual. Before replacing files, archive the current exports, export the latest CSVs from FPMA into data/raw/, update the manifest, and run profiling:

~~~bash
python -m src.fao_extraction --archive-current
# Manually export the current FPMA CSVs into the configured data/raw/ paths.
python -m src.fao_extraction
python -m src.fao_profiling
~~~

The World Bank and Wikipedia refresh commands are separate and may access the network:

~~~bash
python -m src.world_bank_api
python -m src.wikipedia_scraper
~~~

World Bank refresh failures are logged and raise an error so an incomplete refresh does not report success; interim indicator CSVs are not updated on that failure path. Wikipedia refresh observes robots.txt and request pacing and can reuse its saved page.

### Offline pipeline

The one-command integration and publishing pipeline is:

~~~bash
python -m src.pipeline
~~~

It rebuilds derived inputs from saved FAO CSVs, World Bank JSON, and Wikipedia HTML. It does not download or refresh sources. In order, it profiles saved FAO files; rebuilds governorates, series metadata and market review, and World Bank interim data; cleans and transforms the price observations; integrates and validates current-run data; generates figures after successful validation; then exports the final dataset and data dictionary. Pipeline log timestamps are UTC. Observation dates are calendar dates without time zones.

#### Processing workflow

1. **Discovery/source preparation:** src.fao_profiling.py profiles raw FAO exports; src.wikipedia_scraper.py processes the cached page; src.text_processing.py parses FAO series descriptions and records exact market-name review decisions; src.world_bank_api.py rebuilds interim indicators from saved JSON during an offline run.
2. **Cleaning:** src.cleaning.py loads and melts price files, attaches series metadata, standardizes dates and units, classifies missing values, separates price types, handles duplicates, flags outliers, validates records, and exports cleaned and rejected data.
3. **Transformation:** src.transformation.py creates month-start dates, monthly medians, observation counts, prior-year prices, and YoY changes.
4. **Integration:** src.integration.py merges monthly and cleaned prices, geography, and annual economic indicators with checked keys and cardinality.
5. **Validation:** src.validation.py produces the validation report and failing-row counts. The pipeline stops on validation failure when configured to do so.
6. **Publishing:** src.visualization.py generates figures after successful validation; src.integration.py exports the final dataset and data dictionary.

The pipeline passes current-run DataFrames and the in-memory integration report to visualization functions. It does not use stale interim CSVs instead of the current cleaning and transformation steps.

### Dashboard

The Dash entry point is dashboard.py. Launch it from the repository root:

~~~bash
python dashboard.py
~~~

The dashboard provides overview, data-source, dataset, visualization, data-quality, integration, and documentation pages. It reads project datasets, reports, and saved figures. Dataset tables use Dash DataTable paging, sorting, and filtering controls.

### Tests

Run the full test suite with:

~~~bash
python -m pytest -v tests
~~~

Focused test commands:

~~~bash
python -m pytest -v tests/test_fao_extraction.py
python -m pytest -v tests/test_world_bank_api.py
python -m pytest -v tests/test_wikipedia_scraper.py tests/test_text_processing.py
python -m pytest -v tests/test_cleaning_modules.py
python -m pytest -v tests/test_transformation.py tests/test_visualization.py
~~~

The last documented full-suite result is 87 passed and 1 warning. Tests were not rerun for this README update. The integration/publishing pipeline is not a replacement for component tests.

The nine test modules cover:
- test_fao_extraction.py: description-row/header detection, raw file dimensions, date/duplicate profile, and manifest hash behavior.
- test_raw_manifest.py: legacy timestamp labels, hash-protection rules, recorded retrieval times, and archival snapshot behavior.
- test_world_bank_api.py: pagination, invalid/failed HTTP responses, snapshot saving, and interim data processing.
- test_wikipedia_scraper.py: HTML table parsing, governorate validation, cache reuse, robots policy, request pacing, and fail-closed behavior.
- test_text_processing.py: series parsing, name normalization, and reviewed market matching.
- test_cleaning_modules.py: missing values, conversion, price-type split, duplicates, outlier flags, and changelog examples.
- test_transformation.py: date/price validation, median groups, YoY matching and missing cases, and monthly output.
- test_integration.py: national-market handling in geographic matching.
- test_visualization.py: plotting helpers, figure outputs, missing-data cases, and orchestration of all twelve functions.

### Outputs, configuration, and traceability

- data/raw/MANIFEST.csv records the seven current source files, URLs, SHA-256 hashes, row counts, notes, and retrieval-time status. Unverified legacy capture times remain marked unknown; filesystem modification times are not treated as retrieval times.
- src/cleaning_modules/data_loading.py assigns raw_row_id, melts wide series into long observations, and joins series metadata on source file and source column using many-to-one validation.
- Cleaned observations retain source_file, raw_row_id, source_column, and original values including raw_price, raw_date, raw_country_code, and raw_unit. Rejected rows retain rejection reasons in data/rejected/rejected_rows.csv.
- The cleaning audit is saved in reports/cleaning_changelog.csv; supported conversion mappings are documented in unit_conversion_table.csv.
- The final 37-column dataset is documented by the 37-row data/final/data_dictionary.csv. Its fields cover monthly price summaries, source references, raw and standardized values, conversion factors, price type, geographic status, year, inflation, and exchange rate.
- config.yaml contains paths, input filenames, date bounds, allowed values, expected missing indicator year, and pipeline switches. URLs, request retry/timeout details, unit mappings, and IQR settings are partly defined in code.
- schedule.md specifies a refresh on the first business day of each month at 09:00 Africa/Cairo time, responsible roles, source-to-publishing order, and a retry plan. The pipeline log is logs/pipeline.log.

## Row Counts

Raw wide-row counts differ from long-form observations because each wide monthly row is melted across its price-series columns.

| FAO source file | Raw wide rows | Raw columns | Price series | Long observations | Cleaned | Rejected | Final integrated | Reconciliation |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| fao_raw_kg.csv | 142 | 12 | 10 | 1,420 | 1,148 | 272 | 1,148 | 1,420 = 1,148 + 272 |
| fao_raw_unit.csv | 118 | 4 | 2 | 236 | 186 | 50 | 186 | 236 = 186 + 50 |
| fao_raw_liter.csv | 118 | 3 | 1 | 118 | 118 | 0 | 118 | 118 = 118 + 0 |
| **Total** | **378** | **—** | **13** | **1,774** | **1,452** | **322** | **1,452** | **1,774 = 1,452 + 322** |

The rejected rows comprise 292 outside_coverage and 30 internal_gap records. The raw profile records 322 missing price cells out of 1,774 (18.2%), including 292 leading/trailing gaps and 30 internal gaps. It reports zero invalid dates, duplicate dates, exact duplicate rows, and non-positive prices. The three files have zero detected description rows above their headers. Their dates cover January 2015 through October 2026 and are stored newest first. The raw Date field is text in MM/DD/YYYY format, price columns are numeric, and iso3_country_code is empty in the source exports. Two wide rows have every price series empty: March 2015 and July 2021.

The monthly dataset has 1,452 rows × 11 columns. The final integrated dataset has 1,452 rows × 37 columns. The final counts reconcile to accepted cleaned source rows; the monthly/cleaned merge has 1,452 matches, zero monthly-only rows, and zero cleaned-only rows. Each World Bank indicator has 66 annual rows for 1960–2025; 1,322 final rows match an annual indicator and 130 rows for 2026 have no indicator value. The governorate reference contains 27 rows. These supporting datasets are not part of the FAO price-row reconciliation.

### Final dataset schema

The 37 columns are: month, commodity, market, price_type, standard_unit, country, currency, monthly_median_price, observation_count, previous_year_price, yoy_change_pct, raw_row_id, iso3_country_code, source_column, price, source_file, raw_price, raw_date, raw_country_code, country_cleaned, currency_cleaned, unit, raw_unit, conversion_factor, standard_price, raw_price_type, duplicate_conflict, is_outlier, outlier_checked, outlier_lower_bound, outlier_upper_bound, governorate, status, geographic_level, year, inflation_rate, exchange_rate.

## Key Cleaning Decisions

src/cleaning.py coordinates src/cleaning_modules/. The following eight decisions describe the implemented rules and reasons:

1. **Preserve source traceability and dates.** Each melted observation retains its source file, raw row ID, source column, original date, and raw values. Dates are parsed from the source format and represented at the first day of the month; invalid dates are rejected.
2. **Do not impute missing prices.** Missing values outside a series’ observed coverage are classified as outside_coverage; gaps within coverage are internal_gap. Missing, invalid, or non-finite prices are rejected and retained with reasons rather than replaced. Missing months remain unavailable for YoY comparisons.
3. **Fill the Egyptian country code from verified metadata.** Missing iso3_country_code values are filled as EGY where the country is Egypt; raw_country_code preserves the original source value.
4. **Convert only supported commodity/unit combinations.** The mapping checks unit compatibility, preserves raw price/unit fields, and calculates standard_price. Every conversion factor applied in this snapshot is 1.0, so unit labels are standardized but prices are not numerically rescaled.
5. **Keep RETAIL and WHOLESALE separate.** Price type labels are standardized and outputs remain separate because these market levels are not interchangeable. The current raw data contains RETAIL observations only; wholesale_prices.csv is header-only.
6. **Handle duplicates transparently.** Exact duplicate observations with matching keys and price are rejected; conflicting prices at the same observation key are flagged for review rather than silently resolved.
7. **Flag rather than remove potential outliers.** The IQR rule uses Q1 − 1.5 × IQR and Q3 + 1.5 × IQR within comparable commodity, market, currency, unit, and price-type groups. Groups with fewer than four observations or zero IQR are not evaluated. Flags are not proof of data errors, so observations are retained.
8. **Use medians and comparable YoY periods.** Monthly prices use the median within month, commodity, market, type, unit, and available country/currency dimensions. YoY compares the same calendar month one year earlier and remains missing if the prior observation is absent or zero.

### Cleaning modules and audit outputs

The cleaning modules have separate responsibilities:

- data_loading.py loads raw files, assigns raw_row_id, melts price series, and attaches metadata.
- dates.py parses and standardizes observation dates.
- missing_values.py classifies missing observations and rejects missing or invalid prices without imputation.
- units.py checks supported unit/commodity combinations and applies configured conversion factors.
- price_types.py standardizes RETAIL and WHOLESALE labels.
- duplicates.py rejects exact duplicates and flags conflicting observations.
- outliers.py calculates IQR bounds and marks potential outliers.
- auditing.py records changes, affected rows, examples, and details.
- exporting.py writes cleaned, retail, wholesale, rejected, changelog, review, and unit-conversion outputs.
- validation.py checks cleaning invariants before export.

The changelog records step, column, rule, rows_affected, before_example, and after_example, plus operation, counts, descriptions, and details. Aggregate rules can involve multiple columns; zero-affected rules retain rule/count information even when no example exists. The outlier and duplicate review files preserve results for inspection.

### Transformation, integration, and validation

src/transformation.py parses dates into month-start values and creates summaries only for observed groups; it does not fabricate a complete month-by-commodity grid. The monthly output includes monthly_median_price, observation_count, previous_year_price, and yoy_change_pct.

src/integration.py checks duplicate price keys and merges monthly/cleaned records one-to-one. Geography and annual indicators use many-to-one merges. The market review leaves National Average records national. Annual World Bank values are joined by year and repeated across monthly price records in the corresponding year.

src/validation.py reports 12 independent checks in reports/validation_report.md. The saved report records 12 passed and 0 failed:

1. Positive Prices
2. No Missing Prices
3. No Missing Price Types
4. Valid Price Types
5. Valid Dates
6. Configured Date Range
7. No Missing Markets
8. Valid Geographic Levels
9. National Records Without Governorate
10. Governorate Records With Governorate
11. Valid Inflation Values
12. Positive Exchange Rates

The final integration validator has no separate standardized-unit check; the cleaning validation does check unit compatibility. The integration report records row counts and matched/unmatched records for prices, geography, inflation, and exchange rate.

## Figures

The pipeline calls generate_visualizations() after validation succeeds, passing the in-memory monthly prices, cleaned prices, and integration report. The visualization module also reconstructs the pre-clean long-form FAO observations from the saved raw CSVs and series metadata in memory. It generates Figures 01–12 in order and saves the PNGs under reports/figures/; findings are summarized in reports/visualization_notes.md. Figures use project data and pandas plotting tools. Missing months remain gaps, and prices with different standard units should not be compared directly.

### Existing project figures (01–06)

1. **Figure 01 — 01_monthly_price_trends.png:** Small-multiple line charts of monthly_median_price by commodity, with EGP per kg, liter, or unit shown on each panel. Prices were mostly flat or rose slowly until about 2022, then rose sharply from 2023 for most commodities. Beef reached about 453 EGP/kg in October 2026 after a 2022 median near 170; onions peaked near 36 EGP/kg in January 2024 before returning to roughly 15–20; tomatoes and potatoes vary more from month to month. Coverage starts at different times and missing months appear as line breaks; levels across different units are not directly comparable.
2. **Figure 02 — 02_yoy_price_trends.png:** Small-multiple monthly lines of yoy_change_pct, calculated against the same calendar month one year earlier, with a zero reference line. The largest broad increases cluster in 2023: eggs reached +99% in February, chicken +114% in March, beef +94% in June, and onions +429% in September from a low base near 4.5 EGP/kg. Eggs were below the prior year from mid-2025 onward (−19.6% in October 2026); tomatoes reached +353% in March 2026. Missing comparisons remain gaps when the prior-year month is unavailable, and large percentages can reflect a low starting price.
3. **Figure 03 — 03_annual_price_trends.png:** Annual median monthly prices, split into kg, liter, and unit panels. Beef rose from about 169 EGP/kg in 2022 to 399 in 2024 and 448 in 2026; milk rose from 13.7 to 35.7 EGP/liter; chicken from 55.9 to 110.8 EGP/unit between 2022 and 2023; and sugar from 13.9 to 42.8 EGP/kg between 2022 and 2024. Commodity-years with fewer than six observed months are omitted; 2026 covers January–October, and the kg panel uses a logarithmic price axis so beef does not compress the other series.
4. **Figure 04 — 04_yoy_heatmap.png:** Heatmap of mean yoy_change_pct grouped by commodity and year. Every commodity had a positive annual average in 2023, from +25% for bananas to +311% for onions, with a median near +76%. Since 2025 most annual averages are roughly within ±20%, with exceptions including bananas (+74% in 2025), potatoes (−33% in 2025 and +48% in 2026), and tomatoes (+140% in 2026 through October). The color scale runs from −50% to +150%, so the onions 2023 value is saturated; 2026 is partial through October, and white cells indicate unavailable YoY data.
5. **Figure 05 — 05_seasonal_price_patterns.png:** Lines of average calendar-month price index by commodity. Each observation is divided by its centered 12-month moving average and multiplied by 100, with 100 marking the trend level. Most commodities remain within about ±7%; larger swings include tomatoes (+40% in October, −20% in January), potatoes (+23% in November, −17% in June), bananas (+15% in September, −12% in February), and onions about 13–15% above average in January–April and 13–15% below in June–September. This is exploratory: each calendar month is averaged over only about 5–12 years, so a few unusual years can influence the pattern.
6. **Figure 06 — 06_latest_commodity_prices.png:** Horizontal bars for each commodity’s latest observed monthly median, displayed in separate kg, liter, and unit panels. The latest month shown is October 2026: beef was about 453 EGP/kg, bananas 40.7, sugar 40.0, packaged rice 39.1, and onions about 20; milk was 36.4 EGP/liter. Chicken (139.5) and eggs (4.4) are priced per unit, so the bar lengths should be compared only within their unit panel.

### Required assignment figures (07–12)

7. **Figure 07 — 07_missing_values_before_after.png (required):** Horizontal percentages of missing values in shared columns before cleaning (n=1,774) and after cleaning (n=1,452). In the raw long-form data, price and raw_price are 18.2% missing; both are complete in the retained cleaned rows because missing-price rows are excluded, not imputed. The chart also shows iso3_country_code changing from fully missing to populated from country metadata, while raw_country_code preserves the raw source value; its missingness remains visible. The 59.9% missing rate for onions is verified in the raw source data but is not broken out by commodity in this column-level chart. The before and after percentages use different row denominators.
8. **Figure 08 — 08_price_distribution_before_after.png (required):** Overlaid histograms of valid raw price and cleaned standard_price observations, shown separately for kg, liter, and unit. The distributions overlap within each unit in this snapshot, consistent with the observed conversion factors of 1.0; missing raw prices are absent from the histograms. Separate panels avoid mixing different units, and the displayed observation counts apply only to nonmissing prices.
9. **Figure 09 — 09_main_merge_match_status.png (required):** Bar chart of matched, monthly-only, and cleaned-only row counts from the in-memory main merge report. All 1,452 rows matched, with zero monthly-only and zero cleaned-only rows. This reports merge alignment for the two inputs; it does not measure raw-source coverage or missing values.
10. **Figure 10 — 10_wheat_flour_rice_retail_trends.png (required):** Monthly median retail prices for Wheat (flour), Rice (packaged), and Rice (unpackaged), using the National Average market and EGP/kg. In October 2026 the three values were 24.18, 39.07, and 29.71 EGP/kg, respectively, and all are higher than their first available observations. Start dates differ by series and unavailable months remain breaks rather than being filled or connected.
11. **Figure 11 — 11_prices_before_after_unit_conversion.png (required):** Box plots of raw_price and standard_price by commodity, separated by price type, market, and standard unit. Every observed conversion factor in this dataset is 1.0, so the raw and standardized boxes overlap; the figure honestly shows that no numeric rescaling occurred in this snapshot. Outlier markers are hidden in the box plots, and comparisons remain separated by unit.
12. **Figure 12 — 12_latest_month_yoy_by_commodity.png (required):** Sorted horizontal bars of yoy_change_pct for each retail commodity in the latest available month, derived from the monthly data rather than hardcoded. The current latest month is October 2026, with values available for all 13 commodities: potatoes have the largest increase (+78.1%) and eggs the largest decrease (−19.6%). This compares each commodity with the same month one year earlier; unavailable values are labeled N/A and are not replaced with earlier months.

## Limitations

### Data and source limitations

- The price dataset contains national-average retail prices only. It has no wholesale or governorate-level price series, so the Wikipedia governorate reference cannot provide subnational price analysis.
- FAO coverage starts at different dates by series. The 322 missing raw price cells include leading/trailing coverage differences and internal gaps; prices are not imputed. YoY is unavailable for 159 of 1,452 rows where the comparison month is missing.
- Series start dates differ: January 2015 for potatoes, unpackaged rice, sugar, tomatoes, and wheat flour; October 2015 for beef; January 2017 for chicken, milk, and packaged rice; October 2020 for bananas, eggs, and wheat; and May 2021 for onions. Bananas, eggs, and wheat lack June–September 2021 observations; onions have nine missing months between June 2021 and March 2022. Other series have shorter gaps.
- World Bank indicators are annual and end in 2025. The 130 monthly price rows for 2026 have no matching annual inflation or exchange-rate values.
- Wikipedia population reference years are not retained; the scraper does not establish that population values are current or authoritative.
- Prices use kg, liter, or per-unit measures. They should be compared within a standard unit, not across units. All conversion factors applied in this snapshot are 1.0.
- The project is descriptive and does not establish that inflation or exchange-rate movements caused observed price changes.

### Technical limitations and documented caveats

- Text matching is exact. Geographic fuzzy matching is not applicable to current National Average records; no governorates are assigned by inference. Arabic normalization is not applicable to the current English source names.
- Some operational settings—including URLs, request retry/timeouts, unit mappings, and IQR thresholds—remain in code rather than config.yaml.
- The final 12-check integration validator has no separate standardized-unit check, although the cleaning validator checks unit compatibility.
- All-null raw_country_code and governorate fields can be inferred as numeric types by some CSV readers. Their nulls are valid and are not filled merely to change type inference.
- FAO collection remains manual. The source evaluation also identifies limited series-level collection methodology and national-agency provenance in the exports.
- Unavailable historical retrieval times remain marked unknown in the manifest; file modification times are not treated as retrieval timestamps.

## Team Roles

| Member | Role | Responsibilities and owned files/outputs |
|---|---|---|
| 1 | FAO Data Collection & Profiling | Manually collect and preserve FPMA exports; profile raw files and series. Owns src/fao_extraction.py, src/fao_profiling.py, raw FAO CSVs and catalog, data/raw/MANIFEST.csv, and source profiling reports. |
| 2 | World Bank API & Data Extraction | Retrieve annual inflation and exchange-rate series, preserve raw API responses, and prepare interim indicators. Owns src/world_bank_api.py, versioned World Bank JSON, data/interim/inflation.csv, data/interim/exchange_rate.csv, and extraction reporting/logging. |
| 3 | Wikipedia Scraping & Text Processing | Refresh and validate governorate reference data; parse FAO series descriptions and maintain market review inputs. Owns src/wikipedia_scraper.py, src/text_processing.py, Wikipedia source/cache and governorate output, series_breakdown.csv, and market_governorate_match_review.csv. National Average remains national. |
| 4 | Data Cleaning & Standardization | Reshape and validate FAO observations; apply missing-value, date, unit, price-type, duplicate, and outlier policies; retain rejected records and audit evidence. Owns src/cleaning.py, src/cleaning_modules/, cleaned/rejected datasets, changelog, and cleaning review reports. |
| 5 | Transformation & Visualization | Calculate monthly medians and YoY changes; generate and document all twelve figures. Owns src/transformation.py, src/visualization.py, data/interim/monthly_prices.csv, reports/figures/, and reports/visualization_notes.md. |
| 6 | Integration, Validation & Publishing | Integrate prepared local datasets, review merge and validation reports, run the offline pipeline, and publish final outputs. Owns src/integration.py, src/validation.py, src/pipeline.py, final dataset and data dictionary, integration/validation reports, logs/pipeline.log, and schedule.md. |
