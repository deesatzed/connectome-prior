"""Gain optimizer isolation and bounded evaluation contracts."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))


class GainTrainingTests(unittest.TestCase):
    def test_optimizer_selects_by_its_explicit_validation_only_objective(self):
        from gain_training import BoundedGainOptimizer

        optimizer = BoundedGainOptimizer(type_scope=("L1", "L2"), seed=4, budget=3)
        def validation_objective(candidate: np.ndarray) -> float:
            return -float(np.square(candidate - 1.0).sum())

        result = optimizer.optimize(
            validation_objective=validation_objective,
        )
        self.assertEqual(result.gains.shape, (2,))
        self.assertEqual(len(result.evaluations), 3)
        self.assertTrue(all({"candidate_sha256", "validation_score", "elapsed_seconds"} <= row.keys() for row in result.evaluations))
        self.assertEqual(
            max(row["validation_score"] for row in result.evaluations),
            validation_objective(result.gains),
        )
        self.assertNotIn("test", repr(optimizer.__dict__).lower())
