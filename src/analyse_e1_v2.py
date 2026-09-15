#!/usr/bin/env python3
"""Receipt-only aggregation for the frozen corrected E1-v2 evidence."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from e1_statistics import paired_summary


NULLS = ("degree", "cell_sign", "er")
ENGINE = "sparse_alpha_lif_v1"
UNIT = "signed_mV"


def _load(path: Path) -> dict:
    try:
        return json.loads(path.read_text())
    except FileNotFoundError:
        raise
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"malformed receipt: {path}") from exc


def _hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _resource(path: Path, input_hashes: dict, peaks: dict) -> dict:
    data = _load(path)
    _require(data.get("status") == "COMPLETE" and data.get("exit_code") == 0,
             f"failed resource receipt: {path}")
    _require(data.get("threads") == 2 and data.get("memory_limit_mib") == 8192,
             f"unsafe resource configuration: {path}")
    peak = data.get("peak_rss_mib")
    _require(isinstance(peak, (int, float)) and 0 <= peak < 8192,
             f"unsafe resource peak: {path}")
    _require(isinstance(data.get("elapsed_seconds"), (int, float))
             and data["elapsed_seconds"] >= 0,
             f"missing resource elapsed time: {path}")
    input_hashes[path.name] = _hash(path)
    peaks[path.stem.removesuffix("_resource")] = peak
    return data


def _preflight(receipt: dict, path: Path) -> None:
    preflight = receipt.get("preflight", {})
    _require(preflight.get("status") == "PASSED"
             and preflight.get("soft_limit_mib") == 6144
             and isinstance(preflight.get("estimated_peak_mib"), (int, float))
             and preflight["estimated_peak_mib"] < 6144,
             f"unsafe preflight: {path}")


def _scientific_provenance(receipt: dict, path: Path) -> None:
    _require(isinstance(receipt.get("stimulus_id"), str) and receipt["stimulus_id"],
             f"missing stimulus identity: {path}")
    _require(isinstance(receipt.get("dynamics"), dict) and receipt["dynamics"],
             f"missing dynamics: {path}")
    _require(isinstance(receipt.get("code_revision"), str) and receipt["code_revision"],
             f"missing code revision: {path}")
    _require(isinstance(receipt.get("elapsed_seconds"), (int, float))
             and receipt["elapsed_seconds"] >= 0,
             f"missing scientific elapsed time: {path}")


def _frozen_inputs(plan: dict, results: Path, input_hashes: dict) -> tuple[dict, str, str]:
    _require(plan.get("status") == "FROZEN", "analysis plan is not frozen")
    inputs = plan.get("inputs", {})
    names = {
        "protocol_sha256": "e1_v2_protocol_v6.json",
        "signal_gate_sha256": "e1_v2_signal_gate_v6.json",
        "null_manifest_sha256": "e1_v2_null_manifest.json",
    }
    loaded = {}
    for key, name in names.items():
        path = results / name
        data = _load(path)
        digest = _hash(path)
        _require(inputs.get(key) == digest, f"frozen input hash mismatch: {path}")
        input_hashes[name] = digest
        loaded[key] = data
    _require(loaded["protocol_sha256"].get("status") == "FROZEN", "protocol is not frozen")
    _require(loaded["signal_gate_sha256"].get("gate") == "PASSED", "signal gate failed")
    _require(loaded["null_manifest_sha256"].get("gate") == "PASSED", "null manifest failed")
    return loaded["null_manifest_sha256"], inputs["protocol_sha256"], _hash(results / "e1_v2_analysis_plan_v2.json")


def _validate_null(receipt: dict, path: Path, name: str, topology: int, seed: int,
                   expected_graph_hash: str, protocol_hash: str, plan_hash: str,
                   role: str) -> float:
    _require(receipt.get("run_status") == "COMPLETE", f"incomplete unit: {path}")
    _require(receipt.get("graph") == name and receipt.get("null_role") == role,
             f"wrong null role: {path}")
    _require(receipt.get("topology_seed") == topology and receipt.get("seed") == seed,
             f"wrong pairing: {path}")
    _require(receipt.get("graphs_loaded_in_process") == 1,
             f"invalid graph-load count: {path}")
    _require(receipt.get("graph_sha256") == expected_graph_hash,
             f"manifest graph hash mismatch: {path}")
    _require(receipt.get("weight_unit") == UNIT and receipt.get("engine_id") == ENGINE,
             f"wrong engine or weight unit: {path}")
    _require(receipt.get("protocol_sha256") == protocol_hash
             and receipt.get("analysis_plan_sha256") == plan_hash,
             f"wrong frozen input hash: {path}")
    _require(receipt.get("test_samples") == 96, f"wrong endpoint: {path}")
    _preflight(receipt, path)
    _scientific_provenance(receipt, path)
    score = receipt.get("held_out_accuracy")
    _require(isinstance(score, (int, float)) and 0 <= score <= 1,
             f"invalid accuracy: {path}")
    return float(score)


def _validate_real(receipt: dict, path: Path, seed: int) -> float:
    _require(receipt.get("run_status") == "COMPLETE" and receipt.get("graph") == "real"
             and receipt.get("seed") == seed, f"invalid real receipt: {path}")
    _require(str(receipt.get("protocol_path", "")).endswith("e1_v2_protocol_v6.json"),
             f"v5 or incorrect real protocol path: {path}")
    _require(receipt.get("weight_unit") == UNIT and receipt.get("engine_id") == ENGINE
             and receipt.get("test_samples") == 96, f"wrong real method: {path}")
    _preflight(receipt, path)
    _scientific_provenance(receipt, path)
    score = receipt.get("held_out_accuracy")
    _require(isinstance(score, (int, float)) and 0 <= score <= 1,
             f"invalid real accuracy: {path}")
    return float(score)


def aggregate(plan_path: Path, results_dir: Path, output: Path) -> dict:
    """Validate the complete evidence chain and write a new immutable summary."""
    output, results = Path(output), Path(results_dir)
    if output.exists():
        raise FileExistsError(f"refusing to overwrite summary: {output}")
    plan_path = Path(plan_path)
    plan = _load(plan_path)
    analysis = plan.get("analysis", {})
    _require(analysis.get("topology_aggregation") == "mean_null_accuracy_within_paired_seed",
             "unexpected topology aggregation")
    _require(analysis.get("primary_null") == "degree", "unexpected primary null")
    _require(analysis.get("paired_seeds") == list(range(5))
             and analysis.get("topology_seeds") == [0, 1], "unexpected frozen pairing")
    _require(analysis.get("uncertainty") == {"method": "paired bootstrap", "draws": 10000,
                                             "seed": 20260912, "no_iqr_equivalence_rule": True}
             or (analysis.get("uncertainty", {}).get("draws") == 10000
                 and analysis["uncertainty"].get("seed") == 20260912),
             "unexpected uncertainty rule")
    input_hashes = {plan_path.name: _hash(plan_path)}
    manifest, protocol_hash, plan_hash = _frozen_inputs(plan, results, input_hashes)
    _require(plan_hash == _hash(plan_path), "analysis plan path/hash mismatch")
    resource_peaks: dict[str, dict[str, float] | float] = {name: {} for name in NULLS}
    rows = {name: {seed: [] for seed in analysis["paired_seeds"]} for name in NULLS}
    for name in NULLS:
        role = analysis["null_roles"].get(name)
        _require(isinstance(role, str), f"missing null role: {name}")
        for topology in analysis["topology_seeds"]:
            expected = manifest.get("nulls", {}).get(name, {}).get(str(topology), {}).get("artifact_sha256")
            _require(isinstance(expected, str), f"missing manifest graph: {name}/{topology}")
            for seed in analysis["paired_seeds"]:
                stem = f"e1_v2_v6_{name}_topology{topology}_seed{seed}"
                path = results / f"{stem}.json"
                receipt = _load(path)
                rows[name][seed].append(_validate_null(receipt, path, name, topology, seed,
                                                       expected, protocol_hash, plan_hash, role))
                input_hashes[path.name] = _hash(path)
                resource = results / f"{stem}_resource.json"
                peak_book = resource_peaks[name]
                assert isinstance(peak_book, dict)
                _resource(resource, input_hashes, peak_book)
    real = []
    real_peaks: dict[str, float] = {}
    for seed in analysis["paired_seeds"]:
        stem = f"e1_v2_signal_v6_seed{seed}"
        path = results / f"{stem}.json"
        real.append(_validate_real(_load(path), path, seed))
        input_hashes[path.name] = _hash(path)
        _resource(results / f"{stem}_resource.json", input_hashes, real_peaks)
    resource_peaks["real"] = real_peaks
    summaries = {}
    topology_accuracy = {}
    for name in NULLS:
        topology_accuracy[name] = {str(seed): rows[name][seed] for seed in analysis["paired_seeds"]}
        null = np.array([np.mean(rows[name][seed]) for seed in analysis["paired_seeds"]])
        summaries[name] = paired_summary(
            real=np.array(real), null=null, baseline=.25,
            test_samples=analysis["endpoint"]["test_samples"],
            bootstrap_seed=analysis["uncertainty"]["seed"],
            bootstrap_draws=analysis["uncertainty"]["draws"],
        )
    ci = summaries["degree"]["bootstrap_95_ci"]
    conclusion = ("SUPPORTED_IN_BOUNDED_CORE" if ci[0] > 0 else
                  "UNSUPPORTED_IN_BOUNDED_CORE" if ci[1] <= 0 else "INCONCLUSIVE")
    payload = {
        "format": "e1_v2_summary_v2", "run_status": "COMPLETE",
        "whole_connectome": "UNTESTED", "conclusion": conclusion,
        "frozen_analysis": {"topology_aggregation": analysis["topology_aggregation"],
                            "primary_null": "degree", "bootstrap_draws": 10000,
                            "bootstrap_seed": 20260912},
        "input_hashes": input_hashes, "missing_or_failed_units": [],
        "real_accuracy": real, "topology_accuracy": topology_accuracy,
        "resource_peaks_mib": resource_peaks, "summaries": summaries,
    }
    output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    return payload
