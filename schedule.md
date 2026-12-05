
# Pipeline Schedule and Retry Plan

## 1. Pipeline Execution Schedule

The refresh cycle starts on the first business day of each month at 09:00 Africa/Cairo time. Member 6 (Integration, Validation & Publishing) coordinates the cycle and records whether each source has published a newer release. If a source has not updated, keep its existing snapshot and continue with the latest available data.

| Order | Responsible role | Monthly action |
|---|---|---|
| 1 | Member 1 — FAO Data Collection & Profiling | Check FPMA for a new release. Before replacing current exports, run `python -m src.fao_extraction --archive-current`; manually export the latest available CSVs, then run `python -m src.fao_extraction` to refresh profiling and manifest details. Keep unavailable retrieval times marked unknown. |
| 2 | Member 2 — World Bank API & Data Extraction | Run `python -m src.world_bank_api` to retrieve both indicators. Resolve any reported failure before continuing. |
| 3 | Member 3 — Wikipedia Scraping & Text Processing | Refresh the governorate source when needed with `python -m src.wikipedia_scraper`; review the generated metadata and match inputs. |
| 4 | Member 6 — Integration, Validation & Publishing | After the required raw snapshots are current, run `python -m src.pipeline`. The offline run rebuilds derived inputs, performs cleaning and monthly transformation, then integrates, validates, generates figures, and publishes. Members 4–5 review their generated outputs. |

The offline pipeline reads saved local raw snapshots and does not make external requests. The World Bank and Wikipedia refresh commands are separate source-collection steps; FAO exports remain manual.

## 2. Pipeline Execution Command

Run the pipeline from the project root:

```powershell
python -m src.pipeline
```

## 3. Retry Plan

| Failure Type | Recommended Action |
|---|---|
| Missing input file | Verify the file path and data availability, then rerun |
| File access error | Retry after resolving the file access issue |
| Temporary file or system error | Retry up to 3 times |
| Integration error | Inspect the integration logs and correct the issue |
| Validation failure | Review the validation report and fix failing records |
| Configuration error | Correct config.yaml and rerun the pipeline |

## 4. Retry Policy

- Maximum recommended retries for temporary failures: 3.
- Retry only after resolving the original failure when necessary.
- Do not automatically retry permanent errors such as missing files or invalid data.
- Validation failures must be investigated before accepting the final dataset.
- Every execution should be recorded in pipeline.log.

## 5. Output Locations

| Output | Location |
|---|---|
| Final dataset | data/final/final_dataset.csv |
| Data dictionary | data/final/data_dictionary.csv |
| Integration report | reports/integration_report.md |
| Validation report | reports/validation_report.md |
| Pipeline logs | logs/pipeline.log |

## 6. Execution Mode

The pipeline operates offline from saved FAO CSV, World Bank JSON, and Wikipedia HTML snapshots. It rebuilds the derived inputs, cleaning, monthly transformation, integration, validation, figures, and published outputs from those local raw files.

No external requests are made during `python -m src.pipeline`; source refresh commands are separate.
