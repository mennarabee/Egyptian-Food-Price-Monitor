# Source Evaluation: FAO FPMA (Member 1 section)

Snapshot date: 2026-11-29. Facts below were checked on the FPMA site and FAO pages on that date; counts come from `reports/data_quality_report.md`.

## 1. Source overview
The Food Price Monitoring and Analysis (FPMA) Tool is run by FAO's Global Information and Early Warning System (GIEWS). It publishes domestic retail and wholesale food prices for many countries. The tool's home page showed 4,032 domestic price series in 136 countries. Egypt has 13 series, all `RETAIL`, `National Average`, in EGP.

Data used: manual CSV exports from `Price Data > Domestic Prices > Egypt > Chart Data` (monthly, period "All"). Because the tool only charts series with the same unit together, the export is split into three files (Kg, 1 unit, Liter). A fourth file lists the 13 series and their coverage.

## 2. Reliability
**High institutional credibility; series-level provenance is not stated in the export.**
FAO is an intergovernmental organization and FPMA is its official price-monitoring tool. FAO's own Egypt country brief cites FPMA as a data source. The exported CSV does not say which national agency produced each series or how prices were collected, so reliability should not be assumed identical across commodities.

## 3. Readability
**Good for pandas, but the layout needs reshaping.**
Files are plain CSV with a single header row (`skiprows` = 0 for the current exports). Layout is wide (one column per series). Country, price type, market, commodity, currency and unit are packed into the column name and must be parsed. Dates are `MM/DD/YYYY`, sorted newest first. `iso3_country_code` is empty in every row.

## 4. Cleanliness
**Fairly clean structurally; gaps and mixed units need handling downstream.**
Measured on this snapshot: no invalid dates, no duplicate dates or rows, no zero or negative prices, no missing months inside any file. 322 of 1,774 price cells are missing (18.2%); 292 of those are series that start later than the file, and 30 are internal gaps. Units differ across series (Kg, 1 unit, Liter). Only retail national-average series exist, so there are no wholesale prices and no governorate-level markets.

## 5. Expected longevity
**Good institutional continuity; format stability is not guaranteed.**
FAO describes the first FPMA version as released in March 2009 and the current version (v4) in mid-2022, so the tool has lasted well over a decade. The data is still updated (latest month in the snapshot is Oct 2026). The web interface has changed across versions and the export is manual, so column naming or layout may change. The pipeline mitigates this by keeping raw files unchanged, recording SHA256 hashes in `MANIFEST.csv`, and detecting the header row automatically.

## 6. Licensing note
The FPMA page displays Creative Commons BY-NC-SA icons next to a "Statistical Database Terms of Use" link. The team should read those terms and cite FAO as the source in the final report.

## 7. Overall assessment
FAO FPMA is an appropriate primary source for Egyptian staple-food prices: official, monthly, 2015 to 2026, with a documented gap profile. Its main limits for this project are the lack of wholesale and governorate data, the mixed units, and the manual export step.
