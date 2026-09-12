import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock


PROJECT = Path(__file__).resolve().parents[1]
MODULE_PATH = PROJECT / "src" / "e1_core.py"


def load_module():
    if not MODULE_PATH.exists():
        return None
    spec = importlib.util.spec_from_file_location("e1_core", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class CoreE1GateTests(unittest.TestCase):
    def test_missing_or_blocked_gate_prevents_graph_load(self):
        module = load_module()
        self.assertIsNotNone(module, "e1_core.py is missing")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            blocked = root / "blocked.json"
            blocked.write_text(json.dumps({"gate": "BLOCKED"}))
            passed = root / "passed.json"
            passed.write_text(json.dumps({"gate": "PASSED"}))

            with mock.patch.object(module, "load_core") as loader:
                with self.assertRaises((FileNotFoundError, PermissionError)):
                    module.run_one(
                        "real",
                        0,
                        signal_gate=root / "missing.json",
                        phase0_gate=passed,
                        graphs_dir=root / "graphs",
                        results_dir=root / "results",
                    )
                with self.assertRaises(PermissionError):
                    module.run_one(
                        "real",
                        0,
                        signal_gate=passed,
                        phase0_gate=blocked,
                        graphs_dir=root / "graphs",
                        results_dir=root / "results",
                    )
            loader.assert_not_called()

    def test_graphs_are_enforced_in_serial_order(self):
        module = load_module()
        self.assertIsNotNone(module, "e1_core.py is missing")

        with tempfile.TemporaryDirectory() as tmp:
            results = Path(tmp)
            module.require_predecessors("real", 3, results)
            with self.assertRaisesRegex(PermissionError, "real"):
                module.require_predecessors("degree", 3, results)

            result = module.result_path("real", 3, results)
            resource = module.resource_path("real", 3, results)
            result.write_text(json.dumps({"run_status": "COMPLETE"}))
            resource.write_text(json.dumps({"status": "COMPLETE", "exit_code": 0}))
            module.require_predecessors("degree", 3, results)
            with self.assertRaisesRegex(PermissionError, "degree"):
                module.require_predecessors("signshuf", 3, results)

    def test_runner_is_one_graph_per_invocation_and_uses_dual_safe_ridge(self):
        module = load_module()
        self.assertIsNotNone(module, "e1_core.py is missing")

        from e1 import ridge_fit

        self.assertEqual(module.GRAPH_ORDER, ("real", "degree", "signshuf", "er"))
        self.assertIs(module.ridge_fit, ridge_fit)
        self.assertEqual(module.TRAIN_SIZES, (4, 8, 12, 16, 24))
        source = MODULE_PATH.read_text()
        self.assertNotIn("load_null", source)
        args = module.parse_args(["--graph", "degree", "--seed", "2"])
        self.assertEqual(args.graph, "degree")
        self.assertEqual(args.seed, 2)
        self.assertFalse(hasattr(args, "graphs"))


if __name__ == "__main__":
    unittest.main()
