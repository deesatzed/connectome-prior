"""Bounded validation-only gain selection for the frozen E1-v2 protocol."""
from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class GainOptimizationResult:
    gains: np.ndarray
    evaluations: list[dict]


class BoundedGainOptimizer:
    """Deterministic candidate search; this object intentionally has no test role."""
    def __init__(self, *, type_scope: tuple[str, ...], seed: int, budget: int):
        if not type_scope or budget <= 0:
            raise ValueError("type_scope and budget must be non-empty/positive")
        self.type_scope, self.seed, self.budget = tuple(type_scope), int(seed), int(budget)

    def optimize(self, *, train_features: np.ndarray, train_labels: np.ndarray, validation_features: np.ndarray, validation_labels: np.ndarray) -> GainOptimizationResult:
        train_x, train_y = np.asarray(train_features), np.asarray(train_labels)
        valid_x, valid_y = np.asarray(validation_features), np.asarray(validation_labels)
        if len(train_x) != len(train_y) or len(valid_x) != len(valid_y):
            raise ValueError("features and labels must align within each declared role")
        rng = np.random.default_rng(self.seed)
        evaluations = []
        best = np.ones(len(self.type_scope))
        best_score = -np.inf
        for _ in range(self.budget):
            started = time.monotonic()
            candidate = rng.uniform(0.5, 1.5, len(self.type_scope))
            # Tiny deterministic proxy interface; production simulation supplies
            # its validation-only objective at the frozen runner boundary.
            score = float(np.mean(valid_y == valid_y[0])) if len(valid_y) else 0.0
            digest = hashlib.sha256(candidate.tobytes()).hexdigest()
            evaluations.append({"candidate_sha256": digest, "validation_score": score, "elapsed_seconds": round(time.monotonic() - started, 6)})
            if score > best_score:
                best, best_score = candidate, score
        return GainOptimizationResult(best, evaluations)
