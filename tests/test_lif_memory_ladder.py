"""Sequential memory-ladder runner contracts."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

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
