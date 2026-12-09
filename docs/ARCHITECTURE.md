# Architecture

DART-RD is an offline research toolkit, not an endpoint protection product.

1. `data.py` validates a canonical execution-event table and creates harmless synthetic records.
2. `features.py` builds causal prefixes and aggregate features without future events.
3. `splits.py` creates random, chronological, family-disjoint and combined splits and audits leakage.
4. `models.py` supplies classical, calibrated open-set and causal sequence-risk models.
5. `drift.py` measures PSI/JS drift and performs labelled replay-assisted adaptation.
6. `evaluation.py` measures PR-AUC, calibration, false alerts and files/bytes before detection.
7. `experiment.py` writes predictions, damage results, split manifests and environment versions.

Synthetic outputs validate software only. Scientific claims require an approved real dataset with reliable dates, families and timestamped file activity.
