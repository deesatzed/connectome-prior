#!/usr/bin/env python3
"""Freeze outcome-free E1-v2 comparison interpretation before null runs."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path


FORBIDDEN_OUTCOME_KEYS = {"held_out_accuracy", "accuracy", "gain_evaluations"}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def require(path: Path, *, key: str, expected: str, label: str) -> dict:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"{label} not found: {path}")
    value = json.loads(path.read_text())
    if value.get(key) != expected:
        raise PermissionError(f"{label} is not {expected}: {path}")
    return value


def assert_outcome_free(value) -> None:
    if isinstance(value, dict):
        forbidden = FORBIDDEN_OUTCOME_KEYS.intersection(value)
        if forbidden:
            raise ValueError(f"null manifest contains forbidden outcome keys: {sorted(forbidden)}")
        for child in value.values():
            assert_outcome_free(child)
    elif isinstance(value, list):
        for child in value:
            assert_outcome_free(child)


def freeze_analysis_plan(
    protocol_path: Path,
    signal_gate_path: Path,
    null_manifest_path: Path,
    output: Path,
) -> dict:
    """Freeze roles and a directional paired-CI rule without null outcomes."""
    output = Path(output)
    if output.exists():
        raise FileExistsError(f"refusing to overwrite frozen analysis plan: {output}")
    protocol_receipt = require(protocol_path, key="status", expected="FROZEN", label="protocol")
    require(signal_gate_path, key="gate", expected="PASSED", label="real-only signal gate")
    null_manifest = require(null_manifest_path, key="gate", expected="PASSED", label="null manifest")
    assert_outcome_free(null_manifest)
    protocol = protocol_receipt["protocol"]
    paired_seeds = protocol["paired_seeds"]
    topology_seeds = protocol["topology_null_seeds"]
    if null_manifest.get("topology_seeds") != topology_seeds:
        raise PermissionError("null manifest topology seeds do not match frozen protocol")

    payload = {
        "status": "FROZEN",
        "inputs": {
            "protocol": str(protocol_path),
            "protocol_sha256": sha256_file(protocol_path),
            "signal_gate": str(signal_gate_path),
            "signal_gate_sha256": sha256_file(signal_gate_path),
            "null_manifest": str(null_manifest_path),
            "null_manifest_sha256": sha256_file(null_manifest_path),
        },
        "analysis": {
            "paired_seeds": paired_seeds,
            "topology_seeds": topology_seeds,
            "topology_aggregation": "mean_null_accuracy_within_paired_seed",
            "primary_null": "degree",
            "null_roles": {
                "degree": "primary_topology_comparator",
                "cell_sign": "mechanistic_sign_sensitivity",
                "er": "destructive_sensitivity_control",
            },
            "conclusion_rule": {
                "supported": "degree_bootstrap_95_ci_lower_gt_zero",
                "unsupported": "degree_bootstrap_95_ci_upper_lte_zero",
                "otherwise": "INCONCLUSIVE",
                "whole_connectome": "UNTESTED",
            },
            "uncertainty": protocol["uncertainty_method"],
            "endpoint": protocol["primary_endpoint"],
        },
        "code_revision": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2) + "\n")
    return payload


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", required=True, type=Path)
    parser.add_argument("--signal-gate", required=True, type=Path)
    parser.add_argument("--null-manifest", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    freeze_analysis_plan(args.protocol, args.signal_gate, args.null_manifest, args.output)
    print(f"E1_V2_ANALYSIS_PLAN=FROZEN output={args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
