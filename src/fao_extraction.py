"""FAO FPMA raw-file loading and manifest creation (Member 1).

The raw CSV files were exported manually from the FPMA tool
(https://fpma.fao.org -> Price Data -> Domestic Prices -> Egypt -> Chart Data
-> Download CSV). The tool only allows series with the same measure unit to be
charted together, so the export is split into three files:

    fao_raw_kg.csv     10 series, EGP/Kg
    fao_raw_unit.csv    2 series, EGP/1 unit  (Chicken, Eggs)
    fao_raw_liter.csv   1 series, EGP/Liter   (Milk)

Raw files are NEVER modified. This module only reads them and writes
data/raw/MANIFEST.csv.

Run from the project root:
    python -m src.fao_extraction
"""
from __future__ import annotations

import argparse
import shutil
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from src.raw_manifest import (
    build_manifest as build_source_manifest,
    sha256_file,
    timestamped_snapshot_path,
    write_manifest,
)

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
SOURCE_URL = "https://fpma.fao.org/giews/fpmat4/#/dashboard/tool/domestic"
HEADER_MARKER = "iso3_country_code"   # first column name of every FPMA export
DATE_FORMAT = "%m/%d/%Y"
DATE_COL = "Date"

RAW_FILES = [
    {"file": "fao_raw_kg.csv", "kind": "prices",
     "notes": "Egypt, RETAIL, National Average; 10 series in EGP/Kg; monthly; period 'All'."},
    {"file": "fao_raw_unit.csv", "kind": "prices",
     "notes": "Egypt, RETAIL, National Average; Chicken and Eggs in EGP/1 unit; monthly; period 'All'."},
    {"file": "fao_raw_liter.csv", "kind": "prices",
     "notes": "Egypt, RETAIL, National Average; Milk in EGP/Liter; monthly; period 'All'."},
    {"file": "fao_series_catalog.csv", "kind": "catalog",
     "notes": "List of the 13 Egypt series with coverage periods (metadata only, no prices)."},
]


def detect_skiprows(path: Path) -> int:
    """Number of descriptive lines above the real table header.

    Looks for the line that starts with the known header marker instead of
    hard-coding a value, so it works if FAO adds descriptive rows later.
    """
    with path.open(encoding="utf-8-sig") as handle:
        for index, line in enumerate(handle):
            if line.lstrip('"').startswith(HEADER_MARKER):
                return index
    raise ValueError(f"Header row starting with '{HEADER_MARKER}' not found in {path}")


def load_raw(path: Path) -> pd.DataFrame:
    """Read a raw FPMA export exactly as delivered (no cleaning)."""
    skip = detect_skiprows(path)
    return pd.read_csv(path, skiprows=skip, encoding="utf-8-sig",
                       dtype={HEADER_MARKER: "string"})


def build_manifest() -> pd.DataFrame:
    """Build provenance for every recognized raw source snapshot."""
    for item in RAW_FILES:
        path = RAW_DIR / item["file"]
        if not path.exists():
            raise FileNotFoundError(f"Missing raw file: {path}")
    return build_source_manifest(raw_dir=RAW_DIR, project_root=ROOT)


def archive_current_fao_snapshots() -> list[Path]:
    """Copy current manual FAO exports before an operator replaces them."""
    # Establish and validate hashes before creating archival copies.
    write_manifest(build_manifest(), raw_dir=RAW_DIR)
    archived_paths = []
    for item in RAW_FILES:
        source = RAW_DIR / item["file"]
        archive, _ = timestamped_snapshot_path(
            RAW_DIR,
            source.stem,
            source.suffix,
        )
        shutil.copyfile(source, archive)
        archived_paths.append(archive)

    manifest = build_manifest()
    for archive in archived_paths:
        mask = manifest["file"].eq(archive.name)
        index = manifest.index[mask][0]
        manifest.loc[index, "retrieval_time_status"] = (
            "archived_copy_original_time_unknown"
        )
        manifest.loc[index, "notes"] = (
            f"{manifest.loc[index, 'notes']} Archived before manual refresh; "
            "original source retrieval time is unknown."
        )
    write_manifest(manifest, raw_dir=RAW_DIR)
    return archived_paths


def apply_operator_retrieval_times(
    manifest: pd.DataFrame,
    specifications: list[str],
) -> pd.DataFrame:
    """Apply operator-recorded UTC times for manually downloaded FAO files."""
    allowed_files = {item["file"] for item in RAW_FILES}
    updated = manifest.copy()
    for specification in specifications:
        try:
            file_name, value = specification.split("=", 1)
        except ValueError as error:
            raise ValueError(
                "Retrieval time must use FILE=ISO_8601_WITH_TIMEZONE format"
            ) from error
        if file_name not in allowed_files:
            raise ValueError(f"Not a configured manual FAO file: {file_name}")
        timestamp_text = value.strip()
        if timestamp_text.endswith("Z"):
            timestamp_text = timestamp_text[:-1] + "+00:00"
        try:
            timestamp = datetime.fromisoformat(timestamp_text)
        except ValueError as error:
            raise ValueError(f"Invalid retrieval timestamp: {value}") from error
        if timestamp.tzinfo is None or timestamp.utcoffset() is None:
            raise ValueError("Retrieval timestamps must include a UTC offset")
        timestamp = timestamp.astimezone(timezone.utc)
        utc_value = timestamp.isoformat(timespec="seconds")

        mask = updated["file"].eq(file_name)
        if int(mask.sum()) != 1:
            raise ValueError(f"Expected one current manifest row for {file_name}")
        index = updated.index[mask][0]
        existing_time = updated.loc[index, "retrieved_at_utc"]
        if existing_time and existing_time != utc_value:
            raise ValueError(
                f"Refusing to replace an existing retrieval time for {file_name}"
            )
        updated.loc[index, "retrieved_at_utc"] = utc_value
        updated.loc[index, "retrieval_time_status"] = "operator_supplied_utc"
    return updated


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(
        description="Profile manually exported FAO files and update raw provenance."
    )
    parser.add_argument(
        "--archive-current",
        action="store_true",
        help="Copy current FAO snapshots before manually replacing them.",
    )
    parser.add_argument(
        "--retrieval-time",
        action="append",
        default=[],
        metavar="FILE=ISO_8601_WITH_TIMEZONE",
        help="Record a verified operator-known UTC retrieval time; repeat per file.",
    )
    args = parser.parse_args(argv)

    if args.archive_current and args.retrieval_time:
        parser.error("Use --archive-current before export, without retrieval times")
    if args.archive_current:
        archived = archive_current_fao_snapshots()
        print("Archived current FAO snapshots:")
        for path in archived:
            print(f"- {path}")
        return

    manifest = build_manifest()
    if args.retrieval_time:
        manifest = apply_operator_retrieval_times(
            manifest,
            args.retrieval_time,
        )
    out = write_manifest(manifest, raw_dir=RAW_DIR)
    print(manifest[["file", "rows", "retrieved_at_utc", "sha256"]].to_string(index=False))
    print(f"\nManifest written to {out}")


if __name__ == "__main__":
    main()
