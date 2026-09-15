"""Bounded sparse implementation of the declared alpha-LIF dynamics.

This is the production-side engine.  It deliberately stores only the sparse
presynaptic columns needed when a neuron fires; it never constructs an ``N x
N`` dense adjacency or a dense delayed-event buffer.
"""
from __future__ import annotations

from collections import defaultdict

import numpy as np
import scipy.sparse as sp

from dynamics import AlphaLIFParams, require_weight_unit
from substrate import Graph


SPARSE_ENGINE_ID = "sparse_alpha_lif_v1"


def advance_alpha_lif(
    v_mv: np.ndarray, g_mv: np.ndarray, params: AlphaLIFParams
) -> tuple[np.ndarray, np.ndarray]:
    """Advance the passive alpha-LIF state one fixed timestep exactly."""
    params.validate()
    v = np.asarray(v_mv, dtype=np.float64)
    g = np.asarray(g_mv, dtype=np.float64)
    if v.shape != g.shape:
        raise ValueError("v_mv and g_mv must have identical shapes")
    e_m = np.exp(-params.dt_ms / params.tau_m_ms)
    e_s = np.exp(-params.dt_ms / params.tau_syn_ms)
    next_v = (
        params.v_rest_mv
        + (v - params.v_rest_mv) * e_m
        + g
        * params.tau_syn_ms
        / (params.tau_syn_ms - params.tau_m_ms)
        * (e_s - e_m)
    )
    return next_v, g * e_s


class SparseAlphaLIF:
    """Sparse, fixed-clock alpha-LIF simulator with bounded delayed events."""

    engine_id = SPARSE_ENGINE_ID

    def __init__(self, graph: Graph, params: AlphaLIFParams = AlphaLIFParams()):
        require_weight_unit(graph.weight_unit)
        params.validate()
        if graph.csr.shape != (graph.n, graph.n):
            raise ValueError("graph adjacency must be square")
        self.graph = graph
        self.params = params
        # CSC columns are outgoing synapses (rows=postsynaptic, cols=source).
        self.csc: sp.csc_matrix = graph.csr.tocsc(copy=True)

    def run_events(
        self,
        *,
        events: list[tuple[float, int, float]],
        duration_ms: float,
        gains: np.ndarray | None = None,
    ) -> dict:
        """Run deterministic direct-voltage events for a bounded duration.

        ``gains`` is an explicit outgoing multiplier for every source neuron.
        It is intentionally applied only as a source fires, rather than
        materialising a reweighted connectome.
        """
        p = self.params
        steps = self._duration_steps(duration_ms)
        event_schedule = self._schedule_events(events, steps)
        gain_by_neuron = self._validate_gains(gains)
        delay_steps = int(round(p.delay_ms / p.dt_ms))

        v = np.full(self.graph.n, p.v_rest_mv, dtype=np.float64)
        g = np.zeros(self.graph.n, dtype=np.float64)
        refractory_until = np.zeros(self.graph.n, dtype=np.int64)
        spike_times: list[list[float]] = [[] for _ in range(self.graph.n)]
        # Each bucket contains sparse (postsynaptic indices, amplitudes) chunks.
        pending: dict[int, list[tuple[np.ndarray, np.ndarray]]] = defaultdict(list)

        for step in range(steps):
            active = refractory_until <= step
            if np.any(active):
                next_v, next_g = advance_alpha_lif(v[active], g[active], p)
                v[active] = next_v
                g[active] = next_g

            fired = np.flatnonzero(active & (v > p.v_threshold_mv))
            if fired.size:
                time_ms = step * p.dt_ms
                for source in fired:
                    spike_times[int(source)].append(time_ms)
                    start, stop = self.csc.indptr[source : source + 2]
                    if start != stop:
                        targets = self.csc.indices[start:stop]
                        values = self.csc.data[start:stop].astype(np.float64, copy=False)
                        pending[step + delay_steps].append(
                            (targets, values * gain_by_neuron[source])
                        )
                v[fired] = p.v_reset_mv
                g[fired] = 0.0
                refractory_until[fired] = step + int(round(p.refractory_ms / p.dt_ms))

            # Arrival occurs after threshold/reset at this clock tick, matching
            # the direct synaptic update stage used by the Brian reference.
            for targets, values in pending.pop(step, ()):
                np.add.at(g, targets, values)
            for target, amplitude in event_schedule.get(step, ()):
                # Brian2's ``unless refractory`` state is protected from this
                # direct event pathway until the refractory interval ends.
                if refractory_until[target] <= step:
                    v[target] += amplitude

        return {
            "engine_id": self.engine_id,
            "spike_counts": np.asarray([len(times) for times in spike_times], dtype=np.int64),
            "spike_times_ms": [np.asarray(times, dtype=np.float64) for times in spike_times],
            "outgoing_gain_by_neuron": gain_by_neuron,
        }

    def _duration_steps(self, duration_ms: float) -> int:
        if duration_ms <= 0:
            raise ValueError("duration_ms must be positive")
        steps = duration_ms / self.params.dt_ms
        if not np.isclose(steps, round(steps), rtol=0.0, atol=1e-9):
            raise ValueError("duration_ms must be an integer number of timesteps")
        return int(round(steps))

    def _schedule_events(
        self, events: list[tuple[float, int, float]], steps: int
    ) -> dict[int, list[tuple[int, float]]]:
        scheduled: dict[int, list[tuple[int, float]]] = defaultdict(list)
        previous_step = -1
        for event in events:
            if len(event) != 3:
                raise ValueError("events must be (time_ms, target_index, amplitude_mv) triples")
            time_ms, target, amplitude = event
            step = time_ms / self.params.dt_ms
            if not np.isclose(step, round(step), rtol=0.0, atol=1e-9):
                raise ValueError("event time must be an integer number of timesteps")
            step = int(round(step))
            if step < 0 or step >= steps:
                raise ValueError("event time is outside the simulation duration")
            if step < previous_step:
                raise ValueError("events must be sorted by time")
            previous_step = step
            if int(target) != target or target < 0 or target >= self.graph.n:
                raise ValueError("event target is outside the graph")
            scheduled[step].append((int(target), float(amplitude)))
        return scheduled

    def _validate_gains(self, gains: np.ndarray | None) -> np.ndarray:
        if gains is None:
            return np.ones(self.graph.n, dtype=np.float64)
        gain_by_neuron = np.asarray(gains, dtype=np.float64)
        if gain_by_neuron.shape != (self.graph.n,):
            raise ValueError("gains must provide exactly one value per source neuron")
        if not np.all(np.isfinite(gain_by_neuron)):
            raise ValueError("gains must be finite")
        return gain_by_neuron
