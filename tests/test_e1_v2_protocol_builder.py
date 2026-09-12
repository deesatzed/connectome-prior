"""Outcome-free construction of the complete frozen E1-v2 protocol."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import scipy.sparse as sp

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))


class E1V2ProtocolBuilderTests(unittest.TestCase):
    def test_builder_supplies_all_required_fields_and_serialized_split_roles(self):
        from e1_v2_protocol_builder import build_protocol
        from freeze_e1_v2_protocol import REQUIRED_PROTOCOL_FIELDS
        from substrate import Graph

        graph = Graph("fixture", sp.csr_matrix((12, 12)), np.arange(12), np.array(["L1"] * 12),
            np.array(["ol_sensory"] * 12), np.array(["x"] * 12), np.array(["x"] * 12), np.ones(12), "signed_mV", {})
        protocol = build_protocol(graph, graph_hashes={"core": "abc"})
        self.assertTrue(set(REQUIRED_PROTOCOL_FIELDS) <= protocol.keys())
        self.assertEqual(protocol["stimulus_adapter"]["id"], "shiu_poisson_v1")
        self.assertEqual(protocol["stimulus_adapter"]["duration_ms"], 15.0)
        self.assertEqual(protocol["stimulus_adapter"]["rate_hz"], 120.0)
        self.assertIn("train", protocol["splits"])
