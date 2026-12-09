# Phase 3: Preprocessing, Deduplication and Family Normalisation

Phase 3 converts a raw canonical event table into a research-ready table without modifying the source file.

## Implemented

- UTC timestamp and collection-date normalisation.
- Event alias mapping.
- Windows path sanitisation with username and drive removal.
- File-extension normalisation.
- Exact event deduplication.
- Deterministic process-tree depth reconstruction.
- Family alias mapping and explicit uncertainty.
- Trace-sequence fingerprints and configurable near-duplicate groups.
- Source dataset and environment provenance.
- SHA-256 checksums for input and output files.
- JSON preprocessing report.

## Command

```bash
dartrd prepare-data \
  --data data/raw/events.csv \
  --output data/processed/events.csv \
  --report data/processed/preprocessing-report.json \
  --family-aliases configs/family-aliases.json \
  --near-duplicate-threshold 0.95
```

The source file is read-only. The command writes a separate processed table and report.

## Family-label rules

- Aliases map to one canonical lowercase label.
- `unknown`, `generic`, `unclassified` and blank values are uncertain.
- Strict family-disjoint experiments must exclude uncertain families.
- Every changed alias appears in the preprocessing report.

## Near duplicates

Near-duplicate groups use Jaccard similarity over three-event shingles. They are reported, not automatically deleted. This avoids silently discarding legitimate repeated executions. Phase 5 will keep every reported group within one partition.

## Safety

This phase parses event-table records only. It does not run malware or access the paths recorded in the table.
