#!/usr/bin/env python3
"""Run the isolated Brian2 reference oracle on a tiny preflighted fixture."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from run_lif_memory_ladder import _tiny_graph
from resource_preflight import preflight_lif


def run(output: Path, *, rung: str = "reference_tiny") -> dict:
    output = Path(output)
    if output.exists():
        raise FileExistsError(f"refusing to overwrite immutable reference-smoke receipt: {output}")
    from lif_brian import BrianReferenceLIF

    if rung == "reference_tiny":
        graph = _tiny_graph()
    elif rung == "reference_induced_1000":
        from substrate import Graph, load_real
        parent = load_real()
        selected = np.arange(1000)
        graph = Graph(name=rung, csr=parent.csr[selected][:, selected].tocsr(), bodies=parent.bodies[selected], types=parent.types[selected], superclass=parent.superclass[selected], subclass=parent.subclass[selected], nt=parent.nt[selected], sign=parent.sign[selected], weight_unit=parent.weight_unit, provenance={"kind": "reference_memory_ladder"})
    else:
        raise ValueError("unsupported reference rung")
    preflight = preflight_lif(nodes=graph.n, edges=graph.nnz, steps=100)
    result = BrianReferenceLIF(graph).run_scripted_events(events=[(0.1, 0, 8.0)], duration_ms=10.0)
    receipt = {
        "status": "PASSED", "rung": rung, "nodes": graph.n, "edges": graph.nnz,
        "preflight": preflight, "engine_id": result["engine_id"], "codegen_target": result["codegen_target"],
        "spike_counts": result["spike_counts"].tolist(),
        "spike_times_ms": [times.tolist() for times in result["spike_times_ms"]],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(receipt, indent=2) + "\n")
    return receipt


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rung", choices=["reference_tiny", "reference_induced_1000"], default="reference_tiny")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(f"REFERENCE_MEMORY_SMOKE={run(args.output, rung=args.rung)['status']}")
