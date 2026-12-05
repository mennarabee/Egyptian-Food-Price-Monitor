# Source Evaluation: Wikipedia – Subdivisions of Egypt

**Member 3 – Wikipedia Scraping & Text Processing**  
**Snapshot date: December 5, 2026**

This evaluation covers the Wikipedia page used by the project to extract Egyptian governorate names and population figures. It evaluates this page as a supporting geographic reference, not as a source of food-price observations.

## 1. Source Overview

The project uses the Wikipedia page **Subdivisions of Egypt**:

https://en.wikipedia.org/wiki/Subdivisions_of_Egypt

The page is used to obtain governorate names and population figures. The project scraper is implemented in `src/wikipedia_scraper.py`.

The source HTML is retained at `data/raw/wikipedia_governorates.html`, and the extracted structured data is saved to `data/interim/governorates.csv`.

The scraper downloads the page or reuses the cached HTML, identifies the governorates table, extracts governorate names and population values, and validates the resulting dataset.

## 2. Reliability

**Assessment: Useful secondary reference; population figures should be treated cautiously and verified for formal statistical use.**

Wikipedia is a collaboratively edited encyclopedia. Its page is useful for collecting a structured list of Egyptian governorates, but it is not an official statistical authority.

The project validates that the extracted dataset contains 27 governorates, that governorate names are unique, and that population values are positive integers. These checks establish structural validity; they do not independently verify that every population figure is current or authoritative.

The population reference years are not retained in the extracted output according to the project audit. As a result, users cannot reliably determine from the extracted CSV alone which year each population figure represents.

## 3. Readability

**Assessment: Readable HTML table; extraction depends on page structure.**

The source is an HTML page rather than a dedicated data API. The project uses its scraper to identify the relevant table and extract the required fields into a structured CSV file.

The cached HTML snapshot makes the extraction input inspectable and helps preserve the version used by a particular run. However, changes to the page layout, table headings, or markup may require updates to the scraper.

## 4. Cleanliness and Coverage

**Assessment: Structurally validated for the project's geographic lookup purpose, with important scope limitations.**

The scraper validates the extracted output for:
- Exactly 27 governorate records.
- Unique governorate names.
- Positive integer population values.

These checks do not establish that population estimates are up to date, use a common reference year, or follow one consistent estimation methodology.

The geographic table also cannot be used to assign the project's current FAO food-price observations to individual governorates. The FAO series used in this project are labelled `National Average`, which is a national-level market value rather than a governorate name. Therefore, the Wikipedia table supports geographic reference and lookup tasks, but it does not create governorate-level food-price data.

## 5. Expected Longevity

**Assessment: Page availability is useful, but content and HTML structure may change.**

Wikipedia pages can be edited over time. The page may change its table structure, governorate names, population values, or references. A cached HTML copy helps preserve the input used for an existing run, but it can become stale and should not be treated as a current snapshot indefinitely.

When downloading a page, the scraper checks `robots.txt` first and refuses to request the page if it is disallowed or the robots policy cannot be verified; an HTTP 404 is treated as having no rules. It sends a descriptive User-Agent containing the project repository URL as its contact, waits at least one second between requests, and honors a longer robots crawl delay. A valid cached page is reused unless a refresh is explicitly requested.

## 6. Licensing and Attribution

Wikipedia content is generally made available under Creative Commons licensing, subject to the applicable page and Wikimedia terms. Before redistributing extracted content, the project should verify the license and attribution requirements that apply to the specific page and preserve an attribution link to the source page.

## 7. Overall Assessment

Wikipedia's **Subdivisions of Egypt** page is a practical supporting source for obtaining a list of governorates and associated population figures. The project improves usability by caching the HTML, extracting a structured CSV, and validating the 27 unique governorate records.

Its main limitations are its collaboratively edited nature, possible staleness, missing population reference years in the extracted output, dependency on HTML structure, and the fact that national-average FAO prices cannot be localized using this table.
