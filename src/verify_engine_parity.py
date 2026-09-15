#!/usr/bin/env python3
"""Fixture-only, fail-closed Brian2 versus sparse alpha-LIF parity gate."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
from dataclasses import asdict
from pathlib import Path

import numpy as np
import scipy.sparse as sp

from dynamics import AlphaLIFParams, SIGNED_MV
from lif_brian import BrianReferenceLIF
from lif_sparse import SparseAlphaLIF
from substrate import Graph


REQUIRED_FIXTURES = (
    "quiet",
    "excitatory_chain",
    "inhibitory_cancellation",
    "refractory_arrival",
    "simultaneous_input",
    "recurrent_loop",
)
TIME_TOLERANCE_MS = 0.1


def _sha256_bytes(*parts: bytes) -> str:
    hasher = hashlib.sha256()
    for part in parts:
        hasher.update(part)
    return hasher.hexdigest()


def graph_sha256(graph: Graph) -> str:
    csr = graph.csr.tocsr()
    return _sha256_bytes(
        np.asarray(csr.shape, dtype=np.int64).tobytes(),
        csr.indptr.tobytes(),
        csr.indices.tobytes(),
        csr.data.astype(np.float64).tobytes(),
        graph.weight_unit.encode("utf-8"),
    )


def events_sha256(events: list[tuple[float, int, float]]) -> str:
    return _sha256_bytes(json.dumps(events, separators=(",", ":")).encode("utf-8"))


def _graph(name: str, n: int, rows: list[int], cols: list[int], data: list[float]) -> Graph:
    return Graph(
        name=name,
        csr=sp.csr_matrix((np.asarray(data), (rows, cols)), shape=(n, n)),
        bodies=np.arange(1, n + 1),
        types=np.full(n, "fixture"),
        superclass=np.full(n, "fixture"),
        subclass=np.full(n, "fixture"),
        nt=np.full(n, "fixture"),
        sign=np.ones(n),
        weight_unit=SIGNED_MV,
        provenance={"kind": "semantic_fixture", "name": name},
    )


def fixture_spec(name: str) -> tuple[Graph, list[tuple[float, int, float]], float]:
    """Return one deterministic graph/event stream shared without alteration."""
    if name == "quiet":
        return _graph(name, 2, [], [], []), [], 4.0
    if name == "excitatory_chain":
        return _graph(name, 3, [1, 2], [0, 1], [80.0, 80.0]), [(0.1, 0, 8.0)], 12.0
    if name == "inhibitory_cancellation":
        return _graph(name, 3, [2, 2], [0, 1], [80.0, -80.0]), [(0.1, 0, 8.0), (0.1, 1, 8.0)], 8.0
    if name == "refractory_arrival":
        return _graph(name, 2, [], [], []), [(0.1, 0, 8.0), (0.3, 0, 8.0)], 4.0
    if name == "simultaneous_input":
        return _graph(name, 2, [], [], []), [(0.1, 0, 4.0), (0.1, 0, 4.0)], 2.0
    if name == "recurrent_loop":
        return _graph(name, 2, [1, 0], [0, 1], [80.0, 80.0]), [(0.1, 0, 8.0)], 14.0
    raise ValueError(f"unknown fixture {name!r}")


def _times_match(reference: list[np.ndarray], sparse: list[np.ndarray]) -> bool:
    if len(reference) != len(sparse):
        return False
    return all(
        left.shape == right.shape and np.all(np.abs(left - right) <= TIME_TOLERANCE_MS)
        for left, right in zip(reference, sparse)
    )


def compare_fixture_results(reference: dict, sparse: dict) -> dict:
    """Return a fail-closed comparison verdict for one semantic fixture."""
    reasons: list[str] = []
    if reference.get("brian2_version") != "2.5.1":
        reasons.append("brian2_version_not_2_5_1")
    if not np.array_equal(reference.get("spike_counts"), sparse.get("spike_counts")):
        reasons.append("spike_counts_differ")
    if not _times_match(reference.get("spike_times_ms", []), sparse.get("spike_times_ms", [])):
        reasons.append("spike_times_differ")
    if reference.get("engine_parameters") != sparse.get("engine_parameters"):
        reasons.append("engine_parameters_differ")
    if reference.get("graph_sha256") != sparse.get("graph_sha256"):
        reasons.append("graph_hash_differ")
    if reference.get("events_sha256") != sparse.get("events_sha256"):
        reasons.append("events_hash_differ")
    return {"passed": not reasons, "reasons": reasons}


def run_fixture(name: str) -> dict:
    graph, events, duration_ms = fixture_spec(name)
    params = AlphaLIFParams()
    common = {
        "engine_parameters": asdict(params),
        "graph_sha256": graph_sha256(graph),
        "events_sha256": events_sha256(events),
    }
    reference = BrianReferenceLIF(graph, params).run_scripted_events(
        events=events, duration_ms=duration_ms
    )
    sparse = SparseAlphaLIF(graph, params).run_events(events=events, duration_ms=duration_ms)
    reference.update(common, brian2_version=importlib.metadata.version("brian2"))
    sparse.update(common)
    comparison = compare_fixture_results(reference, sparse)
    return {
        "name": name,
        **comparison,
        "reference": {
            "spike_counts": reference["spike_counts"].tolist(),
            "spike_times_ms": [times.tolist() for times in reference["spike_times_ms"]],
        },
        "sparse": {
            "spike_counts": sparse["spike_counts"].tolist(),
            "spike_times_ms": [times.tolist() for times in sparse["spike_times_ms"]],
        },
        **common,
    }


def verify_all() -> dict:
    fixtures = [run_fixture(name) for name in REQUIRED_FIXTURES]
    return {
        "gate": "PASSED" if all(fixture["passed"] for fixture in fixtures) else "FAILED",
        "engine_ids": {
            "reference": "brian2_reference_2_5_1",
            "sparse": "sparse_alpha_lif_v1",
        },
        "brian2_version": importlib.metadata.version("brian2"),
        "time_tolerance_ms": TIME_TOLERANCE_MS,
        "fixtures": fixtures,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f"refusing to overwrite immutable receipt: {args.output}")
    receipt = verify_all()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(receipt, indent=2) + "\n")
    print(f"ENGINE_PARITY={receipt['gate']}")
    return 0 if receipt["gate"] == "PASSED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
