
# Pipeline Schedule and Retry Plan

## 1. Pipeline Execution Schedule

The Egyptian Food Price Monitor pipeline runs in offline mode using locally stored datasets.

| Activity | Schedule |
|---|---|
| Raw data collection | According to the source data update cycle |
| Data cleaning | After new raw data becomes available |
| Data integration | After successful data cleaning |
| Data validation | During every pipeline execution |
| Final dataset generation | After successful validation |
| Report generation | During every pipeline execution |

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

The pipeline operates offline and reads previously saved intermediate datasets.

No external API requests are required during pipeline execution.
