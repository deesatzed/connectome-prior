"""Contracts for versioned, task-label-free stimulus adapters."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np


SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))


class StimulusAdapterTests(unittest.TestCase):
    def test_shiu_poisson_is_seed_deterministic_and_hash_bound(self) -> None:
        from stimulus import SHIU_POISSON_V1, shiu_poisson_v1

        rates = {0: 150.0, 2: 75.0}
        left = shiu_poisson_v1(rates, duration_ms=10.0, seed=9)
        right = shiu_poisson_v1(rates, duration_ms=10.0, seed=9)

        self.assertEqual(left.adapter_id, SHIU_POISSON_V1)
        self.assertEqual(left.events, right.events)
        self.assertEqual(left.sha256, right.sha256)
        self.assertEqual(left.parameters["direct_voltage_amplitude_mv"], 68.75)
        self.assertEqual(left.parameters["targeted_refractory_ms"], 0.0)
        self.assertNotIn("task_label", left.parameters)

    def test_event_stream_requires_sorted_clock_aligned_events_and_serializes_receipt(self) -> None:
        from stimulus import EventStream

        stream = EventStream(
            adapter_id="fixture_v1",
            events=((0.1, 1, 2.0),),
            parameters={"seed": 1},
            dt_ms=0.1,
        )
        self.assertEqual(stream.receipt()["adapter_id"], "fixture_v1")
        self.assertIn("sha256", stream.receipt())
        with self.assertRaises(ValueError):
            EventStream("fixture_v1", ((0.11, 1, 2.0),), {}, 0.1)

    def test_retina_projection_is_named_l1_luminance_l2_complement(self) -> None:
        from stimulus import PROJECT_RETINA_L1L2_V1, project_retina_l1l2_v1

        projection = project_retina_l1l2_v1(
            np.array([0, 1]), np.array([2, 3]), np.array([0.2, 0.8]), 120.0
        )
        self.assertEqual(projection.adapter_id, PROJECT_RETINA_L1L2_V1)
        np.testing.assert_allclose(projection.rates_hz, [24.0, 96.0, 96.0, 24.0])
        self.assertEqual(projection.parameters["l1_encoding"], "luminance")
        self.assertEqual(projection.parameters["l2_encoding"], "complement")


if __name__ == "__main__":
    unittest.main()
