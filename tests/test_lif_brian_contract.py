"""Contract tests for the pinned Brian2 semantic-reference adapter."""
from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

import numpy as np
import scipy.sparse as sp


SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from dynamics import AlphaLIFParams, SIGNED_MV, WeightUnitError  # noqa: E402
from substrate import Graph  # noqa: E402


def graph_with_weight(weight_unit: str = SIGNED_MV) -> Graph:
    # W[post, pre]: neuron 0 reaches neuron 1 with one already-scaled synapse.
    return Graph(
        name="fixture",
        csr=sp.csr_matrix(
            (np.array([0.275], dtype=np.float32), (np.array([1]), np.array([0]))),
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


@unittest.skipUnless(importlib.util.find_spec("brian2"), "requires isolated Brian2 reference environment")
class BrianReferenceContractTests(unittest.TestCase):
    def test_reference_engine_uses_declared_parameters_and_unscaled_graph_weights(self) -> None:
        from lif_brian import BRIAN_ENGINE_ID, BrianReferenceLIF

        engine = BrianReferenceLIF(graph_with_weight())

        self.assertEqual(engine.engine_id, BRIAN_ENGINE_ID)
        self.assertEqual(engine.params, AlphaLIFParams())
        np.testing.assert_allclose(engine.recurrent_weights_mv, [0.275], rtol=1e-6)

    def test_reference_engine_rejects_an_ambiguous_graph_unit(self) -> None:
        from lif_brian import BrianReferenceLIF

        with self.assertRaises(WeightUnitError):
            BrianReferenceLIF(graph_with_weight("raw_synapse_count"))

    def test_scripted_direct_voltage_event_can_trigger_a_spike(self) -> None:
        from lif_brian import BrianReferenceLIF

        result = BrianReferenceLIF(graph_with_weight()).run_scripted_events(
            events=[(0.1, 0, 8.0)],
            duration_ms=1.0,
        )

        self.assertEqual(result["spike_counts"].tolist(), [1, 0])
        self.assertLessEqual(result["spike_times_ms"][0][0], 1.0)
        self.assertEqual(result["codegen_target"], "numpy")

    def test_reference_engine_allows_an_empty_sparse_fixture(self) -> None:
        from lif_brian import BrianReferenceLIF

        graph = graph_with_weight()
        graph = Graph(
            name=graph.name,
            csr=sp.csr_matrix((2, 2)),
            bodies=graph.bodies,
            types=graph.types,
            superclass=graph.superclass,
            subclass=graph.subclass,
            nt=graph.nt,
            sign=graph.sign,
            weight_unit=graph.weight_unit,
            provenance=graph.provenance,
        )
        result = BrianReferenceLIF(graph).run_scripted_events(events=[], duration_ms=1.0)

        self.assertEqual(result["spike_counts"].tolist(), [0, 0])


if __name__ == "__main__":
    unittest.main()
