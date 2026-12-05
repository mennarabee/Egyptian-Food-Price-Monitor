"""Append-only provenance helpers for raw source snapshots."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
MANIFEST_NAME = "MANIFEST.csv"
HEADER_MARKER = "iso3_country_code"

FAO_URL = "https://fpma.fao.org/giews/fpmat4/#/dashboard/tool/domestic"
WORLD_BANK_BASE_URL = "https://api.worldbank.org/v2/country/EGY/indicator"
WORLD_BANK_CODES = {
    "inflation": "FP.CPI.TOTL.ZG",
    "exchange_rate": "PA.NUS.FCRF",
}
WIKIPEDIA_URL = "https://en.wikipedia.org/wiki/Subdivisions_of_Egypt"

MANIFEST_COLUMNS = [
    # Assignment-required fields.
    "file",
    "source_url",
    "retrieved_at_utc",
    "sha256",
    "rows",
    "notes",
    # Additional provenance and backwards-compatible field names.
    "file_path",
    "retrieval_time_status",
    "legacy_retrieval_timestamp_proxy",
    "manifest_created_utc",
    "file_size_bytes",
    "column_count",
    "skiprows_used",
    "file_name",
    "row_count",
]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def timestamped_snapshot_path(
    raw_dir: Path,
    stem: str,
    suffix: str,
    retrieved_at_utc: datetime | None = None,
) -> tuple[Path, datetime]:
    """Return a unique UTC-named path without replacing an existing snapshot."""
    captured = retrieved_at_utc or datetime.now(timezone.utc)
    if captured.tzinfo is None or captured.utcoffset() is None:
        raise ValueError("retrieved_at_utc must be timezone-aware")
    captured = captured.astimezone(timezone.utc)
    stamp = captured.strftime("%Y%m%dT%H%M%S%fZ")
    path = raw_dir / f"{stem}_{stamp}{suffix}"
    if path.exists():
        raise FileExistsError(f"Refusing to overwrite raw snapshot: {path}")
    return path, captured


def _source_metadata(path: Path):
    name = path.name
    if re.fullmatch(
        r"fao_raw_(?:kg|unit|liter)(?:_\d{8}T\d{12}Z)?\.csv", name
    ) or re.fullmatch(r"fao_series_catalog(?:_\d{8}T\d{12}Z)?\.csv", name):
        return "csv", FAO_URL, "FAO FPMA export; manually downloaded source snapshot."

    world_bank_match = re.fullmatch(
        r"world_bank_(inflation|exchange_rate)(?:_\d{8}T\d{12}Z)?\.json",
        name,
    )
    if world_bank_match:
        indicator = world_bank_match.group(1)
        code = WORLD_BANK_CODES[indicator]
        url = f"{WORLD_BANK_BASE_URL}/{code}?format=json"
        return "json", url, f"World Bank API response pages for {indicator} ({code})."

    if re.fullmatch(r"wikipedia_governorates(?:_\d{8}T\d{12}Z)?\.html", name):
        return "html", WIKIPEDIA_URL, "Cached Wikipedia governorates source page."

    return None


def _count_csv_rows(path: Path):
    skiprows = 0
    if path.name.startswith("fao_raw_"):
        with path.open(encoding="utf-8-sig") as handle:
            for index, line in enumerate(handle):
                if line.lstrip('"').startswith(HEADER_MARKER):
                    skiprows = index
                    break
            else:
                raise ValueError(f"FAO header not found in {path}")
    frame = pd.read_csv(path, skiprows=skiprows, encoding="utf-8-sig")
    return len(frame), frame.shape[1], skiprows


def _count_json_rows(path: Path):
    with path.open(encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, list):
        raise ValueError(f"Expected a list of World Bank response pages in {path}")

    total = 0
    for page in payload:
        if (
            not isinstance(page, list)
            or len(page) < 2
            or (page[1] is not None and not isinstance(page[1], list))
        ):
            raise ValueError(f"Unexpected World Bank page shape in {path}")
        total += len(page[1] or [])
    return total, None, None


def _count_html_rows(path: Path):
    html = path.read_text(encoding="utf-8")
    # Use the scraper's parser so the manifest count follows the same row
    # interpretation as the saved governorates dataset.
    from src.wikipedia_scraper import extract_governorates, find_governorates_table

    table = find_governorates_table(html)
    return len(extract_governorates(table)), None, None


def _read_existing_manifest(manifest_path: Path):
    if not manifest_path.exists():
        return []

    existing = pd.read_csv(
        manifest_path,
        encoding="utf-8-sig",
        dtype="string",
        keep_default_na=False,
    )
    normalized = []
    for source in existing.to_dict(orient="records"):
        row = {column: "" for column in MANIFEST_COLUMNS}
        row.update(source)
        row["file"] = source.get("file") or source.get("file_name", "")
        row["file_name"] = source.get("file_name") or row["file"]
        row["rows"] = source.get("rows") or source.get("row_count", "")
        row["row_count"] = source.get("row_count") or row["rows"]
        row["file_path"] = source.get("file_path") or row["file"]

        # The original manifest populated this field from filesystem mtime.
        # Preserve that value as evidence, but do not present it as a verified
        # source retrieval time.
        if not source.get("retrieval_time_status"):
            old_time = source.get("retrieved_at_utc", "")
            row["legacy_retrieval_timestamp_proxy"] = old_time
            row["retrieved_at_utc"] = ""
            row["retrieval_time_status"] = (
                "unverified_legacy_file_mtime" if old_time else "unknown_legacy_time"
            )
        normalized.append(row)
    return normalized


def _relative_file_path(path: Path, project_root: Path):
    try:
        return path.resolve().relative_to(project_root.resolve()).as_posix()
    except ValueError:
        # Used by tests which supply an isolated raw directory.
        return path.name


def _new_entry(path: Path, raw_dir: Path, project_root: Path):
    metadata = _source_metadata(path)
    if metadata is None:
        return None
    kind, source_url, notes = metadata

    if kind == "csv":
        rows, columns, skiprows = _count_csv_rows(path)
    elif kind == "json":
        rows, columns, skiprows = _count_json_rows(path)
    else:
        rows, columns, skiprows = _count_html_rows(path)

    relative_path = _relative_file_path(path, project_root)
    return {
        "file": path.name,
        "source_url": source_url,
        "retrieved_at_utc": "",
        "sha256": sha256_file(path),
        "rows": rows,
        "notes": notes,
        "file_path": relative_path,
        "retrieval_time_status": "unknown_legacy_capture_time",
        "legacy_retrieval_timestamp_proxy": "",
        "manifest_created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "file_size_bytes": path.stat().st_size,
        "column_count": columns if columns is not None else "",
        "skiprows_used": skiprows if skiprows is not None else "",
        "file_name": path.name,
        "row_count": rows,
    }


def build_manifest(raw_dir: Path = RAW_DIR, project_root: Path = PROJECT_ROOT):
    """Build a complete manifest while refusing to rewrite recorded hashes."""
    raw_dir = Path(raw_dir)
    project_root = Path(project_root)
    manifest_path = raw_dir / MANIFEST_NAME
    rows = _read_existing_manifest(manifest_path)
    by_path = {row["file_path"]: row for row in rows}

    for row in rows:
        recorded_path = project_root / row["file_path"]
        if not recorded_path.is_file():
            recorded_path = raw_dir / Path(row["file_path"]).name
        if not recorded_path.is_file():
            raise FileNotFoundError(
                f"Manifest snapshot is missing: {recorded_path}"
            )

    source_files = sorted(
        path for path in raw_dir.iterdir()
        if path.is_file() and _source_metadata(path) is not None
    )
    for path in source_files:
        fresh = _new_entry(path, raw_dir, project_root)
        previous = by_path.get(fresh["file_path"])
        if previous is not None:
            actual_hash = fresh["sha256"]
            if previous["sha256"].lower() != actual_hash.lower():
                archived_copy = next(
                    (
                        row for row in rows
                        if row is not previous
                        and Path(row["file"]).stem.startswith(
                            f"{Path(fresh['file']).stem}_"
                        )
                        and row["sha256"].lower() == previous["sha256"].lower()
                        and (project_root / row["file_path"]).is_file()
                        and sha256_file(project_root / row["file_path"])
                        == previous["sha256"].lower()
                    ),
                    None,
                )
                if archived_copy is None:
                    raise ValueError(
                        "Raw snapshot hash differs from its manifest record and "
                        "no verified archived copy exists; refusing to rewrite "
                        f"provenance for {fresh['file_path']}"
                    )
                rows.remove(previous)
                by_path.pop(fresh["file_path"], None)
                previous = None

            if previous is None:
                rows.append(fresh)
                by_path[fresh["file_path"]] = fresh
                continue
            if str(previous["rows"]) != str(fresh["rows"]):
                raise ValueError(
                    "Raw snapshot row count differs from its manifest record; "
                    f"refusing to rewrite provenance for {fresh['file_path']}"
                )
            # Keep historic evidence and verified fetch timestamps unchanged.
            previous["file"] = previous["file"] or fresh["file"]
            previous["file_name"] = previous["file_name"] or fresh["file_name"]
            previous["source_url"] = previous["source_url"] or fresh["source_url"]
            previous["notes"] = previous["notes"] or fresh["notes"]
            previous["file_size_bytes"] = previous["file_size_bytes"] or fresh["file_size_bytes"]
            previous["column_count"] = previous["column_count"] or fresh["column_count"]
            previous["skiprows_used"] = previous["skiprows_used"] or fresh["skiprows_used"]
            previous["rows"] = fresh["rows"]
            previous["row_count"] = fresh["row_count"]
        else:
            rows.append(fresh)
            by_path[fresh["file_path"]] = fresh

    return pd.DataFrame(rows, columns=MANIFEST_COLUMNS)


def write_manifest(manifest: pd.DataFrame, raw_dir: Path = RAW_DIR):
    raw_dir = Path(raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    output_path = raw_dir / MANIFEST_NAME
    temporary_path = output_path.with_name(f"{output_path.name}.tmp")
    manifest.to_csv(temporary_path, index=False, encoding="utf-8-sig")
    temporary_path.replace(output_path)
    return output_path


def record_source_snapshot(
    path: Path,
    source_url: str,
    retrieved_at_utc: datetime,
    rows: int,
    notes: str,
    raw_dir: Path = RAW_DIR,
    project_root: Path = PROJECT_ROOT,
):
    """Record a newly fetched, immutable source snapshot in the manifest."""
    if retrieved_at_utc.tzinfo is None or retrieved_at_utc.utcoffset() is None:
        raise ValueError("retrieved_at_utc must be timezone-aware")
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)
    manifest = build_manifest(raw_dir=raw_dir, project_root=project_root)
    relative_path = _relative_file_path(path, Path(project_root))
    mask = manifest["file_path"].eq(relative_path)
    if not mask.any():
        raise ValueError(f"Snapshot was not discovered by the manifest: {relative_path}")
    stamp = retrieved_at_utc.astimezone(timezone.utc).isoformat(timespec="seconds")
    index = manifest.index[mask][0]
    manifest.loc[index, "source_url"] = source_url
    manifest.loc[index, "retrieved_at_utc"] = stamp
    manifest.loc[index, "retrieval_time_status"] = "recorded_at_fetch"
    manifest.loc[index, "notes"] = notes
    if int(manifest.loc[index, "rows"]) != int(rows):
        raise ValueError(
            f"Recorded row count {manifest.loc[index, 'rows']} does not match "
            f"the supplied source count {rows} for {relative_path}"
        )
    write_manifest(manifest, raw_dir=raw_dir)
    return manifest.loc[index].to_dict()
