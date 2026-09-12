"""
E2 - regime width, and the choice of operating point for E1.

Four open-source implementations picked synaptic weights 55x apart and each
reported a plausible regime. This sweeps the single free scalar across orders
of magnitude on all four graphs and reports where each is neither silent nor
saturated.

Honesty constraint (docs/02-experiments.md): firing rates here are a
DESCRIPTIVE readout across the sweep, never a fitting target. The operating
point for E1 is selected by a rule fixed in advance -- the geometric centre of
the real graph's active band -- and then applied unchanged to every null, so it
cannot be tuned to favour one graph.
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

W_GRID = [0.275, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0, 12.0, 20.0]
STEPS, BURN_IN = 150, 30

# A graph is "active" when its readout population fires in this band. Wide
# enough to be a regime rather than a target, and fixed before running.
ACTIVE_LO, ACTIVE_HI = 2.0, 50.0


def stimulus(seed=0):
    rng = np.random.default_rng(seed)
    img = rng.random((32, 32)).astype(np.float32)
    return img


def sweep(g, retina, pops, seed=0):
    rows = []
    img = stimulus(seed)
    for w in W_GRID:
        sim = LIF(g, Params(w_syn=w))
        d = retina.drive(img)
        t = time.time()
        o = sim.run(d, steps=STEPS, record=pops, burn_in=BURN_IN, seed=seed)
        rows.append(
            {
                "w_syn": w,
                "vp_hz": round(float(o["vp"]), 3),
                "ol_hz": round(float(o["ol"]), 3),
                "total_hz": round(float(o["_total_hz"]), 3),
                "seconds": round(time.time() - t, 2),
            }
        )
    return rows


def active_band(rows):
    """Contiguous w_syn values whose readout sits inside the active band."""
    ok = [r["w_syn"] for r in rows if ACTIVE_LO <= r["vp_hz"] <= ACTIVE_HI]
    return (min(ok), max(ok)) if ok else (None, None)


def main() -> int:
    real = load_real()
    retina = Retina(real)
    pops = {
        "vp": np.flatnonzero(real.superclass == "visual_projection"),
        "ol": np.flatnonzero(real.superclass == "ol_intrinsic"),
    }

    print("E2 - regime sweep")
    print("=" * 72)
    results = {}
    for name in ["real", "degree", "signshuf", "er"]:
        g = real if name == "real" else load_null(name, real)
        rows = sweep(g, retina, pops)
        lo, hi = active_band(rows)
        results[name] = {"sweep": rows, "active_band": [lo, hi]}
        print(f"\n{name}")
        for r in rows:
            flag = "  <<" if lo is not None and lo <= r["w_syn"] <= hi else ""
            print(
                f"  w={r['w_syn']:6.3f}  vp {r['vp_hz']:7.2f} Hz"
                f"  ol {r['ol_hz']:7.2f} Hz  total {r['total_hz']:6.2f} Hz{flag}"
            )
        print(f"  active band: {lo} - {hi}")

    lo, hi = results["real"]["active_band"]
    if lo is None:
        print("\nNo active band on the real graph; E1 cannot be scoped.")
        return 1
    w_star = float(np.sqrt(lo * hi))  # geometric centre, rule fixed in advance
    # snap to the grid so the reported value is one actually measured
    w_star = min(W_GRID, key=lambda w: abs(np.log(w) - np.log(w_star)))

    results["operating_point"] = {
        "w_syn": w_star,
        "rule": "geometric centre of the real graph's active band, snapped to grid",
        "active_band_real": [lo, hi],
        "band_definition_hz": [ACTIVE_LO, ACTIVE_HI],
        "note": "fixed before E1; applied unchanged to every graph",
    }
    print("\n" + "=" * 72)
    print(f"operating point for E1: w_syn = {w_star}")
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "e2_regime.json").write_text(json.dumps(results, indent=2))
    print(f"written: {RESULTS_DIR / 'e2_regime.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
