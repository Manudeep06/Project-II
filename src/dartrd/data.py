"""Canonical event schema, validation, auditing and harmless synthetic data.

The synthetic generator creates event-table records only. It never opens, encrypts,
renames, deletes or otherwise modifies user files.
"""
from __future__ import annotations

import hashlib
import json
import random
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

EVENT_TYPES = {
    "PROCESS_START", "PROCESS_END", "CHILD_PROCESS_START", "FILE_OPEN",
    "FILE_READ", "FILE_CREATE", "FILE_WRITE", "FILE_RENAME", "FILE_DELETE",
    "DIRECTORY_ENUMERATE", "REGISTRY_CREATE", "REGISTRY_WRITE", "SERVICE_STOP",
    "SHADOW_COPY_DELETE", "NETWORK_CONNECT", "RANSOM_NOTE_CREATE", "OTHER",
}
OBJECT_TYPES = {"process", "file", "directory", "registry", "service", "network", "other"}
MODIFY = {"FILE_WRITE", "FILE_CREATE", "FILE_RENAME", "FILE_DELETE"}
REQUIRED = {
    "execution_id", "sample_sha256", "timestamp_utc", "relative_time_ms",
    "process_id", "event_type", "object_type", "operation", "bytes_read",
    "bytes_written", "label", "family", "family_uncertain", "collection_date",
    "source_dataset", "environment_id", "workload",
}


class CanonicalEvent(BaseModel):
    """One timestamped endpoint event in the DART-RD interchange schema."""

    model_config = ConfigDict(extra="forbid")

    execution_id: str = Field(min_length=1)
    sample_sha256: str
    timestamp_utc: datetime
    relative_time_ms: int = Field(ge=0)
    process_id: str = Field(min_length=1)
    parent_process_id: str | None = None
    process_depth: int = Field(default=0, ge=0)
    event_type: str
    object_type: str
    object_id: str | None = None
    operation: str = Field(min_length=1)
    bytes_read: int = Field(default=0, ge=0)
    bytes_written: int = Field(default=0, ge=0)
    file_extension_before: str | None = None
    file_extension_after: str | None = None
    entropy_before: float | None = Field(default=None, ge=0.0, le=8.0)
    entropy_after: float | None = Field(default=None, ge=0.0, le=8.0)
    label: int = Field(ge=0, le=1)
    family: str | None = None
    family_uncertain: bool = False
    collection_date: date
    source_dataset: str = Field(min_length=1)
    environment_id: str = Field(min_length=1)
    workload: str = Field(min_length=1)

    @field_validator("sample_sha256")
    @classmethod
    def valid_sha256(cls, value: str) -> str:
        value = value.lower()
        if len(value) != 64:
            raise ValueError("sample_sha256 must contain 64 hexadecimal characters")
        try:
            int(value, 16)
        except ValueError as exc:
            raise ValueError("sample_sha256 must be hexadecimal") from exc
        return value

    @field_validator("timestamp_utc")
    @classmethod
    def timezone_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("timestamp_utc must include a timezone")
        return value.astimezone(timezone.utc)

    @field_validator("event_type")
    @classmethod
    def known_event(cls, value: str) -> str:
        if value not in EVENT_TYPES:
            raise ValueError(f"unsupported event_type: {value}")
        return value

    @field_validator("object_type")
    @classmethod
    def known_object(cls, value: str) -> str:
        if value not in OBJECT_TYPES:
            raise ValueError(f"unsupported object_type: {value}")
        return value

    @field_validator("file_extension_before", "file_extension_after", mode="before")
    @classmethod
    def normalise_extension(cls, value: Any) -> str | None:
        if value is None or pd.isna(value) or str(value).strip() == "":
            return None
        extension = str(value).strip().lower()
        return extension if extension.startswith(".") else f".{extension}"

    @model_validator(mode="after")
    def coherent_label_and_object(self) -> "CanonicalEvent":
        if self.label == 1 and not self.family and not self.family_uncertain:
            raise ValueError("ransomware requires family or family_uncertain=true")
        if self.label == 0 and self.family:
            raise ValueError("benign events cannot have a ransomware family")
        if self.event_type in MODIFY and not self.object_id:
            raise ValueError("file modification events require object_id")
        return self


@dataclass
class DatasetAudit:
    total_rows: int = 0
    accepted_rows: int = 0
    rejected_rows: int = 0
    duplicate_rows: int = 0
    executions: int = 0
    benign_executions: int = 0
    ransomware_executions: int = 0
    families: list[str] = field(default_factory=list)
    workloads: list[str] = field(default_factory=list)
    min_collection_date: str | None = None
    max_collection_date: str | None = None
    rejection_reasons: dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def write_json(self, path: str | Path) -> Path:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(self.to_dict(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return output


def _normalise_missing(value: Any) -> Any:
    return None if pd.isna(value) else value


def validate_records(records: Iterable[dict[str, Any]], strict: bool = True) -> tuple[pd.DataFrame, DatasetAudit]:
    rows = list(records)
    audit = DatasetAudit(total_rows=len(rows))
    accepted: list[dict[str, Any]] = []
    seen: set[tuple[Any, ...]] = set()

    for record in rows:
        clean = {key: _normalise_missing(value) for key, value in record.items()}
        try:
            event = CanonicalEvent.model_validate(clean)
            row = event.model_dump(mode="json")
            key = (
                row["execution_id"], row["relative_time_ms"], row["process_id"],
                row["event_type"], row["object_id"], row["operation"],
            )
            if key in seen:
                audit.duplicate_rows += 1
                continue
            seen.add(key)
            accepted.append(row)
        except ValidationError as exc:
            audit.rejected_rows += 1
            for error in exc.errors():
                reason = ".".join(str(item) for item in error["loc"]) or "record"
                audit.rejection_reasons[reason] = audit.rejection_reasons.get(reason, 0) + 1

    if strict and audit.rejected_rows:
        reasons = ", ".join(f"{key}={value}" for key, value in sorted(audit.rejection_reasons.items()))
        raise ValueError(f"Rejected {audit.rejected_rows} invalid rows ({reasons})")

    frame = pd.DataFrame(accepted)
    if not frame.empty:
        frame["timestamp_utc"] = pd.to_datetime(frame["timestamp_utc"], utc=True)
        frame["collection_date"] = pd.to_datetime(frame["collection_date"])
        frame = frame.sort_values(["execution_id", "relative_time_ms", "event_type"], kind="stable").reset_index(drop=True)
        executions = frame.drop_duplicates("execution_id")
        audit.executions = int(executions.shape[0])
        audit.benign_executions = int((executions["label"] == 0).sum())
        audit.ransomware_executions = int((executions["label"] == 1).sum())
        audit.families = sorted(str(value) for value in executions["family"].dropna().unique())
        audit.workloads = sorted(str(value) for value in executions["workload"].dropna().unique())
        audit.min_collection_date = frame["collection_date"].min().date().isoformat()
        audit.max_collection_date = frame["collection_date"].max().date().isoformat()
    audit.accepted_rows = len(frame)
    return frame, audit


def validate_events(df: pd.DataFrame, strict: bool = True) -> pd.DataFrame:
    missing = REQUIRED - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    frame, _ = validate_records(df.to_dict(orient="records"), strict=strict)
    return frame


def audit_events(df: pd.DataFrame, strict: bool = False) -> tuple[pd.DataFrame, DatasetAudit]:
    missing = REQUIRED - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    return validate_records(df.to_dict(orient="records"), strict=strict)


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def generate_synthetic(
    n_benign: int = 80,
    n_ransomware: int = 100,
    seed: int = 42,
    events: int = 100,
) -> pd.DataFrame:
    """Create deterministic, harmless event-table records for software tests."""
    if n_benign < 1 or n_ransomware < 1 or events < 2:
        raise ValueError("positive benign/ransomware counts and at least two events are required")

    rng = random.Random(seed)
    rows: list[dict[str, Any]] = []
    base = date(2023, 1, 1)
    benign_workloads = ["office", "backup", "archive", "sync", "build", "media", "legitimate_encryption"]
    families = ["alpha_sim", "beta_sim", "gamma_sim", "delta_sim", "epsilon_sim"]

    for index in range(n_benign + n_ransomware):
        malicious = index >= n_benign
        family = families[(index - n_benign) % len(families)] if malicious else None
        workload = "ransomware_simulation" if malicious else benign_workloads[index % len(benign_workloads)]
        delay = families.index(family) * 150 if family else 0
        day = base + timedelta(days=delay + rng.randint(0, 260) if malicious else rng.randint(0, 950))
        execution_id = f"exec-{index:05d}"
        sample_hash = _sha(f"{execution_id}-{family}-{seed}")
        start = datetime.combine(day, datetime.min.time(), tzinfo=timezone.utc)
        elapsed = 0

        for event_index in range(events):
            elapsed += 0 if event_index == 0 else rng.randint(25, 85)
            if event_index == 0:
                event_type, object_type, operation = "PROCESS_START", "process", "start"
            elif malicious and event_index > 12:
                event_type = rng.choices(["FILE_WRITE", "FILE_RENAME", "FILE_CREATE", "FILE_READ"], [.55, .2, .1, .15])[0]
                object_type, operation = "file", event_type.removeprefix("FILE_").lower()
            elif workload in {"backup", "archive", "sync", "legitimate_encryption"}:
                event_type = rng.choices(["FILE_READ", "FILE_WRITE", "FILE_CREATE", "FILE_RENAME"], [.35, .35, .2, .1])[0]
                object_type, operation = "file", event_type.removeprefix("FILE_").lower()
            else:
                event_type = rng.choices(["FILE_OPEN", "FILE_READ", "FILE_WRITE"], [.35, .45, .2])[0]
                object_type, operation = "file", event_type.removeprefix("FILE_").lower()

            modifying = event_type in {"FILE_WRITE", "FILE_CREATE"}
            entropy_before = rng.uniform(2.0, 6.0) if object_type == "file" else None
            entropy_after = (
                rng.uniform(6.8, 8.0) if malicious and event_type in MODIFY
                else rng.uniform(2.0, 7.5) if object_type == "file" else None
            )
            object_id = f"file:{execution_id}:{event_index % 30:03d}" if object_type == "file" else f"process:{execution_id}"
            rows.append({
                "execution_id": execution_id,
                "sample_sha256": sample_hash,
                "timestamp_utc": start + timedelta(milliseconds=elapsed),
                "relative_time_ms": elapsed,
                "process_id": f"pid-{execution_id}",
                "parent_process_id": None,
                "process_depth": 0,
                "event_type": event_type,
                "object_type": object_type,
                "object_id": object_id,
                "operation": operation,
                "bytes_read": rng.randint(1024, 65536) if event_type == "FILE_READ" else 0,
                "bytes_written": rng.randint(1024, 131072) if modifying else 0,
                "file_extension_before": ".txt" if object_type == "file" else None,
                "file_extension_after": ".locked" if malicious and event_type == "FILE_RENAME" else ".txt" if object_type == "file" else None,
                "entropy_before": entropy_before,
                "entropy_after": entropy_after,
                "label": int(malicious),
                "family": family,
                "family_uncertain": False,
                "collection_date": day,
                "source_dataset": "synthetic-safe-v2",
                "environment_id": "synthetic-environment",
                "workload": workload,
            })

    frame, _ = validate_records(rows, strict=True)
    return frame


def read_event_table(path: str | Path) -> pd.DataFrame:
    source = Path(path)
    suffix = source.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(source)
    if suffix in {".parquet", ".pq"}:
        return pd.read_parquet(source)
    raise ValueError("event table must use .csv, .parquet or .pq")


def write_event_table(df: pd.DataFrame, path: str | Path) -> Path:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    suffix = output.suffix.lower()
    if suffix == ".csv":
        df.to_csv(output, index=False)
    elif suffix in {".parquet", ".pq"}:
        df.to_parquet(output, index=False)
    else:
        raise ValueError("event table must use .csv, .parquet or .pq")
    return output


def load_events(path: str | Path, strict: bool = True) -> pd.DataFrame:
    return validate_events(read_event_table(path), strict=strict)
