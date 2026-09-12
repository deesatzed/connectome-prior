"""Real-only E1-v2 signal gate; null graphs are intentionally unreachable."""
from __future__ import annotations

import json
from pathlib import Path

from attest_graph_units import attested_unit
from hex_core import load_core
from substrate import GRAPHS_DIR, RESULTS_DIR


GRAPH_ID = "real"


def events_for_image(retina, image, *, seed: int, duration_ms: float, rate_hz: float):
    """Create the frozen named event stream without any task-label input."""
    from stimulus import shiu_poisson_v1

    projection = retina.project_v1(image, rate_hz=rate_hz)
    rates: dict[int, float] = {}
    for target, rate in zip(projection.targets, projection.rates_hz):
        rates[int(target)] = rates.get(int(target), 0.0) + float(rate)
    return shiu_poisson_v1(rates, duration_ms=duration_ms, seed=seed)


def _require(path: Path, *, key: str, expected: str, label: str) -> dict:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"{label} receipt not found: {path}")
    payload = json.loads(path.read_text())
    if payload.get(key) != expected:
        raise PermissionError(f"{label} is not {expected}: {path}")
    return payload


def run_real_seed(
    seed: int,
    *,
    parity: Path = RESULTS_DIR / "lif_engine_parity_v1.json",
    ladder: Path = RESULTS_DIR / "lif_memory_ladder_v1.json",
    protocol: Path = RESULTS_DIR / "e1_v2_protocol_v3.json",
    attestation: Path = RESULTS_DIR / "graph_weight_units_v1.json",
) -> dict:
    """Validate all frozen predecessors before the single real-core graph load."""
    _require(parity, key="gate", expected="PASSED", label="engine parity")
    _require(ladder, key="gate", expected="PASSED", label="memory ladder")
    frozen = _require(protocol, key="status", expected="FROZEN", label="E1-v2 protocol")
    attested = _require(attestation, key="status", expected="ATTESTED", label="graph unit attestation")
    core_path = GRAPHS_DIR / "hex_core_v1.npz"
    unit = attested_unit(core_path, attested)
    graph = load_core(core_path, attested_weight_unit=unit)
    if frozen["protocol"]["graph_hashes"].get("bounded_core") != __import__("attest_graph_units").sha256_file(core_path):
        raise PermissionError("frozen protocol does not bind the loaded bounded core")
    raise RuntimeError("E1-v2 real execution is not implemented; no scientific result was written")
