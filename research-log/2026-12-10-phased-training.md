# Research Log: Phased Training Implementation

**Date:** 10 December 2026  
**Branch:** `feat/complete-dart-rd`  
**Commit:** `7edf7c86a3e312c428396bb476319b6978036fa7`

## Request

Divide the DART-RD project into phases, train models according to the agreed research plan, and push the full codebase to GitHub.

## Actions completed

1. Inspected the existing feature branch and open pull request.
2. Confirmed that the codebase already included event validation, synthetic data, four split strategies, causal features, baseline models, damage metrics, drift helpers, open-set calibration and replay adaptation.
3. Added a seven-phase project plan in `docs/PHASES.md`.
4. Added `src/dartrd/phases.py` to orchestrate the planned training grid.
5. Added the `dartrd run-phases` CLI command.
6. Added tests for phase coverage and phased-output generation.
7. Updated the README with phase descriptions and commands.
8. Pushed the changes to `feat/complete-dart-rd`.

## Training grid implemented

| Job | Split | Model | Purpose |
|---|---|---|---|
| Random baseline | Random grouped | Logistic regression | Measure optimistic random-split performance |
| Chronological baseline | Chronological | Logistic regression | Measure temporal shift |
| Family baseline | Family-disjoint | Random forest | Measure unseen-family generalisation |
| Combined damage test | Temporal-family | Logistic regression | Primary damage-aware stress test |
| Combined stronger baseline | Temporal-family | Gradient boosting | Compare stronger tabular model |

All jobs use causal event-count horizons of 10, 25, 50 and 100 events.

## Outputs

The phased runner writes:

- One directory per training job.
- Prediction streams.
- Damage-at-detection tables.
- Hard-benign false-alert tables.
- Environment and split manifests.
- `phase_summary.csv`.
- `phase_plan.json`.

## Scientific status

The models can be trained on synthetic data to validate the software pipeline. Synthetic scores are not valid ransomware-research results.

Publication-grade training remains dependent on an approved real dataset with:

- reliable dates,
- normalised ransomware families,
- timestamped Windows endpoint events,
- hard-benign executions,
- lawful research use.

## Safety

No malware executables or destructive actions were added. Generated data consist only of harmless event-table records.
