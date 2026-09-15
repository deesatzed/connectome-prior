"""Predeclared paired summaries for E1-v2, without equivalence shortcuts."""
from __future__ import annotations

import numpy as np


def paired_summary(*, real: np.ndarray, null: np.ndarray, baseline: float, test_samples: int, bootstrap_seed: int, bootstrap_draws: int) -> dict:
    real, null = np.asarray(real, dtype=float), np.asarray(null, dtype=float)
    if real.shape != null.shape or real.ndim != 1 or not len(real):
        raise ValueError("real and null must be paired non-empty vectors")
    if test_samples <= 0 or bootstrap_draws <= 0:
        raise ValueError("test_samples and bootstrap_draws must be positive")
    difference = real - null
    rng = np.random.default_rng(bootstrap_seed)
    draws = np.array([rng.choice(difference, size=len(difference), replace=True).mean() for _ in range(bootstrap_draws)])
    return {
        "paired_differences": difference.round(12).tolist(),
        "mean_paired_difference": float(difference.mean()),
        "bootstrap_95_ci": [float(np.quantile(draws, 0.025)), float(np.quantile(draws, 0.975))],
        "accuracy_resolution": 1.0 / test_samples,
        "baseline": float(baseline),
        "baseline_relative_real": round(float(real.mean() - baseline), 12),
        "baseline_relative_null": round(float(null.mean() - baseline), 12),
        "bootstrap_seed": int(bootstrap_seed),
        "bootstrap_draws": int(bootstrap_draws),
    }
