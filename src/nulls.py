"""
Matched null models.

Every null preserves node count, edge count, the weight multiset, and the
11,914 cell-type labels that define the trainable parameter budget. They
therefore have identical parameter count, identical FLOPs and identical memory
access volume to the measured graph. Only the edge arrangement differs.

This is what isolates "does *this* wiring carry task-relevant information" from
"does sparsity carry it". A dense baseline would answer a different question
and would confound sample efficiency with compute cost.

Three nulls:

  degree    double-edge swap. Destroys which-connects-to-which; preserves every
            neuron's in-degree and out-degree exactly.
  signshuf  permutes edge signs. Destroys the E/I assignment; preserves
            topology, weight magnitudes, and the global E/I ratio.
  er        Erdos-Renyi at matched density. Destroys degree heterogeneity and
            topology; preserves node count, edge count, weight multiset.
"""
from __future__ import annotations

import numpy as np
import scipy.sparse as sp

from substrate import Graph


def _coo_no_dupes_no_self(rows, cols, n):
    """True if (rows, cols) has no self-loops and no repeated pairs."""
    if np.any(rows == cols):
        return False
    keys = rows.astype(np.int64) * n + cols.astype(np.int64)
    return len(np.unique(keys)) == len(keys)


def degree_preserving(
    g: Graph, seed: int = 0, swaps_per_edge: int = 10, block: int = 1_000_000
) -> Graph:
    """Double-edge swap rewiring.

    Storage is W[post, pre]. Repeatedly picks edge pairs pre1->post1 and
    pre2->post2, then swaps their postsynaptic targets. Both degree sequences
    remain unchanged. A swap is rejected if it would create a self-loop or
    duplicate an existing edge, so the result stays a simple directed graph.

    Each weight stays attached to its presynaptic neuron, preserving the
    biological neurotransmitter sign as well as the global weight multiset.
    """
    rng = np.random.default_rng(seed)
    coo = g.csr.tocoo()
    rows = coo.row.astype(np.int64).copy()
    cols = coo.col.astype(np.int64).copy()
    data = coo.data.copy()
    m = len(rows)
    n = g.n

    # Existing (pre, post) pairs as a hash set, kept current as swaps land.
    keys = rows * n + cols
    edge_set = set(keys.tolist())

    target = int(swaps_per_edge * m)
    accepted = 0
    attempted = 0

    while attempted < target:
        batch = min(block, target - attempted)
        i = rng.integers(0, m, size=batch)
        j = rng.integers(0, m, size=batch)

        for k in range(batch):
            attempted += 1
            a, b = i[k], j[k]
            if a == b:
                continue
            r1, c1 = rows[a], cols[a]
            r2, c2 = rows[b], cols[b]
            # W[post, pre]. Proposed: c1->r2 and c2->r1.
            if r2 == c1 or r1 == c2:
                continue  # self-loop
            k1 = r2 * n + c1
            k2 = r1 * n + c2
            if k1 in edge_set or k2 in edge_set:
                continue  # would duplicate
            if k1 == k2:
                continue
            old1 = r1 * n + c1
            old2 = r2 * n + c2
            edge_set.discard(old1)
            edge_set.discard(old2)
            edge_set.add(k1)
            edge_set.add(k2)
            rows[a], rows[b] = r2, r1
            accepted += 1

    csr = sp.csr_matrix((data, (rows, cols)), shape=(n, n))
    csr.sort_indices()
    return g.with_csr(
        "degree",
        csr,
        {
            "kind": "null",
            "method": "double-edge swap",
            "seed": seed,
            "swaps_attempted": int(attempted),
            "swaps_accepted": int(accepted),
            "acceptance_rate": round(accepted / max(attempted, 1), 4),
            "preserves": "in-degree, out-degree, presynaptic sign, weight multiset, type labels",
            "destroys": "which-connects-to-which",
        },
    )


def sign_shuffled(g: Graph, seed: int = 0) -> Graph:
    """Permute edge signs across edges, holding topology and magnitudes fixed.

    Tests whether the *assignment* of excitation and inhibition to particular
    connections matters, as distinct from the global 61/39 edge-level ratio,
    which is preserved exactly.
    """
    rng = np.random.default_rng(seed)
    csr = g.csr.copy()
    mag = np.abs(csr.data)
    signs = np.sign(csr.data)
    rng.shuffle(signs)
    csr.data = (mag * signs).astype(csr.data.dtype)

    return g.with_csr(
        "signshuf",
        csr,
        {
            "kind": "null",
            "method": "edge-sign permutation",
            "seed": seed,
            "preserves": "topology, weight magnitudes, global E/I edge ratio, type labels",
            "destroys": "which connections are excitatory vs inhibitory",
        },
    )


def cell_sign_shuffled(g: Graph, seed: int = 0) -> Graph:
    """Shuffle biological E/I identities across neurons, not individual edges."""
    rng = np.random.default_rng(seed)
    # Unknown/zero-sign neurons cannot become an E/I source: assigning one to
    # an outgoing column would erase its weight magnitudes. Shuffle only the
    # biological E/I identities of neurons which actually emit synapses.
    new_sign = g.sign.copy()
    eligible = np.flatnonzero((g.sign != 0) & (g.out_degree() > 0))
    new_sign[eligible] = rng.permutation(new_sign[eligible])
    csr = g.csr.copy()
    csr.data = (np.abs(csr.data) * new_sign[csr.indices]).astype(csr.data.dtype)
    original_counts = {"excitatory": int((g.sign > 0).sum()), "inhibitory": int((g.sign < 0).sum())}
    edge_counts = {
        "excitatory": int((csr.data > 0).sum()),
        "inhibitory": int((csr.data < 0).sum()),
    }
    return Graph(
        name="cell_sign",
        csr=csr,
        bodies=g.bodies,
        types=g.types,
        superclass=g.superclass,
        subclass=g.subclass,
        nt=g.nt,
        sign=new_sign,
        weight_unit=g.weight_unit,
        provenance={
            "kind": "null",
            "method": "neuron-sign identity permutation",
            "seed": seed,
            "preserves": "topology, weight magnitudes, neuron-level E/I counts, type labels",
            "destroys": "assignment of E/I identity to individual presynaptic neurons",
            "original_neuron_sign_counts": original_counts,
            "measured_edge_sign_counts": edge_counts,
        },
    )


def erdos_renyi(g: Graph, seed: int = 0) -> Graph:
    """Uniform random directed graph, matched node and edge count.

    Weights are drawn from the real graph's weight multiset without
    replacement, so the weight distribution is identical and only the
    structure -- including degree heterogeneity -- is destroyed.
    """
    rng = np.random.default_rng(seed)
    n = g.n
    m = g.nnz

    # Sample distinct non-self pairs, oversampling to absorb collisions.
    chosen = np.empty(0, dtype=np.int64)
    while len(chosen) < m:
        need = m - len(chosen)
        cand = rng.integers(0, n * n, size=int(need * 1.2) + 1024, dtype=np.int64)
        cand = cand[(cand // n) != (cand % n)]  # drop self-loops
        chosen = np.unique(np.concatenate([chosen, cand]))
    chosen = rng.permutation(chosen)[:m]

    rows = (chosen // n).astype(np.int32)
    cols = (chosen % n).astype(np.int32)
    data = rng.permutation(g.csr.data.copy())

    csr = sp.csr_matrix((data, (rows, cols)), shape=(n, n))
    csr.sort_indices()
    return g.with_csr(
        "er",
        csr,
        {
            "kind": "null",
            "method": "Erdos-Renyi, matched density",
            "seed": seed,
            "preserves": "node count, edge count, weight multiset, type labels",
            "destroys": "degree heterogeneity, topology",
            "role": "destructive_sensitivity_control",
        },
    )


BUILDERS = {
    "degree": degree_preserving,
    "signshuf": sign_shuffled,
    "cell_sign": cell_sign_shuffled,
    "er": erdos_renyi,
}
