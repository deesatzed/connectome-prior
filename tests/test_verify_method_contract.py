from __future__ import annotations
import json
import shutil
import subprocess, sys, tempfile, unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))


class VerifyMethodContractTests(unittest.TestCase):
    def test_verifier_passes_current_frozen_v6_evidence(self):
        root = Path(__file__).resolve().parents[1]
        run = subprocess.run([sys.executable, "src/verify_method_contract.py"], cwd=root,
                             text=True, capture_output=True, check=True)
        self.assertIn("E1_V2_METHOD_CONTRACT=PASSED", run.stdout)

    def test_verifier_rejects_a_tampered_v6_input(self):
        import verify_method_contract as module
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as d:
            results = Path(d) / "results"
            results.mkdir()
            for source in (root / "results").glob("e1_v2*.json"):
                shutil.copy2(source, results / source.name)
            target = results / "e1_v2_v6_degree_topology0_seed0.json"
            payload = json.loads(target.read_text())
            payload["protocol_sha256"] = "not-the-frozen-protocol"
            target.write_text(json.dumps(payload) + "\n")
            with self.assertRaises(ValueError):
                module.verify(results)
