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


def run_rung(name: str, output: Path, *, graph_loader=None, core_loader=None) -> dict:
    """Run one rung only; callers must use safe_run for resource measurement."""
    output = Path(output)
    if output.exists():
        raise FileExistsError(f"refusing to overwrite immutable ladder receipt: {output}")
    if name == "tiny":
        graph = _tiny_graph()
    elif name in {"induced_1000", "induced_5000"}:
        if graph_loader is None:
            from substrate import load_real
            graph_loader = load_real
        parent = graph_loader()
        size = int(name.removeprefix("induced_"))
        if parent.n < size:
            raise ValueError(f"{name} requires at least {size} source nodes")
        selected = np.arange(size)
        graph = Graph(
            name=f"memory_ladder_{name}", csr=parent.csr[selected][:, selected].tocsr(),
            bodies=parent.bodies[selected], types=parent.types[selected], superclass=parent.superclass[selected],
            subclass=parent.subclass[selected], nt=parent.nt[selected], sign=parent.sign[selected],
            weight_unit=parent.weight_unit, provenance={"kind": "induced_memory_ladder", "source": parent.name},
        )
    elif name == "core":
        if core_loader is None:
            from attest_graph_units import attested_unit
            from hex_core import load_core
            from substrate import GRAPHS_DIR
            core_path = GRAPHS_DIR / "hex_core_v1.npz"
            attestation = json.loads((GRAPHS_DIR.parent / "results" / "graph_weight_units_v1.json").read_text())
            unit = attested_unit(core_path, attestation)
            core_loader = lambda: load_core(core_path, attested_weight_unit=unit)
        graph = core_loader()
    else:
        raise ValueError("unsupported rung")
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
    parser.add_argument("--rung", choices=["tiny", "induced_1000", "induced_5000", "core"], required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run_rung(args.rung, args.output)
    print(f"LIF_MEMORY_LADDER_RUNG={result['rung']} status={result['status']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
