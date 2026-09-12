"""Conservative soft memory gate for LIF plans before process launch."""
from __future__ import annotations


SOFT_LIMIT_MIB = 6144
SAFETY_FACTOR = 2.5


class ResourcePreflightError(RuntimeError):
    """The requested plan cannot be launched under the declared safety policy."""


def preflight_lif(*, nodes: int, edges: int, steps: int, dense_connectivity: bool = False) -> dict:
    """Estimate sparse LIF resident memory without allocating any workload arrays."""
    if min(nodes, edges, steps) < 0:
        raise ValueError("nodes, edges, and steps must be non-negative")
    if dense_connectivity:
        raise ResourcePreflightError("dense N x N connectivity is prohibited")
    mib = 1024 * 1024
    # CSC indices/data plus copies/transient construction, eight float/int bytes.
    connectivity = edges * 24 / mib
    # v, g, refractory, spike counts, gains, and temporary vector updates.
    neuron_state = nodes * 64 / mib
    # Bounded delay buckets: a conservative maximum of one sparse arrival per
    # edge, or one event per neuron-time slot, whichever is smaller.
    delay_events = min(edges, nodes * steps) * 24 / mib
    workspace = (nodes * 32 + edges * 8) / mib
    raw = connectivity + neuron_state + delay_events + workspace
    estimated = raw * SAFETY_FACTOR
    components = {
        "connectivity": round(connectivity, 3),
        "neuron_state": round(neuron_state, 3),
        "delay_events": round(delay_events, 3),
        "workspace": round(workspace, 3),
        "safety_factor": SAFETY_FACTOR,
    }
    if estimated > SOFT_LIMIT_MIB:
        raise ResourcePreflightError(
            f"estimated peak {estimated:.1f} MiB exceeds {SOFT_LIMIT_MIB} MiB soft limit"
        )
    return {
        "status": "PASSED",
        "soft_limit_mib": SOFT_LIMIT_MIB,
        "estimated_peak_mib": round(estimated, 3),
        "components_mib": components,
        "assumptions": "sparse CSC, bounded event buckets, no dense adjacency",
    }
