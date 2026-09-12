"""
Pathway structure and the trainable parameter budget.

Gains are per cell type, so the number of trainable parameters for an
experiment is set by how many distinct types its pathway touches -- not by the
full 11,914. A visual experiment trains far fewer, which both strengthens the
sample-efficiency claim and makes the optimisation tractable.

This module reports those counts from the real graph so E1 can be scoped from
measurement rather than assumption.
"""
from __future__ import annotations

import numpy as np

from substrate import Graph

# Superclasses forming the visual pathway, in anatomical order.
VISUAL_PATHWAY = ["ol_sensory", "ol_intrinsic", "visual_projection"]

# The brain -> body bottleneck. Shared output interface for every module.
INTERFACE = ["descending_neuron"]


def pathway_types(g: Graph, superclasses: list[str]) -> np.ndarray:
    """Distinct cell types appearing in the given superclasses."""
    m = np.isin(g.superclass, superclasses)
    return np.unique(g.types[m])


def budget(g: Graph, superclasses: list[str]) -> dict:
    """Trainable gain count for a pathway, with its per-superclass breakdown."""
    rows = []
    for sc in superclasses:
        m = g.superclass == sc
        rows.append(
            {
                "superclass": sc,
                "neurons": int(m.sum()),
                "types": int(len(np.unique(g.types[m]))),
            }
        )
    types = pathway_types(g, superclasses)
    return {
        "superclasses": rows,
        "total_neurons": sum(r["neurons"] for r in rows),
        "trainable_gains": int(len(types)),
    }


def connectivity(g: Graph, src: list[str], dst: list[str]) -> dict:
    """Edge count and density between two superclass groups."""
    si = np.flatnonzero(np.isin(g.superclass, src))
    di = np.flatnonzero(np.isin(g.superclass, dst))
    sub = g.csr[si][:, di]
    return {
        "src_neurons": len(si),
        "dst_neurons": len(di),
        "edges": int(sub.nnz),
        "density": float(sub.nnz / (len(si) * len(di))) if len(si) and len(di) else 0.0,
    }


def summarise(g: Graph) -> str:
    out = []
    vis = budget(g, VISUAL_PATHWAY)
    out.append("Visual pathway (E1 scope)")
    for r in vis["superclasses"]:
        out.append(
            f"  {r['superclass']:20s} neurons {r['neurons']:7,}  types {r['types']:5,}"
        )
    out.append(
        f"  {'TOTAL':20s} neurons {vis['total_neurons']:7,}  "
        f"trainable gains {vis['trainable_gains']:,}"
    )

    iface = budget(g, INTERFACE)
    out.append("")
    out.append("Descending interface")
    for r in iface["superclasses"]:
        out.append(
            f"  {r['superclass']:20s} neurons {r['neurons']:7,}  types {r['types']:5,}"
        )

    out.append("")
    out.append("Pathway connectivity")
    for a, b in [
        (["ol_sensory"], ["ol_intrinsic"]),
        (["ol_intrinsic"], ["visual_projection"]),
        (["visual_projection"], ["descending_neuron"]),
    ]:
        c = connectivity(g, a, b)
        out.append(
            f"  {a[0]:20s} -> {b[0]:20s} edges {c['edges']:8,}  "
            f"density {c['density']:.2e}"
        )

    out.append("")
    out.append(f"Full-graph gain budget: {len(np.unique(g.types)):,}")
    return "\n".join(out)
