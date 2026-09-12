"""Versioned stimulus adapters, kept separate from recurrent simulation."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Mapping

import numpy as np


SHIU_POISSON_V1 = "shiu_poisson_v1"
PROJECT_RETINA_L1L2_V1 = "project_retina_l1l2_v1"
SHIU_DIRECT_VOLTAGE_AMPLITUDE_MV = 68.75


@dataclass(frozen=True)
class EventStream:
    adapter_id: str
    events: tuple[tuple[float, int, float], ...]
    parameters: Mapping[str, object]
    dt_ms: float

    def __post_init__(self) -> None:
        if not self.adapter_id.endswith("_v1"):
            raise ValueError("adapter_id must be explicitly versioned")
        last_time = -1.0
        for time_ms, target, _ in self.events:
            if time_ms < last_time or not np.isclose(time_ms / self.dt_ms, round(time_ms / self.dt_ms)):
                raise ValueError("events must be sorted and clock-aligned")
            if int(target) != target or target < 0:
                raise ValueError("event targets must be non-negative integers")
            last_time = time_ms

    @property
    def sha256(self) -> str:
        payload = {
            "adapter_id": self.adapter_id,
            "events": self.events,
            "parameters": dict(self.parameters),
            "dt_ms": self.dt_ms,
        }
        return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

    def receipt(self) -> dict:
        return {"adapter_id": self.adapter_id, "parameters": dict(self.parameters), "sha256": self.sha256}


@dataclass(frozen=True)
class RetinaProjection:
    adapter_id: str
    targets: np.ndarray
    rates_hz: np.ndarray
    parameters: Mapping[str, object]


def project_retina_l1l2_v1(
    l1_targets: np.ndarray, l2_targets: np.ndarray, luminance: np.ndarray, rate_hz: float
) -> RetinaProjection:
    """Encode luminance in L1 and its complement in L2 without task labels."""
    l1 = np.asarray(l1_targets, dtype=np.int64)
    l2 = np.asarray(l2_targets, dtype=np.int64)
    values = np.clip(np.asarray(luminance, dtype=np.float64), 0.0, 1.0)
    if l1.shape != l2.shape or l1.shape != values.shape:
        raise ValueError("L1, L2, and luminance arrays must have identical shapes")
    if rate_hz < 0:
        raise ValueError("rate_hz must be non-negative")
    return RetinaProjection(
        PROJECT_RETINA_L1L2_V1,
        np.concatenate([l1, l2]),
        np.concatenate([values * rate_hz, (1.0 - values) * rate_hz]),
        {"rate_hz": float(rate_hz), "l1_encoding": "luminance", "l2_encoding": "complement"},
    )


def shiu_poisson_v1(
    rates_hz: Mapping[int, float], *, duration_ms: float, seed: int, dt_ms: float = 0.1
) -> EventStream:
    """Produce a seeded, clock-aligned direct-voltage event stream."""
    if duration_ms <= 0 or dt_ms <= 0:
        raise ValueError("duration_ms and dt_ms must be positive")
    if not np.isclose(duration_ms / dt_ms, round(duration_ms / dt_ms)):
        raise ValueError("duration_ms must align to dt_ms")
    rng = np.random.default_rng(seed)
    steps = int(round(duration_ms / dt_ms))
    events: list[tuple[float, int, float]] = []
    for target, rate in sorted(rates_hz.items()):
        if int(target) != target or target < 0 or rate < 0:
            raise ValueError("rates require non-negative integer targets and non-negative values")
        count = rng.poisson(float(rate) * duration_ms / 1000.0)
        for step in np.sort(rng.integers(0, steps, size=count)):
            events.append((float(step * dt_ms), int(target), SHIU_DIRECT_VOLTAGE_AMPLITUDE_MV))
    events.sort(key=lambda event: (event[0], event[1]))
    return EventStream(
        SHIU_POISSON_V1,
        tuple(events),
        {"seed": int(seed), "duration_ms": float(duration_ms), "direct_voltage_amplitude_mv": SHIU_DIRECT_VOLTAGE_AMPLITUDE_MV, "targeted_refractory_ms": 0.0},
        dt_ms,
    )
