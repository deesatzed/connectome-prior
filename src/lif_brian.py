"""Brian2 2.5.1 semantic-reference adapter for tiny deterministic networks."""
from __future__ import annotations

import importlib.metadata

import numpy as np

from dynamics import AlphaLIFParams, require_weight_unit
from substrate import Graph


BRIAN_ENGINE_ID = "brian2_reference_2_5_1"


class BrianReferenceLIF:
    """Literal Brian2 implementation of the declared alpha-LIF contract.

    This oracle is intentionally limited to small, deterministic validation
    networks. It is not an authorized full-connectome runner.
    """

    engine_id = BRIAN_ENGINE_ID

    def __init__(self, graph: Graph, params: AlphaLIFParams = AlphaLIFParams()):
        require_weight_unit(graph.weight_unit)
        params.validate()
        if importlib.metadata.version("brian2") != "2.5.1":
            raise RuntimeError("BrianReferenceLIF requires brian2==2.5.1")
        self.graph = graph
        self.params = params
        # Stored graph values are already signed millivolts. Do not rescale.
        self.recurrent_weights_mv = np.asarray(graph.csr.data, dtype=np.float64)

    def run_scripted_events(
        self,
        *,
        events: list[tuple[float, int, float]],
        duration_ms: float,
    ) -> dict:
        """Run sorted direct-voltage events and return per-neuron spike traces."""
        if duration_ms <= 0:
            raise ValueError("duration_ms must be positive")
        p = self.params
        if not np.isclose(duration_ms / p.dt_ms, round(duration_ms / p.dt_ms)):
            raise ValueError("duration_ms must be an integer number of timesteps")

        from brian2 import (
            Clock,
            Network,
            NeuronGroup,
            SpikeGeneratorGroup,
            SpikeMonitor,
            Synapses,
            mV,
            ms,
            prefs,
        )

        # The oracle intentionally uses deterministic NumPy code generation;
        # it must not probe or fall back from a platform compiler mid-test.
        prefs.codegen.target = "numpy"
        clock = Clock(dt=p.dt_ms * ms)
        namespace = {
            "v_rest": p.v_rest_mv * mV,
            "v_reset": p.v_reset_mv * mV,
            "v_threshold": p.v_threshold_mv * mV,
            "tau_m": p.tau_m_ms * ms,
            "tau_syn": p.tau_syn_ms * ms,
        }
        neurons = NeuronGroup(
            self.graph.n,
            """
            dv/dt = (v_rest - v + g) / tau_m : volt (unless refractory)
            dg/dt = -g / tau_syn : volt (unless refractory)
            rfc : second
            """,
            method="linear",
            threshold="v > v_threshold",
            reset="v = v_reset; g = 0*mV",
            refractory="rfc",
            clock=clock,
            namespace=namespace,
        )
        neurons.v = p.v_rest_mv * mV
        neurons.g = 0 * mV
        neurons.rfc = p.refractory_ms * ms

        recurrent = Synapses(
            neurons,
            neurons,
            "w : volt",
            on_pre="g += w",
            delay=p.delay_ms * ms,
            clock=clock,
        )
        coo = self.graph.csr.tocoo()
        # Brian2 2.5.1 reduces the supplied index arrays internally, so an
        # explicit connect call for an empty sparse graph is invalid.  The
        # unconnected Synapses object is the correct zero-edge representation.
        if coo.nnz:
            recurrent.connect(i=coo.col, j=coo.row)
            recurrent.w = coo.data.astype(np.float64) * mV
        else:
            recurrent.active = False

        monitored = SpikeMonitor(neurons)
        network_objects = [neurons, recurrent, monitored]
        if events:
            event_array = np.asarray(events, dtype=np.float64)
            if event_array.ndim != 2 or event_array.shape[1] != 3:
                raise ValueError("events must be (time_ms, target_index, amplitude_mv) triples")
            if np.any(event_array[:, 0] < 0) or np.any(event_array[:, 0] >= duration_ms):
                raise ValueError("event time is outside the simulation duration")
            targets = event_array[:, 1].astype(np.int64)
            if np.any(targets < 0) or np.any(targets >= self.graph.n):
                raise ValueError("event target is outside the graph")
            if not np.allclose(event_array[:, 1], targets):
                raise ValueError("event target indices must be integers")
            if np.any(np.diff(event_array[:, 0]) < 0):
                raise ValueError("events must be sorted by time")

            sources = SpikeGeneratorGroup(
                len(event_array),
                indices=np.arange(len(event_array), dtype=np.int64),
                times=event_array[:, 0] * ms,
                clock=clock,
            )
            external = Synapses(
                sources,
                neurons,
                "w : volt",
                on_pre="v_post += w",
                clock=clock,
            )
            external.connect(i=np.arange(len(event_array), dtype=np.int64), j=targets)
            external.w = event_array[:, 2] * mV
            network_objects.extend([sources, external])

        network = Network(*network_objects)
        network.run(duration_ms * ms)
        trains = monitored.spike_trains()
        return {
            "engine_id": self.engine_id,
            "codegen_target": str(prefs.codegen.target),
            "spike_counts": np.asarray(monitored.count[:], dtype=np.int64),
            "spike_times_ms": [np.asarray(trains[index] / ms) for index in range(self.graph.n)],
        }
