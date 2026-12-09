# Methodology

The primary experiment trains on older known families and tests on newer families absent from training. It compares the same models under random, chronological, family-disjoint and combined splits.

Primary outcomes are files modified before alert, bytes written before alert, recall, PR-AUC and false alerts by benign workload. Causal predictions use only events at or before each horizon. Thresholds and calibration must be selected without using final test labels.

Open-set output uses calibrated abstention. Drift is measured with PSI and Jensen-Shannon divergence. Adaptation uses only labelled recent data plus a bounded replay sample; the frozen model remains the mandatory baseline.
