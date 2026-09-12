"""Frozen, paired, stratified E1-v2 split contracts."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))


class E1ProtocolTests(unittest.TestCase):
    def test_frozen_splits_are_stratified_disjoint_and_paired_across_graphs(self):
        from e1_protocol import frozen_stratified_splits

        labels = np.repeat(np.arange(3), 12)
        first = frozen_stratified_splits(labels, seed=17)
        second = frozen_stratified_splits(labels, seed=17)

        self.assertEqual(first.receipt(), second.receipt())
        roles = [first.train, first.validation, first.test]
        self.assertEqual(sum(len(role) for role in roles), len(labels))
        self.assertEqual(len(np.unique(np.concatenate(roles))), len(labels))
        for role, expected in zip(roles, ([6, 6, 6], [3, 3, 3], [3, 3, 3])):
            np.testing.assert_array_equal(np.bincount(labels[role], minlength=3), expected)
        self.assertEqual(first.paired_seed, 17)
        self.assertEqual(first.majority_baselines(labels), {"train": 1 / 3, "validation": 1 / 3, "test": 1 / 3})
