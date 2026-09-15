"""Receipt-only E1-v2 real-signal gate; never loads a graph or null."""
import json
from pathlib import Path


EVIDENCE_VERSION = "v6"


def adjudicate(protocol_path: Path, results_dir: Path) -> dict:
    frozen = json.loads(Path(protocol_path).read_text())
    if frozen.get("status") != "FROZEN":
        raise PermissionError("protocol is not frozen")
    protocol = frozen["protocol"]
    threshold = float(protocol["baselines"]["test"]) + float(protocol["abort_rules"]["signal_gate"]["minimum_margin"])
    rows = []
    for seed in protocol["paired_seeds"]:
        result = json.loads((Path(results_dir) / f"e1_v2_signal_{EVIDENCE_VERSION}_seed{seed}.json").read_text())
        resource = json.loads((Path(results_dir) / f"e1_v2_signal_{EVIDENCE_VERSION}_seed{seed}_resource.json").read_text())
        passed = result.get("run_status") == "COMPLETE" and resource.get("status") == "COMPLETE" and resource.get("exit_code") == 0 and float(result["held_out_accuracy"]) >= threshold
        rows.append({"seed": seed, "accuracy": result.get("held_out_accuracy"), "passed": passed})
    return {"gate": "PASSED" if all(row["passed"] for row in rows) else "BLOCKED", "threshold": threshold, "seeds": rows}


def write_gate(protocol_path: Path, results_dir: Path, output: Path) -> dict:
    output = Path(output)
    if output.exists():
        raise FileExistsError(f"refusing to overwrite signal gate: {output}")
    payload = adjudicate(protocol_path, results_dir)
    output.write_text(json.dumps(payload, indent=2) + "\n")
    return payload
