from __future__ import annotations

import json
import random
from pathlib import Path

import numpy as np
import pytest

from dartrd.cli import build_parser
from dartrd.foundation import (
    ConfigurationError,
    FoundationConfig,
    UnsafePathError,
    configure_logging,
    load_config,
    safe_output_path,
    set_global_seed,
    write_run_metadata,
)


def test_configuration_loads(tmp_path: Path) -> None:
    source = tmp_path / "config.yaml"
    source.write_text("project_name: DART-RD\nseed: 7\nlog_level: debug\noutput_root: output\ndeterministic: true\n", encoding="utf-8")
    config = load_config(source)
    assert config.seed == 7
    assert config.log_level == "DEBUG"


def test_unknown_configuration_key_is_rejected(tmp_path: Path) -> None:
    source = tmp_path / "config.yaml"
    source.write_text("unknown: value\n", encoding="utf-8")
    with pytest.raises(ConfigurationError):
        load_config(source)


def test_seed_is_deterministic() -> None:
    set_global_seed(17)
    first = (random.random(), float(np.random.random()))
    set_global_seed(17)
    second = (random.random(), float(np.random.random()))
    assert first == second


def test_safe_output_rejects_traversal(tmp_path: Path) -> None:
    with pytest.raises(UnsafePathError):
        safe_output_path(tmp_path, "../outside/result.json")


def test_metadata_is_stable_and_readable(tmp_path: Path) -> None:
    config = FoundationConfig(seed=9)
    destination = write_run_metadata(tmp_path / "metadata.json", config, set_global_seed(9))
    payload = json.loads(destination.read_text(encoding="utf-8"))
    assert payload["config"]["seed"] == 9
    assert payload["seeds"]["numpy"] == 9


def test_logging_does_not_duplicate_handlers(tmp_path: Path) -> None:
    logger = configure_logging("INFO", tmp_path / "run.log")
    assert len(logger.handlers) == 2
    logger = configure_logging("INFO")
    assert len(logger.handlers) == 1


def test_cli_exposes_foundation_commands() -> None:
    parser = build_parser()
    assert parser.parse_args(["check-config"]).cmd == "check-config"
    assert parser.parse_args(["init-run"]).cmd == "init-run"
