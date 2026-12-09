# DART-RD

Damage-Aware Ransomware Tracking and Recognition under Drift.

DART-RD is a research project for early Windows ransomware detection under temporal drift and unseen-family shift. It is designed to evaluate eight gaps:

1. Random-split evaluation bias
2. Combined temporal and unseen-family testing
3. Damage-aware early-detection measurement
4. Hard-benign workload evaluation
5. Drift characterisation
6. Causal leakage prevention
7. Open-set recognition and abstention
8. Safe model adaptation

## Current status

The repository has been initialised. Code will be developed in testable milestones. No scientific results are claimed yet.

## Safety

This repository must not contain live ransomware, executable malware, credentials, private datasets, or unredacted personal data. Initial development uses harmless synthetic event records. Malware traces may be used only when lawfully obtained, properly licensed, sanitised, and handled in an authorised isolated environment.

## Planned structure

- `src/dartrd/`: Python package
- `tests/`: automated tests
- `configs/`: data, model, split, and experiment configurations
- `docs/`: methodology, safety, and data documentation
- `research-log/`: dated research decisions and evidence
- `paper/`: paper tables, figures, and manuscript material

## Development setup

Requires Python 3.11 or newer.

```bash
python -m venv .venv
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
pytest
```

## Research integrity

Random seeds, dataset versions, exact split manifests, package versions, model configurations, raw prediction scores, and evaluation outputs will be recorded for reproducibility.
