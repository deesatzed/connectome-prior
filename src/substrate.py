"""
Read-only access to the MaleCNS connectome graph.

The graph lives in the upstream open-source `flycoinrh` checkout and is never
modified here. Connectome data is CC-BY 4.0 (HHMI Janelia FlyEM, Cambridge
Connectomics, Google Research) and is not redistributed by this project.

A Graph carries the sparse signed adjacency plus the per-neuron annotations
that define cell type, superclass and neurotransmitter. Null models are
generated from a Graph and share its annotation arrays: only `csr` differs.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import scipy.sparse as sp

# Upstream open-source input. Read-only; not ours, never written to.
UPSTREAM_GRAPH = Path("/Volumes/WS4TB/cosflyBU/flycoinrh/build/graph.npz")

ROOT = Path(__file__).resolve().parent.parent
GRAPHS_DIR = ROOT / "graphs"
RESULTS_DIR = ROOT / "results"

# Expected structure of the real graph, asserted on load so that a changed
# upstream build fails loudly instead of silently altering every experiment.
EXPECTED_N = 165_122
EXPECTED_NNZ = 10_228_000


@dataclass(frozen=True)
class Graph:
    """A signed sparse connectome and its per-neuron annotations.

    `csr` is (n, n) with rows = postsynaptic, cols = presynaptic, matching the
    upstream build. Values are signed synaptic weights: sign comes from the
    presynaptic neuron's predicted neurotransmitter, magnitude from the EM
    synapse count after the upstream builder has converted each raw synapse to
    0.275 mV. ``weight_unit`` is explicit so an engine cannot apply that scale
    a second time.
    """

    name: str
    csr: sp.csr_matrix
    bodies: np.ndarray
    types: np.ndarray
    superclass: np.ndarray
    subclass: np.ndarray
    nt: np.ndarray
    sign: np.ndarray
    weight_unit: str
    provenance: dict

    @property
    def n(self) -> int:
        return self.csr.shape[0]

    @property
    def nnz(self) -> int:
        return self.csr.nnz

    def in_degree(self) -> np.ndarray:
        """Number of presynaptic partners per neuron (row counts)."""
        return np.diff(self.csr.indptr).astype(np.int64)

    def out_degree(self) -> np.ndarray:
        """Number of postsynaptic targets per neuron (column counts)."""
        return np.bincount(self.csr.indices, minlength=self.n).astype(np.int64)

    def type_code(self) -> tuple[np.ndarray, np.ndarray]:
        """(unique type names, per-neuron index into them)."""
        return np.unique(self.types, return_inverse=True)

    def edge_sign_counts(self) -> dict:
        """Edge counts by sign of the stored weight."""
        d = self.csr.data
        return {
            "excitatory": int((d > 0).sum()),
            "inhibitory": int((d < 0).sum()),
            "zero": int((d == 0).sum()),
        }

    def weight_fingerprint(self) -> str:
        """Hash of the sorted weight multiset.

        Invariant under any pure rewiring or permutation of edges, so a null
        that preserves weights must reproduce the real graph's fingerprint.
        """
        w = np.sort(self.csr.data.astype(np.float32))
        return hashlib.sha256(w.tobytes()).hexdigest()[:16]

    def with_csr(self, name: str, csr: sp.csr_matrix, provenance: dict) -> "Graph":
        """A sibling graph: same annotations, different wiring."""
        return replace(self, name=name, csr=csr.tocsr(), provenance=provenance)


def load_real(path: Path = UPSTREAM_GRAPH, verify: bool = True) -> Graph:
    """Load the measured connectome from the upstream build."""
    if not path.exists():
        raise FileNotFoundError(
            f"Upstream graph not found: {path}\n"
            "Build it in the flycoinrh checkout first (see flyDLinfo.md)."
        )

    z = np.load(path, allow_pickle=False)
    csr = sp.csr_matrix(
        (z["data"], z["indices"], z["indptr"]), shape=tuple(z["shape"])
    )

    g = Graph(
        name="real",
        csr=csr,
        bodies=z["bodies"],
        types=z["types"].astype(str),
        superclass=z["superclass"].astype(str),
        subclass=z["subclass"].astype(str),
        nt=z["nt"].astype(str),
        sign=z["sign"],
        weight_unit="signed_mV",
        provenance={
            "source": "MaleCNS v1.0 minconf-0.5, via flycoinrh build_graph.py",
            "upstream_path": str(path),
            "license": "CC-BY 4.0 (HHMI Janelia FlyEM, Cambridge Connectomics, Google Research)",
            "kind": "measured",
        },
    )

    if verify:
        if g.n != EXPECTED_N or g.nnz != EXPECTED_NNZ:
            raise ValueError(
                f"Upstream graph changed: got n={g.n:,} nnz={g.nnz:,}, "
                f"expected n={EXPECTED_N:,} nnz={EXPECTED_NNZ:,}. "
                "Every frozen null and result is invalidated; rebuild Phase 0."
            )
    return g


def save(g: Graph, path: Path) -> None:
    """Persist a graph's wiring and its provenance.

    Annotations are not duplicated per null -- they are reattached from the
    real graph on load. Provenance is stored as JSON so a reloaded null can
    attest to the seed and swap budget it was built with.
    """
    import json

    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        path,
        data=g.csr.data,
        indices=g.csr.indices,
        indptr=g.csr.indptr,
        shape=np.array(g.csr.shape, dtype=np.int64),
        weight_unit=np.asarray(g.weight_unit),
    )
    path.with_suffix(".provenance.json").write_text(
        json.dumps(
            {"name": g.name, "weight_unit": g.weight_unit, "provenance": g.provenance},
            indent=2,
        )
    )


def load_null(name: str, real: Graph, path: Path | None = None) -> Graph:
    """Load a previously frozen null, reattaching the real graph's annotations."""
    path = path or (GRAPHS_DIR / f"{name}.npz")
    import json

    z = np.load(path, allow_pickle=False)
    csr = sp.csr_matrix(
        (z["data"], z["indices"], z["indptr"]), shape=tuple(z["shape"])
    )
    prov = {"loaded_from": str(path)}
    side = path.with_suffix(".provenance.json")
    if side.exists():
        prov.update(json.loads(side.read_text())["provenance"])
    return real.with_csr(name, csr, prov)
