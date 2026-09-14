"""Isolation and predecessor contracts for one E1-v2 null work unit."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))


class E1V2NullRunnerTests(unittest.TestCase):
    def test_runner_selects_the_corrected_v6_protocol(self):
        import e1_v2 as module

        self.assertEqual(module.DEFAULT_PROTOCOL.name, "e1_v2_protocol_v6.json")
        self.assertEqual(module.DEFAULT_ANALYSIS_PLAN.name, "e1_v2_analysis_plan_v2.json")
        self.assertEqual(module.DEFAULT_SIGNAL_GATE.name, "e1_v2_signal_gate_v6.json")

    def test_result_paths_are_unique_per_null_topology_and_paired_seed(self):
        import e1_v2 as module

        self.assertEqual(
            module.result_path("degree", 1, 4, Path("receipts")).name,
            "e1_v2_v6_degree_topology1_seed4.json",
        )

    def test_missing_predecessor_blocks_before_null_graph_load(self):
        import e1_v2 as module

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with mock.patch.object(module, "load_core") as loader:
                with self.assertRaises((FileNotFoundError, PermissionError)):
                    module.run_null_unit(
                        "degree", 0, 0,
                        signal_gate=root / "missing.json",
                        null_manifest=root / "missing.json",
                        analysis_plan=root / "missing.json",
                        output=root / "out.json",
                    )
            loader.assert_not_called()

    def test_existing_output_blocks_before_null_graph_load(self):
        import e1_v2 as module

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            output = root / "already.json"
            output.write_text("{}")
            with mock.patch.object(module, "load_core") as loader:
                with self.assertRaises(FileExistsError):
                    module.run_null_unit("degree", 0, 0, output=output)
            loader.assert_not_called()

    def test_manifest_selection_requires_exact_frozen_artifact_hash(self):
        import e1_v2 as module

        manifest = {"nulls": {"degree": {"0": {"artifact": "graph.npz", "artifact_sha256": "abc"}}}}
        self.assertEqual(module.manifest_artifact(manifest, "degree", 0), ("graph.npz", "abc"))
        with self.assertRaisesRegex(ValueError, "topology seed"):
            module.manifest_artifact(manifest, "degree", 1)


if __name__ == "__main__":
    unittest.main()
