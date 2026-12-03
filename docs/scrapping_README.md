# Member 3 -- Wikipedia Scraping and FAO Text Processing

## 1. Overview

This module collects Egypt governorate names and population figures from
the Wikipedia governorates table, then processes the FAO series metadata
and prepares a review file for matching FAO market names to
governorates.

The workflow produces: - `data/interim/governorates.csv` -
`data/interim/series_breakdown.csv` -
`data/interim/market_governorate_match_review.csv`

The Wikipedia page HTML is cached locally at: -
`data/raw/wikipedia_governorates.html`

The cached HTML is an intermediate source artifact. The FAO raw CSV
files are inputs to the text-processing step and should remain
unchanged.

## 2. Project files

  ----------------------------------------------------------------------------------------
  File                                                 Purpose
  ---------------------------------------------------- -----------------------------------
  `src/wikipedia_scraper.py`                           Reads the Wikipedia governorates
                                                       table, extracts governorate names
                                                       and population, validates the
                                                       result, and saves the interim CSV.

  `src/text_processing.py`                             Parses FAO series metadata, creates
                                                       a series breakdown, normalizes
                                                       market names, and creates the
                                                       governorate matching review.

  `data/raw/wikipedia_governorates.html`               Cached HTML used by the scraper.

  `data/interim/governorates.csv`                      Extracted governorate names and
                                                       population values.

  `data/interim/series_breakdown.csv`                  Structured description of the FAO
                                                       series.

  `data/interim/market_governorate_match_review.csv`   Review of normalized FAO market
                                                       names and their governorate
                                                       matches.
  ----------------------------------------------------------------------------------------

## 3. Inputs

### Wikipedia scraper

-   Source: the governorates table on the English Wikipedia page for
    Governorates of Egypt.
-   The scraper uses the cached HTML file when it exists and contains a
    valid governorates table.
-   If the cache is invalid or cannot be parsed, the scraper downloads
    the page and refreshes the cache.

### FAO text processing

The processing step uses the FAO extraction outputs: -
`data/raw/fao_raw_kg.csv` - `data/raw/fao_raw_unit.csv` -
`data/raw/fao_raw_liter.csv` - `data/raw/fao_series_catalog.csv`

These files are treated as source inputs. This step does not modify the
raw FAO files.

## 4. How to run

Run commands from the project root directory, with the project virtual
environment activated.

Install project dependencies if they are not already installed:

``` powershell
python -m pip install -r requirements.txt
```

Run the Wikipedia scraper:

``` powershell
python -m src.wikipedia_scraper
```

Run the FAO text processing:

``` powershell
python -m src.text_processing
```

Run only Member 3 tests:

``` powershell
python -m pytest -v tests/test_wikipedia_scraper.py tests/test_text_processing.py
```

The Member 3 test files are: - `tests/test_wikipedia_scraper.py` -
`tests/test_text_processing.py`

This command intentionally runs only Member 3 tests; it does not run the
full project test suite.

## 5. Outputs and interpretation

### `governorates.csv`

Contains the extracted governorate names and population values. The
scraper validates that: - the output is not empty; - the expected
columns are present; - governorate names and population values are not
missing or blank; - governorate names are unique; - population values
are positive integers; and - the extracted table contains 27
governorates.

A successful run prints a validation success message and saves the CSV
under `data/interim/`.

### `series_breakdown.csv`

Contains one row per FAO series, with parsed metadata such as commodity,
country, market, unit, source file, and source column (according to the
fields available in the source catalog).

This file makes it easier to inspect which commodities and market levels
are represented in the FAO inputs while retaining links back to their
source file and column.

### `market_governorate_match_review.csv`

Provides a reviewable mapping between FAO market names and governorates.
It includes the original market name, its normalized form, the matched
governorate (if any), a status describing the result, and a
`manual_decision` field when available.

`National Average` is a national-level market label, not a governorate.
Therefore, it is expected to have no governorate match and to be
labelled as a national-level record rather than as a failed governorate
match.

If the review file already exists, the processing code reads existing
`manual_decision` values and carries them forward by `market_name`. This
helps preserve manual review decisions across reruns. Keep a backup of
the review CSV before making manual edits or rerunning the processing
step.

## 6. Data traceability and handling

-   Do not edit the files under `data/raw/` as part of this workflow.
-   The scraper's HTML cache records the page content used for
    extraction.
-   The series breakdown retains source file and source column
    information where available.
-   The match-review file retains the original market name alongside its
    normalized value and match result.
-   Keep manually entered decisions in the `manual_decision` column. The
    processing step is designed to preserve existing decisions by market
    name.
-   The Wikipedia population values represent the figures displayed in
    the source page at the time the page was retrieved. They should not
    be interpreted as a current official population estimate without
    separate verification.

## 7. Validation and test coverage

The Member 3 tests cover scraper parsing and validation, series parsing
and name normalization, and the text-processing workflow using test
data.

The tests are run with:

``` powershell
python -m pytest -v tests/test_wikipedia_scraper.py tests/test_text_processing.py
```

At the time this README was prepared, the Member 3 test run completed
with **17 passed**. This result confirms the tested parsing, validation,
and processing behavior; it does not independently verify every
population figure against an official statistical source.

## 8. Troubleshooting

### The scraper cannot find the governorates table

Check that the cached HTML file is valid. If it is stale or incomplete,
remove or rename `data/raw/wikipedia_governorates.html` and rerun the
scraper so it can download the page again. A network connection is
required for a fresh download.

### The scraper cannot download the page

Check the network connection and whether the source website is
reachable. If the project is expected to run offline, provide a valid
cached HTML file at the documented cache path.

### The text-processing step cannot find an input CSV

Confirm that the four FAO raw input files listed above exist in
`data/raw/`. Run the FAO extraction step first if those files have not
yet been generated.

### A `manual_decision` value appears blank

A blank value means no manual decision is currently recorded for that
market name. Enter the decision in the review CSV and retain the
`market_name` value so it can be carried forward on the next run.

## 9. Reproducibility checklist

Before handing this work to another team member, confirm that: - \[ \]
Dependencies are installed from `requirements.txt`. - \[ \] The FAO raw
input files are present in `data/raw/`. - \[ \]
`python -m src.wikipedia_scraper` completes successfully. - \[ \]
`python -m src.text_processing` completes successfully. - \[ \] All
three documented interim outputs are generated. - \[ \] The Member 3
tests pass. - \[ \] Any manual decisions in the match-review CSV are
retained.
