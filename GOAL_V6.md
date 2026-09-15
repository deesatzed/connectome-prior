/goal

OUTCOME: Complete the corrected E1-v2 (v6) bounded-core comparison without
altering its frozen protocol or reusing method-invalid v5 evidence. Produce one
immutable, resource-safe result and matching resource receipt for every frozen
null unit; aggregate them under the frozen paired-bootstrap rule; independently
verify the complete method contract; and document the resulting bounded-core
conclusion without making a whole-connectome claim.

CURRENT CHECKPOINT (verified 2026-09-14):

- Passed, committed predecessors:
  - `results/lif_engine_parity_v1.json`
  - `results/lif_memory_ladder_v1.json`
  - `results/e1_v2_protocol_v6.json`
  - `results/e1_v2_signal_gate_v6.json`
  - `results/e1_v2_analysis_plan_v2.json`
  - `results/e1_v2_null_manifest.json`
- All five corrected real-only v6 seeds passed the frozen 0.30 signal gate.
- Completed, committed null units: all 30 frozen degree, cell-sign, and ER
  units (topologies 0 and 1, paired seeds 0–4). These are evidence only; they
  must not change the protocol, null contract, endpoint, threshold, or
  execution order.
- `results/e1_v2_summary.json` is preserved as the immutable initial report.
  Its hash-bound reporting-schema supersession record points to
  `results/e1_v2_summary_v2.json`, which retains the frozen paired-bootstrap
  conclusion `UNSUPPORTED_IN_BOUNDED_CORE`, the whole-connectome state
  `UNTESTED`, and the complete provenance/peak inventory.
- `results/e1_v2_v5_schedule_invalidation.json` preserves and classifies the
  prior v5 result lineage as `METHOD_INVALID` due to role-local event indexing.
- The user-owned `results/safe-run.lock` modification is expected dirty state.
  Never stage, alter, or revert it.

PROOF OF DONE:

1. The corrected v6 frozen inputs remain hash-bound and valid.
   - `results/e1_v2_protocol_v6.json` has `status == "FROZEN"`.
   - `results/e1_v2_signal_gate_v6.json` has `gate == "PASSED"`.
   - `results/e1_v2_analysis_plan_v2.json` has `status == "FROZEN"` and its
     three input hashes match the v6 protocol, v6 signal gate, and null
     manifest exactly.
   - No v5 result is read as a v6 input or used in the conclusion.

2. Exactly 30 method-valid v6 null work units exist, one for every frozen
   combination of null, topology seed, and paired seed:
   - nulls: `degree`, `cell_sign`, `er`;
   - topology seeds: `0`, `1`;
   - paired seeds: `0`, `1`, `2`, `3`, `4`.
   Each `results/e1_v2_v6_<null>_topology<T>_seed<S>.json` has
   `run_status == "COMPLETE"`, a matching immutable `_resource.json` receipt,
   the sparse engine ID, `signed_mV`, a matching v6 protocol hash and analysis
   plan hash, one graph loaded in process, and a verified manifest graph hash.

3. Every v6 null unit is generated safely.
   - Each graph-loading or scientific invocation uses exactly one foreground
     `src/safe_run.py --memory-mib 8192 --receipt ...` command.
   - Each resource receipt has `status == "COMPLETE"`, `exit_code == 0`, two
     forced numeric threads, and `peak_rss_mib < 8192`.
   - The preflight attached to each scientific receipt is below 6144 MiB.
   - No `nohup`, `&`, joblib parallelism, `n_proc=-1`, concurrent workload, or
     raised memory ceiling is used.

4. A pure, receipt-only aggregator and its focused tests are implemented.
   - Create `src/analyse_e1_v2.py` and narrowly scoped tests.
   - It loads only immutable JSON receipts and resource receipts: never graph
     artifacts, datasets, simulator code paths, or null-construction code.
   - It fails closed on missing, duplicate, wrong-version, failed,
     hash-mismatched, incomplete, or method-invalid inputs.
   - It aggregates the two topology results within each paired seed exactly as
     `mean_null_accuracy_within_paired_seed`, then applies the frozen degree
     paired-bootstrap rule with 10,000 draws and seed 20260912.
   - `results/e1_v2_summary.json` is immutable and is superseded only by the
     hash-bound `results/e1_v2_summary_v1_supersession.json`. Its immutable
     `results/e1_v2_summary_v2.json` successor has `run_status == "COMPLETE"`;
     it reports raw paired values, effect sizes, paired interval,
     per-split baselines, accuracy resolution, every resource peak, all input
     hashes, missing/failed units (empty on success), exactly one allowed
     bounded-core conclusion, and `whole_connectome: "UNTESTED"`.

5. The conclusion is determined only by the frozen degree rule:
   - `SUPPORTED_IN_BOUNDED_CORE` only if the degree paired-bootstrap 95% CI
     lower bound is greater than zero.
   - `UNSUPPORTED_IN_BOUNDED_CORE` only if its upper bound is less than or
     equal to zero.
   - Otherwise `INCONCLUSIVE`.
   - `cell_sign` is a mechanistic sensitivity and `er` a destructive
     sensitivity control; neither can independently establish a wiring-effect
     claim. Do not use IQR overlap, failed rejection, or early units as a
     conclusion rule.

6. A read-only final method verifier and focused tests are implemented.
   - Create `src/verify_method_contract.py` and
     `tests/test_verify_method_contract.py` using TDD.
   - The verifier rejects v5 inputs, overwritten/malformed evidence, missing
     pairings, unsafe resource receipts, incorrect version paths, wrong input
     hashes, wrong null roles, and a summary inconsistent with frozen analysis
     rules.
   - It returns nonzero on any violation and exits 0 only for the complete
     v6 evidence chain.

7. Truth documentation is synchronized without rewriting history.
   - `docs/06-e1-status.md` and `docs/09-hex-core-status.md` preserve the
     historical E1 tables and `INCONCLUSIVE / METHOD-INVALID` classification,
     clearly separate v5 invalidation from v6, and report only the summary's
     exact bounded-core conclusion.
   - `PROGRESS.md` records commands, exit codes, peaks, evidence hashes,
     conclusion, remaining scope, and the retained dirty lock.
   - `TASK_QUEUE.md` accurately marks completed gates and final verification.
   - `GOAL.md` final verification references v6 protocol/gate/plan artifacts,
     not superseded v1/v5 paths.

8. Final verification passes with actual output retained:

   ```sh
   /Users/o2satz/miniforge3/envs/py313/bin/python3 -m unittest \
     discover -s tests -p 'test_*.py' -v
   /Users/o2satz/miniforge3/envs/py313/bin/python3 -m py_compile src/*.py tests/*.py
   /Users/o2satz/miniforge3/envs/py313/bin/python3 src/verify_method_contract.py
   jq -e '.gate == "PASSED"' results/lif_engine_parity_v1.json
   jq -e '.gate == "PASSED"' results/lif_memory_ladder_v1.json
   jq -e '.status == "FROZEN"' results/e1_v2_protocol_v6.json
   jq -e '.gate == "PASSED"' results/e1_v2_signal_gate_v6.json
   jq -e '.status == "FROZEN"' results/e1_v2_analysis_plan_v2.json
   jq -e '.run_status == "COMPLETE"' results/e1_v2_summary_v2.json
   git diff --check
   git status --short --branch
   ```

SCOPE:

- Create or modify only `GOAL_V6.md`, `GOAL.md`, `DECISIONS.md`, `PROGRESS.md`,
  `TASK_QUEUE.md`, `docs/06-e1-status.md`, `docs/09-hex-core-status.md`,
  `src/analyse_e1_v2.py`, `src/verify_method_contract.py`, directly related
  E1-v2 modules only if a tested contract defect is found, corresponding
  `tests/test_*.py`, and new v6 result/resource/summary receipts.
- Read/reference `AGENTS.md`, `docs/07-resource-safety.md`,
  `docs/plans/2026-09-11-dual-lif-engine-implementation.md`, the frozen v6
  receipts, and the v5 invalidation receipt before any relevant action.
- Do not modify upstream `flycoinrh`, source graph artifacts, historical NPZ or
  JSON evidence, v5 receipts, null-manifest artifacts, the 8 GiB ceiling, or
  unrelated project files.
- Non-goals: full-connectome validation, embodied/MuJoCo work, GPU
  optimization, new task hypotheses, E3–E5, tuning after observed outcomes,
  concurrency, or a claim beyond the bounded core.

CONSTRAINTS:

- Preserve `W[post, pre]`, `signed_mV`, the Brian2 reference boundary, sparse
  engine identity, frozen splits, original-dataset-index event-seed schedule,
  paired seeds, topology seeds, optimizer budget, endpoint, and analysis rule.
- Never overwrite evidence. If an output path exists, inspect and preserve it;
  use a new version only if the frozen method itself is invalidated and record
  a supersession receipt.
- Use TDD for source/test changes: add a failing focused test, observe the
  failure, implement the smallest correction, then rerun focused and nearest
  regression tests. Never weaken tests to obtain a pass.
- Make no source edits during a scientific run. Commit code before launching a
  run so its captured code revision is meaningful.
- Do not inspect outcomes to choose gains, parameters, split assignments,
  thresholds, nulls, stop rules, or conclusion criteria. A negative outcome is
  valid evidence.
- Preserve `results/safe-run.lock` as unrelated dirty state.

SAFETY / PROVENANCE:

- Before every scientific batch, reread `AGENTS.md`,
  `docs/07-resource-safety.md`, this goal, `PROGRESS.md`, and `DECISIONS.md`.
- Run exactly one scientific command at a time, in the foreground, through
  `safe_run.py` with `--memory-mib 8192` and a unique resource receipt.
- After each unit, inspect both receipts, verify exit code/peak/provenance,
  commit only that unit's result and resource receipts, then and only then
  start the next unit.
- Treat simulator semantics, graph hash, unit, stimulus, split/event schedule,
  null identity, analysis-plan hash, code revision, and resource receipt as
  evidence-critical. Separate verified facts from inference.

ITERATION:

1. Reconcile the current inventory against the 30-unit matrix; do not rerun an
   existing immutable unit. Resume in frozen order: remaining degree units,
   then cell-sign units, then ER units; within each null run topology 0 then 1
   and paired seeds ascending.
2. Before each launch, prove the exact result and resource paths do not exist,
   reread the safety/provenance files, then run one guarded unit.
3. On terminal completion, inspect the scientific and resource receipt, commit
   only the pair, and record the command, exit code, peak RSS, hash, and
   remaining matrix count in `PROGRESS.md` at a safe batch checkpoint.
4. After all 30 units exist, implement the receipt-only aggregator test-first,
   run it once to create the immutable summary, inspect it, and commit it.
5. Implement the final verifier test-first, synchronize truth documents, run
   the entire verification surface, and commit only the owned final files.

STOP:

Pause and write a precise blocker to `PROGRESS.md` if any guarded process exits
125, the monitor fails closed, preflight exceeds 6144 MiB, a required frozen
input hash differs, an expected artifact is missing/corrupt, an immutable
output already exists with different content, the same failure persists after
three evidence-based mitigations, or the next action would change the frozen
hypothesis/endpoint/null contract/scope. Do not raise the memory ceiling,
retry by overwrite, tune against an outcome, or substitute a v5 artifact.

COMPLETE:

Mark this goal complete only when every proof item is established by current
artifact inspection and actual command output, all 30 v6 null units and their
matching safe-run receipts are present and valid, the immutable summary and
read-only verifier agree with the frozen analysis plan, the full test and
verification surface passes, documentation distinguishes historical invalid
evidence from the v6 result, and the final conclusion states explicitly that
the whole-connectome claim remains untested.
