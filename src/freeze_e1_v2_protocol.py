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
    "graph_hashes", "dataset", "retained_input_coverage", "stimulus_adapter", "gain_parameterization",
    "optimizer", "optimizer_budget", "splits", "paired_seeds", "topology_null_seeds",
    "baselines", "readout", "primary_endpoint", "uncertainty_method", "abort_rules", "resource_ladder",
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


if __name__ == "__main__":
    import argparse
    from attest_graph_units import attested_unit, sha256_file
    from e1_v2_protocol_builder import build_protocol
    from hex_core import load_core
    from substrate import GRAPHS_DIR, RESULTS_DIR, UPSTREAM_GRAPH

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=RESULTS_DIR / "e1_v2_protocol.json")
    args = parser.parse_args()
    core_path = GRAPHS_DIR / "hex_core_v1.npz"
    attestation = json.loads((RESULTS_DIR / "graph_weight_units_v1.json").read_text())
    core = load_core(core_path, attested_weight_unit=attested_unit(core_path, attestation))
    protocol = build_protocol(core, graph_hashes={"upstream_real": sha256_file(UPSTREAM_GRAPH), "bounded_core": sha256_file(core_path)})
    frozen = freeze_protocol(output=args.output, parity_receipt=RESULTS_DIR / "lif_engine_parity_v1.json", memory_ladder_receipt=RESULTS_DIR / "lif_memory_ladder_v1.json", protocol=protocol)
    print(f"E1_V2_PROTOCOL={frozen['status']}")
