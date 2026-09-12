#!/usr/bin/env python3
"""One-core, one-seed signal gate before any core null is constructed."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np

from e1 import RIDGE_ALPHA, ridge_fit, ridge_predict
from hex_core import load_core
from lif import LIF, Params
from retina import Retina
from substrate import GRAPHS_DIR, RESULTS_DIR
from tasks import TASKS, dataset


CORE_PATH = GRAPHS_DIR / "hex_core_v1.npz"
CORE_MANIFEST = RESULTS_DIR / "hex_core_v1_manifest.json"
TASK = "orientation"
N_SAMPLES = 40
N_TRAIN = 24
STEPS = 150
BURN_IN = 30
W_SYN = 0.275
REQUIRED_ACCURACY = 0.30


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", required=True, type=int)
    parser.add_argument("--output", required=True, type=Path)
    return parser.parse_args(argv)


def sanity_scope(graph) -> tuple[np.ndarray, np.ndarray]:
    """Return the only permitted drive and readout populations."""
    source = np.flatnonzero(np.isin(graph.types, ["L1", "L2"]))
    readout = np.flatnonzero(graph.superclass == "visual_projection")
    if not len(source) or not len(readout):
        raise ValueError("core must contain L1/L2 sources and visual_projection readout")
    return source.astype(np.int64), readout.astype(np.int64)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def accuracy(features: np.ndarray, labels: np.ndarray) -> float:
    train = features[:N_TRAIN]
    test = features[N_TRAIN:]
    mean = train.mean(axis=0)
    scale = train.std(axis=0) + 1e-6
    train = (train - mean) / scale
    test = (test - mean) / scale
    weights = ridge_fit(
        train,
        labels[:N_TRAIN],
        TASKS[TASK]["n_classes"],
        alpha=RIDGE_ALPHA,
    )
    predicted = ridge_predict(weights, test)
    return float((predicted == labels[N_TRAIN:]).mean())


def verified_core():
    if not CORE_MANIFEST.exists():
        raise FileNotFoundError(f"core manifest not found: {CORE_MANIFEST}")
    manifest = json.loads(CORE_MANIFEST.read_text())
    if manifest.get("gate") != "PASSED":
        raise ValueError("core manifest gate is not PASSED")
    observed_hash = sha256_file(CORE_PATH)
    expected_hash = manifest.get("sha256", {}).get("graph")
    if observed_hash != expected_hash:
        raise ValueError(
            f"core artifact hash mismatch: got {observed_hash}, expected {expected_hash}"
        )
    return load_core(CORE_PATH), observed_hash


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.output.exists():
        raise FileExistsError(f"refusing to overwrite result receipt: {args.output}")

    graph, graph_hash = verified_core()
    source, readout = sanity_scope(graph)
    retina = Retina(graph)
    retina_source = np.sort(np.concatenate([retina.on_idx, retina.off_idx]))
    if not np.array_equal(source, retina_source):
        raise ValueError("core L1/L2 scope is not fully coordinate-bearing")

    images, labels = dataset(TASK, N_SAMPLES, seed=args.seed)
    simulator = LIF(graph, Params(w_syn=W_SYN))
    feature_rows = []
    started = time.monotonic()
    for index, image in enumerate(images):
        feature_rows.append(
            simulator.population_rates(
                retina.drive(image),
                STEPS,
                readout,
                seed=args.seed * 1000 + index,
                burn_in=BURN_IN,
            )
        )
    features = np.stack(feature_rows)
    elapsed = time.monotonic() - started
    score = accuracy(features, labels)
    passed = score >= REQUIRED_ACCURACY
    status = "PASS" if passed else "BLOCKED"

    receipt = {
        "status": status,
        "graph": graph.name,
        "graph_sha256": graph_hash,
        "null_graphs_loaded": False,
        "scope": {
            "drive": "coordinate-bearing L1/L2 only",
            "drive_neurons": int(len(source)),
            "readout": "selected visual_projection only",
            "readout_neurons": int(len(readout)),
        },
        "task": TASK,
        "samples": N_SAMPLES,
        "train_samples": N_TRAIN,
        "test_samples": N_SAMPLES - N_TRAIN,
        "features": int(features.shape[1]),
        "seed": args.seed,
        "steps": STEPS,
        "burn_in": BURN_IN,
        "w_syn": W_SYN,
        "chance": 1.0 / TASKS[TASK]["n_classes"],
        "required_accuracy": REQUIRED_ACCURACY,
        "accuracy": round(score, 4),
        "mean_rate_hz": round(float(features.mean()), 4),
        "mean_active_neurons": round(
            float((features > 0).sum(axis=1).mean()), 2
        ),
        "elapsed_seconds": round(elapsed, 3),
        "ridge_form": "dual when features exceed samples",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(receipt, indent=2) + "\n")
    print(
        f"CORE_SIGNAL_GATE={status} seed={args.seed} "
        f"accuracy={score:.4f} required={REQUIRED_ACCURACY:.4f} "
        f"features={features.shape[1]} elapsed_seconds={elapsed:.3f}",
        flush=True,
    )
    print(f"written: {args.output}", flush=True)
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
