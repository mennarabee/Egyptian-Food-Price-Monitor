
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

        try:

            cached_html = CACHE_FILE.read_text(
                encoding="utf-8"
            )

            # Validate cached HTML
            find_governorates_table(cached_html)

            print("Using cached Wikipedia page.")

            return cached_html

        except (ValueError, UnicodeDecodeError):

            print(
                "Cached page is invalid. "
                "Downloading a new copy."
            )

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
    header_indexes = get_header_indexes(table)

    if header_indexes is None:

        raise ValueError(
            "The selected table does not contain "
            "the expected Name and Population headers."
        )

    return table


# 7. Identify Name and Population Columns

def get_header_indexes(table):

    rows = table.find_all("tr")

    grid = []

    # Expand headers to account for rowspan and colspan
    for row_index, row in enumerate(rows[:3]):

        while len(grid) <= row_index:
            grid.append([])

        col_index = 0

        cells = row.find_all(
            ["th", "td"],
            recursive=False
        )

        for cell in cells:

            # Find the next available column
            while (
                col_index < len(grid[row_index])
                and grid[row_index][col_index] is not None
            ):
                col_index += 1

            colspan = int(cell.get("colspan", 1))
            rowspan = int(cell.get("rowspan", 1))

            header_text = cell.get_text(
                " ",
                strip=True
            ).lower()

            # Fill cells occupied by rowspan and colspan
            for r in range(
                row_index,
                row_index + rowspan
            ):

                while len(grid) <= r:
                    grid.append([])

                while len(grid[r]) < col_index + colspan:
                    grid[r].append(None)

                for c in range(
                    col_index,
                    col_index + colspan
                ):

                    grid[r][c] = header_text

            col_index += colspan

    # Identify logical column indexes
    name_index = None
    population_index = None

    for row in grid:

        for index, header in enumerate(row):

            if header is None:
                continue

            if header.strip() == "name":
                name_index = index

            if "population" in header:
                population_index = index

    # Find the first actual data row
    data_start_row = next(
        (
            i
            for i, row in enumerate(rows)
            if row.find("td", recursive=False) is not None
        ),
        None
    )

    if (
        name_index is None
        or population_index is None
        or data_start_row is None
    ):

        return None

    return {
        "name": name_index,
        "population": population_index,
        "data_start_row": data_start_row
    }


# 8. Extract Governorates and Population

def extract_governorates(table):

    records = []

    header_indexes = get_header_indexes(table)

    if header_indexes is None:

        raise ValueError(
            "Could not identify Name and Population columns."
        )

    name_index = header_indexes["name"]
    population_index = header_indexes["population"]
    data_start_row = header_indexes["data_start_row"]

    rows = table.find_all("tr")

    for row in rows[data_start_row:]:

        cells = row.find_all(
            ["th", "td"],
            recursive=False
        )

        # Skip incomplete rows
        if (
            len(cells) <= name_index
            or len(cells) <= population_index
        ):

            continue

        name = clean_footnotes(
            cells[name_index].get_text(
                " ",
                strip=True
            )
        )

        population_text = clean_footnotes(
            cells[population_index].get_text(
                " ",
                strip=True
            )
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

        # Skip invalid population values
        if not population_clean.isdigit():
            continue

        # Exclude summary row
        if name.lower() == "total":
            continue

        records.append({
            "governorate": name,
            "population": int(population_clean)
        })

    return pd.DataFrame(
        records,
        columns=["governorate", "population"]
    )


# 9. Validate Extracted Data

def validate_governorates(df):

    if df.empty:

        raise ValueError(
            "No governorates were extracted."
        )

    # Check expected columns
    if list(df.columns) != [
        "governorate",
        "population"
    ]:

        raise ValueError(
            "Unexpected dataset columns."
        )

    # Check missing values
    if df.isnull().any().any():

        raise ValueError(
            "Missing values detected."
        )

    # Check empty governorate names
    if df["governorate"].str.strip().eq("").any():

        raise ValueError(
            "Empty governorate names detected."
        )

    # Check duplicate governorate names
    if df["governorate"].duplicated().any():

        raise ValueError(
            "Duplicate governorate names detected."
        )

    # Check positive population values
    if (df["population"] <= 0).any():

        raise ValueError(
            "Invalid population values detected."
        )

    # Check integer population values
    if not pd.api.types.is_integer_dtype(
        df["population"]
    ):

        raise ValueError(
            "Population values must be integers."
        )

    # Check expected number of governorates
    if len(df) != EXPECTED_GOVERNORATES:

        raise ValueError(
            f"Expected {EXPECTED_GOVERNORATES} governorates, "
            f"but found {len(df)}."
        )

    print("Data validation passed successfully.")


# 10. Main Execution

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

    print(
        governorates_df.to_string(index=False)
    )

    print(
        "\nTotal governorates:",
        len(governorates_df)
    )

    print(
        "\nGovernorates dataset saved successfully!"
    )

    print("Saved to:", OUTPUT_FILE)


# 11. Run Program

if __name__ == "__main__":
    main()
