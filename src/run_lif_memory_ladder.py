#!/usr/bin/env python3
"""Run exactly one preflighted sparse LIF memory-ladder rung per process."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import scipy.sparse as sp

from dynamics import SIGNED_MV
from lif_sparse import SparseAlphaLIF
from resource_preflight import preflight_lif
from substrate import Graph


def _tiny_graph() -> Graph:
    return Graph(
        name="memory_ladder_tiny",
        csr=sp.csr_matrix((np.array([80.0]), (np.array([1]), np.array([0]))), shape=(2, 2)),
        bodies=np.array([1, 2]), types=np.array(["fixture", "fixture"]),
        superclass=np.array(["fixture", "fixture"]), subclass=np.array(["fixture", "fixture"]),
        nt=np.array(["fixture", "fixture"]), sign=np.array([1.0, 1.0]),
        weight_unit=SIGNED_MV, provenance={"kind": "memory_ladder_fixture"},
    )


def run_rung(name: str, output: Path) -> dict:
    """Run one rung only; callers must use safe_run for resource measurement."""
    output = Path(output)
    if output.exists():
        raise FileExistsError(f"refusing to overwrite immutable ladder receipt: {output}")
    if name != "tiny":
        raise ValueError("only the tiny rung is implemented; larger rungs require their own graph scope")
    graph = _tiny_graph()
    preflight = preflight_lif(nodes=graph.n, edges=graph.nnz, steps=100)
    result = SparseAlphaLIF(graph).run_events(events=[(0.1, 0, 8.0)], duration_ms=10.0)
    receipt = {
        "status": "PASSED",
        "rung": name,
        "engine_id": result["engine_id"],
        "nodes": graph.n,
        "edges": graph.nnz,
        "preflight": preflight,
        "spike_counts": result["spike_counts"].tolist(),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(receipt, indent=2) + "\n")
    return receipt


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rung", choices=["tiny"], required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run_rung(args.rung, args.output)
    print(f"LIF_MEMORY_LADDER_RUNG={result['rung']} status={result['status']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
