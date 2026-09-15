#!/usr/bin/env python3
"""Read-only verifier for the complete corrected E1-v2 v6 evidence chain."""
from __future__ import annotations

import hashlib
import json
import tempfile
from pathlib import Path

from analyse_e1_v2 import aggregate


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"


def _load(path: Path) -> dict:
    try:
        return json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"malformed evidence: {path}") from exc


def _hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def verify(results: Path = RESULTS) -> None:
    """Fail closed unless v2 is a complete, hash-bound recomputation of v6."""
    results = Path(results)
    protocol = results / "e1_v2_protocol_v6.json"
    gate = results / "e1_v2_signal_gate_v6.json"
    plan = results / "e1_v2_analysis_plan_v2.json"
    manifest = results / "e1_v2_null_manifest.json"
    _require(_load(protocol).get("status") == "FROZEN", "v6 protocol not frozen")
    _require(_load(gate).get("gate") == "PASSED", "v6 signal gate not passed")
    plan_data = _load(plan)
    _require(plan_data.get("status") == "FROZEN", "analysis plan not frozen")
    inputs = plan_data.get("inputs", {})
    for key, path in (("protocol_sha256", protocol),
                      ("signal_gate_sha256", gate),
                      ("null_manifest_sha256", manifest)):
        _require(inputs.get(key) == _hash(path), f"wrong frozen input hash: {path}")
    v1 = results / "e1_v2_summary.json"
    v2 = results / "e1_v2_summary_v2.json"
    supersession = _load(results / "e1_v2_summary_v1_supersession.json")
    _require(supersession.get("status") == "SUPERSEDED_REPORTING_SCHEMA",
             "missing reporting-schema supersession")
    _require(supersession.get("method_status") == "V6_PROTOCOL_AND_ANALYSIS_RULE_UNCHANGED",
             "supersession changes frozen method")
    _require(supersession.get("supersedes", {}).get("path") == "results/e1_v2_summary.json"
             and supersession["supersedes"].get("sha256") == _hash(v1),
             "incorrect v1 summary binding")
    _require(supersession.get("successor", {}).get("path") == "results/e1_v2_summary_v2.json"
             and supersession["successor"].get("sha256") == _hash(v2),
             "incorrect v2 summary binding")
    claimed = _load(v2)
    _require(claimed.get("format") == "e1_v2_summary_v2"
             and claimed.get("run_status") == "COMPLETE"
             and claimed.get("whole_connectome") == "UNTESTED",
             "invalid v2 summary header")
    _require(not any("v5" in name.lower() for name in claimed.get("input_hashes", {})),
             "v5 input used by v6 summary")
    with tempfile.TemporaryDirectory() as temp:
        recomputed = aggregate(plan, results, Path(temp) / "recomputed.json")
    _require(claimed == recomputed, "summary inconsistent with frozen receipts/rule")


def main() -> None:
    verify()
    print("E1_V2_METHOD_CONTRACT=PASSED")


if __name__ == "__main__":
    main()
