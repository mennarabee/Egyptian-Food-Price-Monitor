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

import hashlib
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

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


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_manifest() -> pd.DataFrame:
    created = datetime.now(timezone.utc).isoformat(timespec="seconds")
    rows = []
    for item in RAW_FILES:
        path = RAW_DIR / item["file"]
        if not path.exists():
            raise FileNotFoundError(f"Missing raw file: {path}")
        df = load_raw(path)
        modified = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
        rows.append({
            "file_name": path.name,
            "file_path": path.relative_to(ROOT).as_posix(),
            "source_url": SOURCE_URL,
            # File modification time ~ download time, if the file was not copied
            # with a new timestamp. See README for how to record it exactly.
            "retrieved_at_utc": modified.isoformat(timespec="seconds"),
            "manifest_created_utc": created,
            "file_size_bytes": path.stat().st_size,
            "sha256": sha256_file(path),
            "row_count": len(df),
            "column_count": df.shape[1],
            "skiprows_used": detect_skiprows(path),
            "notes": item["notes"],
        })
    return pd.DataFrame(rows)


def main() -> None:
    manifest = build_manifest()
    out = RAW_DIR / "MANIFEST.csv"
    manifest.to_csv(out, index=False, encoding="utf-8-sig")
    print(manifest[["file_name", "row_count", "column_count", "sha256"]].to_string(index=False))
    print(f"\nManifest written to {out}")


if __name__ == "__main__":
    main()
