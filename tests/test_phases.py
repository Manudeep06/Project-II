from pathlib import Path

from dartrd.data import generate_synthetic
from dartrd.phases import PHASE_JOBS, run_phases


def test_phase_jobs_cover_core_strategies() -> None:
    strategies = {job.strategy for job in PHASE_JOBS}
    assert {"random", "chronological", "family", "temporal_family"}.issubset(strategies)


def test_run_phases_writes_summary(tmp_path: Path) -> None:
    data = tmp_path / "events.csv"
    out = tmp_path / "phased"
    generate_synthetic(50, 80, events=35).to_csv(data, index=False)

    summary = run_phases(str(data), str(out))

    assert len(summary) == len(PHASE_JOBS)
    assert (out / "phase_summary.csv").exists()
    assert (out / "phase_plan.json").exists()
