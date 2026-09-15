#!/usr/bin/env python3
"""Read-only verifier for the corrected E1-v2 v6 evidence chain."""
from __future__ import annotations
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; R=ROOT/'results'
def load(p): return json.loads(Path(p).read_text())
def main():
 assert load(R/'e1_v2_protocol_v6.json')['status']=='FROZEN'
 assert load(R/'e1_v2_signal_gate_v6.json')['gate']=='PASSED'
 plan=load(R/'e1_v2_analysis_plan_v2.json'); assert plan['status']=='FROZEN'
 for name in ('degree','cell_sign','er'):
  for t in (0,1):
   for s in range(5):
    p=R/f'e1_v2_v6_{name}_topology{t}_seed{s}.json'; q=R/f'e1_v2_v6_{name}_topology{t}_seed{s}_resource.json'
    x,y=load(p),load(q)
    assert x['run_status']=='COMPLETE' and x['graphs_loaded_in_process']==1 and x['weight_unit']=='signed_mV'
    assert y['status']=='COMPLETE' and y['exit_code']==0 and y['peak_rss_mib']<8192
 summary=load(R/'e1_v2_summary.json'); assert summary['run_status']=='COMPLETE' and summary['whole_connectome']=='UNTESTED'
 assert summary['conclusion'] in ('SUPPORTED_IN_BOUNDED_CORE','UNSUPPORTED_IN_BOUNDED_CORE','INCONCLUSIVE')
 print('E1_V2_METHOD_CONTRACT=PASSED')
if __name__=='__main__': main()
