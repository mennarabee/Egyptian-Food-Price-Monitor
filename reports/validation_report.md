# Data Validation Report

- Total Checks: 12
- Passed: 12
- Failed: 0

## Validation Results

| check_name | description | status | failing_rows | total_rows |
| --- | --- | --- | --- | --- |
| Positive Prices | All food prices must be greater than zero. | PASS | 0 | 1452 |
| No Missing Prices | Food prices must not contain missing values. | PASS | 0 | 1452 |
| No Missing Price Types | Every record must have a price type. | PASS | 0 | 1452 |
| Valid Price Types | Price types must be one of: RETAIL, WHOLESALE. | PASS | 0 | 1452 |
| Valid Dates | All dates must be valid and non-missing. | PASS | 0 | 1452 |
| Configured Date Range | Dates must be between 2015-01-01 and 2026-10-01. | PASS | 0 | 1452 |
| No Missing Markets | Every record must have a market. | PASS | 0 | 1452 |
| Valid Geographic Levels | Geographic level must be one of: national, governorate. | PASS | 0 | 1452 |
| National Records Without Governorate | National records must not be assigned to a governorate. | PASS | 0 | 1452 |
| Governorate Records With Governorate | Governorate-level records must have a governorate assigned. | PASS | 0 | 1452 |
| Valid Inflation Values | Inflation values must be finite. Missing values are allowed only for configured years. | PASS | 0 | 1452 |
| Positive Exchange Rates | Exchange rates must be finite and positive. Missing values are allowed only for configured years. | PASS | 0 | 1452 |
