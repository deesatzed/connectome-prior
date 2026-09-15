"""Ridge must never choose a feature-square system when features dominate."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))


class RidgeMemoryGuardTests(unittest.TestCase):
    def test_feature_square_ridge_is_refused_when_features_exceed_samples(self):
        from e1 import RidgeMemoryError, ridge_solver_kind

        self.assertEqual(ridge_solver_kind(samples=8, features=8001), "dual")
        with self.assertRaises(RidgeMemoryError):
            ridge_solver_kind(samples=8, features=8001, requested="primal")
