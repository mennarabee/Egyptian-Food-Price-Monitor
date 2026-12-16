# Monthly Source Refresh and Offline Pipeline Runbook

## 1. Monthly Schedule and Ownership

The planned refresh trigger is the first business day of each month at 09:00 Africa/Cairo time. Member 6 coordinates this manual runbook and records whether each source has a newer release. This schedule is not an automated job: the repository does not configure a calendar or operating-system scheduler. If a source has not changed, retain its existing snapshot and record that no new release was available.

Run the source steps in order, then run the offline integration and publishing pipeline:

| Order | Responsible member and ownership | Monthly action |
|---|---|---|
| 1 | Member 1 — FAO Data Collection & Profiling; `src/fao_extraction.py`, `src/fao_profiling.py`, FAO raw exports and manifest | Check for an FPMA release and manually export it if updated. Archive prior files, refresh the manifest, and run profiling. |
| 2 | Member 2 — World Bank API & Data Extraction; `src/world_bank_api.py`, versioned World Bank JSON and interim indicators | Refresh both annual indicators through the network-enabled extractor; resolve any failed indicator before proceeding. |
| 3 | Member 3 — Wikipedia Scraping & Text Processing; `src/wikipedia_scraper.py`, the Wikipedia snapshot and governorate reference | When a page refresh is needed, force a network fetch and then rebuild the governorate output from the saved page. |
| 4 | Member 6 — Integration, Validation & Publishing; `src/pipeline.py`, `src/integration.py`, `src/validation.py`, final outputs and `schedule.md` | Run the offline pipeline after source updates. Confirm validation and pipeline completion before treating its outputs as published. |

After the pipeline run, review responsibilities are:

| Member | Review scope and owned files/outputs |
|---|---|
| 4 — Data Cleaning & Standardization | Review cleaning decisions, rejected rows, and cleaning evidence; owns `src/cleaning.py`, `src/cleaning_modules/`, `data/rejected/rejected_rows.csv`, cleaning changelog, and cleaning review reports. |
| 5 — Transformation & Visualization | Review monthly summaries and figures; owns `src/transformation.py`, `src/visualization.py`, `data/interim/monthly_prices.csv`, `reports/figures/`, and `reports/visualization_notes.md`. |
| 6 — Integration, Validation & Publishing | Confirm integration, validation, and publication evidence; owns `src/integration.py`, `src/validation.py`, `src/pipeline.py`, final dataset and dictionary, integration/validation reports, `logs/pipeline.log`, and this schedule. |

All commands below are run from the project root.

## 2. Source Refresh Steps

### 2.1 FAO FPMA — manual export

FAO files are not downloaded by project code. Member 1 checks FPMA and manually exports the three current price CSVs into `data/raw/`; update the separate `fao_series_catalog.csv` manually if the FPMA series catalog changes. If there is no newer FPMA release, keep the existing files. Before replacing current exports or the catalog, archive the current snapshots:

    python -m src.fao_extraction --archive-current

After manually placing the new exports in `data/raw/`, rebuild the source manifest, then run the separate profiling module:

    python -m src.fao_extraction
    python -m src.fao_profiling

`src.fao_extraction` detects and reads the exported files and maintains manifest and extraction-related metadata; it does not profile the data or download FAO files. `src.fao_profiling` writes the source-quality profiles. Add a retrieval time only when the operator has a verified timestamp; otherwise leave it marked unknown. Never use file modification time as a substitute.

### 2.2 World Bank Indicators API — network refresh

Run the extractor to request the inflation and official exchange-rate indicators and preserve timestamped raw responses:

    python -m src.world_bank_api

This command is network-enabled and logs to `logs/api_extraction.log`. The API session retries eligible GET failures up to three times. If either indicator still fails, the extractor logs the failure and raises an exception without updating the interim indicator CSVs. Stop the refresh cycle, resolve the failure, and do not run the offline pipeline with an incomplete refresh.

### 2.3 Wikipedia governorate reference — network refresh when needed

The regular module command is cache-first: if a valid saved page exists, it reuses that page and does not request a newer one. To explicitly refresh the page, use the implemented force-refresh function, then run the module to parse the newly saved snapshot and write the governorate table:

    python -c "from src.wikipedia_scraper import download_wikipedia_page; download_wikipedia_page(force_refresh=True)"
    python -m src.wikipedia_scraper

The forced fetch checks `robots.txt`, uses the project User-Agent, and observes request pacing. A failed robots check or page request must stop this step; the previous saved snapshot remains the available source. Do not describe a cache-only run as a new Wikipedia retrieval.

## 3. Offline Pipeline and Publishing

After the source steps are complete, run:

    python -m src.pipeline

This command is offline. It reads the saved FAO CSVs, World Bank JSON snapshots, and Wikipedia HTML snapshot; it does not refresh or download any source. It rebuilds source-derived inputs, cleans and transforms prices, integrates datasets, validates the final dataset, generates figures after successful validation, and then exports the final dataset and data dictionary. The current configuration sets `fail_on_validation_errors: true`; a validation failure stops the run before figures and final dataset export. The integration and validation reports are saved before the validation decision.

Do not treat the run as successful or publish its outputs until `reports/validation_report.md` shows all checks passing and `logs/pipeline.log` records successful validation and `Pipeline completed successfully.` On success, review the generated reports and figures as part of the member handoff.

## 4. Retry and Failure Handling

| Failure | Required response |
|---|---|
| FAO release unavailable | Keep the existing raw exports and manifest; record that no newer release was available. Do not invent a retrieval time. |
| FAO export, manifest, or profile error | Keep the archived snapshots, correct the file or metadata issue, then rerun the relevant FAO command before continuing. |
| World Bank request failure | Allow the extractor's configured request retries. If `run_extraction()` raises, stop; inspect `logs/api_extraction.log`, resolve the cause, and rerun the refresh before the pipeline. |
| Wikipedia robots, network, or page-validation failure | Stop the Wikipedia refresh. Resolve the cause before retrying; the scraper does not silently treat the previous cached page as a newly retrieved page. |
| Temporary file or system error | Retry up to three times only after resolving the original issue. Do not repeatedly retry a permanent error. |
| Missing input or invalid source data | Verify the expected path and source file; stop until corrected. Do not bypass validation or substitute fabricated values. |
| Integration or validation failure | Inspect `reports/integration_report.md`, `reports/validation_report.md`, and `logs/pipeline.log`; correct the underlying issue and rerun. Do not publish a failed run. |
| Configuration error | Correct the relevant `config.yaml` setting, then rerun from the appropriate step. |

The World Bank extractor has its own API retry behavior; the project does not implement an automatic monthly scheduler or a universal retry loop for the full workflow. Do not automatically retry permanent errors such as missing files, invalid data, or validation failures.

## 5. Logs and Execution Evidence

| Evidence | Location and purpose |
|---|---|
| FAO source manifest | `data/raw/MANIFEST.csv` records file metadata and hashes. Unavailable historical retrieval times remain marked unknown. |
| World Bank refresh log and snapshots | `logs/api_extraction.log` and timestamped JSON files under `data/raw/` record the network refresh. |
| Wikipedia source snapshot | Timestamped HTML under `data/raw/` and its manifest entry provide the saved-page provenance; the scraper also prints its outcome. |
| Pipeline execution log | `logs/pipeline.log` records the offline run with explicitly UTC timestamps. Separate source-refresh commands are not appended to this pipeline log. |
| Integration and validation evidence | `reports/integration_report.md` and `reports/validation_report.md` document merge results and validation status. |
| Published outputs | `data/final/final_dataset.csv`, `data/final/data_dictionary.csv`, and generated PNGs under `reports/figures/`. |

For each monthly cycle, retain the source provenance and reports alongside the pipeline log so the source refresh status and successful offline run can be reviewed together.
