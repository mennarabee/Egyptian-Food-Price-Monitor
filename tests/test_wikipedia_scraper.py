import pandas as pd
import pytest
from bs4 import BeautifulSoup

from src import wikipedia_scraper as scraper


def make_governorates_table():
    html = """
    <table class="wikitable">
      <tr><th colspan="8">Governorates</th></tr>
      <tr>
        <th rowspan="2">Name</th>
        <th colspan="2">Area</th>
        <th rowspan="2">Population (Nov. 2023 estimate)</th>
        <th colspan="2">Density (Nov. 2023)</th>
        <th rowspan="2">Capital</th>
        <th rowspan="2">Economic Region</th>
      </tr>
      <tr>
        <th>km 2</th><th>sq mi</th>
        <th>per km 2</th><th>per sq mi</th>
      </tr>
      <tr>
        <td>Alexandria</td><td>2,300</td><td>890</td>
        <td>5,703,824</td><td>2,480</td><td>6,400</td>
        <td>Alexandria</td><td>Alexandria</td>
      </tr>
      <tr>
        <td>Cairo</td><td>3,085</td><td>1,191</td>
        <td>10,456,284</td><td>3,389</td><td>8,778</td>
        <td>Cairo</td><td>Greater Cairo</td>
      </tr>
    </table>
    """
    return BeautifulSoup(html, "html.parser").find("table")


def test_clean_footnotes_removes_reference_markers():
    assert scraper.clean_footnotes("Cairo [1]") == "Cairo"
    assert scraper.clean_footnotes("Alexandria [ 25 ]") == "Alexandria"


def test_get_header_indexes_handles_rowspan_and_colspan():
    indexes = scraper.get_header_indexes(make_governorates_table())

    assert indexes is not None
    assert indexes["name"] == 0
    assert indexes["population"] == 3
    assert indexes["data_start_row"] == 3


def test_extract_governorates_uses_population_column_not_area_or_density():
    result = scraper.extract_governorates(make_governorates_table())

    assert result.to_dict("records") == [
        {"governorate": "Alexandria", "population": 5_703_824},
        {"governorate": "Cairo", "population": 10_456_284},
    ]


def test_find_governorates_table_rejects_missing_section():
    with pytest.raises(ValueError, match="section was not found"):
        scraper.find_governorates_table("<html><body><table></table></body></html>")


def test_validate_governorates_accepts_27_valid_rows():
    df = pd.DataFrame({
        "governorate": [f"Governorate {i}" for i in range(27)],
        "population": [100_000 + i for i in range(27)],
    })

    # The function validates shape and basic quality, not external population accuracy.
    scraper.validate_governorates(df)


@pytest.mark.parametrize(
    "df",
    [
        pd.DataFrame(columns=["governorate", "population"]),
        pd.DataFrame({
            "governorate": ["Cairo", "Cairo"],
            "population": [1_000_000, 2_000_000],
        }),
        pd.DataFrame({
            "governorate": ["Cairo"] * 27,
            "population": [1_000_000] * 27,
        }),
        pd.DataFrame({
            "governorate": ["Cairo"] * 26 + ["Giza"],
            "population": [1_000_000] * 26 + [-1],
        }),
    ],
)
def test_validate_governorates_rejects_invalid_data(df):
    with pytest.raises(ValueError):
        scraper.validate_governorates(df)
