#!/usr/bin/env python3
"""Hash-preserve E1-v2 v5 receipts invalidated by role-local event indexing."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def evidence_paths(results_dir: Path) -> list[Path]:
    results_dir = Path(results_dir)
    patterns = (
        "e1_v2_degree_topology*_seed*.json",
        "e1_v2_cell_sign_topology*_seed*.json",
        "e1_v2_er_topology*_seed*.json",
        "e1_v2_signal_seed*.json",
    )
    return sorted({path for pattern in patterns for path in results_dir.glob(pattern)})


def write_invalidation(*, results_dir: Path, output: Path) -> dict:
    """Freeze hashes for every v5 outcome/resource receipt without mutation."""
    output = Path(output)
    if output.exists():
        raise FileExistsError(f"refusing to overwrite invalidation receipt: {output}")
    artifacts = evidence_paths(results_dir)
    if not artifacts:
        raise FileNotFoundError("no E1-v2 v5 outcome receipts found to invalidate")
    payload = {
        "status": "METHOD_INVALID",
        "immutable": True,
        "reason": "role_local_event_seed_indices",
        "detail": (
            "v5 enumerated each split subset from zero instead of using the "
            "frozen original dataset index in its Poisson event seed schedule"
        ),
        "replacement_protocol": "e1_v2_protocol_v6.json",
        "superseded_artifacts": [
            {"path": path.name, "sha256": sha256_file(path)} for path in artifacts
        ],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2) + "\n")
    return payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    receipt = write_invalidation(results_dir=args.results_dir, output=args.output)
    print(f"E1_V2_SCHEDULE_INVALIDATION={receipt['status']} artifacts={len(receipt['superseded_artifacts'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
