"""Command-line interface."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .data import audit_events, generate_synthetic, read_event_table, write_event_table
from .experiment import Config, run
from .foundation import configure_logging, load_config, safe_output_path, set_global_seed, write_run_metadata
from .phases import run_phases
from .preprocessing import prepare_dataset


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
    generate.add_argument("--audit-output", default=None)
    generate.add_argument("--seed", type=int, default=42)
    generate.add_argument("--benign", type=int, default=80)
    generate.add_argument("--ransomware", type=int, default=100)
    generate.add_argument("--events", type=int, default=100)

    audit = sub.add_parser("audit-data", help="Validate an event table and write an audit report")
    audit.add_argument("--data", required=True)
    audit.add_argument("--output", required=True)
    audit.add_argument("--clean-output", default=None)
    audit.add_argument("--strict", action="store_true")

    prepare = sub.add_parser("prepare-data", help="Preprocess data without modifying the raw source")
    prepare.add_argument("--data", required=True)
    prepare.add_argument("--output", required=True)
    prepare.add_argument("--report", required=True)
    prepare.add_argument("--family-aliases", default=None)
    prepare.add_argument("--event-aliases", default=None)
    prepare.add_argument("--near-duplicate-threshold", type=float, default=0.95)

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
        set_global_seed(args.seed)
        frame = generate_synthetic(args.benign, args.ransomware, args.seed, args.events)
        output = write_event_table(frame, args.output)
        _, report = audit_events(frame)
        audit_output = Path(args.audit_output) if args.audit_output else output.with_suffix(output.suffix + ".audit.json")
        report.write_json(audit_output)
        print(json.dumps({"data": str(output), "audit": str(audit_output), **report.to_dict()}, sort_keys=True))
        return

    if args.cmd == "audit-data":
        clean, report = audit_events(read_event_table(args.data), strict=args.strict)
        report.write_json(args.output)
        if args.clean_output:
            write_event_table(clean, args.clean_output)
        print(json.dumps(report.to_dict(), sort_keys=True))
        return

    if args.cmd == "prepare-data":
        report = prepare_dataset(
            source=args.data,
            output=args.output,
            report_path=args.report,
            family_alias_path=args.family_aliases,
            event_alias_path=args.event_aliases,
            near_duplicate_threshold=args.near_duplicate_threshold,
        )
        print(json.dumps(report.to_dict(), sort_keys=True))
        return

    if args.cmd == "run":
        result = run(Config(data=args.data, output=args.output, strategy=args.strategy, model=args.model, seed=args.seed, threshold=args.threshold))
        print(result["metrics"])
        return

    summary = run_phases(data=args.data, output=args.output, seed=args.seed, threshold=args.threshold)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
