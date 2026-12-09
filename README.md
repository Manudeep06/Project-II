# DART-RD

Damage-Aware Ransomware Tracking and Recognition under Drift is a safe, offline research toolkit for studying early Windows ransomware detection under temporal drift and unseen-family shift.

## What this repository implements

The project is divided into phases and maps directly to the eight research gaps identified for the conference-paper plan.

1. **Random-split evaluation bias**: random grouped split compared with stricter splits.
2. **Combined temporal and unseen-family testing**: `temporal_family` split.
3. **Damage-aware early detection**: files and bytes before alert.
4. **Hard-benign false alerts**: false alerts grouped by benign workload.
5. **Drift characterisation**: PSI and Jensen-Shannon feature-shift measures.
6. **Causal evaluation**: feature extraction uses only events before each horizon.
7. **Open-set behaviour**: calibrated abstention model helper.
8. **Safe adaptation**: replay-assisted adaptation helper.

## Safety and scientific status

The repository contains no ransomware, malware executables or destructive file operations. The generator creates event-table rows only. Synthetic outputs validate software and do not support claims about real detection performance.

Real experiments require lawful, sanitised data with:

- reliable collection or first-seen dates,
- normalised ransomware-family labels,
- timestamped endpoint file/process events,
- benign hard-negative workloads.

## Install

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
```

## Run tests

```bash
pytest
```

## Generate safe synthetic data

```bash
dartrd generate --output data/synthetic/events.csv --benign 80 --ransomware 100 --events 100
```

## Train one model

```bash
dartrd run \
  --data data/synthetic/events.csv \
  --strategy temporal_family \
  --model logistic \
  --output experiments/demo
```

Outputs:

- `predictions.csv`
- `damage.csv`
- `false_alerts.csv`
- `manifest.json`

## Run the phased training workflow

```bash
dartrd run-phases \
  --data data/synthetic/events.csv \
  --output experiments/phased
```

Outputs:

- one experiment folder per phase,
- `phase_summary.csv`,
- `phase_plan.json`.

## Implemented phases

See [`docs/PHASES.md`](docs/PHASES.md).

Summary:

- Phase 0: safety and repository setup.
- Phase 1: event schema and validation.
- Phase 2: leakage-resistant splits.
- Phase 3: causal feature extraction.
- Phase 4: baseline model training.
- Phase 5: damage-aware and hard-benign evaluation.
- Phase 6: drift, open-set and adaptation modules.
- Phase 7: real dataset and conference-paper validation.

## Repository map

- `src/dartrd/data.py`: validation and safe synthetic traces.
- `src/dartrd/features.py`: causal prefixes and behavioural features.
- `src/dartrd/splits.py`: four split protocols and leakage audit.
- `src/dartrd/models.py`: baselines, calibrated abstention and sequence proxy.
- `src/dartrd/drift.py`: drift statistics and replay adaptation.
- `src/dartrd/evaluation.py`: classification, damage and false-alert metrics.
- `src/dartrd/experiment.py`: reproducible single-experiment runner.
- `src/dartrd/phases.py`: phased training workflow.

## Limitations

This is research software, not production endpoint protection. Synthetic metrics are not scientific findings. Family aliases and date semantics must be normalised for real data. Adaptation requires labelled recent data.