
import requests
import pandas as pd
import json
import logging
from pathlib import Path
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# =====================================
# 1. PROJECT CONFIGURATION
# =====================================

BASE_URL = "https://api.worldbank.org/v2/country/EGY/indicator"

INDICATORS = {
    "inflation": "FP.CPI.TOTL.ZG",
    "exchange_rate": "PA.NUS.FCRF"
}

# Project directories
RAW_DIR = Path("data/raw")
INTERIM_DIR = Path("data/interim")
LOG_DIR = Path("logs")

RAW_DIR.mkdir(parents=True, exist_ok=True)
INTERIM_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    filename=LOG_DIR / "api_extraction.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

print("Project configuration completed successfully!")

# =====================================
# CONFIGURE API SESSION
# =====================================

session = requests.Session()

retry_strategy = Retry(
    total=3,
    backoff_factor=1,
    status_forcelist=[429, 500, 502, 503, 504],
    allowed_methods=["GET"]
)

adapter = HTTPAdapter(max_retries=retry_strategy)

session.mount("https://", adapter)

print("API session configured successfully!")

# =====================================
# 2. API DATA EXTRACTION
# =====================================

def fetch_indicator(indicator_code):

    all_records = []
    raw_pages = []

    page = 1
    total_pages = 1

    while page <= total_pages:

        url = f"{BASE_URL}/{indicator_code}"

        params = {
            "format": "json",
            "per_page": 100,
            "page": page
        }

        try:
            response = session.get(
                url,
                params=params,
                timeout=30
            )

            response.raise_for_status()

            data = response.json()

            if not isinstance(data, list) or len(data) < 2:
                raise ValueError("Invalid API response")

            metadata = data[0]
            records = data[1] or []

            total_pages = int(metadata["pages"])

            # Save original API response
            raw_pages.append(data)

            # Collect all records
            all_records.extend(records)

            print(
                f"{indicator_code}: "
                f"Page {page}/{total_pages} retrieved"
            )

            page += 1

        except (requests.RequestException, ValueError, KeyError) as error:

            logging.exception(
                f"Failed to retrieve {indicator_code}"
            )

            raise

    return all_records, raw_pages


# =====================================
# 3. SAVE RAW API DATA
# =====================================

def save_raw_data(name, raw_pages):

    file_path = RAW_DIR / f"world_bank_{name}.json"

    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(
            raw_pages,
            file,
            ensure_ascii=False,
            indent=4
        )

    print(f"Raw data saved: {file_path}")

    # Return the saved file path
    return file_path


# =====================================
# 4. CONVERT JSON TO CSV
# =====================================

def process_data(name, indicator_code, records):

    # Define indicator units
    units = {
        "inflation": "Annual %",
        "exchange_rate": "EGP per USD"
    }

    # Convert JSON records to DataFrame
    df = pd.DataFrame([
        {
            "country": record["country"]["value"],
            "country_code": record["countryiso3code"],
            "year": record["date"],
            "indicator_code": indicator_code,
            "indicator_name": record["indicator"]["value"],
            "unit": units.get(name, "Unknown"),
            "value": record["value"]
        }
        for record in records
    ])

    # Convert data types
    df["year"] = pd.to_numeric(df["year"])
    df["value"] = pd.to_numeric(df["value"], errors="coerce")

    # Sort data by year
    df = df.sort_values("year").reset_index(drop=True)

    # Check missing values
    print("\nMissing Values:")
    print(df.isnull().sum())

    # Check duplicate rows
    print("\nDuplicate Rows:")
    print(df.duplicated().sum())

    # Save CSV
    csv_path = INTERIM_DIR / f"{name}.csv"
    df.to_csv(csv_path, index=False)

    print(f"\n{name}.csv saved successfully!")
    print(df.head())

    return df


# =====================================
# 5. MAIN EXECUTION
# =====================================

if __name__ == "__main__":

    for name, indicator_code in INDICATORS.items():

        print(f"\nExtracting {name}...")

        try:
            # Fetch data
            records, raw_pages = fetch_indicator(indicator_code)

            # Save original JSON
            save_raw_data(name, raw_pages)

            # Convert JSON to CSV
            df = process_data(name, indicator_code, records)

            print(f"Total records: {len(df)}")

            # Log successful extraction
            logging.info(
                f"Successfully extracted {name}. "
                f"Indicator: {indicator_code}. "
                f"Total records: {len(df)}"
            )

        except Exception as error:
            logging.exception(f"Error processing {name}")
            print(f"Error processing {name}: {error}")

    print("\nAll data extraction completed!")
