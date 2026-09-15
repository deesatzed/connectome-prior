import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


class SignalGateTests(unittest.TestCase):
    def test_all_declared_real_receipts_must_clear_frozen_margin(self):
        from e1_v2_signal_gate import adjudicate
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            protocol = root / "protocol.json"
            protocol.write_text(json.dumps({"status": "FROZEN", "protocol": {"paired_seeds": [0, 1], "baselines": {"test": .25}, "abort_rules": {"signal_gate": {"minimum_margin": .05}}}}))
            for seed in [0, 1]:
                (root / f"e1_v2_signal_v6_seed{seed}.json").write_text(json.dumps({"run_status": "COMPLETE", "held_out_accuracy": .4}))
                (root / f"e1_v2_signal_v6_seed{seed}_resource.json").write_text(json.dumps({"status": "COMPLETE", "exit_code": 0}))
            self.assertEqual(adjudicate(protocol, root)["gate"], "PASSED")
