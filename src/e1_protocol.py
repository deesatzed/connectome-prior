"""Frozen E1-v2 data-role assignments, independent of graph identity."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class FrozenSplits:
    train: np.ndarray
    validation: np.ndarray
    test: np.ndarray
    paired_seed: int

    def receipt(self) -> dict:
        return {"paired_seed": self.paired_seed, "train": self.train.tolist(), "validation": self.validation.tolist(), "test": self.test.tolist()}

    def majority_baselines(self, labels: np.ndarray) -> dict[str, float]:
        y = np.asarray(labels)
        def majority(indices: np.ndarray) -> float:
            values = np.bincount(y[indices])
            return float(values.max() / len(indices))
        return {"train": majority(self.train), "validation": majority(self.validation), "test": majority(self.test)}


def frozen_stratified_splits(labels: np.ndarray, *, seed: int) -> FrozenSplits:
    y = np.asarray(labels)
    if y.ndim != 1 or y.size == 0:
        raise ValueError("labels must be a non-empty one-dimensional array")
    rng = np.random.default_rng(seed)
    train: list[int] = []
    validation: list[int] = []
    test: list[int] = []
    for value in np.unique(y):
        indices = np.flatnonzero(y == value)
        if len(indices) < 3 or len(indices) % 4:
            raise ValueError("each class must contain a multiple of four and at least four items")
        indices = rng.permutation(indices)
        n = len(indices)
        train.extend(indices[: n // 2])
        validation.extend(indices[n // 2 : 3 * n // 4])
        test.extend(indices[3 * n // 4 :])
    return FrozenSplits(np.sort(train), np.sort(validation), np.sort(test), int(seed))
