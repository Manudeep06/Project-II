# Research Log: Phase 2 Canonical Data Schema

**Date:** 10 December 2026  
**Branch:** `phase/02-data-schema`  
**Base:** `phase/01-foundation`

## Objective

Implement the canonical event schema, validation and auditing boundary, safe deterministic synthetic traces, and CSV/Parquet interchange required by later DART-RD phases.

## Actions

1. Inspected Phase 1 PR #2 and the existing monolithic `data.py` implementation.
2. Created a dedicated Phase 2 branch from the Phase 1 branch so foundation changes are preserved.
3. Replaced loose dataframe-only checks with a strict Pydantic canonical event model.
4. Added event, object, hash, timestamp, byte-count, entropy, family and modification-object validation.
5. Added non-strict diagnostic auditing and strict fail-fast validation.
6. Added duplicate-event detection and a structured JSON audit report.
7. Reworked synthetic generation to use monotonic relative timestamps and deterministic seeds.
8. Added ordinary and hard-benign synthetic workload categories.
9. Added CSV and Parquet read/write helpers.
10. Added `audit-data` and enhanced `generate` CLI workflows.
11. Added Phase 2 unit and CLI tests.
12. Documented the schema, commands, evidence boundaries and safety constraints.

## Decisions

- Synthetic traces are software-validation fixtures only and cannot support publication claims.
- The generator performs no filesystem behaviour beyond writing the explicitly requested table and report.
- Unknown family labels are preserved through an explicit uncertainty flag instead of silently assigning a family.
- Invalid data fail in strict mode; diagnostic mode preserves valid rows and records rejection fields.
- Exact duplicates are removed and counted. Near-duplicate trace analysis remains Phase 3 work.

## Evidence and outputs

- Canonical model: `src/dartrd/data.py`
- CLI: `src/dartrd/cli.py`
- Tests: `tests/test_phase02_data.py`
- Documentation: `docs/phase-02-data-schema.md`

## Limitations

- No real ransomware dataset was downloaded or executed.
- Family alias normalisation and near-duplicate similarity are deliberately deferred to Phase 3.
- Test commands are supplied, but no claim is made that remote GitHub execution occurred.
