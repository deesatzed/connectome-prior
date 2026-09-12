"""Outcome-free freeze contract for E1-v2 comparison interpretation."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path


SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))


class E1V2AnalysisPlanTests(unittest.TestCase):
    def test_freeze_binds_inputs_and_declares_primary_and_control_roles(self):
        import e1_v2_analysis_plan as module

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            protocol = root / "protocol.json"
            signal = root / "signal.json"
            nulls = root / "nulls.json"
            output = root / "plan.json"
            protocol.write_text(json.dumps({"status": "FROZEN", "protocol": {
                "paired_seeds": [0, 1], "topology_null_seeds": [0, 1],
                "primary_endpoint": {"test_samples": 96},
                "uncertainty_method": {"draws": 10, "seed": 4},
            }}))
            signal.write_text(json.dumps({"gate": "PASSED"}))
            nulls.write_text(json.dumps({"gate": "PASSED", "topology_seeds": [0, 1]}))

            frozen = module.freeze_analysis_plan(protocol, signal, nulls, output)

            self.assertEqual(frozen["status"], "FROZEN")
            self.assertEqual(frozen["analysis"]["primary_null"], "degree")
            self.assertEqual(
                frozen["analysis"]["null_roles"]["er"], "destructive_sensitivity_control"
            )
            self.assertEqual(
                frozen["analysis"]["conclusion_rule"]["supported"],
                "degree_bootstrap_95_ci_lower_gt_zero",
            )
            self.assertTrue(output.exists())

    def test_freeze_refuses_existing_output_before_loading_inputs(self):
        import e1_v2_analysis_plan as module

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            output = root / "plan.json"
            output.write_text("{}")
            with self.assertRaises(FileExistsError):
                module.freeze_analysis_plan(root / "missing", root / "missing", root / "missing", output)


if __name__ == "__main__":
    unittest.main()
