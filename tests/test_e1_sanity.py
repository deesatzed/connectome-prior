import importlib.util
import unittest
from pathlib import Path

import numpy as np


MODULE_PATH = Path(__file__).resolve().parents[1] / "src" / "e1_sanity.py"


class TinyGraph:
    types = np.array(["L1", "L2", "L3", "Mi1", "other", "other"])
    superclass = np.array(
        [
            "ol_intrinsic",
            "ol_intrinsic",
            "ol_intrinsic",
            "ol_intrinsic",
            "visual_projection",
            "cb_intrinsic",
        ]
    )


class E1SanityScopeTests(unittest.TestCase):
    def load_module(self):
        self.assertTrue(MODULE_PATH.exists(), "e1_sanity.py is missing")
        spec = importlib.util.spec_from_file_location("e1_sanity", MODULE_PATH)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_candidate_readouts_are_explicit_bounded_stages(self):
        module = self.load_module()
        populations = module.candidate_populations(TinyGraph())

        self.assertEqual(
            list(populations),
            ["L1L2", "L3", "Mi1", "visual_projection"],
        )
        self.assertNotIn("ol_intrinsic", populations)
        np.testing.assert_array_equal(populations["L1L2"], [0, 1])
        np.testing.assert_array_equal(populations["visual_projection"], [4])

    def test_union_mapping_reuses_one_simulation_per_image(self):
        module = self.load_module()
        populations = {
            "first": np.array([3, 1]),
            "second": np.array([1, 4]),
        }

        union, positions = module.union_with_positions(populations)

        np.testing.assert_array_equal(union, [1, 3, 4])
        np.testing.assert_array_equal(union[positions["first"]], [3, 1])
        np.testing.assert_array_equal(union[positions["second"]], [1, 4])


if __name__ == "__main__":
    unittest.main()
