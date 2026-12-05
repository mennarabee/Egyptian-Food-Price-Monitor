
import requests
import pandas as pd
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from src.raw_manifest import record_source_snapshot, timestamped_snapshot_path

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

def save_raw_data(name, raw_pages, retrieved_at_utc=None):
    """Save a versioned raw response without replacing an earlier snapshot."""
    if name not in INDICATORS:
        raise ValueError(f"Unknown World Bank indicator name: {name}")

    captured = retrieved_at_utc or datetime.now(timezone.utc)
    file_path, captured = timestamped_snapshot_path(
        RAW_DIR,
        f"world_bank_{name}",
        ".json",
        captured,
    )

    with file_path.open("x", encoding="utf-8") as file:
        json.dump(
            raw_pages,
            file,
            ensure_ascii=False,
            indent=4
        )

    rows = sum(len(page[1]) for page in raw_pages)
    indicator_code = INDICATORS[name]
    record_source_snapshot(
        path=file_path,
        source_url=f"{BASE_URL}/{indicator_code}?format=json",
        retrieved_at_utc=captured,
        rows=rows,
        notes=f"World Bank API response pages for {name} ({indicator_code}).",
        raw_dir=RAW_DIR,
    )

    print(f"Raw snapshot saved: {file_path}")
    return file_path



# =====================================
# 4. CONVERT JSON TO CSV
# =====================================
def _saved_raw_path(name):
    versioned_files = sorted(
        RAW_DIR.glob(f"world_bank_{name}_*.json"),
        key=lambda path: path.name,
        reverse=True,
    )
    if versioned_files:
        return versioned_files[0]

    legacy_file = RAW_DIR / f"world_bank_{name}.json"
    if legacy_file.is_file():
        return legacy_file
    raise FileNotFoundError(
        f"No saved World Bank raw JSON found for {name} in {RAW_DIR}."
    )


def _records_from_saved_payload(payload, path):
    if not isinstance(payload, list):
        raise ValueError(f"Invalid World Bank JSON payload in {path}.")

    if len(payload) >= 2 and isinstance(payload[0], dict):
        pages = [payload]
    else:
        pages = payload

    if not pages:
        raise ValueError(f"World Bank JSON payload has no pages: {path}")

    records = []
    for page_number, page in enumerate(pages, start=1):
        if (
            not isinstance(page, list)
            or len(page) < 2
            or not isinstance(page[0], dict)
        ):
            raise ValueError(
                f"Invalid World Bank response page {page_number} in {path}."
            )
        page_records = page[1] or []
        if not isinstance(page_records, list):
            raise ValueError(
                f"Invalid records in World Bank response page "
                f"{page_number} in {path}."
            )
        if not all(isinstance(record, dict) for record in page_records):
            raise ValueError(
                f"World Bank response page {page_number} contains "
                f"non-record values in {path}."
            )
        records.extend(page_records)
    return records


def process_data(name, indicator_code, records, save=True):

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

    if save:
        csv_path = INTERIM_DIR / f"{name}.csv"
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(csv_path, index=False)
        print(f"\n{name}.csv saved successfully!")
    else:
        print(f"\n{name}.csv prepared from saved raw data.")
    print(df.head())

    return df


def process_saved_data():
    """Rebuild both indicator CSVs from saved raw JSON without network access."""
    saved_records = {}
    for name, indicator_code in INDICATORS.items():
        raw_path = _saved_raw_path(name)
        with raw_path.open(encoding="utf-8") as file:
            payload = json.load(file)
        saved_records[name] = (
            indicator_code,
            _records_from_saved_payload(payload, raw_path),
        )

    # Parse and validate all indicators before replacing either interim CSV.
    dataframes = {
        name: process_data(name, indicator_code, records, save=False)
        for name, (indicator_code, records) in saved_records.items()
    }

    INTERIM_DIR.mkdir(parents=True, exist_ok=True)
    for name, dataframe in dataframes.items():
        dataframe.to_csv(INTERIM_DIR / f"{name}.csv", index=False)
        logging.info(
            "Rebuilt %s interim indicator data from saved raw JSON (%s rows).",
            name,
            len(dataframe),
        )
    return dataframes


# =====================================
# 5. MAIN EXECUTION
# =====================================

def run_extraction():
    """Refresh both indicators, leaving interim CSVs untouched on request failure."""
    fetched_indicators = {}
    failed_indicators = []

    for name, indicator_code in INDICATORS.items():

        print(f"\nExtracting {name}...")

        try:
            # Fetch and preserve every successful raw response before processing.
            records, raw_pages = fetch_indicator(indicator_code)
            retrieved_at_utc = datetime.now(timezone.utc)
            save_raw_data(name, raw_pages, retrieved_at_utc)
            fetched_indicators[name] = (indicator_code, records)

        except Exception as error:
            logging.exception(
                "Failed to refresh World Bank indicator %s (%s)",
                name,
                indicator_code,
            )
            print(f"Error processing {name}: {error}")
            failed_indicators.append(name)

    if failed_indicators:
        message = (
            "World Bank refresh failed for indicators: "
            + ", ".join(failed_indicators)
            + ". Interim indicator CSVs were not updated."
        )
        logging.error(message)
        raise RuntimeError(message)

    for name, (indicator_code, records) in fetched_indicators.items():
        df = process_data(name, indicator_code, records)
        print(f"Total records: {len(df)}")
        logging.info(
            "Successfully extracted %s. Indicator: %s. Total records: %s",
            name,
            indicator_code,
            len(df),
        )

    print("\nAll data extraction completed!")
    return fetched_indicators


if __name__ == "__main__":
    run_extraction()


