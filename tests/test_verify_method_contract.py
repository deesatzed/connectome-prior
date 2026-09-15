from __future__ import annotations
import subprocess, sys, unittest
from pathlib import Path
class VerifyMethodContractTests(unittest.TestCase):
 def test_verifier_passes_current_frozen_v6_evidence(self):
  root=Path(__file__).resolve().parents[1]
  run=subprocess.run([sys.executable,'src/verify_method_contract.py'],cwd=root,text=True,capture_output=True,check=True)
  self.assertIn('E1_V2_METHOD_CONTRACT=PASSED',run.stdout)
