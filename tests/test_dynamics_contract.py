"""Unit and parameter contracts shared by all repaired simulators."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import scipy.sparse as sp


SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from dynamics import (  # noqa: E402
    SIGNED_MV,
    AlphaLIFParams,
    WeightUnitError,
    raw_counts_to_signed_mv,
    require_weight_unit,
)
from substrate import Graph  # noqa: E402


class AlphaLIFParameterTests(unittest.TestCase):
    def test_defaults_match_the_declared_reference_contract(self) -> None:
        params = AlphaLIFParams()

        self.assertEqual(params.dt_ms, 0.1)
        self.assertEqual(params.tau_m_ms, 20.0)
        self.assertEqual(params.tau_syn_ms, 5.0)
        self.assertEqual(params.refractory_ms, 2.2)
        self.assertEqual(params.delay_ms, 1.8)
        self.assertEqual(params.raw_synapse_mv, 0.275)
        params.validate()

    def test_rejects_a_delay_not_representable_in_whole_timesteps(self) -> None:
        with self.assertRaisesRegex(ValueError, "integer number"):
            AlphaLIFParams(delay_ms=1.85).validate()


class WeightUnitTests(unittest.TestCase):
    def test_only_signed_millivolts_are_accepted_without_conversion(self) -> None:
        self.assertIsNone(require_weight_unit(SIGNED_MV))

        with self.assertRaises(WeightUnitError):
            require_weight_unit(None)
        with self.assertRaises(WeightUnitError):
            require_weight_unit("raw_synapse_count")

    def test_one_raw_synapse_becomes_point_two_seven_five_millivolts_once(self) -> None:
        weight = raw_counts_to_signed_mv(
            np.array([1.0], dtype=np.float32),
            np.array([1.0], dtype=np.float32),
        )

        self.assertEqual(float(weight[0]), 0.275)
        self.assertNotEqual(float(weight[0]), 0.075625)

    def test_graph_requires_an_explicit_weight_unit(self) -> None:
        graph = Graph(
            name="fixture",
            csr=sp.csr_matrix((1, 1), dtype=np.float32),
            bodies=np.array([1]),
            types=np.array(["fixture"]),
            superclass=np.array(["fixture"]),
            subclass=np.array(["fixture"]),
            nt=np.array(["acetylcholine"]),
            sign=np.array([1.0], dtype=np.float32),
            weight_unit=SIGNED_MV,
            provenance={"kind": "fixture"},
        )

        self.assertEqual(graph.weight_unit, SIGNED_MV)


if __name__ == "__main__":
    unittest.main()
