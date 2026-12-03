import pandas as pd
import pytest

from src import text_processing as processing


def test_parse_series_extracts_all_fields():
    description = "Egypt, RETAIL, Cairo, Bananas, EGP/Kg"

    result = processing.parse_series(description)

    assert result == {
        "country": "Egypt",
        "price_type": "RETAIL",
        "market": "Cairo",
        "commodity": "Bananas",
        "currency": "EGP",
        "unit": "Kg",
        "source_column": description,
    }


@pytest.mark.parametrize(
    "description",
    [
        "Egypt, RETAIL, Cairo",
        "Egypt, RETAIL, Cairo, Bananas, EGP",
    ],
)
def test_parse_series_rejects_invalid_descriptions(description):
    with pytest.raises(ValueError):
        processing.parse_series(description)


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Cairo Governorate", "cairo"),
        ("Al-Minya", "minya"),
        ("El Giza", "giza"),
        ("  Kafr   El Sheikh  ", "kafr el sheikh"),
    ],
)
def test_normalize_name(source, expected):
    assert processing.normalize_name(source) == expected


def test_main_matches_governorate_and_preserves_manual_decision(
    tmp_path, monkeypatch
):
    raw_dir = tmp_path / "raw"
    interim_dir = tmp_path / "interim"
    raw_dir.mkdir()
    interim_dir.mkdir()

    # Each raw file contains the expected FAO identifier columns.
    # Two series are enough to test one governorate market and National Average.
    raw_files = [
        "fao_raw_kg.csv",
        "fao_raw_liter.csv",
        "fao_raw_unit.csv",
    ]

    pd.DataFrame(columns=[
        "Date",
        "iso3_country_code",
        "Egypt, RETAIL, Cairo, Bananas, EGP/Kg",
        "Egypt, RETAIL, National Average, Beef meat, EGP/Kg",
    ]).to_csv(raw_dir / raw_files[0], index=False)

    for filename in raw_files[1:]:
        pd.DataFrame(columns=["Date", "iso3_country_code"]).to_csv(
            raw_dir / filename, index=False
        )

    pd.DataFrame({
        "governorate": ["Cairo", "Giza"],
        "population": [10_456_284, 9_534_283],
    }).to_csv(interim_dir / "governorates.csv", index=False)

    # Existing manual decision must survive a new processing run.
    pd.DataFrame({
        "market_name": ["National Average"],
        "manual_decision": ["Reviewed - keep as national level"],
    }).to_csv(
        interim_dir / "market_governorate_match_review.csv",
        index=False,
    )

    monkeypatch.setattr(processing, "RAW", raw_dir)
    monkeypatch.setattr(processing, "INTERIM", interim_dir)
    monkeypatch.setattr(
        processing, "GOV_FILE", interim_dir / "governorates.csv"
    )
    monkeypatch.setattr(processing, "RAW_FILES", raw_files)

    processing.main()

    breakdown = pd.read_csv(interim_dir / "series_breakdown.csv")
    review = pd.read_csv(
        interim_dir / "market_governorate_match_review.csv"
    ).set_index("market_name")

    assert len(breakdown) == 2
    assert set(breakdown["commodity"]) == {"Bananas", "Beef meat"}

    assert review.loc["Cairo", "matched_governorate"] == "Cairo"
    assert review.loc["Cairo", "status"] == "Matched"

    assert pd.isna(review.loc["National Average", "matched_governorate"])
    assert (
        review.loc["National Average", "status"]
        == "National level - no governorate match"
    )
    assert (
        review.loc["National Average", "manual_decision"]
        == "Reviewed - keep as national level"
    )
