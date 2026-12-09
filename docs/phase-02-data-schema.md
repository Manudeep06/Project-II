# Phase 2: Canonical Data Schema and Safe Synthetic Dataset

## Scope

Phase 2 defines the event interchange format used by later preprocessing, feature, split and model phases. It also supplies deterministic synthetic event tables for software verification.

## Safety boundary

The synthetic generator creates rows in memory and writes only the requested CSV or Parquet output. It does not discover, open, encrypt, rename or delete user files. Synthetic traces are test fixtures, not scientific evidence.

## Canonical entities

Each row represents one timestamped endpoint event. Required research identities are the execution ID, SHA-256, process identity, timestamp, event type, label, family status, collection date, source and environment.

Ransomware-labelled records require either a normalised family or `family_uncertain=true`. Benign rows cannot carry a ransomware family. File modification events require an object identifier.

## Generate safe data

```bash
dartrd generate \
  --output data/synthetic/events.csv \
  --audit-output data/synthetic/events.audit.json \
  --seed 42 --benign 80 --ransomware 100 --events 100
```

For Parquet output, use an output path ending in `.parquet`. The project installs `pyarrow` for this support.

## Audit an event table

```bash
dartrd audit-data \
  --data data/synthetic/events.csv \
  --output data/synthetic/audit.json \
  --clean-output data/synthetic/events.clean.parquet \
  --strict
```

Without `--strict`, invalid rows are rejected and counted while valid rows remain available for diagnosis. With `--strict`, any invalid row fails the command. Exact duplicate events are removed and reported in both modes.

## Audit report

The JSON report includes total, accepted, rejected and duplicate rows; execution and class counts; families; workloads; date range; and rejection fields. It must accompany every dataset snapshot used in later phases.

## Completion evidence

Phase 2 is complete when schema tests pass, generation is deterministic, audit reports are emitted, duplicate handling is verified, and CSV/Parquet round trips succeed in a clean environment.
