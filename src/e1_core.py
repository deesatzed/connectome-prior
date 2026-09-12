#!/usr/bin/env python3
"""Serial, receipt-gated E1 comparison on the frozen hex-column core."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np

from e1 import RIDGE_ALPHA, ridge_fit, ridge_predict
from e1_core_sanity import sanity_scope, sha256_file
from hex_core import load_core
from lif import LIF, Params
from retina import Retina
from substrate import GRAPHS_DIR, RESULTS_DIR
from tasks import TASKS, dataset


GRAPH_ORDER = ("real", "degree", "signshuf", "er")
TRAIN_SIZES = (4, 8, 12, 16, 24)
FULL_SEEDS = (0, 1, 2, 3, 4)
TASK = "orientation"
N_SAMPLES = 40
N_TRAIN = 24
STEPS = 150
BURN_IN = 30
W_SYN = 0.275
SIGNAL_GATE = RESULTS_DIR / "e1_core_signal_gate.json"
PHASE0_GATE = RESULTS_DIR / "phase0_v2_manifest.json"


def graph_path(name: str, graphs_dir: Path = GRAPHS_DIR) -> Path:
    if name not in GRAPH_ORDER:
        raise ValueError(f"unknown comparison graph: {name}")
    filename = "hex_core_v1.npz" if name == "real" else f"hex_core_{name}_v1.npz"
    return Path(graphs_dir) / filename


def result_path(name: str, seed: int, results_dir: Path = RESULTS_DIR) -> Path:
    if name not in GRAPH_ORDER:
        raise ValueError(f"unknown comparison graph: {name}")
    return Path(results_dir) / f"e1_core_{TASK}_{name}_seed{seed}.json"


def resource_path(name: str, seed: int, results_dir: Path = RESULTS_DIR) -> Path:
    if name not in GRAPH_ORDER:
        raise ValueError(f"unknown comparison graph: {name}")
    return Path(results_dir) / f"e1_core_{TASK}_{name}_seed{seed}_resource.json"


def require_comparison_gates(
    signal_gate: Path = SIGNAL_GATE,
    phase0_gate: Path = PHASE0_GATE,
) -> tuple[dict, dict]:
    receipts = []
    for label, path in (("signal", Path(signal_gate)), ("phase0_v2", Path(phase0_gate))):
        if not path.exists():
            raise FileNotFoundError(f"{label} gate receipt not found: {path}")
        receipt = json.loads(path.read_text())
        if receipt.get("gate") != "PASSED":
            raise PermissionError(f"{label} gate is not PASSED: {path}")
        receipts.append(receipt)
    if receipts[0].get("graph_sha256") != receipts[1].get("core", {}).get("sha256"):
        raise PermissionError("signal and phase0_v2 gates refer to different core artifacts")
    return receipts[0], receipts[1]


def require_predecessors(
    name: str,
    seed: int,
    results_dir: Path = RESULTS_DIR,
) -> None:
    if name not in GRAPH_ORDER:
        raise ValueError(f"unknown comparison graph: {name}")
    for predecessor in GRAPH_ORDER[: GRAPH_ORDER.index(name)]:
        result = result_path(predecessor, seed, results_dir)
        resource = resource_path(predecessor, seed, results_dir)
        if not result.exists() or not resource.exists():
            raise PermissionError(
                f"{name} seed {seed} is locked until {predecessor} completes"
            )
        result_data = json.loads(result.read_text())
        resource_data = json.loads(resource.read_text())
        if (
            result_data.get("run_status") != "COMPLETE"
            or resource_data.get("status") != "COMPLETE"
            or resource_data.get("exit_code") != 0
        ):
            raise PermissionError(
                f"{name} seed {seed} is locked because {predecessor} did not pass"
            )


def expected_graph_hash(name: str, phase0: dict) -> str:
    if name == "real":
        return phase0["core"]["sha256"]
    return phase0["nulls"][name]["artifact_sha256"]


def learning_curve(features: np.ndarray, labels: np.ndarray) -> dict[str, float]:
    test = features[N_TRAIN:]
    answers = {}
    n_classes = TASKS[TASK]["n_classes"]
    for count in TRAIN_SIZES:
        train = features[:count]
        mean = train.mean(axis=0)
        scale = train.std(axis=0) + 1e-6
        normalized_train = (train - mean) / scale
        normalized_test = (test - mean) / scale
        weights = ridge_fit(
            normalized_train,
            labels[:count],
            n_classes,
            alpha=RIDGE_ALPHA,
        )
        predicted = ridge_predict(weights, normalized_test)
        answers[str(count)] = round(
            float((predicted == labels[N_TRAIN:]).mean()), 4
        )
    return answers


def run_one(
    name: str,
    seed: int,
    *,
    signal_gate: Path = SIGNAL_GATE,
    phase0_gate: Path = PHASE0_GATE,
    graphs_dir: Path = GRAPHS_DIR,
    results_dir: Path = RESULTS_DIR,
) -> dict:
    """Run one graph and one seed; no sibling graph is loaded in this process."""
    _, phase0 = require_comparison_gates(signal_gate, phase0_gate)
    if name not in GRAPH_ORDER:
        raise ValueError(f"unknown comparison graph: {name}")
    require_predecessors(name, seed, results_dir)

    output = result_path(name, seed, results_dir)
    if output.exists():
        raise FileExistsError(f"refusing to overwrite comparison receipt: {output}")
    artifact = graph_path(name, graphs_dir)
    observed_hash = sha256_file(artifact)
    expected_hash = expected_graph_hash(name, phase0)
    if observed_hash != expected_hash:
        raise ValueError(
            f"{name} graph hash mismatch: got {observed_hash}, expected {expected_hash}"
        )

    graph = load_core(artifact)
    source, readout = sanity_scope(graph)
    retina = Retina(graph)
    retina_source = np.sort(np.concatenate([retina.on_idx, retina.off_idx]))
    if not np.array_equal(source, retina_source):
        raise ValueError(f"{name} L1/L2 scope is not fully coordinate-bearing")

    images, labels = dataset(TASK, N_SAMPLES, seed=seed)
    simulator = LIF(graph, Params(w_syn=W_SYN))
    started = time.monotonic()
    features = np.stack(
        [
            simulator.population_rates(
                retina.drive(image),
                STEPS,
                readout,
                seed=seed * 1000 + index,
                burn_in=BURN_IN,
            )
            for index, image in enumerate(images)
        ]
    )
    elapsed = time.monotonic() - started
    curve = learning_curve(features, labels)
    receipt = {
        "run_status": "COMPLETE",
        "comparison_scope": "hex_core_v1",
        "graph": name,
        "graph_sha256": observed_hash,
        "seed": seed,
        "task": TASK,
        "samples": N_SAMPLES,
        "train_samples": N_TRAIN,
        "test_samples": N_SAMPLES - N_TRAIN,
        "train_sizes": list(TRAIN_SIZES),
        "accuracy": curve,
        "chance": 1.0 / TASKS[TASK]["n_classes"],
        "drive_neurons": int(len(source)),
        "readout_neurons": int(len(readout)),
        "steps": STEPS,
        "burn_in": BURN_IN,
        "w_syn": W_SYN,
        "mean_rate_hz": round(float(features.mean()), 4),
        "mean_active_neurons": round(
            float((features > 0).sum(axis=1).mean()), 2
        ),
        "elapsed_seconds": round(elapsed, 3),
        "ridge_form": "dual when features exceed samples",
        "graphs_loaded_in_process": 1,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(receipt, indent=2) + "\n")
    print(
        f"E1_CORE_RUN=COMPLETE graph={name} seed={seed} "
        f"n24={curve['24']:.4f} rate_hz={features.mean():.4f} "
        f"elapsed_seconds={elapsed:.3f}",
        flush=True,
    )
    print(f"written: {output}", flush=True)
    return receipt


def summarize(seeds=FULL_SEEDS, results_dir: Path = RESULTS_DIR) -> dict:
    """Aggregate the predeclared five-seed curves without loading any graph."""
    require_comparison_gates()
    seeds = tuple(seeds)
    if seeds != FULL_SEEDS:
        raise ValueError(f"final E1 summary requires predeclared seeds {FULL_SEEDS}")
    output = Path(results_dir) / f"e1_core_{TASK}.json"
    if output.exists():
        raise FileExistsError(f"refusing to overwrite E1 summary: {output}")

    rows = {name: [] for name in GRAPH_ORDER}
    resources = {name: [] for name in GRAPH_ORDER}
    for seed in seeds:
        for name in GRAPH_ORDER:
            result_file = result_path(name, seed, results_dir)
            resource_file = resource_path(name, seed, results_dir)
            if not result_file.exists() or not resource_file.exists():
                raise PermissionError(f"missing completed {name} seed {seed} evidence")
            result = json.loads(result_file.read_text())
            resource = json.loads(resource_file.read_text())
            if result.get("run_status") != "COMPLETE" or resource.get("exit_code") != 0:
                raise PermissionError(f"incomplete {name} seed {seed} evidence")
            rows[name].append(result)
            resources[name].append(resource)

    summary = {}
    for name in GRAPH_ORDER:
        curve = {}
        for count in TRAIN_SIZES:
            values = np.asarray(
                [row["accuracy"][str(count)] for row in rows[name]], dtype=float
            )
            curve[str(count)] = {
                "median": round(float(np.median(values)), 4),
                "iqr_lo": round(float(np.percentile(values, 25)), 4),
                "iqr_hi": round(float(np.percentile(values, 75)), 4),
                "mean": round(float(values.mean()), 4),
                "std": round(float(values.std()), 4),
                "values": values.tolist(),
            }
        summary[name] = {
            "curve": curve,
            "peak_rss_mib": max(item["peak_rss_mib"] for item in resources[name]),
            "mean_rate_hz": round(
                float(np.mean([row["mean_rate_hz"] for row in rows[name]])), 4
            ),
        }

    overlaps = {}
    for count in TRAIN_SIZES:
        real = summary["real"]["curve"][str(count)]
        degree = summary["degree"]["curve"][str(count)]
        overlaps[str(count)] = not (
            real["iqr_hi"] < degree["iqr_lo"]
            or degree["iqr_hi"] < real["iqr_lo"]
        )
    if all(overlaps.values()):
        assessment = "UNSUPPORTED"
    elif all(
        summary["real"]["curve"][str(count)]["median"]
        > summary["degree"]["curve"][str(count)]["median"]
        for count in TRAIN_SIZES
    ):
        assessment = "SUPPORTED_IN_BOUNDED_CORE"
    else:
        assessment = "INCONCLUSIVE"

    payload = {
        "gate": "COMPLETE",
        "scope": "bounded hex_core_v1 comparison",
        "claim1_assessment": assessment,
        "claim1_scope_note": (
            "This result applies only to the frozen bounded core and does not "
            "revive the invalid historical full-connectome comparison."
        ),
        "task": TASK,
        "seeds": list(seeds),
        "train_sizes": list(TRAIN_SIZES),
        "chance": 1.0 / TASKS[TASK]["n_classes"],
        "real_degree_iqr_overlap": overlaps,
        "summary": summary,
    }
    output.write_text(json.dumps(payload, indent=2) + "\n")
    print(f"E1_CORE_COMPLETE assessment={assessment} written={output}", flush=True)
    return payload


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--graph", choices=GRAPH_ORDER)
    action.add_argument("--finalize", action="store_true")
    parser.add_argument("--seed", type=int)
    args = parser.parse_args(argv)
    if args.graph is not None and args.seed is None:
        parser.error("--seed is required with --graph")
    if args.finalize and args.seed is not None:
        parser.error("--seed cannot be used with --finalize")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.finalize:
        summarize()
    else:
        run_one(args.graph, args.seed)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
