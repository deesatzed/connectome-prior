"""Gain optimizer isolation and bounded evaluation contracts."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))


class GainTrainingTests(unittest.TestCase):
    def test_optimizer_receives_only_train_validation_and_logs_candidates(self):
        from gain_training import BoundedGainOptimizer

        optimizer = BoundedGainOptimizer(type_scope=("L1", "L2"), seed=4, budget=3)
        result = optimizer.optimize(
            train_features=np.array([[0.0], [1.0]]), train_labels=np.array([0, 1]),
            validation_features=np.array([[0.0], [1.0]]), validation_labels=np.array([0, 1]),
        )
        self.assertEqual(result.gains.shape, (2,))
        self.assertEqual(len(result.evaluations), 3)
        self.assertTrue(all({"candidate_sha256", "validation_score", "elapsed_seconds"} <= row.keys() for row in result.evaluations))
        self.assertNotIn("test", repr(optimizer.__dict__).lower())
