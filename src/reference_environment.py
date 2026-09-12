#!/usr/bin/env python3
"""Pinned environment metadata for the Brian2 semantic-reference oracle."""
from __future__ import annotations

import argparse
import importlib.metadata
import json
import platform
import sys
from pathlib import Path


PINNED_PYTHON = "3.10"
PINNED_BRIAN2 = "2.5.1"
PINNED_NUMPY = "1.22.3"
PINNED_SCIPY = "1.8.1"
PINNED_SETUPTOOLS = "67.8.0"


def read_environment_pins(path: Path) -> dict[str, str]:
    """Read the small Conda dependency subset without adding a YAML dependency."""
    pins: dict[str, str] = {}
    for raw_line in Path(path).read_text().splitlines():
        line = raw_line.strip()
        if not line.startswith("- "):
            continue
        dependency = line[2:]
        if "=" not in dependency:
            continue
        name, version = dependency.split("=", 1)
        pins[name] = version
    return pins


def runtime_receipt() -> dict:
    """Return runtime versions and fail closed if this is not the pinned oracle."""
    import brian2

    versions = {
        "python": f"{sys.version_info.major}.{sys.version_info.minor}",
        "brian2": importlib.metadata.version("brian2"),
        "numpy": importlib.metadata.version("numpy"),
        "scipy": importlib.metadata.version("scipy"),
        "setuptools": importlib.metadata.version("setuptools"),
    }
    expected = {
        "python": PINNED_PYTHON,
        "brian2": PINNED_BRIAN2,
        "numpy": PINNED_NUMPY,
        "scipy": PINNED_SCIPY,
        "setuptools": PINNED_SETUPTOOLS,
    }
    mismatches = {
        name: {"expected": expected[name], "actual": actual}
        for name, actual in versions.items()
        if actual != expected[name]
    }
    if mismatches:
        raise RuntimeError(f"reference environment version mismatch: {mismatches}")
    return {
        "status": "VERIFIED",
        "versions": versions,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "brian2_runtime_version": brian2.__version__,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    receipt = runtime_receipt()
    payload = json.dumps(receipt, indent=2) + "\n"
    if args.output:
        if args.output.exists():
            raise FileExistsError(f"refusing to overwrite reference receipt: {args.output}")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload)
    else:
        print(payload, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
