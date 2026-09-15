#!/usr/bin/env python3
"""Create hash-bound attestations for graph artifacts expressed in signed mV."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

from dynamics import SIGNED_MV, WeightUnitError, require_weight_unit
from substrate import GRAPHS_DIR, ROOT, UPSTREAM_GRAPH


RAW_SYNAPSE_MV = 0.275
UPSTREAM_BUILDER = ROOT.parent / "flycoinrh" / "build_graph.py"


def sha256_file(path: Path) -> str:
    """Return a streaming SHA-256 without loading a whole graph into memory."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _display_path(path: Path, workspace_root: Path) -> str:
    try:
        return str(path.resolve().relative_to(workspace_root.resolve()))
    except ValueError:
        return str(path.resolve())


def _require_upstream_scale(builder: Path) -> None:
    source = Path(builder).read_text()
    pattern = r"MV_PER_SYNAPSE\s*=\s*0?\.275\b"
    if not re.search(pattern, source):
        raise ValueError(
            f"upstream builder does not declare MV_PER_SYNAPSE={RAW_SYNAPSE_MV}: {builder}"
        )


def write_attestation(
    output: Path,
    *,
    artifacts: list[Path],
    upstream_builder: Path,
    workspace_root: Path = ROOT,
) -> dict:
    """Write one immutable receipt binding artifact hashes to the known unit."""
    output = Path(output)
    workspace_root = Path(workspace_root)
    upstream_builder = Path(upstream_builder)
    if output.exists():
        raise FileExistsError(f"refusing to overwrite immutable attestation: {output}")
    if not artifacts:
        raise ValueError("at least one graph artifact is required")
    if not upstream_builder.is_file():
        raise FileNotFoundError(f"upstream builder not found: {upstream_builder}")
    _require_upstream_scale(upstream_builder)

    entries = []
    seen = set()
    for artifact in artifacts:
        artifact = Path(artifact)
        if not artifact.is_file():
            raise FileNotFoundError(f"graph artifact not found: {artifact}")
        resolved = artifact.resolve()
        if resolved in seen:
            raise ValueError(f"duplicate graph artifact: {artifact}")
        seen.add(resolved)
        entries.append(
            {
                "path": _display_path(artifact, workspace_root),
                "sha256": sha256_file(artifact),
                "weight_unit": SIGNED_MV,
            }
        )

    receipt = {
        "status": "ATTESTED",
        "immutable": True,
        "weight_unit": SIGNED_MV,
        "raw_synapse_mv": RAW_SYNAPSE_MV,
        "unit_contract": (
            "stored graph values are signed millivolts already scaled once "
            "from raw synapse counts"
        ),
        "upstream_builder": _display_path(upstream_builder, workspace_root),
        "upstream_builder_sha256": sha256_file(upstream_builder),
        "artifacts": entries,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(receipt, indent=2) + "\n")
    return receipt


def attested_unit(path: Path, receipt: dict, *, workspace_root: Path = ROOT) -> str:
    """Return the attested unit for ``path`` or fail closed on hash mismatch."""
    path = Path(path)
    digest = sha256_file(path)
    display = _display_path(path, Path(workspace_root))
    for artifact in receipt.get("artifacts", []):
        if artifact.get("path") == display and artifact.get("sha256") == digest:
            unit = artifact.get("weight_unit")
            require_weight_unit(unit)
            return unit
    raise WeightUnitError(f"unattested graph artifact: {path}")


def default_artifacts() -> list[Path]:
    """The measured source and all extant bounded-core v1 graph artifacts."""
    return [
        UPSTREAM_GRAPH,
        GRAPHS_DIR / "hex_core_v1.npz",
        GRAPHS_DIR / "hex_core_degree_v1.npz",
        GRAPHS_DIR / "hex_core_signshuf_v1.npz",
        GRAPHS_DIR / "hex_core_er_v1.npz",
    ]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "results" / "graph_weight_units_v1.json",
    )
    parser.add_argument("--upstream-builder", type=Path, default=UPSTREAM_BUILDER)
    parser.add_argument("--artifact", type=Path, action="append")
    args = parser.parse_args()

    artifacts = args.artifact or default_artifacts()
    receipt = write_attestation(
        args.output,
        artifacts=artifacts,
        upstream_builder=args.upstream_builder,
    )
    print(
        f"GRAPH_WEIGHT_UNITS=ATTESTED artifacts={len(receipt['artifacts'])} "
        f"output={args.output}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
