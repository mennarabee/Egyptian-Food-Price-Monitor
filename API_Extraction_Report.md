# API Extraction Report
## Egyptian Food Price Monitor

### 1. Introduction
This report documents the extraction of inflation and exchange rate data for Egypt using the World Bank API.

### 2. Data Source
- **Source:** World Bank Open Data API
- **Country:** Egypt
- **Country Code:** EGY
- **API Format:** JSON
- **Python Libraries:** requests, pandas, json, logging

### 3. Selected Indicators

| Indicator | Indicator Code | Unit |
|---|---|---|
| Inflation | FP.CPI.TOTL.ZG | Annual % |
| Official Exchange Rate | PA.NUS.FCRF | EGP per USD |

### 4. Data Extraction Method
The data was extracted using Python and the World Bank API.

The extraction process included:
1. Sending GET requests to the World Bank API.
2. Using JSON as the response format.
3. Retrieving data with pagination (`per_page = 100`).
4. Applying a 30-second request timeout.
5. Configuring automatic retries for temporary HTTP errors.
6. Parsing the JSON responses into Pandas DataFrames.
7. Converting year and value columns to numeric data types.
8. Sorting records by year.
9. Checking missing values and duplicate rows.
10. Exporting the processed data to CSV files.

### 5. Extraction Results

| Item | Inflation | Exchange Rate |
|---|---:|---:|
| Total Records | 66 | 66 |
| First Year | 1960 | 1960 |
| Last Year | 2025 | 2025 |
| Missing Values | 0 | 0 |
| Duplicate Rows | 0 | 0 |
| Pages Retrieved | 1 | 1 |

### 6. Output Files

**Raw Data:**
- `data/raw/world_bank_inflation.json`
- `data/raw/world_bank_exchange_rate.json`

**Processed Data:**
- `data/interim/inflation.csv`
- `data/interim/exchange_rate.csv`

**Python Script:**
- `src/world_bank_api.py`

### 7. Data Processing
The JSON responses were converted into Pandas DataFrames containing:
- Country
- Country Code
- Year
- Indicator Code
- Indicator Name
- Unit
- Value

The processed data was sorted by year and checked for missing and duplicate records.

### 8. Conclusion
The World Bank API extraction was completed successfully for both selected indicators.

A total of 66 records were retrieved for each indicator, covering the period from 1960 to 2025. No missing values or duplicate rows were found in the extracted datasets.

The raw JSON responses and processed CSV files were saved in their respective project directories.