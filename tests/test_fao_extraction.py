"""Small checks for Member 1 code. Run from the project root: python -m pytest tests"""
from pathlib import Path

import pandas as pd

from src import fao_extraction as fe


def test_detect_skiprows_skips_descriptive_lines(tmp_path: Path):
    f = tmp_path / "x.csv"
    f.write_text('Some title\nDownloaded on 2026\n"iso3_country_code","Date","A"\n"","01/01/2020","1"\n',
                 encoding="utf-8")
    assert fe.detect_skiprows(f) == 2
    df = fe.load_raw(f)
    assert list(df.columns) == ["iso3_country_code", "Date", "A"]
    assert len(df) == 1


def test_raw_files_load_with_expected_shape():
    expected = {"fao_raw_kg.csv": (142, 12), "fao_raw_unit.csv": (118, 4),
                "fao_raw_liter.csv": (118, 3)}
    for name, shape in expected.items():
        assert fe.load_raw(fe.RAW_DIR / name).shape == shape


def test_dates_parse_and_no_duplicates():
    for item in fe.RAW_FILES:
        if item["kind"] != "prices":
            continue
        df = fe.load_raw(fe.RAW_DIR / item["file"])
        d = pd.to_datetime(df[fe.DATE_COL], format=fe.DATE_FORMAT, errors="coerce")
        assert d.notna().all()
        assert not d.duplicated().any()


def test_manifest_hashes_match_files():
    manifest = pd.read_csv(fe.RAW_DIR / "MANIFEST.csv", encoding="utf-8-sig")
    for _, row in manifest.iterrows():
        assert fe.sha256_file(fe.ROOT / row["file_path"]) == row["sha256"]
