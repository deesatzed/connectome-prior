import importlib.util
import inspect
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock


PROJECT = Path(__file__).resolve().parents[1]
MODULE_PATH = PROJECT / "src" / "phase0_core.py"


def load_module():
    if not MODULE_PATH.exists():
        return None
    spec = importlib.util.spec_from_file_location("phase0_core", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class CorePhaseZeroGateTests(unittest.TestCase):
    def test_uses_e1_v2_signal_gate_and_accepts_frozen_topology_seed(self):
        module = load_module()
        self.assertEqual(module.SIGNAL_GATE.name, "e1_v2_signal_gate.json")
        self.assertEqual(module.TOPOLOGY_SEEDS, (0, 1))

    def test_finalizer_targets_new_e1_v2_manifest_for_every_frozen_topology_seed(self):
        module = load_module()
        self.assertEqual(module.MANIFEST_PATH.name, "e1_v2_null_manifest.json")
        parameter = inspect.signature(module.finalize).parameters["topology_seeds"]
        self.assertEqual(parameter.default, module.TOPOLOGY_SEEDS)
    def test_cli_accepts_an_explicit_topology_seed(self):
        module = load_module()
        self.assertEqual(module.parse_args(["--null", "degree", "--seed", "9"]).seed, 9)

    def test_missing_signal_receipt_prevents_builder_call(self):
        module = load_module()
        self.assertIsNotNone(module, "phase0_core.py is missing")
        builder = mock.Mock()

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with mock.patch.object(module, "BUILDERS", {"degree": builder}):
                with self.assertRaisesRegex(FileNotFoundError, "signal gate"):
                    module.build_one(
                        "degree",
                        signal_gate=root / "missing.json",
                        core_path=root / "core.npz",
                        graphs_dir=root / "graphs",
                        receipts_dir=root / "results",
                    )

        builder.assert_not_called()

    def test_blocked_signal_receipt_prevents_builder_call(self):
        module = load_module()
        self.assertIsNotNone(module, "phase0_core.py is missing")
        builder = mock.Mock()

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            gate = root / "signal.json"
            gate.write_text(json.dumps({"gate": "BLOCKED"}))
            with mock.patch.object(module, "BUILDERS", {"degree": builder}):
                with self.assertRaisesRegex(PermissionError, "not PASSED"):
                    module.build_one(
                        "degree",
                        signal_gate=gate,
                        core_path=root / "core.npz",
                        graphs_dir=root / "graphs",
                        receipts_dir=root / "results",
                    )

        builder.assert_not_called()

    def test_paths_are_versioned_and_existing_output_is_rejected(self):
        module = load_module()
        self.assertIsNotNone(module, "phase0_core.py is missing")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            expected = {
                "degree": root / "hex_core_degree_v2_seed0.npz",
                "cell_sign": root / "hex_core_cell_sign_v3_seed0.npz",
                "er": root / "hex_core_er_v2_seed0.npz",
            }
            for name, path in expected.items():
                self.assertEqual(module.null_path(name, 0, root), path)

            self.assertEqual(
                module.null_path("degree", 9, root), root / "hex_core_degree_v2_seed9.npz"
            )

            expected["degree"].touch()
            with self.assertRaisesRegex(FileExistsError, "refusing to overwrite"):
                module.refuse_existing_output("degree", 0, root, root / "results")

    def test_predecessors_are_required_in_serial_order(self):
        module = load_module()
        self.assertIsNotNone(module, "phase0_core.py is missing")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            results = root / "results"
            results.mkdir()

            module.require_predecessors("degree", results)
            with self.assertRaisesRegex(PermissionError, "degree"):
                module.require_predecessors("cell_sign", results)

            module.receipt_path("degree", 0, results).write_text(
                json.dumps({"gate": "PASSED", "null": "degree"})
            )
            module.require_predecessors("cell_sign", results)
            with self.assertRaisesRegex(PermissionError, "cell_sign"):
                module.require_predecessors("er", results)

    def test_finalizer_selects_the_unique_completed_retry_resource_receipt(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as tmp:
            results = Path(tmp)
            failed = module.resource_receipt_path("degree", 0, results)
            failed.write_text(json.dumps({"exit_code": 1}))
            retry = results / "phase0_core_degree_v2_seed0_resource_v2.json"
            retry.write_text(json.dumps({"exit_code": 0, "status": "COMPLETE"}))
            self.assertEqual(
                module.completed_resource_receipt_path("degree", 0, results), retry
            )


if __name__ == "__main__":
    unittest.main()
