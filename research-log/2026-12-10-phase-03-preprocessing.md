# Research Log: Phase 3 Preprocessing

**Date:** 10 December 2026  
**Branch:** `phase/03-preprocessing`  
**Base:** `main` at `a58c503ec819a4cddb77e0054a02a90358a4a48d`

## Objective

Implement preprocessing, exact and near-duplicate analysis, family normalisation, path sanitisation, process-tree reconstruction and provenance evidence.

## Actions

1. Inspected `main`, open pull requests, tests and existing data-schema code.
2. Confirmed only `main` existed before implementation.
3. Created `phase/03-preprocessing` from the latest `main`.
4. Added a preprocessing module that never mutates raw source data.
5. Added default and user-supplied event and ransomware-family alias maps.
6. Added explicit uncertain-family handling.
7. Added Windows path sanitisation and process-tree depth reconstruction.
8. Added exact event deduplication.
9. Added deterministic trace fingerprints and near-duplicate grouping.
10. Added input/output SHA-256 checksums and JSON provenance reports.
11. Added `prepare-data` CLI support.
12. Added Phase 3 unit tests and documentation.

## Decisions

- Near duplicates are reported but not deleted automatically. Automatic deletion could remove legitimate repeated executions.
- Unknown family labels remain explicit and must be excluded from strict family-disjoint tests.
- Raw files remain unchanged; processed outputs are written separately.
- Trace similarity uses three-event shingles as an interpretable baseline. It is not a binary similarity substitute.

## Evidence

- Source module: `src/dartrd/preprocessing.py`
- Tests: `tests/test_phase03_preprocessing.py`
- Documentation: `docs/PHASE_03_PREPROCESSING.md`
- CLI: `dartrd prepare-data`

## Limitations

- Default family aliases are intentionally small and require expansion from an approved label source.
- Process-tree depth depends on the supplied parent process IDs.
- Sequence similarity can group common benign patterns and therefore remains an audit signal rather than a deletion rule.
- No real ransomware dataset was processed in this phase.
