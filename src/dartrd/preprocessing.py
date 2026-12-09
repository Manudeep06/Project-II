"""Phase 3 preprocessing, deduplication, family normalisation and provenance.

Raw inputs are never modified. The pipeline returns a new canonical event table,
a versioned manifest and an audit report suitable for research records.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path, PureWindowsPath
from typing import Any, Iterable, Mapping

import pandas as pd

from .data import audit_events, read_event_table, write_event_table

DEFAULT_EVENT_ALIASES: dict[str, str] = {
    "PROCESS_CREATE": "PROCESS_START",
    "PROC_START": "PROCESS_START",
    "CREATE_PROCESS": "PROCESS_START",
    "PROCESS_TERMINATE": "PROCESS_END",
    "FILE_MODIFY": "FILE_WRITE",
    "WRITE_FILE": "FILE_WRITE",
    "READ_FILE": "FILE_READ",
    "CREATE_FILE": "FILE_CREATE",
    "MOVE_FILE": "FILE_RENAME",
    "DELETE_FILE": "FILE_DELETE",
}

DEFAULT_FAMILY_ALIASES: dict[str, str] = {
    "conti-ransomware": "conti",
    "conti_ransomware": "conti",
    "ryuk-ransomware": "ryuk",
    "lockbit-3.0": "lockbit",
    "lockbit_black": "lockbit",
    "wannacrypt": "wannacry",
    "wcry": "wannacry",
}

SENSITIVE_PATH_PARTS = {"users", "documents and settings"}


@dataclass
class PreprocessingReport:
    input_rows: int = 0
    output_rows: int = 0
    exact_duplicate_rows: int = 0
    near_duplicate_executions: int = 0
    uncertain_family_executions: int = 0
    family_alias_changes: dict[str, str] = field(default_factory=dict)
    event_alias_changes: dict[str, str] = field(default_factory=dict)
    trace_groups: dict[str, list[str]] = field(default_factory=dict)
    source_datasets: list[str] = field(default_factory=list)
    environments: list[str] = field(default_factory=list)
    input_sha256: str | None = None
    output_sha256: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def write_json(self, path: str | Path) -> Path:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(self.to_dict(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return output


def file_sha256(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _normalise_token(value: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(value).strip().lower()).strip("-")


def load_alias_map(path: str | Path | None) -> dict[str, str]:
    if path is None:
        return {}
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("Alias map must be a JSON object")
    return {_normalise_token(key): _normalise_token(value) for key, value in raw.items()}


def normalise_family(value: Any, aliases: Mapping[str, str] | None = None) -> tuple[str | None, bool]:
    if value is None or pd.isna(value) or not str(value).strip():
        return None, True
    token = _normalise_token(value)
    if token in {"unknown", "unclassified", "generic", "ransomware", "none", "nan"}:
        return None, True
    mapping = {_normalise_token(key): _normalise_token(item) for key, item in DEFAULT_FAMILY_ALIASES.items()}
    mapping.update({_normalise_token(key): _normalise_token(item) for key, item in (aliases or {}).items()})
    return mapping.get(token, token), False


def normalise_event_type(value: Any, aliases: Mapping[str, str] | None = None) -> str:
    token = re.sub(r"[^A-Z0-9]+", "_", str(value).strip().upper()).strip("_")
    mapping = dict(DEFAULT_EVENT_ALIASES)
    mapping.update({str(key).upper(): str(item).upper() for key, item in (aliases or {}).items()})
    return mapping.get(token, token)


def sanitise_object_id(value: Any) -> str | None:
    """Remove usernames and host-specific drive/UNC prefixes without touching files."""
    if value is None or pd.isna(value) or not str(value).strip():
        return None
    text = str(value).replace("/", "\\")
    if text.startswith("file:"):
        prefix, text = "file:", text[5:]
    else:
        prefix = ""
    path = PureWindowsPath(text)
    parts = list(path.parts)
    cleaned: list[str] = []
    index = 0
    while index < len(parts):
        part = parts[index]
        lowered = part.lower().rstrip("\\")
        if lowered.endswith(":") or part.startswith("\\\\"):
            cleaned.append("<ROOT>")
        elif lowered in SENSITIVE_PATH_PARTS and index + 1 < len(parts):
            cleaned.extend([part, "<USER>"])
            index += 1
        else:
            cleaned.append(part)
        index += 1
    return prefix + "\\".join(cleaned)


def build_process_tree(events: pd.DataFrame) -> pd.DataFrame:
    frame = events.copy()
    depth: dict[tuple[str, str], int] = {}
    for execution_id, group in frame.groupby("execution_id", sort=False):
        parents = {
            str(row.process_id): None if pd.isna(row.parent_process_id) else str(row.parent_process_id)
            for row in group[["process_id", "parent_process_id"]].drop_duplicates().itertuples(index=False)
        }
        for process_id in parents:
            seen: set[str] = set()
            current, level = process_id, 0
            while parents.get(current) and current not in seen:
                seen.add(current)
                current = str(parents[current])
                level += 1
            depth[(str(execution_id), process_id)] = level
    frame["process_depth"] = [depth.get((str(e), str(p)), 0) for e, p in zip(frame["execution_id"], frame["process_id"])]
    return frame


def trace_fingerprint(group: pd.DataFrame) -> str:
    ordered = group.sort_values(["relative_time_ms", "event_type"], kind="stable")
    tokens = ordered["event_type"].astype(str).tolist()
    return hashlib.sha256("|".join(tokens).encode("utf-8")).hexdigest()


def find_near_duplicate_executions(events: pd.DataFrame, threshold: float = 0.95) -> dict[str, list[str]]:
    if not 0.0 <= threshold <= 1.0:
        raise ValueError("Near-duplicate threshold must be between 0 and 1")
    signatures: dict[str, tuple[set[str], str]] = {}
    for execution_id, group in events.groupby("execution_id", sort=True):
        sequence = group.sort_values("relative_time_ms", kind="stable")["event_type"].astype(str).tolist()
        shingles = {"|".join(sequence[i:i + 3]) for i in range(max(1, len(sequence) - 2))}
        signatures[str(execution_id)] = (shingles, trace_fingerprint(group))
    grouped: dict[str, list[str]] = {}
    assigned: set[str] = set()
    ids = sorted(signatures)
    for left_index, left in enumerate(ids):
        if left in assigned:
            continue
        members = [left]
        left_set, left_hash = signatures[left]
        for right in ids[left_index + 1:]:
            if right in assigned:
                continue
            right_set, right_hash = signatures[right]
            union = left_set | right_set
            similarity = 1.0 if left_hash == right_hash else (len(left_set & right_set) / len(union) if union else 1.0)
            if similarity >= threshold:
                members.append(right)
                assigned.add(right)
        if len(members) > 1:
            group_id = hashlib.sha256("|".join(members).encode("utf-8")).hexdigest()[:12]
            grouped[group_id] = members
            assigned.update(members)
    return grouped


def preprocess_events(
    raw: pd.DataFrame,
    family_aliases: Mapping[str, str] | None = None,
    event_aliases: Mapping[str, str] | None = None,
    near_duplicate_threshold: float = 0.95,
) -> tuple[pd.DataFrame, PreprocessingReport]:
    frame = raw.copy(deep=True)
    report = PreprocessingReport(input_rows=len(frame))

    frame["timestamp_utc"] = pd.to_datetime(frame["timestamp_utc"], utc=True, errors="raise")
    frame["collection_date"] = pd.to_datetime(frame["collection_date"], errors="raise").dt.date
    frame["event_type"] = frame["event_type"].map(lambda value: normalise_event_type(value, event_aliases))
    frame["object_id"] = frame["object_id"].map(sanitise_object_id)
    for column in ("file_extension_before", "file_extension_after"):
        if column in frame:
            frame[column] = frame[column].map(
                lambda value: None if value is None or pd.isna(value) or not str(value).strip()
                else (str(value).strip().lower() if str(value).strip().startswith(".") else "." + str(value).strip().lower())
            )

    family_changes: dict[str, str] = {}
    for execution_id, group in frame.groupby("execution_id", sort=False):
        if int(group["label"].iloc[0]) != 1:
            frame.loc[group.index, ["family", "family_uncertain"]] = [None, False]
            continue
        original = group["family"].iloc[0]
        family, uncertain = normalise_family(original, family_aliases)
        frame.loc[group.index, "family"] = family
        frame.loc[group.index, "family_uncertain"] = uncertain or bool(group["family_uncertain"].fillna(False).any())
        if original is not None and not pd.isna(original) and family and _normalise_token(original) != family:
            family_changes[str(original)] = family

    identity_columns = ["execution_id", "relative_time_ms", "process_id", "event_type", "object_id", "operation"]
    before = len(frame)
    frame = frame.drop_duplicates(identity_columns, keep="first").copy()
    report.exact_duplicate_rows = before - len(frame)
    frame = build_process_tree(frame)

    clean, audit = audit_events(frame.drop(columns=["process_depth"]), strict=True)
    depth_map = frame.set_index(identity_columns)["process_depth"]
    clean["process_depth"] = [depth_map.loc[tuple(row)] for row in clean[identity_columns].itertuples(index=False, name=None)]
    clean = clean.sort_values(["execution_id", "relative_time_ms", "event_type"], kind="stable").reset_index(drop=True)

    groups = find_near_duplicate_executions(clean, near_duplicate_threshold)
    report.output_rows = len(clean)
    report.near_duplicate_executions = sum(len(members) - 1 for members in groups.values())
    report.trace_groups = groups
    report.family_alias_changes = family_changes
    report.event_alias_changes = {
        str(key): str(value) for key, value in (event_aliases or DEFAULT_EVENT_ALIASES).items()
        if str(key).upper() != str(value).upper()
    }
    executions = clean.drop_duplicates("execution_id")
    report.uncertain_family_executions = int(((executions["label"] == 1) & executions["family_uncertain"]).sum())
    report.source_datasets = sorted(executions["source_dataset"].astype(str).unique().tolist())
    report.environments = sorted(executions["environment_id"].astype(str).unique().tolist())
    if audit.rejected_rows:
        raise ValueError("Canonical validation rejected preprocessed rows")
    return clean, report


def prepare_dataset(
    source: str | Path,
    output: str | Path,
    report_path: str | Path,
    family_alias_path: str | Path | None = None,
    event_alias_path: str | Path | None = None,
    near_duplicate_threshold: float = 0.95,
) -> PreprocessingReport:
    source_path = Path(source)
    raw = read_event_table(source_path)
    family_aliases = load_alias_map(family_alias_path)
    event_aliases = load_alias_map(event_alias_path)
    clean, report = preprocess_events(raw, family_aliases, event_aliases, near_duplicate_threshold)
    report.input_sha256 = file_sha256(source_path)
    output_path = write_event_table(clean, output)
    report.output_sha256 = file_sha256(output_path)
    report.write_json(report_path)
    return report
