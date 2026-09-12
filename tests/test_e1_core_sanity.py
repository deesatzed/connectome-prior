import importlib.util
import unittest
from pathlib import Path

import numpy as np


PROJECT = Path(__file__).resolve().parents[1]
MODULE_PATH = PROJECT / "src" / "e1_core_sanity.py"


class TinyCore:
    types = np.array(["L1", "L2", "L3", "VP1", "VP2", "other"])
    superclass = np.array(
        [
            "ol_intrinsic",
            "ol_intrinsic",
            "ol_intrinsic",
            "visual_projection",
            "visual_projection",
            "cb_intrinsic",
        ]
    )


def load_module():
    if not MODULE_PATH.exists():
        return None
    spec = importlib.util.spec_from_file_location("e1_core_sanity", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class CoreSanityContractTests(unittest.TestCase):
    def test_scope_is_l1_l2_input_and_visual_projection_readout_only(self):
        module = load_module()
        self.assertIsNotNone(module, "e1_core_sanity.py is missing")

        source, readout = module.sanity_scope(TinyCore())

        np.testing.assert_array_equal(source, [0, 1])
        np.testing.assert_array_equal(readout, [3, 4])

    def test_cli_requires_exactly_one_seed_and_output(self):
        module = load_module()
        self.assertIsNotNone(module, "e1_core_sanity.py is missing")

        args = module.parse_args(["--seed", "7", "--output", "receipt.json"])

        self.assertEqual(args.seed, 7)
        self.assertEqual(args.output, Path("receipt.json"))
        self.assertFalse(hasattr(args, "seeds"))

    def test_runner_uses_frozen_core_dual_safe_ridge_and_no_null_loader(self):
        module = load_module()
        self.assertIsNotNone(module, "e1_core_sanity.py is missing")

        from e1 import ridge_fit

        self.assertEqual(module.CORE_PATH.name, "hex_core_v1.npz")
        self.assertIs(module.ridge_fit, ridge_fit)
        source = MODULE_PATH.read_text()
        self.assertNotIn("load_null", source)


if __name__ == "__main__":
    unittest.main()
