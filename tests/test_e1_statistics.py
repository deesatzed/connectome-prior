"""Paired E1-v2 summaries reject IQR-overlap decision rules."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))


class E1StatisticsTests(unittest.TestCase):
    def test_paired_summary_reports_raw_resolution_baseline_and_bootstrap_interval(self):
        from e1_statistics import paired_summary

        summary = paired_summary(
            real=np.array([0.7, 0.8, 0.9]), null=np.array([0.5, 0.6, 0.7]),
            baseline=0.5, test_samples=20, bootstrap_seed=3, bootstrap_draws=200,
        )
        self.assertEqual(summary["paired_differences"], [0.2, 0.2, 0.2])
        self.assertEqual(summary["accuracy_resolution"], 0.05)
        self.assertEqual(summary["baseline_relative_real"], 0.3)
        self.assertIn("bootstrap_95_ci", summary)
        self.assertNotIn("iqr_overlap", summary)
