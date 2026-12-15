
import json
from unittest.mock import Mock

import pandas as pd
import pytest
import requests

from src import world_bank_api as wb


def make_api_record(year, value):
    return {
        "country": {"value": "Egypt"},
        "countryiso3code": "EGY",
        "date": str(year),
        "indicator": {"value": "Test Indicator"},
        "value": value,
    }


def make_response(payload):
    response = Mock()
    response.json.return_value = payload
    response.raise_for_status.return_value = None
    return response


# =====================================
# 1. TEST API PAGINATION
# =====================================

def test_fetch_indicator_collects_records_from_all_pages(monkeypatch):

    first_page = [{"pages": 2}, [make_api_record(2020, 5.0)]]
    second_page = [{"pages": 2}, [make_api_record(2021, 6.0)]]

    get_mock = Mock(side_effect=[
        make_response(first_page),
        make_response(second_page),
    ])

    monkeypatch.setattr(wb.session, "get", get_mock)

    records, raw_pages = wb.fetch_indicator("TEST.INDICATOR")

    assert len(records) == 2
    assert [record["date"] for record in records] == ["2020", "2021"]
    assert raw_pages == [first_page, second_page]
    assert get_mock.call_count == 2
    assert get_mock.call_args_list[0].kwargs["params"]["page"] == 1
    assert get_mock.call_args_list[1].kwargs["params"]["page"] == 2


# =====================================
# 2. TEST INVALID API RESPONSE
# =====================================

def test_fetch_indicator_raises_for_invalid_api_response(monkeypatch):

    monkeypatch.setattr(
        wb.session,
        "get",
        Mock(return_value=make_response({"unexpected": "format"})),
    )

    with pytest.raises(ValueError, match="Invalid API response"):
        wb.fetch_indicator("TEST.INDICATOR")


# =====================================
# 3. TEST HTTP ERRORS
# =====================================

def test_fetch_indicator_propagates_http_errors(monkeypatch):

    response = Mock()
    response.raise_for_status.side_effect = requests.HTTPError("HTTP failure")

    monkeypatch.setattr(
        wb.session,
        "get",
        Mock(return_value=response),
    )

    with pytest.raises(requests.HTTPError, match="HTTP failure"):
        wb.fetch_indicator("TEST.INDICATOR")


# =====================================
# 4. TEST RAW JSON DATA SAVING
# =====================================

def test_save_raw_data_saves_json(monkeypatch, tmp_path):

    monkeypatch.setattr(wb, "RAW_DIR", tmp_path)

    raw_pages = [
        [{"pages": 1}, [make_api_record(2020, 5.0)]]
    ]

    output_file = wb.save_raw_data("inflation", raw_pages)

    # Check that the JSON file exists
    assert output_file.exists()

    # Check the file name
    assert output_file.name == "world_bank_inflation.json"

    # Check that the saved data matches the original data
    with output_file.open(encoding="utf-8") as file:
        saved_data = json.load(file)

    assert saved_data == raw_pages


# =====================================
# 5. TEST DATA PROCESSING AND CSV EXPORT
# =====================================

def test_process_data_creates_sorted_csv_and_standardized_columns(
    monkeypatch, tmp_path
):

    monkeypatch.setattr(wb, "INTERIM_DIR", tmp_path)

    records = [
        make_api_record(2021, 6.5),
        make_api_record(2019, 4.2),
        make_api_record(2020, None),
    ]

    result = wb.process_data(
        "inflation",
        wb.INDICATORS["inflation"],
        records,
    )

    assert result.columns.tolist() == [
        "country",
        "country_code",
        "year",
        "indicator_code",
        "indicator_name",
        "unit",
        "value",
    ]

    assert result["year"].tolist() == [2019, 2020, 2021]
    assert result["country"].eq("Egypt").all()
    assert result["country_code"].eq("EGY").all()
    assert result["indicator_code"].eq(
        wb.INDICATORS["inflation"]
    ).all()
    assert result["unit"].eq("Annual %").all()

    assert pd.isna(
        result.loc[result["year"].eq(2020), "value"]
    ).all()

    output_file = tmp_path / "inflation.csv"

    assert output_file.exists()

    assert pd.read_csv(output_file)["year"].tolist() == [
        2019, 2020, 2021
    ]


# =====================================
# 6. TEST EXCHANGE RATE UNIT
# =====================================

def test_process_data_uses_exchange_rate_unit(monkeypatch, tmp_path):

    monkeypatch.setattr(wb, "INTERIM_DIR", tmp_path)

    result = wb.process_data(
        "exchange_rate",
        wb.INDICATORS["exchange_rate"],
        [make_api_record(2022, 19.6)],
    )

    assert result.loc[0, "unit"] == "EGP per USD"

    assert (tmp_path / "exchange_rate.csv").exists()
