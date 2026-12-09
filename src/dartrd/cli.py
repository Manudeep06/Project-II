"""Command-line interface."""
from __future__ import annotations

import argparse
from pathlib import Path

from .data import generate_synthetic
from .experiment import Config, run
from .phases import run_phases


def main() -> None:
    p = argparse.ArgumentParser(prog="dartrd")
    sub = p.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("generate", help="Generate harmless synthetic event-table data")
    g.add_argument("--output", default="data/synthetic/events.csv")
    g.add_argument("--seed", type=int, default=42)
    g.add_argument("--benign", type=int, default=80)
    g.add_argument("--ransomware", type=int, default=100)
    g.add_argument("--events", type=int, default=100)

    e = sub.add_parser("run", help="Train and evaluate one model/split experiment")
    e.add_argument("--data", required=True)
    e.add_argument("--output", default="experiments/latest")
    e.add_argument("--strategy", choices=["random", "chronological", "family", "temporal_family"], default="temporal_family")
    e.add_argument("--model", choices=["logistic", "forest", "boosting"], default="logistic")
    e.add_argument("--seed", type=int, default=42)
    e.add_argument("--threshold", type=float, default=0.5)

    ph = sub.add_parser("run-phases", help="Run the planned phased training grid")
    ph.add_argument("--data", required=True)
    ph.add_argument("--output", default="experiments/phased")
    ph.add_argument("--seed", type=int, default=42)
    ph.add_argument("--threshold", type=float, default=0.5)

    a = p.parse_args()

    if a.cmd == "generate":
        out = Path(a.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        generate_synthetic(
            n_benign=a.benign,
            n_ransomware=a.ransomware,
            seed=a.seed,
            events=a.events,
        ).to_csv(out, index=False)
        print(out)
    elif a.cmd == "run":
        print(
            run(
                Config(
                    data=a.data,
                    output=a.output,
                    strategy=a.strategy,
                    model=a.model,
                    seed=a.seed,
                    threshold=a.threshold,
                )
            )["metrics"]
        )
    else:
        summary = run_phases(data=a.data, output=a.output, seed=a.seed, threshold=a.threshold)
        print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
