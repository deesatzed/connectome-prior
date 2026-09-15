"""Receipt-only aggregator for frozen E1-v2 evidence."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from e1_statistics import paired_summary

def aggregate(plan_path: Path, results_dir: Path, output: Path) -> dict:
    output=Path(output)
    if output.exists(): raise FileExistsError(f"refusing to overwrite summary: {output}")
    plan=json.loads(Path(plan_path).read_text())
    if plan.get("status") != "FROZEN": raise PermissionError("analysis plan is not frozen")
    a=plan["analysis"]
    rows={}
    for name in ("degree","cell_sign","er"):
      rows[name]={}
      for topology in a["topology_seeds"]:
       for seed in a["paired_seeds"]:
        path=Path(results_dir)/f"e1_v2_v6_{name}_topology{topology}_seed{seed}.json"
        if not path.exists(): raise FileNotFoundError(path)
        receipt=json.loads(path.read_text())
        resource=path.with_name(path.stem+"_resource.json")
        if receipt.get("run_status")!="COMPLETE" or not resource.exists(): raise PermissionError(f"invalid unit: {path}")
        r=json.loads(resource.read_text())
        if r.get("status")!="COMPLETE" or r.get("exit_code")!=0: raise PermissionError(f"unsafe unit: {path}")
        rows[name].setdefault(seed,[]).append(float(receipt["held_out_accuracy"]))
    real=[]
    for seed in a["paired_seeds"]:
      path=Path(results_dir)/f"e1_v2_signal_v6_seed{seed}.json"
      if not path.exists(): raise FileNotFoundError(path)
      real.append(float(json.loads(path.read_text())["held_out_accuracy"]))
    summaries={}
    for name in rows:
      null=np.array([np.mean(rows[name][s]) for s in a["paired_seeds"]])
      summaries[name]=paired_summary(real=np.array(real),null=null,baseline=.25,test_samples=a["endpoint"]["test_samples"],bootstrap_seed=a["uncertainty"]["seed"],bootstrap_draws=a["uncertainty"]["draws"])
    ci=summaries["degree"]["bootstrap_95_ci"]
    conclusion="SUPPORTED_IN_BOUNDED_CORE" if ci[0]>0 else "UNSUPPORTED_IN_BOUNDED_CORE" if ci[1]<=0 else "INCONCLUSIVE"
    payload={"run_status":"COMPLETE","whole_connectome":"UNTESTED","conclusion":conclusion,"real_accuracy":real,"summaries":summaries}
    output.write_text(json.dumps(payload,indent=2)+"\n")
    return payload
