"""
Per-graph operating points for E1.

E2 found that the measured connectome holds ~40-47 Hz at the readout across a
73x range of w_syn, while every null saturates near the refractory ceiling
(455 Hz) as soon as it leaves silence. Running E1 at one shared w_syn would
therefore hand the real graph a win it did not earn: the nulls would fail
because they are saturated, not because they lack a structural prior.

So each graph is calibrated to the SAME readout firing rate before E1, by
bisection on its own w_syn. Every graph then classifies from an equally
informative dynamic regime, and the only thing E1 can still measure is whether
the wiring carries task structure.

This is a deviation from docs/02-experiments.md, which assumed a shared scalar.
It is recorded in docs/05-e1-results.md. The deviation makes the test HARDER
for the real graph, not easier, which is the direction a deviation is allowed
to go without undermining the claim.
"""
from __future__ import annotations

import numpy as np

from lif import LIF, Params
from substrate import Graph

TARGET_HZ = 40.0     # readout rate every graph is calibrated to
TOL_HZ = 6.0         # acceptance tolerance (widened: see N_SEEDS note)
W_LO, W_HI = 1e-4, 50.0
MAX_ITERS = 24


N_SEEDS = 5  # nulls are seed-sensitive; a single seed cannot locate a regime


def readout_rate(g: Graph, retina, readout, w_syn, img, steps=150, burn_in=30,
                 seeds=N_SEEDS):
    """Mean readout rate over several seeds.

    Single-seed measurement is unusable for the nulls: at a fixed w_syn they
    swing between near-silence and near-saturation depending on the RNG (er
    spans 0.4-103 Hz, CV 0.70, versus 0.17 for the real graph). Averaging makes
    the bisection target well-defined for every graph.
    """
    sim = LIF(g, Params(w_syn=w_syn))
    d = retina.drive(img)
    rs = [
        float(sim.run(d, steps=steps, record={"r": readout}, burn_in=burn_in,
                      seed=k)["r"])
        for k in range(seeds)
    ]
    return float(np.mean(rs))


def calibrate(g: Graph, retina, readout, img, target=TARGET_HZ, verbose=False) -> dict:
    """Bisect w_syn until the readout population fires at `target` Hz.

    Returns the operating point plus the search trace, so the calibration is
    auditable rather than a bare number.
    """
    lo, hi = W_LO, W_HI
    r_lo = readout_rate(g, retina, readout, lo, img)
    r_hi = readout_rate(g, retina, readout, hi, img)

    if r_hi < target - TOL_HZ:
        return {
            "ok": False,
            "reason": f"saturates below target: max {r_hi:.1f} Hz at w={hi}",
            "w_syn": None,
            "rate_hz": r_hi,
        }

    trace = []
    w = None
    for i in range(MAX_ITERS):
        w = float(np.sqrt(lo * hi))  # geometric bisection, w spans decades
        r = readout_rate(g, retina, readout, w, img)
        trace.append({"iter": i, "w_syn": round(w, 6), "rate_hz": round(r, 2)})
        if verbose:
            print(f"    iter {i:2d}  w={w:9.5f}  {r:7.2f} Hz")
        if abs(r - target) <= TOL_HZ:
            return {
                "ok": True,
                "w_syn": w,
                "rate_hz": r,
                "target_hz": target,
                "iters": i + 1,
                "trace": trace,
            }
        if r < target:
            lo = w
        else:
            hi = w

    return {
        "ok": False,
        "reason": f"did not converge in {MAX_ITERS} iters",
        "w_syn": w,
        "rate_hz": trace[-1]["rate_hz"] if trace else None,
        "trace": trace,
    }
