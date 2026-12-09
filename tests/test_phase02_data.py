from __future__ import annotations

from datetime import date, datetime, timezone

import pandas as pd
import pytest
from pydantic import ValidationError

from dartrd.cli import main
from dartrd.data import CanonicalEvent, audit_events, generate_synthetic, load_events, validate_events, write_event_table


def valid_record() -> dict:
    return {
        "execution_id": "exec-1",
        "sample_sha256": "a" * 64,
        "timestamp_utc": datetime(2026, 1, 1, tzinfo=timezone.utc),
        "relative_time_ms": 10,
        "process_id": "100",
        "parent_process_id": None,
        "event_type": "FILE_WRITE",
        "object_type": "file",
        "object_id": "file:1",
        "operation": "write",
        "bytes_read": 0,
        "bytes_written": 20,
        "file_extension_before": "TXT",
        "file_extension_after": "locked",
        "entropy_before": 3.0,
        "entropy_after": 7.8,
        "label": 1,
        "family": "family-a",
        "family_uncertain": False,
        "collection_date": date(2026, 1, 1),
        "source_dataset": "unit-test",
        "environment_id": "test-lab",
        "workload": "ransomware_simulation",
    }


def test_canonical_event_normalises_hash_time_and_extensions() -> None:
    record = valid_record()
    record["sample_sha256"] = "A" * 64
    event = CanonicalEvent.model_validate(record)
    assert event.sample_sha256 == "a" * 64
    assert event.timestamp_utc.tzinfo is not None
    assert event.file_extension_before == ".txt"
    assert event.file_extension_after == ".locked"


def test_invalid_hash_and_negative_values_are_rejected() -> None:
    record = valid_record()
    record["sample_sha256"] = "not-a-hash"
    with pytest.raises(ValidationError):
        CanonicalEvent.model_validate(record)
    record = valid_record()
    record["bytes_written"] = -1
    with pytest.raises(ValidationError):
        CanonicalEvent.model_validate(record)


def test_family_rules_are_enforced() -> None:
    record = valid_record()
    record["family"] = None
    with pytest.raises(ValidationError):
        CanonicalEvent.model_validate(record)
    record["family_uncertain"] = True
    assert CanonicalEvent.model_validate(record).family_uncertain


def test_synthetic_data_is_deterministic_and_safe(tmp_path) -> None:
    before = set(tmp_path.iterdir())
    first = generate_synthetic(4, 6, seed=7, events=20)
    second = generate_synthetic(4, 6, seed=7, events=20)
    pd.testing.assert_frame_equal(first, second)
    assert set(tmp_path.iterdir()) == before
    assert first["execution_id"].nunique() == 10
    assert set(first["label"]) == {0, 1}
    assert {"backup", "archive", "sync"}.issubset(set(first["workload"]))


def test_duplicate_events_are_reported() -> None:
    frame = generate_synthetic(2, 3, seed=9, events=5)
    duplicated = pd.concat([frame, frame.iloc[[0]]], ignore_index=True)
    clean, report = audit_events(duplicated)
    assert report.duplicate_rows == 1
    assert len(clean) == len(frame)


def test_csv_round_trip_and_cli_audit(tmp_path) -> None:
    frame = generate_synthetic(2, 3, seed=11, events=5)
    source = write_event_table(frame, tmp_path / "events.csv")
    loaded = load_events(source)
    assert len(loaded) == len(frame)
    report = tmp_path / "audit.json"
    clean = tmp_path / "clean.csv"
    main(["audit-data", "--data", str(source), "--output", str(report), "--clean-output", str(clean), "--strict"])
    assert report.exists()
    assert clean.exists()


def test_parquet_round_trip(tmp_path) -> None:
    pytest.importorskip("pyarrow")
    frame = generate_synthetic(2, 3, seed=13, events=5)
    source = write_event_table(frame, tmp_path / "events.parquet")
    loaded = load_events(source)
    assert len(loaded) == len(frame)


def test_missing_columns_are_rejected() -> None:
    with pytest.raises(ValueError, match="Missing columns"):
        validate_events(pd.DataFrame({"execution_id": ["x"]}))
