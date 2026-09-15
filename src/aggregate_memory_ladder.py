"""Freeze completed sequential memory-ladder evidence into one gate receipt."""
from __future__ import annotations

import json
from pathlib import Path


def aggregate(*, output: Path, rung_files: list[tuple[str, Path, Path]]) -> dict:
    output = Path(output)
    if output.exists():
        raise FileExistsError(f"refusing to overwrite memory-ladder receipt: {output}")
    rungs = []
    for name, result_path, resource_path in rung_files:
        result = json.loads(Path(result_path).read_text())
        resource = json.loads(Path(resource_path).read_text())
        if result.get("status") != "PASSED" or result.get("rung") != name:
            raise PermissionError(f"ladder rung {name} did not pass")
        if resource.get("status") != "COMPLETE" or resource.get("exit_code") != 0 or resource.get("peak_rss_mib", 8192) >= 8192:
            raise PermissionError(f"ladder resource receipt {name} did not pass")
        rungs.append({"name": name, "result": str(result_path), "resource": str(resource_path), "peak_rss_mib": resource["peak_rss_mib"]})
    receipt = {"gate": "PASSED", "execution": "sequential_guarded", "memory_limit_mib": 8192, "rungs": rungs}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(receipt, indent=2) + "\n")
    return receipt


if __name__ == "__main__":
    from substrate import RESULTS_DIR
    names = [
        "tiny", "induced_1000", "induced_5000", "core", "reference_tiny", "reference_induced_1000",
    ]
    entries = []
    for name in names:
        version = "v2" if name in {"core", "reference_tiny"} else "v1"
        entries.append((name, RESULTS_DIR / f"lif_memory_ladder_{name}_{version}.json", RESULTS_DIR / f"lif_memory_ladder_{name}_{version}_resource.json"))
    print(f"LIF_MEMORY_LADDER={aggregate(output=RESULTS_DIR / 'lif_memory_ladder_v1.json', rung_files=entries)['gate']}")
