# Phase 1: Repository Foundation and Reproducible Environment

## Status

Implemented on `phase/01-foundation`.

## Delivered

- Strict YAML configuration through `FoundationConfig`.
- Deterministic Python and NumPy seed setup.
- Structured package logging with optional UTF-8 log files.
- Safe output-path resolution that rejects directory traversal.
- Stable JSON run metadata.
- CLI commands for configuration checks and run initialisation.
- Local quality commands in `Makefile`.
- A clean `.env.example` with no credentials.
- Unit tests for configuration, seeds, paths, logging, metadata, CLI, and version consistency.

## Verification

```bash
python -m pip install -e ".[dev]"
python -m ruff check src tests
python -m pytest
python scripts/check_phase1.py
dartrd check-config --config configs/foundation.yaml
dartrd init-run --config configs/foundation.yaml --root .
```

## Completion evidence

A successful run creates `experiments/foundation/run-metadata.json` and a foundation log. Generated experiment outputs remain untracked by Git.

## Boundaries

Phase 1 does not validate scientific model performance. It creates the reproducible environment required by later data, feature, split, training, and evaluation phases.
