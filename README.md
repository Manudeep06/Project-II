# DART-RD

Damage-Aware Ransomware Tracking and Recognition under Drift is a safe, offline research toolkit for studying early Windows ransomware detection under temporal drift and unseen-family shift.

## Eight implemented research dimensions

1. Random versus grouped evaluation bias
2. Combined chronological and unseen-family testing
3. Files and bytes modified before alert
4. False alerts by hard-benign workload
5. Feature drift using PSI and Jensen-Shannon divergence
6. Causal prefixes that exclude future events
7. Calibrated open-set abstention
8. Frozen versus replay-assisted adaptation

## Safety and scientific status

The repository contains no ransomware, malware executables or destructive file operations. The generator creates event-table rows only. Synthetic outputs validate software and do not support claims about real detection performance. Real experiments require lawful, sanitised data with reliable dates, family labels and timestamped endpoint events.

## Install and run

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
pytest
dartrd generate --output data/synthetic/events.csv
dartrd run --data data/synthetic/events.csv --strategy temporal_family --model logistic --output experiments/demo
```

Outputs include `predictions.csv`, `damage.csv`, `false_alerts.csv` and `manifest.json`.

## Repository map

- `src/dartrd/data.py`: validation and safe synthetic traces
- `features.py`: causal prefixes and behavioural features
- `splits.py`: four protocols and leakage audit
- `models.py`: baselines, sequence proxy and open-set model
- `drift.py`: drift statistics and replay adaptation
- `evaluation.py`: classification, damage and false-alert metrics
- `experiment.py`: reproducible runner

## Limitations

This is research software, not production endpoint protection. Synthetic metrics are not findings. Family aliases and date semantics must be normalised for real data. Adaptation requires labelled recent data.
