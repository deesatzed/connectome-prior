"""The legacy instant LIF remains reproducible but cannot emit science receipts."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import scipy.sparse as sp


SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from lif import LIF, LegacyInstantLIF, Params  # noqa: E402
from substrate import Graph  # noqa: E402


def one_neuron_graph() -> Graph:
    return Graph(
        name="fixture",
        csr=sp.csr_matrix((1, 1), dtype=np.float32),
        bodies=np.array([1]),
        types=np.array(["fixture"]),
        superclass=np.array(["fixture"]),
        subclass=np.array(["fixture"]),
        nt=np.array(["acetylcholine"]),
        sign=np.array([1.0], dtype=np.float32),
        weight_unit="signed_mV",
        provenance={"kind": "fixture"},
    )


class LegacyLIFTests(unittest.TestCase):
    def test_legacy_alias_is_explicitly_non_scientific(self) -> None:
        self.assertIs(LIF, LegacyInstantLIF)
        self.assertEqual(LegacyInstantLIF.engine_id, "legacy_instant_lif_invalid_v1")

        simulator = LegacyInstantLIF(one_neuron_graph(), Params())
        with self.assertRaisesRegex(PermissionError, "cannot emit scientific receipts"):
            simulator.scientific_receipt()


if __name__ == "__main__":
    unittest.main()
