"""Phased training orchestration for the DART-RD research plan."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import json
import pandas as pd

from .experiment import Config, run


@dataclass(frozen=True)
class PhaseJob:
    phase: str
    description: str
    strategy: str
    model: str
    horizons: tuple[int, ...]


PHASE_JOBS: tuple[PhaseJob, ...] = (
    PhaseJob(
        phase="phase_4_random_baseline",
        description="Conventional random grouped split baseline used to expose optimistic evaluation bias.",
        strategy="random",
        model="logistic",
        horizons=(10, 25, 50, 100),
    ),
    PhaseJob(
        phase="phase_4_chronological_baseline",
        description="Train on earlier executions and test on later executions for temporal shift.",
        strategy="chronological",
        model="logistic",
        horizons=(10, 25, 50, 100),
    ),
    PhaseJob(
        phase="phase_4_family_baseline",
        description="Hold out ransomware families from training for unseen-family generalisation.",
        strategy="family",
        model="forest",
        horizons=(10, 25, 50, 100),
    ),
    PhaseJob(
        phase="phase_5_temporal_family_damage",
        description="Combined temporal-family stress test with damage-aware outputs.",
        strategy="temporal_family",
        model="logistic",
        horizons=(10, 25, 50, 100),
    ),
    PhaseJob(
        phase="phase_5_temporal_family_boosting",
        description="Stronger tabular baseline for the combined temporal-family setting.",
        strategy="temporal_family",
        model="boosting",
        horizons=(10, 25, 50, 100),
    ),
)


def run_phases(data: str, output: str, seed: int = 42, threshold: float = 0.5) -> pd.DataFrame:
    """Run the planned safe training/evaluation grid.

    This trains on the provided event table. If the input is synthetic, the outputs are
    software-validation artefacts only and are not scientific ransomware findings.
    """
    out = Path(output)
    out.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []

    for job in PHASE_JOBS:
        job_dir = out / job.phase
        manifest = run(
            Config(
                data=data,
                output=str(job_dir),
                strategy=job.strategy,
                model=job.model,
                horizons=job.horizons,
                seed=seed,
                threshold=threshold,
            )
        )
        row = {
            "phase": job.phase,
            "description": job.description,
            "strategy": job.strategy,
            "model": job.model,
            "output": str(job_dir),
            **manifest["metrics"],
        }
        rows.append(row)

    summary = pd.DataFrame(rows)
    summary.to_csv(out / "phase_summary.csv", index=False)
    (out / "phase_plan.json").write_text(
        json.dumps([job.__dict__ for job in PHASE_JOBS], indent=2),
        encoding="utf-8",
    )
    return summary
