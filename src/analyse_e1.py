"""
E1 verdict.

Reads results/e1_<task>.json and decides Claim 1 by the rule fixed in
docs/02-experiments.md: the real graph wins only if its learning curve is
separated from every null's by non-overlapping interquartile ranges. Anything
less is reported as "not separated", not as a win.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np

from substrate import RESULTS_DIR

NULLS = ["degree", "signshuf", "er"]


def verdict(res: dict, sizes: list[int]) -> dict:
    """Per-train-size comparison of real against every null."""
    rows = []
    for m in sizes:
        r = res["real"]["summary"][str(m)]
        beaten = []
        for n in NULLS:
            s = res[n]["summary"][str(m)]
            # separated = real's IQR sits entirely above the null's
            sep = r["iqr_lo"] > s["iqr_hi"]
            beaten.append({"null": n, "separated": bool(sep),
                           "real_iqr": [r["iqr_lo"], r["iqr_hi"]],
                           "null_iqr": [s["iqr_lo"], s["iqr_hi"]],
                           "delta_median": round(r["median"] - s["median"], 4)})
        rows.append({"n_train": m, "real_median": r["median"],
                     "comparisons": beaten,
                     "all_separated": all(b["separated"] for b in beaten)})
    return rows


def main() -> int:
    task = sys.argv[1] if len(sys.argv) > 1 else "orientation"
    path = RESULTS_DIR / f"e1_{task}.json"
    if not path.exists():
        print(f"missing {path}")
        return 1
    d = json.loads(path.read_text())
    res, sizes = d["results"], d["train_sizes"]
    chance = res["real"]["chance"]

    print(f"E1 verdict - {task}   (chance {chance:.3f})")
    print("=" * 74)
    hdr = f"{'graph':10s}" + "".join(f"{('n=' + str(m)):>14s}" for m in sizes)
    print(hdr)
    for name in ["real"] + NULLS:
        s = res[name]["summary"]
        cells = "".join(
            f"{s[str(m)]['median']:.3f}±{s[str(m)]['std']:.3f}".rjust(14)
            for m in sizes
        )
        print(f"{name:10s}{cells}")

    rows = verdict(res, sizes)
    print()
    any_sep = False
    for r in rows:
        marks = " ".join(
            f"{b['null']}:{'SEP' if b['separated'] else '---'}"
            for b in r["comparisons"]
        )
        print(f"  n={r['n_train']:>4}  real {r['real_median']:.3f}   {marks}")
        any_sep |= r["all_separated"]

    # Does any graph beat chance at all?
    best = {n: max(res[n]["summary"][str(m)]["median"] for m in sizes)
            for n in ["real"] + NULLS}
    print()
    print("best median accuracy:", {k: round(v, 3) for k, v in best.items()})

    print()
    print("=" * 74)
    if best["real"] <= chance + 0.05:
        print("VERDICT: real graph does not exceed chance. Claim 1 untestable on")
        print("this task as run - the readout carries no decodable signal.")
        out = "no_signal"
    elif any_sep:
        print("VERDICT: real separated from ALL nulls at >=1 train size.")
        print("Claim 1 SUPPORTED for this task.")
        out = "supported"
    else:
        print("VERDICT: real not separated from all nulls at any train size.")
        print("Claim 1 NOT SUPPORTED for this task.")
        out = "not_supported"

    (RESULTS_DIR / f"e1_{task}_verdict.json").write_text(
        json.dumps({"task": task, "verdict": out, "rows": rows,
                    "best_median": best, "chance": chance}, indent=2)
    )
    print(f"written: results/e1_{task}_verdict.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
