#!/usr/bin/env python3
"""Build the frozen v1 anatomy-selected hex-column core artifact."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd

from hex_core import induced_graph, save_core, select_hex_core_indices
from retina import ANNOTATIONS
from substrate import GRAPHS_DIR, RESULTS_DIR, UPSTREAM_GRAPH, load_real


CORE_NAME = "hex_core_v1"
CORE_PATH = GRAPHS_DIR / f"{CORE_NAME}.npz"
MANIFEST_PATH = RESULTS_DIR / f"{CORE_NAME}_manifest.json"
EXPECTED = {
    "nodes": 27_954,
    "edges": 250_592,
    "coordinate_neurons": 23_720,
    "direct_visual_projection_targets": 4_234,
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def aligned_hex_coordinates(graph, annotations: Path = ANNOTATIONS):
    table = (
        pd.read_feather(
            annotations,
            columns=["bodyId", "assignedOlHex1", "assignedOlHex2"],
        )
        .drop_duplicates("bodyId")
        .set_index("bodyId")
    )
    aligned = table.reindex(graph.bodies)
    return (
        aligned["assignedOlHex1"].to_numpy(dtype=float),
        aligned["assignedOlHex2"].to_numpy(dtype=float),
    )


def source_sign_mismatches(graph) -> int:
    expected_sign = graph.sign[graph.csr.indices]
    return int(np.count_nonzero(np.sign(graph.csr.data) != expected_sign))


def refuse_existing_outputs() -> None:
    candidates = (
        CORE_PATH,
        CORE_PATH.with_suffix(".provenance.json"),
        MANIFEST_PATH,
    )
    existing = [str(path) for path in candidates if path.exists()]
    if existing:
        raise FileExistsError(
            "refusing to overwrite frozen v1 outputs: " + ", ".join(existing)
        )


def main() -> int:
    refuse_existing_outputs()
    real = load_real()
    hex1, hex2 = aligned_hex_coordinates(real)
    selected = select_hex_core_indices(real, hex1, hex2)

    coordinate_mask = ~(np.isnan(hex1) | np.isnan(hex2))
    reached = np.asarray(
        abs(real.csr) @ coordinate_mask.astype(np.float32)
    ).ravel() > 0
    direct_vp = reached & (real.superclass == "visual_projection")

    core = induced_graph(real, selected, name=CORE_NAME)
    counts = {
        "nodes": int(core.n),
        "edges": int(core.nnz),
        "coordinate_neurons": int(coordinate_mask.sum()),
        "direct_visual_projection_targets": int(direct_vp.sum()),
    }
    if counts != EXPECTED:
        raise ValueError(f"frozen count mismatch: got {counts}, expected {EXPECTED}")

    mismatches = source_sign_mismatches(core)
    if mismatches:
        raise ValueError(
            f"W[post, pre] source-sign verification failed: {mismatches} mismatches"
        )

    core.provenance.update(
        {
            "version": 1,
            "selection_rule": (
                "all neurons with complete assignedOlHex1/assignedOlHex2 plus "
                "directly reached visual_projection targets"
            ),
            "upstream_graph_path": str(UPSTREAM_GRAPH),
            "annotations_path": str(ANNOTATIONS),
            "counts": counts,
            "source_sign_mismatches": mismatches,
        }
    )
    save_core(core, CORE_PATH)

    sidecar = CORE_PATH.with_suffix(".provenance.json")
    manifest = {
        "gate": "PASSED",
        "core": CORE_NAME,
        "matrix_contract": "W[post, pre]",
        "counts": counts,
        "expected_counts": EXPECTED,
        "source_sign_mismatches": mismatches,
        "artifacts": {
            "graph": str(CORE_PATH),
            "provenance": str(sidecar),
        },
        "sha256": {
            "graph": sha256_file(CORE_PATH),
            "provenance": sha256_file(sidecar),
            "upstream_graph": sha256_file(UPSTREAM_GRAPH),
            "annotations": sha256_file(ANNOTATIONS),
        },
        "sources": {
            "upstream_graph": str(UPSTREAM_GRAPH),
            "annotations": str(ANNOTATIONS),
        },
    }
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n")
    print(
        "CORE_GATE=PASSED "
        f"nodes={core.n} edges={core.nnz} "
        f"coordinate_neurons={counts['coordinate_neurons']} "
        f"direct_vp={counts['direct_visual_projection_targets']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
