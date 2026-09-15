"""
Phase 0 verification gate.

Every null must differ from the measured connectome in exactly one respect and
match it in all others. A null that fails any check invalidates every
experiment built on it, so this runs as a gate before E1 rather than as a
diagnostic afterwards.

Checks are declared per graph as (name, predicate) and every one must pass.
There is no partial credit and no check is skipped on failure.
"""
from __future__ import annotations

import numpy as np

from substrate import Graph


def _magnitude_fingerprint(g: Graph) -> str:
    """Hash of the sorted |weight| multiset, for sign-permuting nulls."""
    import hashlib

    w = np.sort(np.abs(g.csr.data).astype(np.float32))
    return hashlib.sha256(w.tobytes()).hexdigest()[:16]


class Check:
    def __init__(self, name: str, ok: bool, detail: str):
        self.name, self.ok, self.detail = name, ok, detail

    def __repr__(self):
        return f"{'PASS' if self.ok else 'FAIL'}  {self.name:34s} {self.detail}"


def _structural(g: Graph, real: Graph) -> list[Check]:
    """Checks every graph must satisfy, null or not."""
    coo = g.csr.tocoo()
    keys = coo.row.astype(np.int64) * g.n + coo.col.astype(np.int64)
    real_self_loops = int((real.csr.tocoo().row == real.csr.tocoo().col).sum())

    # signshuf permutes signs, so it preserves the magnitude multiset rather
    # than the signed one. Every other graph preserves signed weights.
    if g.name in {"signshuf", "cell_sign"}:
        axis, fp = "magnitudes", _magnitude_fingerprint
    else:
        axis, fp = "signed", lambda x: x.weight_fingerprint()

    return [
        Check(
            "node count matches",
            g.n == real.n,
            f"{g.n:,} vs {real.n:,}",
        ),
        Check(
            "edge count matches",
            g.nnz == real.nnz,
            f"{g.nnz:,} vs {real.nnz:,}",
        ),
        Check(
            "no self-loops introduced",
            int((coo.row == coo.col).sum()) <= real_self_loops,
            f"{int((coo.row == coo.col).sum()):,} vs {real_self_loops:,} in real",
        ),
        Check(
            "no duplicate edges",
            len(np.unique(keys)) == len(keys),
            f"{len(keys) - len(np.unique(keys)):,} dupes",
        ),
        Check(
            f"weight multiset preserved ({axis})",
            fp(g) == fp(real),
            f"{fp(g)} vs {fp(real)}",
        ),
        Check(
            "annotation arrays match elementwise",
            all(
                np.array_equal(getattr(g, field), getattr(real, field))
                for field in ("bodies", "types", "superclass", "subclass", "nt")
            ),
            "bodies, types, superclass, subclass, nt",
        ),
    ]


def _degree_null(g: Graph, real: Graph) -> list[Check]:
    """degree: must preserve both degree sequences exactly, and rewire."""
    same_out = np.array_equal(g.out_degree(), real.out_degree())
    same_in = np.array_equal(g.in_degree(), real.in_degree())

    # Must actually have moved: overlap with the real edge set should be small.
    a = set((real.csr.tocoo().row.astype(np.int64) * real.n
             + real.csr.tocoo().col.astype(np.int64)).tolist())
    b = (g.csr.tocoo().row.astype(np.int64) * g.n
         + g.csr.tocoo().col.astype(np.int64))
    overlap = np.fromiter((k in a for k in b.tolist()), dtype=bool, count=len(b))
    frac = overlap.mean()

    acc = g.provenance.get("acceptance_rate", 0.0)
    attempted = g.provenance.get("swaps_attempted", 0)
    coo = g.csr.tocoo()
    biological_sign = np.array_equal(np.sign(coo.data), real.sign[coo.col])

    return [
        Check("out-degree preserved exactly", same_out, "elementwise"),
        Check("in-degree preserved exactly", same_in, "elementwise"),
        Check(
            "presynaptic sign remains biological",
            biological_sign,
            "sign(weight) == sign[presynaptic neuron]",
        ),
        Check(
            "rewiring is substantial",
            frac < 0.05,
            f"{frac:.4%} of edges still in original position",
        ),
        Check(
            "swap budget >= 10x nnz",
            attempted >= 10 * real.nnz,
            f"{attempted:,} attempted, acceptance {acc:.2%}",
        ),
    ]


def _signshuf_null(g: Graph, real: Graph) -> list[Check]:
    """signshuf: topology identical, sign assignment destroyed."""
    same_pattern = (
        np.array_equal(g.csr.indices, real.csr.indices)
        and np.array_equal(g.csr.indptr, real.csr.indptr)
    )
    gs, rs = g.edge_sign_counts(), real.edge_sign_counts()
    same_ratio = gs == rs
    moved = float((np.sign(g.csr.data) != np.sign(real.csr.data)).mean())

    return [
        Check("topology identical", same_pattern, "indices and indptr"),
        Check(
            "global E/I edge ratio preserved",
            same_ratio,
            f"{gs['excitatory']:,}E / {gs['inhibitory']:,}I",
        ),
        Check(
            "sign assignment destroyed",
            moved > 0.3,
            f"{moved:.1%} of edges changed sign",
        ),
        Check(
            "magnitudes untouched",
            np.array_equal(np.abs(g.csr.data), np.abs(real.csr.data)),
            "elementwise |w|",
        ),
    ]


def _cell_sign_null(g: Graph, real: Graph) -> list[Check]:
    """cell_sign: source-neuron identity changes, never edge-by-edge signs."""
    same_pattern = np.array_equal(g.csr.indices, real.csr.indices) and np.array_equal(g.csr.indptr, real.csr.indptr)
    coo = g.csr.tocoo()
    source_consistent = np.array_equal(np.sign(coo.data), g.sign[coo.col])
    same_neuron_counts = np.array_equal(np.sort(g.sign), np.sort(real.sign))
    edge_counts = g.edge_sign_counts()
    return [
        Check("topology identical", same_pattern, "indices and indptr"),
        Check("one sign per presynaptic neuron", source_consistent, "sign(weight) == shuffled sign[source]"),
        Check("neuron-level E/I counts preserved", same_neuron_counts, "sorted neuron signs"),
        Check("edge-level E/I counts measured", True, f"{edge_counts['excitatory']}E / {edge_counts['inhibitory']}I"),
    ]


def _er_null(g: Graph, real: Graph) -> list[Check]:
    """er: degree heterogeneity must be gone."""
    od = g.out_degree()
    rod = real.out_degree()
    return [
        Check(
            "degree heterogeneity reduced",
            od.std() < rod.std() / 2,
            f"std {od.std():.1f} vs real {rod.std():.1f}",
        ),
        Check(
            "max degree reduced",
            od.max() < rod.max() / 2,
            f"max {od.max():,} vs real {rod.max():,}",
        ),
        Check(
            "mean degree matches",
            abs(od.mean() - rod.mean()) < 1e-6,
            f"{od.mean():.2f} vs {rod.mean():.2f}",
        ),
    ]


SPECIFIC = {
    "degree": _degree_null,
    "signshuf": _signshuf_null,
    "cell_sign": _cell_sign_null,
    "er": _er_null,
}


def verify(g: Graph, real: Graph) -> list[Check]:
    checks = _structural(g, real)
    if g.name in SPECIFIC:
        checks += SPECIFIC[g.name](g, real)
    return checks


def report(checks: list[Check], label: str) -> bool:
    passed = sum(c.ok for c in checks)
    print(f"\n{label}  [{passed}/{len(checks)}]")
    for c in checks:
        print("   ", c)
    return all(c.ok for c in checks)
