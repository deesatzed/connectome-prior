from __future__ import annotations
import json, sys, tempfile, unittest
from pathlib import Path
SRC=Path(__file__).resolve().parents[1]/"src"; sys.path.insert(0,str(SRC))
class AnalyseTests(unittest.TestCase):
 def test_rejects_missing_unit(self):
  import analyse_e1_v2 as m
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"plan.json"; p.write_text(json.dumps({"status":"FROZEN","analysis":{"paired_seeds":[0],"topology_seeds":[0,1]}}))
   with self.assertRaises(FileNotFoundError): m.aggregate(p,Path(d),Path(d)/"out.json")
