#!/usr/bin/env python3
"""Run one frozen E1-v2 null graph/topology/paired-seed work unit."""
from __future__ import annotations

import argparse
import json
import subprocess
import time
from dataclasses import asdict
from pathlib import Path

import numpy as np

from attest_graph_units import sha256_file
from dynamics import AlphaLIFParams, SIGNED_MV
from e1_v2_signal import execute_frozen_signal
from hex_core import load_core
from lif_sparse import SparseAlphaLIF
from resource_preflight import preflight_lif
from retina import Retina
from substrate import RESULTS_DIR
from tasks import TASKS, dataset


NULLS = ("degree", "cell_sign", "er")
DEFAULT_PROTOCOL = RESULTS_DIR / "e1_v2_protocol_v6.json"
DEFAULT_SIGNAL_GATE = RESULTS_DIR / "e1_v2_signal_gate_v6.json"
DEFAULT_NULL_MANIFEST = RESULTS_DIR / "e1_v2_null_manifest.json"
DEFAULT_ANALYSIS_PLAN = RESULTS_DIR / "e1_v2_analysis_plan_v2.json"
EVIDENCE_VERSION = "v6"


def result_path(name: str, topology_seed: int, paired_seed: int, results_dir: Path = RESULTS_DIR) -> Path:
    if name not in NULLS:
        raise ValueError(f"unknown E1-v2 null: {name}")
    return Path(results_dir) / f"e1_v2_{EVIDENCE_VERSION}_{name}_topology{topology_seed}_seed{paired_seed}.json"


def require(path: Path, *, key: str, expected: str, label: str) -> dict:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"{label} not found: {path}")
    payload = json.loads(path.read_text())
    if payload.get(key) != expected:
        raise PermissionError(f"{label} is not {expected}: {path}")
    return payload


def manifest_artifact(manifest: dict, name: str, topology_seed: int) -> tuple[str, str]:
    try:
        entry = manifest["nulls"][name][str(topology_seed)]
    except KeyError as exc:
        raise ValueError(f"null manifest lacks {name} topology seed {topology_seed}") from exc
    artifact, artifact_hash = entry.get("artifact"), entry.get("artifact_sha256")
    if not isinstance(artifact, str) or not isinstance(artifact_hash, str):
        raise ValueError(f"null manifest has incomplete {name} topology seed {topology_seed}")
    return artifact, artifact_hash


def _require_analysis_bindings(
    plan: dict,
    *,
    protocol: Path,
    signal_gate: Path,
    null_manifest: Path,
) -> None:
    inputs = plan.get("inputs", {})
    expected = {
        "protocol_sha256": sha256_file(protocol),
        "signal_gate_sha256": sha256_file(signal_gate),
        "null_manifest_sha256": sha256_file(null_manifest),
    }
    if any(inputs.get(key) != value for key, value in expected.items()):
        raise PermissionError("frozen analysis plan does not bind the supplied predecessor receipts")


def run_null_unit(
    name: str,
    topology_seed: int,
    paired_seed: int,
    *,
    protocol: Path = DEFAULT_PROTOCOL,
    signal_gate: Path = DEFAULT_SIGNAL_GATE,
    null_manifest: Path = DEFAULT_NULL_MANIFEST,
    analysis_plan: Path = DEFAULT_ANALYSIS_PLAN,
    output: Path | None = None,
) -> dict:
    """Load exactly one manifest-bound null graph after every receipt gate."""
    output = Path(output) if output is not None else result_path(name, topology_seed, paired_seed)
    if output.exists():
        raise FileExistsError(f"refusing to overwrite E1-v2 null receipt: {output}")
    if name not in NULLS:
        raise ValueError(f"unknown E1-v2 null: {name}")
    require(signal_gate, key="gate", expected="PASSED", label="real-only signal gate")
    manifest = require(null_manifest, key="gate", expected="PASSED", label="null manifest")
    plan = require(analysis_plan, key="status", expected="FROZEN", label="analysis plan")
    protocol_receipt = require(protocol, key="status", expected="FROZEN", label="protocol")
    _require_analysis_bindings(
        plan, protocol=protocol, signal_gate=signal_gate, null_manifest=null_manifest
    )
    settings = protocol_receipt["protocol"]
    if paired_seed not in settings["paired_seeds"]:
        raise ValueError(f"paired seed {paired_seed} is not frozen")
    if topology_seed not in settings["topology_null_seeds"]:
        raise ValueError(f"topology seed {topology_seed} is not frozen")
    if plan["analysis"]["null_roles"].get(name) is None:
        raise PermissionError(f"analysis plan has no declared role for {name}")
    artifact, expected_hash = manifest_artifact(manifest, name, topology_seed)
    artifact_path = Path(artifact)
    observed_hash = sha256_file(artifact_path)
    if observed_hash != expected_hash:
        raise ValueError(f"{name} topology {topology_seed} artifact hash mismatch")
    graph = load_core(artifact_path)
    if graph.weight_unit != SIGNED_MV:
        raise PermissionError(f"null graph has invalid weight unit: {graph.weight_unit}")
    stimulus = settings["stimulus_adapter"]
    preflight = preflight_lif(
        nodes=graph.n,
        edges=int(graph.csr.nnz),
        steps=int(round(float(stimulus["duration_ms"]) / float(stimulus["dt_ms"]))),
    )
    images, labels = dataset(
        settings["dataset"]["task"], int(settings["dataset"]["samples"]),
        seed=int(settings["dataset"]["seed"]),
    )
    readout = np.flatnonzero(np.asarray(graph.superclass) == settings["readout"]["population"])
    if not len(readout):
        raise ValueError("frozen readout population is absent from null graph")
    started = time.monotonic()
    execution = execute_frozen_signal(
        graph, Retina(graph), SparseAlphaLIF(graph), images, labels,
        readout=readout, paired_seed=paired_seed, protocol=settings,
        n_classes=TASKS[settings["dataset"]["task"]]["n_classes"],
    )
    receipt = {
        "run_status": "COMPLETE",
        "graph": name,
        "null_role": plan["analysis"]["null_roles"][name],
        "topology_seed": topology_seed,
        "seed": paired_seed,
        "graphs_loaded_in_process": 1,
        "graph_artifact": str(artifact_path),
        "graph_sha256": observed_hash,
        "weight_unit": graph.weight_unit,
        "engine_id": SparseAlphaLIF.engine_id,
        "dynamics": asdict(AlphaLIFParams()),
        "stimulus_id": stimulus["id"],
        "protocol_sha256": sha256_file(protocol),
        "analysis_plan_sha256": sha256_file(analysis_plan),
        "preflight": preflight,
        "readout_neurons": int(len(readout)),
        "elapsed_seconds": round(time.monotonic() - started, 3),
        "code_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        **execution,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(receipt, indent=2) + "\n")
    return receipt


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--null", choices=NULLS, required=True)
    parser.add_argument("--topology-seed", type=int, required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    receipt = run_null_unit(args.null, args.topology_seed, args.seed, output=args.output)
    print(
        f"E1_V2_NULL=COMPLETE null={args.null} topology={args.topology_seed} "
        f"seed={args.seed} accuracy={receipt['held_out_accuracy']:.4f}", flush=True
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
