"""Real-only E1-v2 signal gate; null graphs are intentionally unreachable."""
from __future__ import annotations

import json
import subprocess
import time
import argparse
from dataclasses import asdict
from pathlib import Path

import numpy as np

from attest_graph_units import attested_unit, sha256_file
from e1 import ridge_fit, ridge_predict
from dynamics import AlphaLIFParams
from hex_core import load_core
from lif_sparse import SparseAlphaLIF
from resource_preflight import preflight_lif
from retina import Retina
from substrate import GRAPHS_DIR, RESULTS_DIR
from tasks import TASKS, dataset


GRAPH_ID = "real"
DEFAULT_PROTOCOL = RESULTS_DIR / "e1_v2_protocol_v6.json"
EVENT_SEED_MULTIPLIER = 1_000_000
EVIDENCE_VERSION = "v6"


def events_for_image(retina, image, *, seed: int, duration_ms: float, rate_hz: float):
    """Create the frozen named event stream without any task-label input."""
    from stimulus import shiu_poisson_v1

    projection = retina.project_v1(image, rate_hz=rate_hz)
    rates: dict[int, float] = {}
    for target, rate in zip(projection.targets, projection.rates_hz):
        rates[int(target)] = rates.get(int(target), 0.0) + float(rate)
    return shiu_poisson_v1(rates, duration_ms=duration_ms, seed=seed)


def event_seed(paired_seed: int, sample_index: int) -> int:
    """Return the v4-frozen independent Poisson seed for one image."""
    if paired_seed < 0 or sample_index < 0:
        raise ValueError("paired_seed and sample_index must be non-negative")
    return paired_seed * EVENT_SEED_MULTIPLIER + sample_index


def sparse_features(
    simulator,
    retina,
    images: np.ndarray,
    *,
    sample_indices: np.ndarray,
    readout: np.ndarray,
    paired_seed: int,
    duration_ms: float,
    rate_hz: float,
    gains: np.ndarray,
) -> np.ndarray:
    """Return one sparse-engine readout-rate vector per image, without labels."""
    readout = np.asarray(readout, dtype=np.int64)
    sample_indices = np.asarray(sample_indices, dtype=np.int64)
    if readout.ndim != 1 or not len(readout):
        raise ValueError("readout must be a non-empty one-dimensional index array")
    if sample_indices.ndim != 1 or len(sample_indices) != len(images):
        raise ValueError("sample_indices must align one-to-one with images")
    if np.any(sample_indices < 0) or len(np.unique(sample_indices)) != len(sample_indices):
        raise ValueError("sample_indices must be unique non-negative dataset indices")
    rows = np.empty((len(images), len(readout)), dtype=np.float64)
    for row_index, (sample_index, image) in enumerate(zip(sample_indices, images)):
        stream = events_for_image(
            retina,
            image,
            seed=event_seed(paired_seed, int(sample_index)),
            duration_ms=duration_ms,
            rate_hz=rate_hz,
        )
        result = simulator.run_events(
            events=list(stream.events), duration_ms=duration_ms, gains=gains
        )
        rows[row_index] = result["spike_counts"][readout] * (1000.0 / duration_ms)
    return rows


def gains_for_type_scope(graph, *, type_scope: tuple[str, ...], candidate: np.ndarray) -> np.ndarray:
    """Expand frozen per-type gains to source-neuron multipliers without rewiring."""
    values = np.asarray(candidate, dtype=np.float64)
    if values.shape != (len(type_scope),) or not np.all(np.isfinite(values)):
        raise ValueError("candidate must be a finite value for every frozen type")
    gains = np.ones(len(graph.types), dtype=np.float64)
    for cell_type, value in zip(type_scope, values):
        gains[np.asarray(graph.types) == cell_type] = value
    return gains


def train_fitted_validation_accuracy(
    *,
    train_features: np.ndarray,
    train_labels: np.ndarray,
    validation_features: np.ndarray,
    validation_labels: np.ndarray,
    n_classes: int,
    ridge_alpha: float,
) -> float:
    """Fit normalization and ridge on train only, then score validation only."""
    train_x = np.asarray(train_features, dtype=np.float64)
    validation_x = np.asarray(validation_features, dtype=np.float64)
    train_y = np.asarray(train_labels)
    validation_y = np.asarray(validation_labels)
    if train_x.ndim != 2 or validation_x.ndim != 2 or train_x.shape[1] != validation_x.shape[1]:
        raise ValueError("train and validation features must be aligned matrices")
    if len(train_x) != len(train_y) or len(validation_x) != len(validation_y):
        raise ValueError("features and labels must align within their declared role")
    mean = train_x.mean(axis=0)
    scale = train_x.std(axis=0) + 1e-6
    weights = ridge_fit((train_x - mean) / scale, train_y, n_classes, alpha=ridge_alpha)
    predicted = ridge_predict(weights, (validation_x - mean) / scale)
    return float((predicted == validation_y).mean())


def execute_frozen_signal(
    graph,
    retina,
    simulator,
    images: np.ndarray,
    labels: np.ndarray,
    *,
    readout: np.ndarray,
    paired_seed: int,
    protocol: dict,
    n_classes: int,
) -> dict:
    """Run the frozen gain-selection and final held-out evaluation roles."""
    from gain_training import BoundedGainOptimizer

    splits = protocol["splits"]
    train = np.asarray(splits["train"], dtype=np.int64)
    validation = np.asarray(splits["validation"], dtype=np.int64)
    test = np.asarray(splits["test"], dtype=np.int64)
    if not len(train) or not len(validation) or not len(test):
        raise ValueError("frozen train, validation, and test roles must be non-empty")
    type_scope = tuple(protocol["gain_parameterization"]["types"])
    budget = protocol["optimizer_budget"]
    stimulus = protocol["stimulus_adapter"]
    ridge_alpha = float(protocol["readout"]["ridge_alpha"])

    def features_for(indices: np.ndarray, candidate: np.ndarray) -> np.ndarray:
        return sparse_features(
            simulator,
            retina,
            np.asarray(images)[indices],
            sample_indices=indices,
            readout=readout,
            paired_seed=paired_seed,
            duration_ms=float(stimulus["duration_ms"]),
            rate_hz=float(stimulus["rate_hz"]),
            gains=gains_for_type_scope(graph, type_scope=type_scope, candidate=candidate),
        )

    def validation_objective(candidate: np.ndarray) -> float:
        # Test indices/labels are deliberately not reachable in this closure.
        return train_fitted_validation_accuracy(
            train_features=features_for(train, candidate),
            train_labels=np.asarray(labels)[train],
            validation_features=features_for(validation, candidate),
            validation_labels=np.asarray(labels)[validation],
            n_classes=n_classes,
            ridge_alpha=ridge_alpha,
        )

    optimizer = BoundedGainOptimizer(
        type_scope=type_scope, seed=int(budget["seed"]), budget=int(budget["candidates"])
    )
    selected = optimizer.optimize(validation_objective=validation_objective)
    train_features = features_for(train, selected.gains)
    test_features = features_for(test, selected.gains)
    held_out_accuracy = train_fitted_validation_accuracy(
        train_features=train_features,
        train_labels=np.asarray(labels)[train],
        validation_features=test_features,
        validation_labels=np.asarray(labels)[test],
        n_classes=n_classes,
        ridge_alpha=ridge_alpha,
    )
    return {
        "held_out_accuracy": held_out_accuracy,
        "selected_gains": selected.gains.tolist(),
        "gain_evaluations": selected.evaluations,
        "train_samples": int(len(train)),
        "validation_samples": int(len(validation)),
        "test_samples": int(len(test)),
    }


def _require(path: Path, *, key: str, expected: str, label: str) -> dict:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"{label} receipt not found: {path}")
    payload = json.loads(path.read_text())
    if payload.get(key) != expected:
        raise PermissionError(f"{label} is not {expected}: {path}")
    return payload


def result_path(seed: int, *, results_dir: Path = RESULTS_DIR) -> Path:
    return Path(results_dir) / f"e1_v2_signal_{EVIDENCE_VERSION}_seed{seed}.json"


def run_real_seed(
    seed: int,
    *,
    parity: Path = RESULTS_DIR / "lif_engine_parity_v1.json",
    ladder: Path = RESULTS_DIR / "lif_memory_ladder_v1.json",
    protocol: Path = DEFAULT_PROTOCOL,
    attestation: Path = RESULTS_DIR / "graph_weight_units_v1.json",
    output: Path | None = None,
) -> dict:
    """Validate all frozen predecessors before the single real-core graph load."""
    output = Path(output) if output is not None else result_path(seed)
    if output.exists():
        raise FileExistsError(f"refusing to overwrite real-only signal receipt: {output}")
    _require(parity, key="gate", expected="PASSED", label="engine parity")
    _require(ladder, key="gate", expected="PASSED", label="memory ladder")
    frozen = _require(protocol, key="status", expected="FROZEN", label="E1-v2 protocol")
    if seed not in frozen["protocol"].get("paired_seeds", ()):
        raise ValueError(f"seed {seed} is not declared by the frozen paired-seed protocol")
    attested = _require(attestation, key="status", expected="ATTESTED", label="graph unit attestation")
    core_path = GRAPHS_DIR / "hex_core_v1.npz"
    unit = attested_unit(core_path, attested)
    graph = load_core(core_path, attested_weight_unit=unit)
    if frozen["protocol"]["graph_hashes"].get("bounded_core") != sha256_file(core_path):
        raise PermissionError("frozen protocol does not bind the loaded bounded core")
    settings = frozen["protocol"]
    stimulus = settings["stimulus_adapter"]
    preflight = preflight_lif(
        nodes=graph.n,
        edges=int(graph.csr.nnz),
        steps=int(round(float(stimulus["duration_ms"]) / float(stimulus["dt_ms"]))),
    )
    images, labels = dataset(
        settings["dataset"]["task"], int(settings["dataset"]["samples"]), seed=int(settings["dataset"]["seed"])
    )
    readout = np.flatnonzero(np.asarray(graph.superclass) == settings["readout"]["population"])
    if not len(readout):
        raise ValueError("frozen readout population is absent from the bounded core")
    started = time.monotonic()
    execution = execute_frozen_signal(
        graph,
        Retina(graph),
        SparseAlphaLIF(graph),
        images,
        labels,
        readout=readout,
        paired_seed=seed,
        protocol=settings,
        n_classes=TASKS[settings["dataset"]["task"]]["n_classes"],
    )
    receipt = {
        "run_status": "COMPLETE",
        "graph": GRAPH_ID,
        "graph_sha256": sha256_file(core_path),
        "weight_unit": unit,
        "engine_id": SparseAlphaLIF.engine_id,
        "dynamics": asdict(AlphaLIFParams()),
        "code_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "seed": seed,
        "stimulus_id": stimulus["id"],
        "protocol_path": str(protocol),
        "preflight": preflight,
        "readout_neurons": int(len(readout)),
        "elapsed_seconds": round(time.monotonic() - started, 3),
        **execution,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(receipt, indent=2) + "\n")
    return receipt


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", required=True, type=int)
    parser.add_argument("--output", required=True, type=Path)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    receipt = run_real_seed(args.seed, output=args.output)
    print(f"E1_V2_SIGNAL=COMPLETE seed={args.seed} accuracy={receipt['held_out_accuracy']:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
