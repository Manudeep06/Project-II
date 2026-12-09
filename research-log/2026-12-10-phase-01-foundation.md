# Research Log: Phase 1 Foundation

**Date:** 10 December 2026  
**Phase:** 1 of 10  
**Branch:** `phase/01-foundation`  
**Base branch:** `feat/complete-dart-rd`

## Objective

Implement and test the repository foundation and reproducible environment without changing the scientific claims of the project.

## Repository inspection

- Confirmed `main` at `c64a83580be433b8e2a7ff177ee8a0706549513b`.
- Confirmed existing implementation branch `feat/complete-dart-rd` at `5e474cf99b18ac413bc363e12b66b89e9b760f10`.
- Confirmed open PR #1 from the implementation branch to `main`.
- Found an existing package, CLI, tests, configuration, documentation, and research logs.
- Found a version inconsistency: `pyproject.toml` and the package declared 0.2.0 while `tests/test_package.py` expected 0.1.0.

## Decisions

1. Base Phase 1 on `feat/complete-dart-rd` so existing work is preserved.
2. Keep version 0.2.0 and correct the stale test.
3. Add strict configuration rather than silently accepting unknown keys.
4. Seed Python and NumPy now; later frameworks must extend the seed record.
5. Reject output paths escaping the project root.
6. Do not add secrets or malware artefacts.
7. Keep scientific training outside Phase 1.

## Implemented outputs

- `src/dartrd/foundation.py`
- Revised CLI with `check-config` and `init-run`
- `configs/foundation.yaml`
- `.env.example`
- `Makefile`
- `scripts/check_phase1.py`
- `tests/test_foundation.py`
- Corrected package-version test
- Phase 1 documentation

## Verification plan

- Install package in a clean Python 3.11+ environment.
- Run Ruff.
- Run pytest.
- Run the standalone Phase 1 check.
- Validate CLI configuration.
- Initialise deterministic run metadata.

## Evidence limitation

Files and tests were committed through the repository connection. No claim of local execution is made unless a CI or local test result is separately recorded.

## Next phase

Phase 2 will implement and verify the canonical data schema and safe synthetic dataset after the user explicitly requests `Phase 2`.
