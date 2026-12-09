# DART-RD Phased Project Plan

This project is divided into seven implementation and research phases. Each phase maps to the eight research gaps identified for the conference-paper work.

## Phase 0: Safety, scope and repository setup

**Goal:** Create a safe research codebase with no malware binaries and no destructive operations.

**Deliverables**

- Python package structure.
- Safety documentation.
- `.gitignore` blocking datasets, malware samples, virtual environments and experiment artefacts.
- Synthetic event generator for software testing only.

**Status:** Implemented.

## Phase 1: Data foundation

**Research gaps covered:** causal leakage, dataset provenance.

**Goal:** Convert all future datasets into one canonical event schema.

**Deliverables**

- Event validation.
- Required fields for timestamp, family, label, sample hash and workload.
- Safe synthetic dataset.
- Dataset audit rules.

**Status:** Implemented for synthetic and CSV/Parquet inputs. Real dataset audit remains pending.

## Phase 2: Leakage-resistant evaluation splits

**Research gaps covered:** random-split bias, temporal-family testing.

**Goal:** Generate fair train/validation/test partitions.

**Deliverables**

- Random grouped split.
- Chronological split.
- Family-disjoint split.
- Combined temporal-family split.
- Leakage audit for execution, hash, family and time overlap.

**Status:** Implemented.

## Phase 3: Causal feature extraction and early detection

**Research gaps covered:** full-trace leakage, early detection.

**Goal:** Build features only from events available before each decision horizon.

**Deliverables**

- Event-count horizons.
- Causal behavioural features.
- Damage-aware decision times.
- Feature matrix generation.

**Status:** Implemented.

## Phase 4: Baseline model training

**Research gaps covered:** fair model comparison.

**Goal:** Train baseline models before adding complex detectors.

**Models**

- Logistic regression.
- Random forest.
- Histogram gradient boosting.

**Deliverables**

- Trained model per split and horizon configuration.
- Prediction stream per execution.
- Metrics manifest.

**Status:** Implemented through `dartrd run` and `dartrd run-phases`.

## Phase 5: Damage-aware and hard-benign evaluation

**Research gaps covered:** damage measurement, hard-benign false positives.

**Goal:** Measure operational usefulness, not only classification performance.

**Deliverables**

- Files modified before alert.
- Bytes written before alert.
- False alerts by benign workload.
- Classification metrics.

**Status:** Implemented.

## Phase 6: Drift, open-set and adaptation modules

**Research gaps covered:** drift characterisation, unknown behaviour, adaptation risk.

**Goal:** Add research modules for distribution shift, abstention and safe retraining.

**Deliverables**

- PSI and Jensen-Shannon drift report.
- Calibrated abstention model.
- Replay-assisted adaptation helper.

**Status:** Implemented as reusable modules. Full publication-grade experiments require real labelled temporal data.

## Phase 7: Real dataset, conference paper and reproducibility

**Goal:** Replace synthetic validation with lawful real endpoint traces.

**Required before publication**

- Dataset with reliable dates.
- Normalised ransomware family labels.
- Timestamped file/process events.
- Real benign hard-negative workloads.
- Frozen split manifests.
- Repeated experiments with confidence intervals.
- Conference CFP selection and template formatting.

**Status:** Blocked until a suitable real dataset is approved.

## How to run the implemented training phases

Generate safe synthetic events:

```bash
dartrd generate --output data/synthetic/events.csv
```

Run one experiment:

```bash
dartrd run --data data/synthetic/events.csv --strategy temporal_family --model logistic --output experiments/demo
```

Run the implemented training grid across phases:

```bash
dartrd run-phases --data data/synthetic/events.csv --output experiments/phased
```

The output contains one subfolder per phase/model/split plus `phase_summary.csv`.

## Scientific limitation

Synthetic metrics prove only that the pipeline executes. They must not be reported as ransomware-detection results in a paper.