"""Bounded validation-only gain selection for the frozen E1-v2 protocol."""
from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass
from typing import Callable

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

    def optimize(
        self, *, validation_objective: Callable[[np.ndarray], float]
    ) -> GainOptimizationResult:
        """Select only by the runner-provided validation-role objective.

        The optimizer deliberately receives neither test data nor labels.  The
        caller owns construction of a train-fitted, validation-scored objective
        from the frozen role assignments.
        """
        rng = np.random.default_rng(self.seed)
        evaluations = []
        best = np.ones(len(self.type_scope))
        best_score = -np.inf
        for _ in range(self.budget):
            started = time.monotonic()
            candidate = rng.uniform(0.5, 1.5, len(self.type_scope))
            score = float(validation_objective(candidate))
            if not np.isfinite(score):
                raise ValueError("validation objective must return a finite score")
            digest = hashlib.sha256(candidate.tobytes()).hexdigest()
            evaluations.append({"candidate_sha256": digest, "validation_score": score, "elapsed_seconds": round(time.monotonic() - started, 6)})
            if score > best_score:
                best, best_score = candidate, score
        return GainOptimizationResult(best, evaluations)
