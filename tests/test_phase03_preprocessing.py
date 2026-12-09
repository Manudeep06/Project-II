from __future__ import annotations

import json

import pandas as pd
import pytest

from dartrd.data import generate_synthetic, write_event_table
from dartrd.preprocessing import (
    find_near_duplicate_executions,
    normalise_family,
    prepare_dataset,
    preprocess_events,
    sanitise_object_id,
)


def test_family_aliases_and_uncertainty_are_explicit() -> None:
    assert normalise_family("LockBit-3.0") == ("lockbit", False)
    assert normalise_family("Generic") == (None, True)
    assert normalise_family("New Family!") == ("new-family", False)


def test_object_paths_are_sanitised() -> None:
    value = sanitise_object_id(r"C:\Users\Alice\Documents\report.docx")
    assert "Alice" not in value
    assert "<USER>" in value
    assert "C:" not in value


def test_preprocessing_does_not_mutate_raw_data_and_removes_duplicates() -> None:
    raw = generate_synthetic(3, 5, seed=31, events=12)
    raw.loc[raw["label"] == 1, "family"] = "LockBit-3.0"
    duplicate = pd.concat([raw, raw.iloc[[0]]], ignore_index=True)
    original = duplicate.copy(deep=True)
    clean, report = preprocess_events(duplicate)
    pd.testing.assert_frame_equal(duplicate, original)
    assert report.exact_duplicate_rows == 1
    assert set(clean.loc[clean["label"] == 1, "family"]) == {"lockbit"}
    assert "process_depth" in clean.columns


def test_process_tree_depth_is_deterministic() -> None:
    raw = generate_synthetic(2, 3, seed=32, events=8)
    target = raw.index[1]
    raw.loc[target, "process_id"] = "child"
    raw.loc[target, "parent_process_id"] = raw.loc[target - 1, "process_id"]
    first, _ = preprocess_events(raw)
    second, _ = preprocess_events(raw)
    pd.testing.assert_series_equal(first["process_depth"], second["process_depth"])
    assert first.loc[first["process_id"] == "child", "process_depth"].iloc[0] == 1


def test_near_duplicate_detection_groups_identical_event_sequences() -> None:
    raw = generate_synthetic(2, 2, seed=33, events=10)
    first_id, second_id = raw["execution_id"].drop_duplicates().iloc[:2]
    first = raw[raw["execution_id"] == first_id].sort_values("relative_time_ms")
    second_index = raw[raw["execution_id"] == second_id].sort_values("relative_time_ms").index
    raw.loc[second_index, "event_type"] = first["event_type"].to_numpy()
    groups = find_near_duplicate_executions(raw, threshold=1.0)
    assert any({first_id, second_id}.issubset(set(members)) for members in groups.values())


def test_invalid_near_duplicate_threshold_is_rejected() -> None:
    with pytest.raises(ValueError):
        find_near_duplicate_executions(generate_synthetic(1, 1, events=3), 1.1)


def test_prepare_dataset_writes_versioned_evidence(tmp_path) -> None:
    raw = generate_synthetic(3, 5, seed=34, events=8)
    source = write_event_table(raw, tmp_path / "raw.csv")
    output = tmp_path / "processed.csv"
    report_path = tmp_path / "report.json"
    aliases = tmp_path / "families.json"
    aliases.write_text(json.dumps({"alpha_sim": "alpha"}), encoding="utf-8")
    report = prepare_dataset(source, output, report_path, aliases)
    assert output.exists() and report_path.exists()
    assert report.input_sha256 and report.output_sha256
    assert report.input_sha256 != report.output_sha256
    saved = json.loads(report_path.read_text(encoding="utf-8"))
    assert saved["output_rows"] == len(raw)
