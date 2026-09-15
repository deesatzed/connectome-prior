"""Canonical units and passive parameters for repaired LIF engines."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


SIGNED_MV = "signed_mV"


class WeightUnitError(ValueError):
    """Raised when an engine-facing graph has no explicit supported unit."""


@dataclass(frozen=True)
class AlphaLIFParams:
    """Published alpha-LIF constants expressed in milliseconds and millivolts."""

    v_rest_mv: float = -52.0
    v_reset_mv: float = -52.0
    v_threshold_mv: float = -45.0
    tau_m_ms: float = 20.0
    tau_syn_ms: float = 5.0
    refractory_ms: float = 2.2
    delay_ms: float = 1.8
    dt_ms: float = 0.1
    raw_synapse_mv: float = 0.275

    def validate(self) -> None:
        """Reject parameters that cannot be represented by the fixed clock."""
        if self.dt_ms <= 0:
            raise ValueError("dt_ms must be positive")
        if self.tau_m_ms <= 0 or self.tau_syn_ms <= 0:
            raise ValueError("time constants must be positive")
        if self.refractory_ms < 0 or self.delay_ms < 0:
            raise ValueError("refractory and delay must be non-negative")
        if self.raw_synapse_mv <= 0:
            raise ValueError("raw_synapse_mv must be positive")
        delay_steps = self.delay_ms / self.dt_ms
        if not np.isclose(delay_steps, round(delay_steps), rtol=0.0, atol=1e-9):
            raise ValueError("delay must be an integer number of timesteps")


def require_weight_unit(unit: str | None) -> None:
    """Accept only graph values already expressed as signed millivolts."""
    if unit != SIGNED_MV:
        raise WeightUnitError(f"expected {SIGNED_MV}, got {unit!r}")


def raw_counts_to_signed_mv(
    counts: np.ndarray,
    source_signs: np.ndarray,
    *,
    params: AlphaLIFParams = AlphaLIFParams(),
) -> np.ndarray:
    """Convert raw synapse counts once to signed millivolt graph values."""
    params.validate()
    counts = np.asarray(counts, dtype=np.float64)
    source_signs = np.asarray(source_signs, dtype=np.float64)
    if counts.shape != source_signs.shape:
        raise ValueError("counts and source_signs must have identical shapes")
    if np.any(counts < 0):
        raise ValueError("raw synapse counts must be non-negative")
    if not np.all(np.isin(source_signs, (-1.0, 1.0))):
        raise ValueError("source_signs must contain only -1 or 1")
    return counts * source_signs * params.raw_synapse_mv
