
# ==========================================
# Egyptian Food Price Monitor
# Member 3 - Wikipedia Scraping
# ==========================================

# 1. Import Libraries

import re
import requests
import pandas as pd

from pathlib import Path
from bs4 import BeautifulSoup


# 2. Project Configuration

PROJECT_ROOT = Path(__file__).resolve().parent.parent

WIKIPEDIA_URL = (
    "https://en.wikipedia.org/wiki/Subdivisions_of_Egypt"
)

RAW_DIR = PROJECT_ROOT / "data" / "raw"
INTERIM_DIR = PROJECT_ROOT / "data" / "interim"

CACHE_FILE = RAW_DIR / "wikipedia_governorates.html"
OUTPUT_FILE = INTERIM_DIR / "governorates.csv"

EXPECTED_GOVERNORATES = 27


# 3. Create Required Directories

RAW_DIR.mkdir(parents=True, exist_ok=True)
INTERIM_DIR.mkdir(parents=True, exist_ok=True)


# 4. Clean Footnote Markers

def clean_footnotes(text):

    text = re.sub(
        r"\[\s*\d+\s*\]",
        "",
        text
    )

    return text.strip()


# 5. Download and Cache Wikipedia Page

def download_wikipedia_page():

    # Reuse cached HTML if available
    if CACHE_FILE.exists() and CACHE_FILE.stat().st_size > 0:

        cached_html = CACHE_FILE.read_text(
            encoding="utf-8"
        )

        if find_governorates_table(cached_html):

            print("Using cached Wikipedia page.")

            return cached_html

        print("Cached page is invalid. Downloading a new copy.")

    else:

        print("Downloading Wikipedia page...")

    headers = {
        "User-Agent": (
            "EgyptianFoodPriceMonitor/1.0 "
            "(educational data project)"
        )
    }

    try:

        response = requests.get(
            WIKIPEDIA_URL,
            headers=headers,
            timeout=20
        )

        response.raise_for_status()

    except requests.RequestException as error:

        raise RuntimeError(
            f"Failed to download Wikipedia page: {error}"
        ) from error

    # Check downloaded page before saving
    find_governorates_table(response.text)

    # Save original HTML
    CACHE_FILE.write_text(
        response.text,
        encoding="utf-8"
    )

    print("Wikipedia page saved successfully.")

    return response.text


# 6. Find Governorates Table

def find_governorates_table(html):

    soup = BeautifulSoup(html, "html.parser")

    section = soup.find(id="List_of_governorates")

    if section is None:

        raise ValueError(
            "Governorates section was not found."
        )

    table = section.find_next(
        "table",
        class_="wikitable"
    )

    if table is None:

        raise ValueError(
            "Governorates table was not found."
        )

    # Check that the selected table has expected headers
    header_text = " ".join(
        cell.get_text(" ", strip=True).lower()
        for row in table.find_all("tr")[:3]
        for cell in row.find_all(
            ["th", "td"],
            recursive=False
        )
    )

    if "name" not in header_text or "population" not in header_text:

        raise ValueError(
            "The selected table does not contain "
            "the expected Name and Population headers."
        )

    return table


# 7. Extract Governorates and Population

def extract_governorates(table):

    records = []

    rows = table.find_all("tr")

    for row in rows:

        cells = row.find_all(
            ["th", "td"],
            recursive=False
        )

        # Skip headers and incomplete rows
        if len(cells) < 4:
            continue

        name = cells[0].get_text(
            " ",
            strip=True
        )

        population_text = cells[3].get_text(
            " ",
            strip=True
        )

        # Remove footnote markers
        name = clean_footnotes(name)

        population_text = clean_footnotes(
            population_text
        )

        # Convert population text to numeric format
        population_clean = (
            population_text
            .replace(",", "")
            .strip()
        )

        # Skip empty governorate names
        if not name:
            continue

        if not population_clean.isdigit():
            continue

        # Exclude summary row
        if name.lower() == "total":
            continue

        records.append({
            "governorate": name,
            "population": int(population_clean)
        })

    return pd.DataFrame(records)


# 8. Validate Extracted Data

def validate_governorates(df):

    if df.empty:
        raise ValueError("No governorates were extracted.")

    # Check expected columns
    if list(df.columns) != ["governorate", "population"]:
        raise ValueError("Unexpected dataset columns.")

    if df.isnull().any().any():
        raise ValueError("Missing values detected.")

    # Check empty governorate names
    if df["governorate"].str.strip().eq("").any():
        raise ValueError("Empty governorate names detected.")

    if df["governorate"].duplicated().any():
        raise ValueError("Duplicate governorate names detected.")

    if (df["population"] <= 0).any():
        raise ValueError("Invalid population values detected.")

    if not pd.api.types.is_integer_dtype(df["population"]):
        raise ValueError("Population values must be integers.")

    if len(df) != EXPECTED_GOVERNORATES:
        raise ValueError(
            f"Expected {EXPECTED_GOVERNORATES} governorates, "
            f"but found {len(df)}."
        )

    print("Data validation passed successfully.")


# 9. Main Execution

def main():

    html = download_wikipedia_page()

    table = find_governorates_table(html)

    governorates_df = extract_governorates(table)

    validate_governorates(governorates_df)

    # Save final extracted dataset
    governorates_df.to_csv(
        OUTPUT_FILE,
        index=False,
        encoding="utf-8"
    )

    print("\nExtracted governorates:")
    print(governorates_df.to_string(index=False))

    print("\nTotal governorates:", len(governorates_df))

    print("\nGovernorates dataset saved successfully!")
    print("Saved to:", OUTPUT_FILE)


# 10. Run Program

if __name__ == "__main__":
    main()
