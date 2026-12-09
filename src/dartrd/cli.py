"""Command-line interface."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .data import generate_synthetic
from .experiment import Config, run
from .foundation import configure_logging, load_config, safe_output_path, set_global_seed, write_run_metadata
from .phases import run_phases


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="dartrd", description="Safe offline DART-RD research toolkit")
    parser.add_argument("--version", action="version", version="%(prog)s 0.2.0")
    sub = parser.add_subparsers(dest="cmd", required=True)

    check = sub.add_parser("check-config", help="Validate Phase 1 configuration")
    check.add_argument("--config", default="configs/foundation.yaml")

    initialise = sub.add_parser("init-run", help="Initialise a deterministic run directory")
    initialise.add_argument("--config", default="configs/foundation.yaml")
    initialise.add_argument("--root", default=".")

    generate = sub.add_parser("generate", help="Generate harmless synthetic event-table data")
    generate.add_argument("--output", default="data/synthetic/events.csv")
    generate.add_argument("--seed", type=int, default=42)
    generate.add_argument("--benign", type=int, default=80)
    generate.add_argument("--ransomware", type=int, default=100)
    generate.add_argument("--events", type=int, default=100)

    experiment = sub.add_parser("run", help="Train and evaluate one model/split experiment")
    experiment.add_argument("--data", required=True)
    experiment.add_argument("--output", default="experiments/latest")
    experiment.add_argument("--strategy", choices=["random", "chronological", "family", "temporal_family"], default="temporal_family")
    experiment.add_argument("--model", choices=["logistic", "forest", "boosting"], default="logistic")
    experiment.add_argument("--seed", type=int, default=42)
    experiment.add_argument("--threshold", type=float, default=0.5)

    phases = sub.add_parser("run-phases", help="Run the planned phased training grid")
    phases.add_argument("--data", required=True)
    phases.add_argument("--output", default="experiments/phased")
    phases.add_argument("--seed", type=int, default=42)
    phases.add_argument("--threshold", type=float, default=0.5)
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)

    if args.cmd == "check-config":
        config = load_config(args.config)
        print(json.dumps(config.to_dict(), indent=2, sort_keys=True))
        return

    if args.cmd == "init-run":
        config = load_config(args.config)
        output = safe_output_path(args.root, config.output_root)
        output.mkdir(parents=True, exist_ok=True)
        logger = configure_logging(config.log_level, output / "logs" / "foundation.log")
        seeds = set_global_seed(config.seed, config.deterministic)
        metadata = write_run_metadata(output / "run-metadata.json", config, seeds)
        logger.info("Initialised deterministic run metadata at %s", metadata)
        print(metadata)
        return

    if args.cmd == "generate":
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        set_global_seed(args.seed)
        generate_synthetic(n_benign=args.benign, n_ransomware=args.ransomware, seed=args.seed, events=args.events).to_csv(output, index=False)
        print(output)
        return

    if args.cmd == "run":
        print(run(Config(data=args.data, output=args.output, strategy=args.strategy, model=args.model, seed=args.seed, threshold=args.threshold))["metrics"])
        return

    summary = run_phases(data=args.data, output=args.output, seed=args.seed, threshold=args.threshold)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
