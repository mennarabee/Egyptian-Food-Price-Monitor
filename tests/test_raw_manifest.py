import hashlib
import json
from datetime import datetime, timezone

import pandas as pd
import pytest

from src import fao_extraction
from src import raw_manifest


def _write_small_fao_file(path, series_name="Wheat"):
    path.write_text(
        'iso3_country_code,Date,"Egypt, RETAIL, National Average, '
        f'{series_name}, EGP/Kg"\n'
        ',01/01/2025,10\n',
        encoding="utf-8",
    )


def test_project_manifest_covers_sources_without_claiming_mtime_is_retrieval():
    old_manifest = pd.read_csv(
        fao_extraction.RAW_DIR / "MANIFEST.csv",
        encoding="utf-8-sig",
        dtype="string",
        keep_default_na=False,
    )
    old_hashes = dict(zip(old_manifest["file_path"], old_manifest["sha256"]))
    timestamp_evidence_column = (
        "legacy_retrieval_timestamp_proxy"
        if "legacy_retrieval_timestamp_proxy" in old_manifest.columns
        else "retrieved_at_utc"
    )
    old_timestamp_evidence = dict(
        zip(old_manifest["file_path"], old_manifest[timestamp_evidence_column])
    )
    old_statuses = (
        dict(zip(old_manifest["file_path"], old_manifest["retrieval_time_status"]))
        if "retrieval_time_status" in old_manifest.columns
        else {}
    )

    manifest = fao_extraction.build_manifest()

    assert {
        "file", "source_url", "retrieved_at_utc", "sha256", "rows", "notes"
    }.issubset(manifest.columns)
    assert set(manifest["file"]) == {
        "fao_raw_kg.csv",
        "fao_raw_unit.csv",
        "fao_raw_liter.csv",
        "fao_series_catalog.csv",
        "world_bank_inflation.json",
        "world_bank_exchange_rate.json",
        "wikipedia_governorates.html",
    }

    for file_path, old_hash in old_hashes.items():
        row = manifest.loc[manifest["file_path"].eq(file_path)].iloc[0]
        assert row["sha256"] == old_hash
        assert row["retrieved_at_utc"] == ""
        assert (
            row["legacy_retrieval_timestamp_proxy"]
            == old_timestamp_evidence[file_path]
        )
        assert row["retrieval_time_status"] == old_statuses.get(
            file_path, "unverified_legacy_file_mtime"
        )

    assert manifest.loc[manifest["file"].eq("fao_raw_kg.csv"), "rows"].iloc[0] == 142
    assert manifest.loc[manifest["file"].eq("fao_series_catalog.csv"), "rows"].iloc[0] == 13
    assert manifest.loc[manifest["file"].eq("world_bank_inflation.json"), "rows"].iloc[0] == 66
    assert manifest.loc[manifest["file"].eq("world_bank_exchange_rate.json"), "rows"].iloc[0] == 66
    assert manifest.loc[manifest["file"].eq("wikipedia_governorates.html"), "rows"].iloc[0] == 27


def test_legacy_manifest_timestamp_is_relabelled_as_unverified_proxy(tmp_path):
    raw_dir = tmp_path / "data" / "raw"
    raw_dir.mkdir(parents=True)
    source = raw_dir / "fao_raw_kg.csv"
    _write_small_fao_file(source)
    old_time = "2026-01-02T03:04:05+00:00"
    pd.DataFrame([{
        "file_name": source.name,
        "file_path": "data/raw/fao_raw_kg.csv",
        "source_url": raw_manifest.FAO_URL,
        "retrieved_at_utc": old_time,
        "sha256": raw_manifest.sha256_file(source),
        "row_count": 1,
        "notes": "legacy entry",
    }]).to_csv(raw_dir / "MANIFEST.csv", index=False)

    manifest = raw_manifest.build_manifest(raw_dir=raw_dir, project_root=tmp_path)
    row = manifest.iloc[0]

    assert row["retrieved_at_utc"] == ""
    assert row["legacy_retrieval_timestamp_proxy"] == old_time
    assert row["retrieval_time_status"] == "unverified_legacy_file_mtime"
    assert row["sha256"] == raw_manifest.sha256_file(source)


def test_manifest_refuses_to_rewrite_a_hash_after_raw_file_changes(tmp_path):
    raw_dir = tmp_path / "data" / "raw"
    raw_dir.mkdir(parents=True)
    source = raw_dir / "fao_raw_kg.csv"
    source.write_text(
        'iso3_country_code,Date,"Egypt, RETAIL, National Average, Wheat, EGP/Kg"\n'
        ',01/01/2025,10\n',
        encoding="utf-8",
    )
    old_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    pd.DataFrame([{
        "file_name": source.name,
        "file_path": "data/raw/fao_raw_kg.csv",
        "source_url": raw_manifest.FAO_URL,
        "retrieved_at_utc": "2026-01-01T00:00:00+00:00",
        "sha256": old_hash,
        "row_count": 1,
        "notes": "test fixture",
    }]).to_csv(raw_dir / "MANIFEST.csv", index=False)

    source.write_text(
        source.read_text(encoding="utf-8") + ",01/02/2025,11\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="refusing to rewrite provenance"):
        raw_manifest.build_manifest(raw_dir=raw_dir, project_root=tmp_path)


def test_new_snapshot_gets_verified_utc_time_and_row_count(tmp_path):
    raw_dir = tmp_path / "data" / "raw"
    raw_dir.mkdir(parents=True)
    retrieved = datetime(2026, 12, 5, 12, 30, 15, tzinfo=timezone.utc)
    snapshot, captured = raw_manifest.timestamped_snapshot_path(
        raw_dir, "world_bank_inflation", ".json", retrieved
    )
    payload = [[{"pages": 1}, [{"date": "2025", "value": 12.5}]]]
    snapshot.write_text(json.dumps(payload), encoding="utf-8")

    row = raw_manifest.record_source_snapshot(
        path=snapshot,
        source_url=(
            f"{raw_manifest.WORLD_BANK_BASE_URL}/"
            f"{raw_manifest.WORLD_BANK_CODES['inflation']}?format=json"
        ),
        retrieved_at_utc=captured,
        rows=1,
        notes="Test-only World Bank snapshot.",
        raw_dir=raw_dir,
        project_root=tmp_path,
    )

    assert row["retrieved_at_utc"] == "2026-12-05T12:30:15+00:00"
    assert row["retrieval_time_status"] == "recorded_at_fetch"
    assert int(row["rows"]) == 1
    assert row["sha256"] == hashlib.sha256(snapshot.read_bytes()).hexdigest()

    written = pd.read_csv(raw_dir / "MANIFEST.csv", encoding="utf-8-sig")
    assert written.loc[0, "file"] == snapshot.name


def test_timestamped_snapshot_refuses_to_overwrite(tmp_path):
    retrieved = datetime(2026, 12, 5, 12, 30, 15, tzinfo=timezone.utc)
    path, _ = raw_manifest.timestamped_snapshot_path(
        tmp_path, "wikipedia_governorates", ".html", retrieved
    )
    path.write_text("previous snapshot", encoding="utf-8")

    with pytest.raises(FileExistsError, match="Refusing to overwrite"):
        raw_manifest.timestamped_snapshot_path(
            tmp_path, "wikipedia_governorates", ".html", retrieved
        )


def test_archive_command_preserves_fao_bytes_and_tracks_replacement(
    tmp_path, monkeypatch
):
    project_root = tmp_path
    raw_dir = project_root / "data" / "raw"
    raw_dir.mkdir(parents=True)
    for item in fao_extraction.RAW_FILES:
        path = raw_dir / item["file"]
        if item["kind"] == "prices":
                _write_small_fao_file(path, item["file"])
        else:
            path.write_text("commodity\nWheat\n", encoding="utf-8")
    monkeypatch.setattr(fao_extraction, "ROOT", project_root)
    monkeypatch.setattr(fao_extraction, "RAW_DIR", raw_dir)

    original_hashes = {
        item["file"]: raw_manifest.sha256_file(raw_dir / item["file"])
        for item in fao_extraction.RAW_FILES
    }
    archives = fao_extraction.archive_current_fao_snapshots()

    assert len(archives) == len(fao_extraction.RAW_FILES)
    for item in fao_extraction.RAW_FILES:
        original = raw_dir / item["file"]
        assert raw_manifest.sha256_file(original) == original_hashes[item["file"]]
    archived_manifest = pd.read_csv(
        raw_dir / "MANIFEST.csv", encoding="utf-8-sig"
    )
    for archive in archives:
        row = archived_manifest.loc[
            archived_manifest["file"].eq(archive.name)
        ].iloc[0]
        assert row["retrieval_time_status"] == "archived_copy_original_time_unknown"
        assert pd.isna(row["retrieved_at_utc"])

    current_kg = raw_dir / "fao_raw_kg.csv"
    current_kg.write_text(
        current_kg.read_text(encoding="utf-8") + ",02/01/2025,11\n",
        encoding="utf-8",
    )
    refreshed_manifest = fao_extraction.build_manifest()
    old_hash = original_hashes["fao_raw_kg.csv"]
    archived_old = refreshed_manifest.loc[
        refreshed_manifest["sha256"].eq(old_hash)
    ]
    new_current = refreshed_manifest.loc[
        refreshed_manifest["file"].eq("fao_raw_kg.csv")
    ].iloc[0]
    assert len(archived_old) >= 1
    assert "fao_raw_kg_" in archived_old.iloc[0]["file"]
    assert new_current["sha256"] != old_hash

    refreshed_manifest = fao_extraction.apply_operator_retrieval_times(
        refreshed_manifest,
        ["fao_raw_kg.csv=2026-12-05T12:00:00Z"],
    )
    new_current = refreshed_manifest.loc[
        refreshed_manifest["file"].eq("fao_raw_kg.csv")
    ].iloc[0]
    assert new_current["retrieved_at_utc"] == "2026-12-05T12:00:00+00:00"
    assert new_current["retrieval_time_status"] == "operator_supplied_utc"
