"""Local Phase 1 completion check."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from dartrd.foundation import load_config, safe_output_path, set_global_seed, write_run_metadata


def main() -> None:
    config = load_config("configs/foundation.yaml")
    with tempfile.TemporaryDirectory() as directory:
        output = safe_output_path(directory, config.output_root)
        output.mkdir(parents=True, exist_ok=True)
        record = set_global_seed(config.seed, config.deterministic)
        metadata = write_run_metadata(output / "run-metadata.json", config, record)
        parsed = json.loads(metadata.read_text(encoding="utf-8"))
        assert parsed["config"]["seed"] == 42
    print("Phase 1 foundation check passed")


if __name__ == "__main__":
    main()
