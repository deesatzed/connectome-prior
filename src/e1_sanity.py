#!/usr/bin/env python3
"""One-graph, one-seed signal-survival gate before any E1 null comparison."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np

from e1 import RIDGE_ALPHA, ridge_fit, ridge_predict
from lif import LIF, Params
from retina import Retina
from substrate import RESULTS_DIR, load_real
from tasks import TASKS, dataset


TASK = "orientation"
N_SAMPLES = 40
N_TRAIN = 24
SEED = 0
STEPS = 150
BURN_IN = 30
W_SYN = 0.275
SIGNAL_MARGIN = 0.05


def candidate_populations(graph) -> dict[str, np.ndarray]:
    """Explicit anatomical stages; never the full 89k-neuron optic-lobe set."""
    return {
        "L1L2": np.flatnonzero(np.isin(graph.types, ["L1", "L2"])),
        "L3": np.flatnonzero(graph.types == "L3"),
        "Mi1": np.flatnonzero(graph.types == "Mi1"),
        "visual_projection": np.flatnonzero(
            graph.superclass == "visual_projection"
        ),
    }


def union_with_positions(
    populations: dict[str, np.ndarray],
) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """Combine readouts so each image requires only one simulation."""
    union = np.unique(np.concatenate(list(populations.values()))).astype(np.int64)
    positions = {
        name: np.searchsorted(union, np.asarray(indices, dtype=np.int64))
        for name, indices in populations.items()
    }
    return union, positions


def accuracy(features: np.ndarray, labels: np.ndarray, n_classes: int) -> float:
    train, test = features[:N_TRAIN], features[N_TRAIN:]
    mu = train.mean(axis=0)
    sd = train.std(axis=0) + 1e-6
    train = (train - mu) / sd
    test = (test - mu) / sd
    weights = ridge_fit(
        train,
        labels[:N_TRAIN],
        n_classes,
        alpha=RIDGE_ALPHA,
    )
    predicted = ridge_predict(weights, test)
    return float((predicted == labels[N_TRAIN:]).mean())


def main() -> int:
    print("E1 real-graph signal sanity gate", flush=True)
    print(
        f"task={TASK} samples={N_SAMPLES} train={N_TRAIN} "
        f"seed={SEED} w_syn={W_SYN}",
        flush=True,
    )

    graph = load_real()
    retina = Retina(graph)
    populations = candidate_populations(graph)
    union, positions = union_with_positions(populations)
    images, labels = dataset(TASK, N_SAMPLES, seed=SEED)
    sim = LIF(graph, Params(w_syn=W_SYN))

    started = time.monotonic()
    feature_rows = []
    for index, image in enumerate(images):
        feature_rows.append(
            sim.population_rates(
                retina.drive(image),
                STEPS,
                union,
                seed=SEED * 1000 + index,
                burn_in=BURN_IN,
            )
        )
    features = np.stack(feature_rows)
    elapsed = time.monotonic() - started

    n_classes = TASKS[TASK]["n_classes"]
    chance = 1.0 / n_classes
    stages = {}
    for name, index in positions.items():
        values = features[:, index]
        stages[name] = {
            "neurons": int(values.shape[1]),
            "mean_rate_hz": round(float(values.mean()), 4),
            "mean_active_neurons": round(
                float((values > 0).sum(axis=1).mean()), 2
            ),
            "accuracy": round(accuracy(values, labels, n_classes), 4),
        }
        print(
            f"{name:18s} n={stages[name]['neurons']:5d} "
            f"rate={stages[name]['mean_rate_hz']:8.3f} Hz "
            f"active={stages[name]['mean_active_neurons']:7.1f} "
            f"acc={stages[name]['accuracy']:.3f}",
            flush=True,
        )

    target_accuracy = stages["visual_projection"]["accuracy"]
    passed = target_accuracy >= chance + SIGNAL_MARGIN
    status = "PASS" if passed else "BLOCKED"
    print(
        f"SIGNAL_GATE={status} visual_projection={target_accuracy:.3f} "
        f"required={chance + SIGNAL_MARGIN:.3f}",
        flush=True,
    )

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    output = {
        "status": status,
        "graph": "real",
        "null_graphs_loaded": False,
        "task": TASK,
        "samples": N_SAMPLES,
        "train_samples": N_TRAIN,
        "seed": SEED,
        "steps": STEPS,
        "burn_in": BURN_IN,
        "w_syn": W_SYN,
        "chance": chance,
        "required_accuracy": chance + SIGNAL_MARGIN,
        "elapsed_seconds": round(elapsed, 3),
        "ridge_form": "dual when features exceed samples",
        "stages": stages,
    }
    path = RESULTS_DIR / "e1_sanity_real.json"
    path.write_text(json.dumps(output, indent=2) + "\n")
    print(f"written: {path}", flush=True)
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
