"""
Legacy instantaneous LIF dynamics retained only for historical reproduction.

Written standalone rather than imported from the upstream flycoinrh checkout so
that this project controls the dynamics exactly and every graph is guaranteed
to run under the same code path. The parameterisation follows Shiu et al. 2024
as flycoinrh does: uniform passive parameters, sign from predicted
neurotransmitter, and per-cell-type gains as the only trainable quantity.

The single free scalar `w_syn` is NOT tuned to any reported metric. E2 sweeps
it and reports the regime width; E1 fixes it at the same value for every graph
so that it cannot favour one.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import scipy.sparse as sp

from substrate import Graph


@dataclass(frozen=True)
class Params:
    v_rest: float = -52.0     # mV
    v_thresh: float = -45.0   # mV
    v_reset: float = -52.0    # mV
    tau_m: float = 20.0       # ms
    refractory: float = 2.2   # ms
    dt: float = 0.2           # ms
    w_syn: float = 0.275      # mV per synapse (Shiu et al. 2024)


class LegacyInstantLIF:
    """Historical instantaneous-voltage simulator, not a scientific engine.

    Cost scales with the number of neurons that actually spike, not with the
    population, because propagation is a gather over the CSC columns of the
    neurons that fired.
    """

    engine_id = "legacy_instant_lif_invalid_v1"

    def __init__(self, g: Graph, p: Params = Params()):
        self.g = g
        self.p = p
        # CSC column j = every postsynaptic target of presynaptic neuron j.
        csc = g.csr.tocsc()
        self.indptr = csc.indptr
        self.indices = csc.indices
        self.wdata = (csc.data * p.w_syn).astype(np.float32)

        self.n = g.n
        self.type_names, self.type_code = g.type_code()
        self.decay = np.float32(np.exp(-p.dt / p.tau_m))
        self.refr_steps = int(np.ceil(p.refractory / p.dt))

    def scientific_receipt(self) -> dict:
        """Fail closed: historical dynamics cannot produce new evidence."""
        raise PermissionError(
            "legacy instant LIF cannot emit scientific receipts; "
            "use an explicitly selected repaired engine"
        )

    def run(
        self,
        drive: dict,
        steps: int,
        gains: np.ndarray | None = None,
        record: dict | None = None,
        seed: int = 0,
        burn_in: int = 0,
    ) -> dict:
        """Simulate, returning mean firing rate (Hz) per recorded population.

        drive   {index_tuple: rate_hz_array} external Poisson input
        gains   (n_types,) multipliers on each type's OUTGOING weights
        record  {name: index_array} populations to report
        burn_in steps to run before recording, so transients are excluded
        """
        p = self.p
        rng = np.random.default_rng(seed)
        n = self.n

        v = np.full(n, p.v_rest, dtype=np.float32)
        refr = np.zeros(n, dtype=np.int32)

        if gains is None:
            gain_per_neuron = np.ones(n, dtype=np.float32)
        else:
            gain_per_neuron = np.asarray(gains, dtype=np.float32)[self.type_code]

        # External drive as per-step spike probability.
        idx_parts, p_parts = [], []
        for k, r in drive.items():
            ii = np.asarray(k, dtype=np.int64)
            rr = np.asarray(r, dtype=np.float32)
            if rr.ndim == 0:
                rr = np.full(len(ii), float(rr), dtype=np.float32)
            idx_parts.append(ii)
            p_parts.append(np.clip(rr * p.dt / 1000.0, 0.0, 1.0))
        ext_idx = (
            np.concatenate(idx_parts) if idx_parts else np.array([], dtype=np.int64)
        )
        ext_p = (
            np.concatenate(p_parts).astype(np.float32)
            if p_parts
            else np.array([], dtype=np.float32)
        )

        record = record or {}
        counts = {k: 0 for k in record}
        counts["_total"] = 0
        recorded_steps = 0

        for t in range(steps + burn_in):
            v *= self.decay
            v += (1.0 - self.decay) * p.v_rest

            if len(ext_idx):
                hit = ext_idx[rng.random(len(ext_idx)) < ext_p]
                if len(hit):
                    # External Poisson events represent sensory spikes. Force
                    # eligible input neurons to threshold rather than treating
                    # the event as a weak synaptic input competing with the
                    # recurrent network.
                    hit = hit[refr[hit] <= 0]
                    v[hit] = p.v_thresh

            active = refr <= 0
            fired = np.flatnonzero((v >= p.v_thresh) & active)

            if len(fired):
                v[fired] = p.v_reset
                refr[fired] = self.refr_steps
                # Gather every target of every neuron that fired.
                starts = self.indptr[fired]
                ends = self.indptr[fired + 1]
                lens = ends - starts
                nz = lens > 0
                if nz.any():
                    f2 = fired[nz]
                    s2, l2 = starts[nz], lens[nz]
                    total = int(l2.sum())
                    if total:
                        pos = np.repeat(s2, l2) + (
                            np.arange(total) - np.repeat(np.cumsum(l2) - l2, l2)
                        )
                        tgt = self.indices[pos]
                        amt = self.wdata[pos] * np.repeat(
                            gain_per_neuron[f2], l2
                        )
                        np.add.at(v, tgt, amt)

            refr -= 1

            if t >= burn_in:
                recorded_steps += 1
                counts["_total"] += len(fired)
                if record:
                    mask = np.zeros(n, dtype=bool)
                    mask[fired] = True
                    for name, idx in record.items():
                        counts[name] += int(mask[idx].sum())

        secs = recorded_steps * p.dt / 1000.0
        out = {}
        for name, idx in record.items():
            out[name] = counts[name] / max(len(idx), 1) / max(secs, 1e-9)
        out["_total_hz"] = counts["_total"] / n / max(secs, 1e-9)
        return out

    def population_rates(
        self, drive, steps, populations, gains=None, seed=0, burn_in=0
    ) -> np.ndarray:
        """Per-neuron firing rates for one population, as a feature vector."""
        p = self.p
        rng = np.random.default_rng(seed)
        n = self.n
        v = np.full(n, p.v_rest, dtype=np.float32)
        refr = np.zeros(n, dtype=np.int32)
        gpn = (
            np.ones(n, dtype=np.float32)
            if gains is None
            else np.asarray(gains, dtype=np.float32)[self.type_code]
        )

        idx_parts, p_parts = [], []
        for k, r in drive.items():
            ii = np.asarray(k, dtype=np.int64)
            rr = np.asarray(r, dtype=np.float32)
            idx_parts.append(ii)
            p_parts.append(np.clip(rr * p.dt / 1000.0, 0.0, 1.0))
        ext_idx = np.concatenate(idx_parts)
        ext_p = np.concatenate(p_parts).astype(np.float32)

        spike_count = np.zeros(len(populations), dtype=np.int64)
        recorded = 0
        for t in range(steps + burn_in):
            v *= self.decay
            v += (1.0 - self.decay) * p.v_rest
            hit = ext_idx[rng.random(len(ext_idx)) < ext_p]
            if len(hit):
                hit = hit[refr[hit] <= 0]
                v[hit] = p.v_thresh
            fired = np.flatnonzero((v >= p.v_thresh) & (refr <= 0))
            if len(fired):
                v[fired] = p.v_reset
                refr[fired] = self.refr_steps
                starts = self.indptr[fired]
                lens = self.indptr[fired + 1] - starts
                nz = lens > 0
                if nz.any():
                    f2, s2, l2 = fired[nz], starts[nz], lens[nz]
                    total = int(l2.sum())
                    if total:
                        pos = np.repeat(s2, l2) + (
                            np.arange(total) - np.repeat(np.cumsum(l2) - l2, l2)
                        )
                        np.add.at(
                            v,
                            self.indices[pos],
                            self.wdata[pos] * np.repeat(gpn[f2], l2),
                        )
            refr -= 1
            if t >= burn_in:
                recorded += 1
                m = np.zeros(n, dtype=bool)
                m[fired] = True
                spike_count += m[populations]
        secs = recorded * p.dt / 1000.0
        return (spike_count / max(secs, 1e-9)).astype(np.float32)


# Compatibility alias for historical scripts only. New evidence-producing
# runners must name a repaired engine explicitly.
LIF = LegacyInstantLIF
