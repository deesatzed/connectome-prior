"""Real-only E1-v2 signal runner predecessor and isolation contracts."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))


class E1V2SignalTests(unittest.TestCase):
    def test_missing_predecessor_blocks_before_any_graph_loader(self):
        import e1_v2_signal as module

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with mock.patch.object(module, "load_core") as loader:
                with self.assertRaises((FileNotFoundError, PermissionError)):
                    module.run_real_seed(0, parity=root / "missing", ladder=root / "missing", protocol=root / "missing", attestation=root / "missing")
            loader.assert_not_called()

    def test_source_has_no_null_loader_or_null_graph_argument(self):
        import e1_v2_signal as module

        self.assertEqual(module.GRAPH_ID, "real")
        self.assertNotIn("load_null", (SRC / "e1_v2_signal.py").read_text())

    def test_named_projection_becomes_seeded_sparse_event_stream(self):
        import e1_v2_signal as module

        class RetinaFixture:
            def project_v1(self, image, rate_hz):
                from stimulus import project_retina_l1l2_v1
                return project_retina_l1l2_v1(np.array([0]), np.array([1]), np.array([1.0]), rate_hz)

        stream = module.events_for_image(
            RetinaFixture(), np.ones((2, 2)), seed=4, duration_ms=15.0, rate_hz=120.0
        )
        self.assertEqual(stream.adapter_id, "shiu_poisson_v1")
        self.assertEqual(stream.parameters["duration_ms"], 15.0)
