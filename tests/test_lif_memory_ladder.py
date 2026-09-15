"""Sequential memory-ladder runner contracts."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import scipy.sparse as sp

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))


class LIFMemoryLadderTests(unittest.TestCase):
    def test_tiny_rung_runs_sparse_fixture_after_preflight_and_refuses_overwrite(self):
        from run_lif_memory_ladder import run_rung

        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "tiny.json"
            receipt = run_rung("tiny", output)
            self.assertEqual(receipt["status"], "PASSED")
            self.assertEqual(receipt["engine_id"], "sparse_alpha_lif_v1")
            self.assertTrue(output.exists())
            with self.assertRaises(FileExistsError):
                run_rung("tiny", output)

    def test_induced_rung_uses_one_loader_call_and_records_selected_size(self):
        from run_lif_memory_ladder import run_rung
        from substrate import Graph

        graph = Graph(
            name="fixture", csr=sp.csr_matrix((1100, 1100)), bodies=np.arange(1100),
            types=np.full(1100, "x"), superclass=np.full(1100, "x"),
            subclass=np.full(1100, "x"), nt=np.full(1100, "x"), sign=np.ones(1100),
            weight_unit="signed_mV", provenance={"kind": "fixture"},
        )
        with tempfile.TemporaryDirectory() as tmp:
            receipt = run_rung("induced_1000", Path(tmp) / "induced.json", graph_loader=lambda: graph)
        self.assertEqual(receipt["nodes"], 1000)

    def test_five_thousand_rung_selects_exact_requested_size(self):
        from run_lif_memory_ladder import run_rung
        from substrate import Graph

        graph = Graph(
            name="fixture", csr=sp.csr_matrix((5100, 5100)), bodies=np.arange(5100),
            types=np.full(5100, "x"), superclass=np.full(5100, "x"),
            subclass=np.full(5100, "x"), nt=np.full(5100, "x"), sign=np.ones(5100),
            weight_unit="signed_mV", provenance={"kind": "fixture"},
        )
        with tempfile.TemporaryDirectory() as tmp:
            receipt = run_rung("induced_5000", Path(tmp) / "induced.json", graph_loader=lambda: graph)
        self.assertEqual(receipt["nodes"], 5000)

    def test_core_rung_uses_explicit_core_loader(self):
        from run_lif_memory_ladder import run_rung
        from substrate import Graph

        graph = Graph(
            name="core", csr=sp.csr_matrix((3, 3)), bodies=np.arange(3),
            types=np.full(3, "x"), superclass=np.full(3, "x"), subclass=np.full(3, "x"),
            nt=np.full(3, "x"), sign=np.ones(3), weight_unit="signed_mV", provenance={"kind": "fixture"},
        )
        with tempfile.TemporaryDirectory() as tmp:
            receipt = run_rung("core", Path(tmp) / "core.json", core_loader=lambda: graph)
        self.assertEqual(receipt["nodes"], 3)
