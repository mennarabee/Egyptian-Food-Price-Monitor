# Source Evaluation: FAO FPMA
**Member 1 – FAO Data Collection & Profiling**

**Snapshot Date:** November 29, 2026

The facts and observations in this evaluation are based on the FAO FPMA website and related FAO resources reviewed on the snapshot date. Dataset statistics were calculated from the collected raw files and are documented in `reports/data_quality_report.md`.

## 1. Source Overview

The Food Price Monitoring and Analysis (FPMA) Tool is operated by the Food and Agriculture Organization of the United Nations (FAO) through its Global Information and Early Warning System (GIEWS).

The tool provides domestic retail and wholesale food price information for multiple countries. At the time of evaluation, the FPMA homepage displayed 4,032 domestic price series across 136 countries. Egypt had 13 available price series, all classified as `RETAIL` and `National Average`, with prices recorded in Egyptian Pounds (EGP).

### Data Collection Method

The data used in this project was manually exported from:

`Price Data > Domestic Prices > Egypt > Chart Data`

The selected frequency was monthly, with the period set to "All".

Because the FPMA interface displays series with the same measurement unit together, the Egyptian data was exported into three separate raw CSV files:

- `fao_raw_kg.csv` – Prices measured in kilograms.
- `fao_raw_unit.csv` – Prices measured per unit.
- `fao_raw_liter.csv` – Prices measured in liters.

A fourth file, `fao_series_catalog.csv`, contains metadata about the 13 available Egyptian price series and their coverage periods. It does not contain price observations.

## 2. Reliability

**Assessment: High institutional credibility; limited series-level provenance.**

FAO is an established intergovernmental organization, and FPMA is its official food price monitoring tool.

The FAO Egypt Country Brief also identifies FPMA as a data source, supporting its relevance for monitoring food prices in Egypt.

However, the exported CSV files do not identify the national agency responsible for producing each individual price series or explain the specific collection methodology used. Therefore, the institutional credibility of FAO should not be interpreted as proof that every individual series has identical collection methods or reliability.

For this reason, the data is considered a credible institutional source, while series-level provenance remains a limitation.

## 3. Readability

**Assessment: Good compatibility with pandas, but the structure requires reshaping.**

The exported datasets are provided in standard CSV format and can be loaded using pandas.

The current exports contain a single header row, so the detected `skiprows` value is 0.

The datasets use a wide format, where each row represents a month and each price series is stored in a separate column.

The column names contain multiple attributes, including:

- Country
- Price type
- Market
- Commodity
- Currency
- Measurement unit

These attributes must be extracted from the column names during later processing.

Additional observations:

- Dates are stored in `MM/DD/YYYY` format.
- Records are sorted from newest to oldest.
- The `iso3_country_code` column is empty in all rows.

The current structure is readable by pandas but requires further transformation before integration and analysis.

## 4. Cleanliness

**Assessment: Structurally consistent, but missing values and mixed measurement units require downstream handling.**

The following statistics were calculated from the project's November 29, 2026 raw data snapshot:

| Data Quality Check | Result |
|---|---:|
| Total price cells | 1,774 |
| Missing price cells | 322 (18.2%) |
| Internal missing-value gaps | 30 |
| Leading/trailing missing cells | 292 |
| Invalid dates | 0 |
| Duplicate dates | 0 |
| Exact duplicate rows | 0 |
| Non-positive prices | 0 |
| Missing months within each file's date range | 0 |

The missing values consist of two main categories:

- **Leading or trailing gaps:** These occur because some price series begin later than others or have shorter coverage periods.
- **Internal gaps:** These occur between the first and last valid observations of a series and may require a missing-value policy during the cleaning stage.

The dataset also contains different measurement units:

- Kg
- 1 unit
- Liter

Therefore, prices across different commodities are not directly comparable without considering their measurement units.

Another limitation is that all available Egyptian series in this export are retail national-average prices. No wholesale or governorate-level market series were available in the collected data.

These findings describe the current project snapshot and may change when newer data is collected.

## 5. Expected Longevity

**Assessment: Good institutional continuity; interface and export format stability are not guaranteed.**

FAO describes the first version of the FPMA tool as having been released in March 2009, while the current version (v4) was introduced in mid-2022.

This demonstrates long-term institutional continuity.

The collected snapshot contains data through October 2026, indicating that the source continues to provide updated observations.

However, the website interface and export structure may change over time. Column names, data layout, and available series may also be modified.

The project addresses some of these risks through:

- Preserving the original raw files without modification.
- Recording SHA256 hashes in `MANIFEST.csv`.
- Automatically detecting the CSV header row.
- Generating profiling reports from the current raw files.

These practices improve traceability and make it easier to identify changes between future data snapshots.

## 6. Licensing and Usage Considerations

The FPMA website displays Creative Commons BY-NC-SA icons alongside a link to its Statistical Database Terms of Use.

However, the presence of these icons alone is not sufficient to establish the exact licensing conditions applicable to every dataset or use case.

Before redistributing the collected data or publishing derived datasets, the project team should review the official Statistical Database Terms of Use and verify the applicable attribution, non-commercial, and share-alike requirements.

FAO FPMA should be properly acknowledged as the original data source in the project's final report and related documentation.

This project records the source URL and collection information in `data/raw/MANIFEST.csv` to support data provenance.

## 7. Limitations

The main limitations identified during source evaluation are:

1. No wholesale price series were available for Egypt in the collected export.
2. No governorate-level market data was available.
3. Different commodities use different measurement units.
4. Some series contain missing observations, including internal gaps.
5. The exported files do not provide detailed series-level collection methodology or national agency provenance.
6. Data extraction is currently performed manually through the FPMA website.
7. The export layout and available series may change in future updates.

These limitations should be considered during data cleaning, transformation, integration, and final interpretation.

## 8. Overall Assessment

FAO FPMA is an appropriate primary institutional source for monitoring staple food prices in Egypt.

It provides monthly price observations, historical coverage, and a structured set of commodity series that can support the objectives of the Egyptian Food Price Monitor project.

The November 29, 2026 snapshot covers observations from January 2015 through October 2026, with 13 available Egyptian price series.

Despite its limitations, the source provides a useful foundation for analyzing food price trends and exploring their relationship with economic indicators.

The main limitations are the absence of wholesale and governorate-level data, mixed measurement units, missing observations, and the manual export process.

Overall, the source is considered suitable for this project, provided that its limitations are documented and addressed during subsequent processing stages.

## 9. References

The following official resources were used or identified during the source evaluation:

1. **FAO – Food Price Monitoring and Analysis (FPMA) Tool**  
   https://fpma.fao.org/giews/fpmat4/#/dashboard/tool/domestic

2. **FAO – Global Information and Early Warning System (GIEWS)**  
   https://www.fao.org/giews/

3. **FAO – Statistical Database Terms of Use**  
   Available through the terms-of-use link displayed on the FPMA website. The applicable terms should be reviewed before redistribution or publication.

4. **FAO – Egypt Country Brief**  
   The relevant FAO country brief was consulted to support the identification of FPMA as a food price data source. The exact report URL should be added when the specific brief used by the team is confirmed.

**Note:** Dataset statistics and observations in this document refer to the project's collected raw data snapshot dated November 29, 2026. They are not permanent statistics for the FPMA platform.