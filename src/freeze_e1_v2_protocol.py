#!/usr/bin/env python3
"""Fail-closed freezer for the E1-v2 protocol receipt."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path


def _load_passed(path: Path, *, field: str, value: str, label: str) -> dict:
    path = Path(path)
    if not path.exists():
        raise PermissionError(f"{label} receipt is missing: {path}")
    receipt = json.loads(path.read_text())
    if receipt.get(field) != value:
        raise PermissionError(f"{label} receipt is not {value}: {path}")
    return receipt


REQUIRED_PROTOCOL_FIELDS = (
    "graph_hashes", "retained_input_coverage", "stimulus_adapter", "gain_parameterization",
    "optimizer", "optimizer_budget", "splits", "paired_seeds", "topology_null_seeds",
    "baselines", "primary_endpoint", "uncertainty_method", "abort_rules", "resource_ladder",
)


def freeze_protocol(*, output: Path, parity_receipt: Path, memory_ladder_receipt: Path, protocol: dict | None = None) -> dict:
    """Refuse protocol creation until exact immutable predecessor gates pass."""
    output = Path(output)
    if output.exists():
        raise FileExistsError(f"refusing to overwrite frozen protocol: {output}")
    parity = _load_passed(parity_receipt, field="gate", value="PASSED", label="engine parity")
    ladder = _load_passed(memory_ladder_receipt, field="gate", value="PASSED", label="memory ladder")
    protocol = protocol or {}
    missing = [field for field in REQUIRED_PROTOCOL_FIELDS if field not in protocol]
    if missing:
        raise ValueError("protocol is missing required fields: " + ", ".join(missing))
    payload = {
        "status": "FROZEN",
        "predecessors": {
            "engine_parity_sha256": hashlib.sha256(Path(parity_receipt).read_bytes()).hexdigest(),
            "memory_ladder_sha256": hashlib.sha256(Path(memory_ladder_receipt).read_bytes()).hexdigest(),
        },
        "engine_parity": parity,
        "memory_ladder": ladder,
        "protocol": protocol,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2) + "\n")
    return payload
