"""Anatomy-only construction and persistence for the frozen hex-column core."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import scipy.sparse as sp


def select_hex_core_indices(graph, hex1, hex2) -> np.ndarray:
    """Select complete hex-coordinate neurons plus their direct VP targets."""
    hex1 = np.asarray(hex1, dtype=float)
    hex2 = np.asarray(hex2, dtype=float)
    if hex1.shape != (graph.n,) or hex2.shape != (graph.n,):
        raise ValueError("coordinate arrays must align one-to-one with graph neurons")

    hexed = ~(np.isnan(hex1) | np.isnan(hex2))
    if not hexed.any():
        raise ValueError("no complete hex coordinates found")

    reached = np.asarray(
        abs(graph.csr) @ hexed.astype(np.float32)
    ).ravel() > 0
    direct_vp = reached & (graph.superclass == "visual_projection")
    return np.flatnonzero(hexed | direct_vp)


def induced_graph(graph, selected, *, name: str):
    """Return the annotation-preserving induced graph for ``selected`` nodes."""
    from substrate import Graph

    selected = np.asarray(selected, dtype=np.int64)
    if selected.ndim != 1:
        raise ValueError("selected indices must be one-dimensional")
    if selected.size == 0:
        raise ValueError("selected indices must not be empty")
    if np.unique(selected).size != selected.size:
        raise ValueError("selected indices must be unique")
    if selected.min() < 0 or selected.max() >= graph.n:
        raise ValueError("selected index is outside the parent graph")

    provenance = {
        "kind": "anatomy-selected subgraph",
        "method": "complete hex coordinates plus direct visual_projection targets",
        "parent_graph": graph.name,
        "parent_indices": selected.tolist(),
        "matrix_contract": "W[post, pre]",
    }
    return Graph(
        name=name,
        csr=graph.csr[selected][:, selected].tocsr(),
        bodies=graph.bodies[selected],
        types=graph.types[selected],
        superclass=graph.superclass[selected],
        subclass=graph.subclass[selected],
        nt=graph.nt[selected],
        sign=graph.sign[selected],
        weight_unit=graph.weight_unit,
        provenance=provenance,
    )


def save_core(graph, path: Path) -> None:
    """Freeze a self-contained core graph without overwriting prior evidence."""
    path = Path(path)
    sidecar = path.with_suffix(".provenance.json")
    existing = [candidate for candidate in (path, sidecar) if candidate.exists()]
    if existing:
        raise FileExistsError(
            "refusing to overwrite frozen core artifact: "
            + ", ".join(str(candidate) for candidate in existing)
        )

    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        path,
        data=graph.csr.data,
        indices=graph.csr.indices,
        indptr=graph.csr.indptr,
        shape=np.asarray(graph.csr.shape, dtype=np.int64),
        bodies=graph.bodies,
        types=graph.types,
        superclass=graph.superclass,
        subclass=graph.subclass,
        nt=graph.nt,
        sign=graph.sign,
        weight_unit=np.asarray(graph.weight_unit),
    )
    sidecar.write_text(
        json.dumps(
            {
                "name": graph.name,
                "weight_unit": graph.weight_unit,
                "provenance": graph.provenance,
            },
            indent=2,
        )
        + "\n"
    )


def load_core(path: Path, *, attested_weight_unit: str | None = None):
    """Load a self-contained frozen core graph and its readable provenance."""
    from substrate import Graph

    path = Path(path)
    sidecar = path.with_suffix(".provenance.json")
    if not sidecar.exists():
        raise FileNotFoundError(f"core provenance sidecar not found: {sidecar}")

    with np.load(path, allow_pickle=False) as artifact:
        csr = sp.csr_matrix(
            (artifact["data"], artifact["indices"], artifact["indptr"]),
            shape=tuple(artifact["shape"]),
        )
        metadata = json.loads(sidecar.read_text())
        stored_unit = metadata.get("weight_unit")
        if stored_unit is None:
            if attested_weight_unit is None:
                raise ValueError("core artifact has no stored weight_unit; an attestation is required")
            stored_unit = attested_weight_unit
        return Graph(
            name=metadata["name"],
            csr=csr,
            bodies=artifact["bodies"],
            types=artifact["types"].astype(str),
            superclass=artifact["superclass"].astype(str),
            subclass=artifact["subclass"].astype(str),
            nt=artifact["nt"].astype(str),
            sign=artifact["sign"],
            weight_unit=str(stored_unit),
            provenance=metadata["provenance"],
        )
