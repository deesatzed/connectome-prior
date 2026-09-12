"""
E1 - sample efficiency at matched parameters, compute, and firing regime.

The question: holding everything else fixed, does the MEASURED arrangement of
edges carry task-relevant information that a rewiring does not?

Design decisions, all fixed before the run:

  * Readout is at `visual_projection` (9,201 neurons), not at descending
    neurons -- vision reaches DNs through central brain (54,787 edges) rather
    than directly (561), so a DN readout would measure the wrong thing.

  * Every graph runs at its OWN calibrated w_syn so all four sit near 40 Hz at
    the readout. E2 showed the real graph is stable across a 73x w_syn range
    while nulls saturate immediately; a shared scalar would let the real graph
    win on regime rather than on structure. This makes the test harder for the
    real graph, which is the only direction a deviation may go.

  * The readout is a plain ridge classifier on population firing rates, with
    identical hyperparameters and identical feature dimension for every graph.
    Gains are held at unity here: this measures what the FIXED wiring makes
    linearly decodable, which is the reservoir-computing form of the question
    and does not require optimising 633 gains through a spiking network.

  * Sample efficiency is examples-to-threshold on held-out data, 5 seeds.

  * Nulls remain locked unless the real graph first clears the information gate
    and a corrected Phase 0 v2 manifest exists. The historical degree artifact
    is invalid and cannot be silently reused.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np

from lif import LIF, Params
from retina import Retina
from substrate import RESULTS_DIR, load_null, load_real
from tasks import TASKS, dataset

# Calibrated operating points (src/calibrate.py, results/e1_calibration.json).
# degree sits on a cliff: 1.1 Hz at w=0.21, 48.3 Hz at w=0.22. There is no
# plateau to land on, so the nearest achievable point is used and recorded.
OPERATING_POINT = {
    "real": 4.26986,
    "degree": 0.22,
    "signshuf": 0.24197,
    "er": 0.53902,
}

STEPS, BURN_IN = 150, 30
N_TRAIN, N_TEST = 240, 120
TRAIN_SIZES = [15, 30, 60, 120, 240]
SEEDS = [0, 1, 2, 3, 4]
RIDGE_ALPHA = 1.0
SIGNAL_GATE_MARGIN = 0.05
NULL_ORDER = ["degree", "signshuf", "er"]


class RidgeMemoryError(RuntimeError):
    """A request would allocate a prohibited feature-by-feature ridge system."""


def ridge_solver_kind(*, samples: int, features: int, requested: str | None = None) -> str:
    """Select the only safe ridge formulation for the declared matrix shape."""
    if samples <= 0 or features <= 0:
        raise ValueError("samples and features must be positive")
    safe = "dual" if features > samples else "primal"
    if requested is not None and requested != safe:
        if requested == "primal" and features > samples:
            raise RidgeMemoryError("feature-square primal ridge is prohibited when features exceed samples")
        raise ValueError(f"requested {requested!r} conflicts with required {safe!r} solver")
    return safe


def passes_signal_gate(result, margin=SIGNAL_GATE_MARGIN):
    """Whether the largest real-graph training split beats chance materially."""
    summary = result.get("summary", {})
    if not summary:
        return False
    largest = max(summary, key=lambda value: int(value))
    median = float(summary[largest]["median"])
    chance = float(result["chance"])
    return median >= chance + margin


def nulls_after_signal_gate(real_result, phase0_gate_passed=False):
    """Return nulls only after both signal and corrected-artifact gates pass."""
    if not phase0_gate_passed or not passes_signal_gate(real_result):
        return []
    return list(NULL_ORDER)


def features(sim, retina, readout, imgs, seed):
    """Readout firing-rate vector per image."""
    out = np.empty((len(imgs), len(readout)), dtype=np.float32)
    for i, img in enumerate(imgs):
        out[i] = sim.population_rates(
            retina.drive(img), STEPS, readout, seed=seed + i, burn_in=BURN_IN
        )
    return out


def ridge_fit(X, y, n_classes, alpha=RIDGE_ALPHA):
    """Closed-form multiclass ridge on one-hot targets."""
    Xb = np.hstack([X, np.ones((len(X), 1), dtype=np.float32)])
    Y = np.eye(n_classes, dtype=np.float32)[y]
    if ridge_solver_kind(samples=Xb.shape[0], features=Xb.shape[1]) == "dual":
        # Dual ridge: solve an n_samples square system. The primal form would
        # allocate n_features^2; at 89,390 connectome features that is ~30 GiB
        # per float32 matrix before solver workspaces.
        system = Xb @ Xb.T + alpha * np.eye(Xb.shape[0], dtype=np.float32)
        return Xb.T @ np.linalg.solve(system, Y)

    system = Xb.T @ Xb + alpha * np.eye(Xb.shape[1], dtype=np.float32)
    return np.linalg.solve(system, Xb.T @ Y)


def ridge_predict(W, X):
    Xb = np.hstack([X, np.ones((len(X), 1), dtype=np.float32)])
    return np.argmax(Xb @ W, axis=1)


def run_graph(name, g, retina, readout, task, log):
    sim = LIF(g, Params(w_syn=OPERATING_POINT[name]))
    n_classes = TASKS[task]["n_classes"]
    curves = []

    for seed in SEEDS:
        Xtr_i, ytr = dataset(task, N_TRAIN, seed=100 + seed)
        Xte_i, yte = dataset(task, N_TEST, seed=900 + seed)

        t = time.time()
        Ftr = features(sim, retina, readout, Xtr_i, seed=seed * 1000)
        Fte = features(sim, retina, readout, Xte_i, seed=seed * 1000 + 500)
        sim_s = time.time() - t

        # Standardise on the training split only.
        mu, sd = Ftr.mean(0), Ftr.std(0) + 1e-6
        Ftr = (Ftr - mu) / sd
        Fte = (Fte - mu) / sd

        row = {"seed": seed, "sim_seconds": round(sim_s, 1), "acc": {}}
        for m in TRAIN_SIZES:
            W = ridge_fit(Ftr[:m], ytr[:m], n_classes)
            acc = float((ridge_predict(W, Fte) == yte).mean())
            row["acc"][str(m)] = round(acc, 4)
        curves.append(row)
        log(
            f"    seed {seed}: "
            + "  ".join(f"n={m} {row['acc'][str(m)]:.3f}" for m in TRAIN_SIZES)
            + f"   ({sim_s:.0f}s)"
        )

    summary = {}
    for m in TRAIN_SIZES:
        a = np.array([c["acc"][str(m)] for c in curves])
        summary[str(m)] = {
            "median": round(float(np.median(a)), 4),
            "iqr_lo": round(float(np.percentile(a, 25)), 4),
            "iqr_hi": round(float(np.percentile(a, 75)), 4),
            "mean": round(float(a.mean()), 4),
            "std": round(float(a.std()), 4),
        }
    return {"curves": curves, "summary": summary,
            "w_syn": OPERATING_POINT[name], "chance": 1.0 / n_classes}


def main() -> int:
    task = sys.argv[1] if len(sys.argv) > 1 else "orientation"
    lines = []

    def log(s=""):
        print(s, flush=True)
        lines.append(s)

    log(f"E1 - sample efficiency  [task: {task}]")
    log("=" * 72)

    real = load_real()
    retina = Retina(real)
    readout = np.flatnonzero(real.superclass == "visual_projection")
    log(f"readout: visual_projection, {len(readout):,} neurons")
    log(f"train sizes {TRAIN_SIZES}, {len(SEEDS)} seeds, "
        f"chance {1.0/TASKS[task]['n_classes']:.3f}")

    results = {}
    log(f"\n  real  (w_syn={OPERATING_POINT['real']})")
    results["real"] = run_graph("real", real, retina, readout, task, log)

    phase0_v2 = RESULTS_DIR / "phase0_v2_manifest.json"
    phase0_gate_passed = False
    if phase0_v2.exists():
        phase0_gate_passed = json.loads(phase0_v2.read_text()).get("gate") == "PASSED"
    remaining = nulls_after_signal_gate(
        results["real"], phase0_gate_passed=phase0_gate_passed
    )
    if not remaining:
        if not passes_signal_gate(results["real"]):
            log(
                "\nSIGNAL_GATE=BLOCKED: real graph did not beat chance by "
                f"{SIGNAL_GATE_MARGIN:.0%}; no null graph will be loaded."
            )
        else:
            log(
                "\nPHASE0_V2_GATE=BLOCKED: corrected null receipt is absent; "
                "no null graph will be loaded."
            )
    for name in remaining:
        g = load_null(name, real)
        log(f"\n  {name}  (w_syn={OPERATING_POINT[name]})")
        results[name] = run_graph(name, g, retina, readout, task, log)

    log("\n" + "=" * 72)
    log(f"{'graph':10s} " + "  ".join(f"n={m:>4}" for m in TRAIN_SIZES))
    for name in results:
        s = results[name]["summary"]
        log(
            f"{name:10s} "
            + "  ".join(f"{s[str(m)]['median']:.3f} " for m in TRAIN_SIZES)
        )

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / f"e1_{task}.json").write_text(
        json.dumps(
            {
                "task": task,
                "readout": "visual_projection",
                "readout_n": int(len(readout)),
                "train_sizes": TRAIN_SIZES,
                "seeds": SEEDS,
                "operating_point": OPERATING_POINT,
                "gains": "unity (fixed wiring; reservoir form)",
                "signal_gate_margin": SIGNAL_GATE_MARGIN,
                "signal_gate": (
                    "passed" if passes_signal_gate(results["real"]) else "blocked"
                ),
                "phase0_v2_gate": "passed" if phase0_gate_passed else "blocked",
                "results": results,
            },
            indent=2,
        )
    )
    (RESULTS_DIR / f"e1_{task}.log").write_text("\n".join(lines))
    log(f"\nwritten: results/e1_{task}.json")
    return 0 if remaining else 2


if __name__ == "__main__":
    raise SystemExit(main())
