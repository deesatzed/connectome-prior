"""Conservative refusal contracts before any scientific memory allocation."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))


class ResourcePreflightTests(unittest.TestCase):
    def test_refuses_dense_connectivity_and_estimates_above_soft_ceiling(self):
        from resource_preflight import ResourcePreflightError, preflight_lif

        with self.assertRaisesRegex(ResourcePreflightError, "dense"):
            preflight_lif(nodes=1000, edges=10, steps=10, dense_connectivity=True)
        with self.assertRaisesRegex(ResourcePreflightError, "6144"):
            preflight_lif(nodes=1_000_000, edges=100_000_000, steps=10_000)

    def test_sparse_small_plan_has_documented_components_below_soft_ceiling(self):
        from resource_preflight import preflight_lif

        receipt = preflight_lif(nodes=100, edges=300, steps=100, dense_connectivity=False)
        self.assertEqual(receipt["status"], "PASSED")
        self.assertLess(receipt["estimated_peak_mib"], 6144)
        self.assertEqual(receipt["soft_limit_mib"], 6144)
        self.assertTrue({"connectivity", "neuron_state", "delay_events", "safety_factor"} <= receipt["components_mib"].keys())
