"""
Phase 0 driver: build the null models, verify them, freeze them.

Exit artifact is four graphs plus a manifest recording seed, swap budget,
acceptance rate and the full verification output, so that any later result can
be traced to the exact graphs it ran on.

The gate is all-or-nothing: if any check fails, nothing is frozen.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np

import nulls
from substrate import GRAPHS_DIR, RESULTS_DIR, load_real, save
from verify import report, verify

SEED = 0
SWAPS_PER_EDGE = 10
REBUILD = False  # set True to regenerate nulls from scratch


def _jsonable(o):
    """Coerce numpy scalars/arrays so the manifest always serialises."""
    if isinstance(o, dict):
        return {str(k): _jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_jsonable(v) for v in o]
    if isinstance(o, np.generic):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    return o


def main() -> int:
    t_all = time.time()
    print("Phase 0 - null model construction and verification")
    print("=" * 64)

    real = load_real()
    print(
        f"real: n={real.n:,}  edges={real.nnz:,}  "
        f"types={len(np.unique(real.types)):,}  fp={real.weight_fingerprint()}"
    )
    print(f"      {real.provenance['source']}")
    print(f"      license: {real.provenance['license']}")

    graphs = {"real": real}
    timings = {}

    CACHE = GRAPHS_DIR / "_cache"
    CACHE.mkdir(parents=True, exist_ok=True)
    for name, builder in nulls.BUILDERS.items():
        cached = CACHE / f"{name}.npz"
        if cached.exists() and not REBUILD:
            from substrate import load_null

            print(f"\nloading cached {name} ...", flush=True)
            graphs[name] = load_null(name, real, path=cached)
            import json as _json

            meta = CACHE / f"{name}.json"
            if meta.exists():
                graphs[name].provenance.update(_json.loads(meta.read_text()))
            timings[name] = None
            continue
        t = time.time()
        kw = {"seed": SEED}
        if name == "degree":
            kw["swaps_per_edge"] = SWAPS_PER_EDGE
        print(f"\nbuilding {name} ...", flush=True)
        graphs[name] = builder(real, **kw)
        timings[name] = round(time.time() - t, 1)
        print(f"  built in {timings[name]}s")
        save(graphs[name], cached)
        import json as _json

        (CACHE / f"{name}.json").write_text(_json.dumps(graphs[name].provenance))

    all_ok = True
    manifest_checks = {}
    for name, g in graphs.items():
        checks = verify(g, real)
        ok = report(checks, f"{name}")
        manifest_checks[name] = [
            {"check": c.name, "ok": bool(c.ok), "detail": c.detail} for c in checks
        ]
        all_ok &= ok

    print("\n" + "=" * 64)
    if not all_ok:
        print("GATE FAILED - nothing frozen. Fix the generators before E1.")
        return 1

    GRAPHS_DIR.mkdir(parents=True, exist_ok=True)
    for name, g in graphs.items():
        if name == "real":
            continue  # upstream, never copied
        save(g, GRAPHS_DIR / f"{name}.npz")

    manifest = {
        "phase": 0,
        "seed": SEED,
        "swaps_per_edge": SWAPS_PER_EDGE,
        "real": {
            "n": real.n,
            "nnz": real.nnz,
            "n_types": int(len(np.unique(real.types))),
            "weight_fingerprint": real.weight_fingerprint(),
            "provenance": real.provenance,
            "note": "not copied into this project; read-only upstream input",
        },
        "nulls": {
            n: {"provenance": g.provenance, "build_seconds": timings.get(n)}
            for n, g in graphs.items()
            if n != "real"
        },
        "verification": manifest_checks,
        "gate": "PASSED",
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "phase0_manifest.json").write_text(
        json.dumps(_jsonable(manifest), indent=2)
    )

    print(f"GATE PASSED - 4 graphs frozen in {GRAPHS_DIR}")
    print(f"manifest: {RESULTS_DIR / 'phase0_manifest.json'}")
    print(f"total {time.time() - t_all:.0f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
