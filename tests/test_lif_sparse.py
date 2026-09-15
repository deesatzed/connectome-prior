"""Unit tests for the bounded sparse alpha-LIF production engine."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import scipy.sparse as sp


SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from dynamics import AlphaLIFParams, SIGNED_MV, WeightUnitError  # noqa: E402
from substrate import Graph  # noqa: E402


def two_neuron_graph(weight: float = 0.275, weight_unit: str = SIGNED_MV) -> Graph:
    # W[post, pre]: neuron 0 reaches neuron 1.
    return Graph(
        name="fixture",
        csr=sp.csr_matrix(
            (np.array([weight], dtype=np.float32), (np.array([1]), np.array([0]))),
            shape=(2, 2),
        ),
        bodies=np.array([1, 2]),
        types=np.array(["source", "target"]),
        superclass=np.array(["fixture", "fixture"]),
        subclass=np.array(["fixture", "fixture"]),
        nt=np.array(["acetylcholine", "acetylcholine"]),
        sign=np.array([1.0, 1.0], dtype=np.float32),
        weight_unit=weight_unit,
        provenance={"kind": "fixture"},
    )


class SparseAlphaLIFTests(unittest.TestCase):
    def test_exact_single_step_matches_the_alpha_lif_solution(self) -> None:
        from lif_sparse import advance_alpha_lif

        params = AlphaLIFParams()
        v = np.array([-50.0])
        g = np.array([2.0])
        next_v, next_g = advance_alpha_lif(v, g, params)

        e_m = np.exp(-params.dt_ms / params.tau_m_ms)
        e_s = np.exp(-params.dt_ms / params.tau_syn_ms)
        expected_v = params.v_rest_mv + (v - params.v_rest_mv) * e_m + (
            g * params.tau_syn_ms / (params.tau_syn_ms - params.tau_m_ms) * (e_s - e_m)
        )
        np.testing.assert_allclose(next_v, expected_v)
        np.testing.assert_allclose(next_g, g * e_s)

    def test_constructor_rejects_ambiguous_graph_unit(self) -> None:
        from lif_sparse import SparseAlphaLIF

        with self.assertRaises(WeightUnitError):
            SparseAlphaLIF(two_neuron_graph(weight_unit="raw_synapse_count"))

    def test_stored_weights_stay_sparse_and_are_not_rescaled(self) -> None:
        from lif_sparse import SparseAlphaLIF

        simulator = SparseAlphaLIF(two_neuron_graph())

        self.assertEqual(simulator.csc.shape, (2, 2))
        self.assertEqual(simulator.csc.nnz, 1)
        np.testing.assert_allclose(simulator.csc.data, [0.275], rtol=1e-6)
        self.assertFalse(hasattr(simulator, "dense_adjacency"))

    def test_scripted_direct_event_spikes_its_target_without_spiking_the_neighbor(self) -> None:
        from lif_sparse import SparseAlphaLIF

        result = SparseAlphaLIF(two_neuron_graph()).run_events(
            events=[(0.1, 0, 8.0)],
            duration_ms=1.0,
        )

        self.assertEqual(result["spike_counts"].tolist(), [1, 0])
        self.assertLessEqual(result["spike_times_ms"][0][0], 1.0)

    def test_outgoing_gain_scales_only_the_source_columns(self) -> None:
        from lif_sparse import SparseAlphaLIF

        simulator = SparseAlphaLIF(two_neuron_graph())
        result = simulator.run_events(
            events=[(0.1, 0, 8.0)],
            duration_ms=2.5,
            gains=np.array([2.0, 7.0]),
        )

        self.assertEqual(result["outgoing_gain_by_neuron"].tolist(), [2.0, 7.0])
        self.assertEqual(result["spike_counts"].tolist(), [1, 0])

    def test_recurrent_delivery_waits_for_the_declared_delay(self) -> None:
        from lif_sparse import SparseAlphaLIF

        # A deliberately large fixture weight makes the delayed arrival visible
        # without changing the production unit convention.
        result = SparseAlphaLIF(two_neuron_graph(weight=80.0)).run_events(
            events=[(0.1, 0, 8.0)], duration_ms=8.0
        )

        self.assertEqual(result["spike_counts"].tolist(), [1, 1])
        self.assertGreaterEqual(result["spike_times_ms"][1][0], 0.1 + 1.8)

    def test_refractory_period_prevents_immediate_repeat_spikes(self) -> None:
        from lif_sparse import SparseAlphaLIF

        result = SparseAlphaLIF(two_neuron_graph()).run_events(
            events=[(0.1, 0, 8.0), (0.3, 0, 8.0)], duration_ms=3.0
        )

        times = result["spike_times_ms"][0]
        self.assertEqual(result["spike_counts"].tolist(), [1, 0])
        self.assertTrue(np.all(np.diff(times) >= AlphaLIFParams().refractory_ms))

    def test_inhibitory_direct_event_does_not_create_a_spike(self) -> None:
        from lif_sparse import SparseAlphaLIF

        result = SparseAlphaLIF(two_neuron_graph()).run_events(
            events=[(0.1, 0, -80.0)], duration_ms=2.0
        )

        self.assertEqual(result["spike_counts"].tolist(), [0, 0])


if __name__ == "__main__":
    unittest.main()
