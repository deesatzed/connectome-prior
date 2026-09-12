"""Fail-closed contracts for the Brian2/sparse semantic parity gate."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np


SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))


class EngineParityGateTests(unittest.TestCase):
    def test_all_required_semantic_fixtures_are_named(self) -> None:
        from verify_engine_parity import REQUIRED_FIXTURES

        self.assertEqual(
            set(REQUIRED_FIXTURES),
            {
                "quiet",
                "excitatory_chain",
                "inhibitory_cancellation",
                "refractory_arrival",
                "simultaneous_input",
                "recurrent_loop",
            },
        )

    def test_comparison_rejects_count_time_parameter_or_input_mismatch(self) -> None:
        from verify_engine_parity import compare_fixture_results

        reference = {
            "spike_counts": np.array([1, 0]),
            "spike_times_ms": [np.array([0.2]), np.array([])],
            "engine_parameters": {"dt_ms": 0.1},
            "graph_sha256": "graph",
            "events_sha256": "events",
            "brian2_version": "2.5.1",
        }
        sparse = {
            "spike_counts": np.array([1, 0]),
            "spike_times_ms": [np.array([0.3]), np.array([])],
            "engine_parameters": {"dt_ms": 0.1},
            "graph_sha256": "graph",
            "events_sha256": "events",
        }
        self.assertTrue(compare_fixture_results(reference, sparse)["passed"])

        sparse["spike_counts"] = np.array([0, 0])
        self.assertFalse(compare_fixture_results(reference, sparse)["passed"])
        sparse["spike_counts"] = np.array([1, 0])
        sparse["spike_times_ms"] = [np.array([0.31]), np.array([])]
        self.assertFalse(compare_fixture_results(reference, sparse)["passed"])
        sparse["spike_times_ms"] = [np.array([0.3]), np.array([])]
        sparse["engine_parameters"] = {"dt_ms": 0.2}
        self.assertFalse(compare_fixture_results(reference, sparse)["passed"])
        sparse["engine_parameters"] = {"dt_ms": 0.1}
        sparse["graph_sha256"] = "different"
        self.assertFalse(compare_fixture_results(reference, sparse)["passed"])
        sparse["graph_sha256"] = "graph"
        reference["brian2_version"] = "2.5.2"
        self.assertFalse(compare_fixture_results(reference, sparse)["passed"])


if __name__ == "__main__":
    unittest.main()
