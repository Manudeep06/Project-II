"""Reproducible project foundation: configuration, logging, seeds, and safe paths."""
from __future__ import annotations

import json
import logging
import os
import random
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import Any, Mapping

import numpy as np
import yaml


class DARTRDError(Exception):
    """Base exception for expected DART-RD failures."""


class ConfigurationError(DARTRDError):
    """Raised when project configuration is missing or invalid."""


class UnsafePathError(DARTRDError):
    """Raised when an output escapes the configured project root."""


@dataclass(frozen=True)
class FoundationConfig:
    """Validated Phase 1 settings shared by later phases."""

    project_name: str = "DART-RD"
    seed: int = 42
    log_level: str = "INFO"
    output_root: str = "experiments"
    deterministic: bool = True

    def __post_init__(self) -> None:
        if not self.project_name.strip():
            raise ConfigurationError("project_name cannot be empty")
        if self.seed < 0 or self.seed > 2**32 - 1:
            raise ConfigurationError("seed must be between 0 and 2^32-1")
        level = self.log_level.upper()
        if level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ConfigurationError(f"unsupported log_level: {self.log_level}")
        if not self.output_root.strip():
            raise ConfigurationError("output_root cannot be empty")
        object.__setattr__(self, "log_level", level)

    @classmethod
    def from_mapping(cls, values: Mapping[str, Any]) -> "FoundationConfig":
        allowed = {item.name for item in fields(cls)}
        unknown = set(values).difference(allowed)
        if unknown:
            raise ConfigurationError(f"unknown configuration keys: {sorted(unknown)}")
        try:
            return cls(**dict(values))
        except TypeError as exc:
            raise ConfigurationError(str(exc)) from exc

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def load_config(path: str | Path) -> FoundationConfig:
    """Load a strict YAML foundation configuration."""
    source = Path(path)
    if not source.is_file():
        raise ConfigurationError(f"configuration file not found: {source}")
    try:
        raw = yaml.safe_load(source.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ConfigurationError(f"invalid YAML in {source}: {exc}") from exc
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        raise ConfigurationError("configuration root must be a mapping")
    return FoundationConfig.from_mapping(raw)


def set_global_seed(seed: int, deterministic: bool = True) -> dict[str, Any]:
    """Seed supported libraries and return an auditable seed record."""
    if seed < 0 or seed > 2**32 - 1:
        raise ConfigurationError("seed must be between 0 and 2^32-1")
    random.seed(seed)
    np.random.seed(seed)
    os.environ["PYTHONHASHSEED"] = str(seed)
    return {"python": seed, "numpy": seed, "deterministic": deterministic}


def configure_logging(level: str = "INFO", log_file: str | Path | None = None) -> logging.Logger:
    """Configure the package logger without duplicating handlers."""
    normalised = level.upper()
    if normalised not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
        raise ConfigurationError(f"unsupported log level: {level}")
    logger = logging.getLogger("dartrd")
    logger.handlers.clear()
    logger.setLevel(normalised)
    logger.propagate = False
    formatter = logging.Formatter("%(asctime)sZ %(levelname)s %(name)s %(message)s", "%Y-%m-%dT%H:%M:%S")
    stream = logging.StreamHandler()
    stream.setFormatter(formatter)
    logger.addHandler(stream)
    if log_file is not None:
        destination = Path(log_file)
        destination.parent.mkdir(parents=True, exist_ok=True)
        handler = logging.FileHandler(destination, encoding="utf-8")
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    return logger


def safe_output_path(project_root: str | Path, relative_path: str | Path, *, create_parent: bool = True) -> Path:
    """Resolve an output path and reject traversal outside project_root."""
    root = Path(project_root).resolve()
    candidate = Path(relative_path)
    if candidate.is_absolute():
        resolved = candidate.resolve()
    else:
        resolved = (root / candidate).resolve()
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise UnsafePathError(f"output path escapes project root: {relative_path}") from exc
    if create_parent:
        resolved.parent.mkdir(parents=True, exist_ok=True)
    return resolved


def write_run_metadata(path: str | Path, config: FoundationConfig, seed_record: Mapping[str, Any]) -> Path:
    """Write deterministic run metadata as JSON."""
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    payload = {"config": config.to_dict(), "seeds": dict(seed_record)}
    destination.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return destination
