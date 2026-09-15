#!/usr/bin/env python3
"""Build and verify one frozen core-only null per guarded invocation."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np

from hex_core import load_core, save_core
from attest_graph_units import attested_unit
from nulls import BUILDERS
from substrate import GRAPHS_DIR, RESULTS_DIR
from verify import report, verify


ORDER = ("degree", "cell_sign", "er")
NULL_VERSION = {"degree": 2, "cell_sign": 3, "er": 2}
SEED = 0
SWAPS_PER_EDGE = 10
CORE_PATH = GRAPHS_DIR / "hex_core_v1.npz"
ATTESTATION = RESULTS_DIR / "graph_weight_units_v1.json"
SIGNAL_GATE = RESULTS_DIR / "e1_v2_signal_gate.json"
TOPOLOGY_SEEDS = (0, 1)
MANIFEST_PATH = RESULTS_DIR / "e1_v2_null_manifest.json"


def null_path(name: str, seed: int = SEED, graphs_dir: Path = GRAPHS_DIR) -> Path:
    if name not in ORDER:
        raise ValueError(f"unknown core null: {name}")
    return Path(graphs_dir) / f"hex_core_{name}_v{NULL_VERSION[name]}_seed{seed}.npz"


def receipt_path(name: str, seed: int = SEED, receipts_dir: Path = RESULTS_DIR) -> Path:
    if name not in ORDER:
        raise ValueError(f"unknown core null: {name}")
    return Path(receipts_dir) / f"phase0_core_{name}_v{NULL_VERSION[name]}_seed{seed}.json"


def resource_receipt_path(name: str, seed: int = SEED, receipts_dir: Path = RESULTS_DIR) -> Path:
    return Path(receipts_dir) / f"phase0_core_{name}_v{NULL_VERSION[name]}_seed{seed}_resource.json"


def completed_resource_receipt_path(
    name: str, seed: int = SEED, receipts_dir: Path = RESULTS_DIR
) -> Path:
    """Return the one successful guarded receipt, retaining failed attempts."""
    base = resource_receipt_path(name, seed, receipts_dir)
    candidates = [base, *sorted(base.parent.glob(f"{base.stem}_v*.json"))]
    completed = []
    for candidate in candidates:
        if not candidate.exists():
            continue
        receipt = json.loads(candidate.read_text())
        if receipt.get("exit_code") == 0 and receipt.get("status") == "COMPLETE":
            completed.append(candidate)
    if len(completed) != 1:
        raise PermissionError(
            f"expected exactly one completed resource receipt for {name} seed {seed}"
        )
    return completed[0]


def require_signal_gate(path: Path = SIGNAL_GATE) -> dict:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"core signal gate receipt not found: {path}")
    receipt = json.loads(path.read_text())
    if receipt.get("gate") != "PASSED":
        raise PermissionError(f"core signal gate is not PASSED: {path}")
    return receipt


def require_predecessors(name: str, receipts_dir: Path = RESULTS_DIR, *, seed: int = SEED) -> None:
    if name not in ORDER:
        raise ValueError(f"unknown core null: {name}")
    for predecessor in ORDER[: ORDER.index(name)]:
        path = receipt_path(predecessor, seed, receipts_dir)
        if not path.exists():
            raise PermissionError(
                f"{name} is locked until {predecessor} has a PASSED receipt"
            )
        receipt = json.loads(path.read_text())
        if receipt.get("gate") != "PASSED" or receipt.get("null") != predecessor:
            raise PermissionError(
                f"{name} is locked because {predecessor} is not verified PASSED"
            )


def refuse_existing_output(
    name: str,
    seed: int = SEED,
    graphs_dir: Path = GRAPHS_DIR,
    receipts_dir: Path = RESULTS_DIR,
) -> None:
    output = null_path(name, seed, graphs_dir)
    candidates = (
        output,
        output.with_suffix(".provenance.json"),
        receipt_path(name, seed, receipts_dir),
    )
    existing = [str(path) for path in candidates if path.exists()]
    if existing:
        raise FileExistsError(
            "refusing to overwrite frozen core-null evidence: "
            + ", ".join(existing)
        )


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def checks_json(checks) -> list[dict]:
    return [
        {"check": check.name, "ok": bool(check.ok), "detail": check.detail}
        for check in checks
    ]


def write_receipt(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n")


def _load_attested_core(path: Path = CORE_PATH, attestation: Path = ATTESTATION):
    receipt = json.loads(Path(attestation).read_text())
    return load_core(path, attested_weight_unit=attested_unit(path, receipt))


def build_one(
    name: str,
    *,
    seed: int = SEED,
    signal_gate: Path = SIGNAL_GATE,
    core_path: Path = CORE_PATH,
    graphs_dir: Path = GRAPHS_DIR,
    receipts_dir: Path = RESULTS_DIR,
) -> dict:
    """Build, verify, save, reload, and reverify exactly one ordered null."""
    require_signal_gate(signal_gate)
    if seed not in TOPOLOGY_SEEDS:
        raise ValueError(f"topology seed {seed} is not frozen")
    if name not in BUILDERS or name not in ORDER:
        raise ValueError(f"unknown core null: {name}")
    require_predecessors(name, receipts_dir, seed=seed)
    refuse_existing_output(name, seed, graphs_dir, receipts_dir)

    real = _load_attested_core(core_path)
    kwargs = {"seed": seed}
    if name == "degree":
        kwargs["swaps_per_edge"] = SWAPS_PER_EDGE

    started = time.monotonic()
    null = BUILDERS[name](real, **kwargs)
    elapsed = time.monotonic() - started
    checks = verify(null, real)
    first_ok = report(checks, f"core {name}")
    output = null_path(name, seed, graphs_dir)
    receipt = receipt_path(name, seed, receipts_dir)
    if not first_ok:
        payload = {
            "gate": "BLOCKED",
            "null": name,
            "reason": "in-memory verification failed",
            "build_seconds": round(elapsed, 3),
            "verification": checks_json(checks),
        }
        write_receipt(receipt, payload)
        raise RuntimeError(f"core {name} verification failed")

    save_core(null, output)
    reloaded = load_core(output)
    reload_checks = verify(reloaded, real)
    reload_ok = report(reload_checks, f"reloaded core {name}")
    payload = {
        "gate": "PASSED" if reload_ok else "BLOCKED",
        "null": name,
        "seed": seed,
        "swaps_per_edge": SWAPS_PER_EDGE if name == "degree" else None,
        "core_sha256": sha256_file(core_path),
        "artifact": str(output),
        "artifact_sha256": sha256_file(output),
        "provenance_sha256": sha256_file(output.with_suffix(".provenance.json")),
        "nodes": int(reloaded.n),
        "edges": int(reloaded.nnz),
        "build_seconds": round(elapsed, 3),
        "provenance": reloaded.provenance,
        "verification": checks_json(reload_checks),
    }
    write_receipt(receipt, payload)
    if not reload_ok:
        raise RuntimeError(f"reloaded core {name} verification failed")
    print(
        f"CORE_NULL_GATE=PASSED null={name} nodes={reloaded.n} "
        f"edges={reloaded.nnz} build_seconds={elapsed:.3f}",
        flush=True,
    )
    return payload


def finalize(
    *,
    signal_gate: Path = SIGNAL_GATE,
    core_path: Path = CORE_PATH,
    graphs_dir: Path = GRAPHS_DIR,
    receipts_dir: Path = RESULTS_DIR,
    manifest_path: Path = MANIFEST_PATH,
    topology_seeds: tuple[int, ...] = TOPOLOGY_SEEDS,
) -> dict:
    """Reload all frozen topology-seed nulls and freeze their manifest."""
    require_signal_gate(signal_gate)
    if tuple(topology_seeds) != TOPOLOGY_SEEDS:
        raise ValueError("finalize requires exactly the frozen topology seeds")
    if manifest_path.exists():
        raise FileExistsError(f"refusing to overwrite manifest: {manifest_path}")

    real = _load_attested_core(core_path)
    null_receipts = {}
    all_checks = {}
    for name in ORDER:
        null_receipts[name] = {}
        all_checks[name] = {}
        for seed in topology_seeds:
            receipt_file = receipt_path(name, seed, receipts_dir)
            if not receipt_file.exists():
                raise PermissionError(f"cannot finalize: missing {name} seed {seed} receipt")
            receipt = json.loads(receipt_file.read_text())
            if (
                receipt.get("gate") != "PASSED"
                or receipt.get("null") != name
                or receipt.get("seed") != seed
            ):
                raise PermissionError(
                    f"cannot finalize: {name} seed {seed} receipt is not PASSED"
                )

            artifact = null_path(name, seed, graphs_dir)
            if sha256_file(artifact) != receipt.get("artifact_sha256"):
                raise ValueError(f"cannot finalize: {name} seed {seed} artifact hash mismatch")
            graph = load_core(artifact)
            checks = verify(graph, real)
            if not report(checks, f"final core {name} seed {seed}"):
                raise RuntimeError(
                    f"cannot finalize: {name} seed {seed} reload verification failed"
                )

            resource_file = completed_resource_receipt_path(name, seed, receipts_dir)
            resource = json.loads(resource_file.read_text())
            null_receipts[name][str(seed)] = {
                **receipt,
                "resource_receipt": str(resource_file),
                "resource": resource,
            }
            all_checks[name][str(seed)] = checks_json(checks)
            del graph

    manifest = {
        "phase": "E1-v2 bounded-core null set",
        "gate": "PASSED",
        "order": list(ORDER),
        "topology_seeds": list(topology_seeds),
        "core": {
            "artifact": str(core_path),
            "sha256": sha256_file(core_path),
            "nodes": int(real.n),
            "edges": int(real.nnz),
        },
        "signal_gate": str(signal_gate),
        "nulls": null_receipts,
        "verification": all_checks,
    }
    write_receipt(manifest_path, manifest)
    print(f"E1_V2_NULL_GATE=PASSED manifest={manifest_path}", flush=True)
    return manifest


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--null", choices=ORDER)
    action.add_argument("--finalize", action="store_true")
    parser.add_argument("--seed", type=int, default=SEED)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.finalize:
        finalize()
    else:
        build_one(args.null, seed=args.seed)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
