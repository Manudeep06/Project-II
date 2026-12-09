# Canonical data dictionary

Required columns: `execution_id`, `sample_sha256`, `timestamp_utc`, `relative_time_ms`, `process_id`, `event_type`, `object_id`, `bytes_written`, `label`, `family`, `collection_date`, `workload`.

`label` is 0 for benign and 1 for ransomware. Ransomware rows require a normalised family. Dates must reflect a documented collection or first-seen meaning. `bytes_written` is observed write volume, not guaranteed irreversible damage. All events from one execution and hash must remain in one partition.
