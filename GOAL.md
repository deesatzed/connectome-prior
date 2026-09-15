/goal

OUTCOME: Complete the dual-engine LIF and E1-v2 method repair so that this
repository has (1) a Brian2 2.5.1 semantic reference, (2) a memory-bounded
sparse alpha-LIF engine proven against that reference, and (3) a frozen,
resource-safe, statistically valid bounded-core E1-v2 result produced without
reusing the invalid historical decision rule.

PROOF OF DONE:

1. Historical evidence is preserved but correctly classified.
   - `results/e1_method_invalidation_2026-09-11.json` exists, is immutable, and
     identifies the hashes of affected historical receipts.
   - It records the double weight scaling, dynamics mismatch, missing gain
     training, under-resolved/unstratified evaluation, and invalid IQR
     interpretation.
   - `docs/06-e1-status.md` and `docs/09-hex-core-status.md` call the historical
     bounded result `INCONCLUSIVE / METHOD-INVALID`, not `UNSUPPORTED`.

2. Graph weights have a machine-enforced unit contract.
   - New scientific graphs declare `signed_mV`.
   - Unknown or raw-count units are rejected unless passed through an explicit
     conversion.
   - A one-synapse fixture proves that one raw synapse contributes `0.275 mV`,
     never `0.075625 mV`.

3. The reference dynamics match the published model.
   - The isolated reference environment pins Brian2 2.5.1.
   - The implementation explicitly fixes `dt=0.1 ms`, `tau_m=20 ms`,
     `tau_syn=5 ms`, refractory `2.2 ms`, delay `1.8 ms`, threshold/reset
     `-45/-52 mV`, and `0.275 mV` per raw synapse.
   - A reference provenance receipt records upstream URLs, file hashes,
     dependency versions, and the exact local equations.

4. The sparse engine is independently validated.
   - Deterministic excitatory, inhibitory, mixed-sign, delay, reset,
     refractory, external-drive, and recurrent-chain fixtures agree with the
     Brian2 reference within one `0.1 ms` timestep and with identical spike
     counts.
   - The sparse path allocates no dense `N x N` connectivity matrix.
   - The ridge path allocates no feature-by-feature system when features exceed
     samples.
   - `results/lif_engine_parity_v1.json` records a passing oracle gate.

5. Memory containment is measured, not assumed.
   - Every scientific or graph-loading command runs through `src/safe_run.py`
     with `--memory-mib 8192` and a unique resource receipt.
   - A preflight refuses predicted peak RSS above 6 GiB.
   - Reference and sparse memory ladders run sequentially and are recorded in
     `results/lif_memory_ladder_v1.json`.
   - No workload uses `nohup`, `&`, joblib parallelism, or `n_proc=-1`.
   - The largest permitted smoke completes below 8 GiB; exit 125 blocks scale-up.

6. E1-v2 is frozen before null outcomes are observed.
   - `results/e1_v2_protocol.json` records the graph hashes, retained-input
     coverage, stimulus adapter, gain parameterization, optimizer and budget,
     stratified splits, paired seeds, topology-null seeds, baselines, primary
     endpoint, uncertainty/statistical method, abort rules, and resource ladder.
   - Gain optimization, readout fitting, validation selection, and final test
     evaluation use disjoint declared roles.
   - The test split and null outcomes cannot influence optimizer or
     hyperparameter selection.

7. Nulls satisfy their actual causal contracts.
   - Degree nulls preserve each neuron's in/out degree, annotation arrays,
     signed weights, and presynaptic biological sign, across multiple topology
     seeds.
   - The sign null assigns one sign per presynaptic neuron and preserves
     neuron-level sign counts; changes to edge-level sign balance are reported.
   - Erdos-Renyi is labelled a destructive sensitivity control and is not used
     as an isolated wiring-effect comparator.
   - Annotation equality is checked elementwise.

8. A claim-bearing bounded-core comparison is completed only after every
   predecessor gate passes.
   - The real-only signal gate passes before any E1-v2 null result is loaded.
   - Real and null graphs run one graph and one seed per guarded process.
   - Every result has an immutable scientific receipt and matching resource
     receipt containing engine ID, graph hash, weight unit, stimulus ID, seed,
     dynamics, code revision, elapsed time, and peak RSS.
   - The aggregate reports effect sizes, paired uncertainty, per-split
     baselines, and one of `SUPPORTED_IN_BOUNDED_CORE`,
     `UNSUPPORTED_IN_BOUNDED_CORE`, or `INCONCLUSIVE` using the frozen rule.
   - It explicitly leaves the original whole-connectome Claim 1 untested.

9. Run the final verification surface and retain actual output:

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
   ```

SCOPE:

- Create or modify only:
  - `GOAL.md`, `DECISIONS.md`, `PROGRESS.md`, and `TASK_QUEUE.md`;
  - `docs/02-experiments.md`, `docs/06-e1-status.md`,
    `docs/07-resource-safety.md`, `docs/09-hex-core-status.md`, and
    `docs/plans/`;
  - `src/dynamics.py`, `src/lif.py`, `src/lif_brian.py`,
    `src/lif_sparse.py`, `src/stimulus.py`, `src/substrate.py`,
    `src/hex_core.py`, `src/nulls.py`, `src/verify.py`, `src/e1.py`,
    `src/e1_core.py`, and new narrowly scoped E1-v2/preflight/verifier modules;
  - corresponding `tests/test_*.py` files;
  - a minimal isolated reference-environment specification; and
  - new versioned graph/result/provenance receipts required by this goal.
- Read/reference:
  - `AGENTS.md` and `docs/07-resource-safety.md` before every execution batch;
  - `docs/plans/2026-09-11-dual-lif-engine-design.md`;
  - the Shiu et al. official model and archived environment;
  - existing historical graph and result artifacts without modifying them.
- Do not modify:
  - the upstream `flycoinrh` checkout or source graph;
  - historical NPZ or JSON evidence already used in a receipt;
  - unrelated project files; or
  - the 8 GiB ceiling without a separate explicit user decision.
- Non-goals:
  - claiming whole-connectome validation from the bounded core;
  - tuning a model until the real graph beats a null;
  - implementing E3, E4, E5, deployment, or ensemble claims;
  - optimizing GPU execution or adding concurrency; and
  - broad cleanup unrelated to the method repair.

CONSTRAINTS:

- Preserve `W[post, pre]` throughout storage, simulation, null construction,
  and verification.
- Preserve the legacy simulator only for reproducibility; new evidence must
  select an engine explicitly.
- Do not silently infer weight units from numerical magnitude.
- Do not overwrite immutable evidence. Use a new versioned artifact or stop.
- Use TDD: create a failing focused test, observe the expected failure,
  implement the smallest correction, and rerun the focused plus nearest
  regression tests.
- Do not remove, skip, loosen, or rewrite a test merely to make a gate pass.
- Keep Brian2 isolated; do not mutate the global Python 3.13 environment.
- Do not add a dependency unless its role and version are recorded.
- Do not parallelize scientific trials. The official upstream `n_proc=-1`
  default is prohibited here.
- Do not report IQR overlap as equivalence or failure to reject as proof of no
  difference.
- Do not inspect final test/null outcomes while selecting gains,
  hyperparameters, splits, thresholds, or stopping rules.
- A negative scientific outcome is valid and must not trigger unplanned tuning.
- Preserve and report dirty-worktree truth. Never revert unrelated user changes,
  including `results/safe-run.lock`.

SAFETY / PROVENANCE:

- Treat simulator semantics, graph direction, weight unit, input adapter, null
  identity, split identity, and code revision as evidence-critical provenance.
- Separate verified implementation behavior from intended or deferred behavior.
- Preserve original receipts and add supersession/invalidation records rather
  than rewriting history.
- Every scientific claim must point to a method-valid result and its matching
  resource receipt.
- If Brian2 2.5.1 cannot be installed or executed safely on this Mac, stop and
  record the incompatibility; do not silently substitute another version.
- Prefer explicit uncertainty and a blocked gate over fake completion.

ITERATION:

1. Follow `docs/plans/2026-09-11-dual-lif-engine-implementation.md` in order.
2. Before each batch, reread `AGENTS.md`, `docs/07-resource-safety.md`, this
   goal, and the current `PROGRESS.md`/`DECISIONS.md` if present.
3. Work in small TDD batches and record the exact commands, exit codes,
   artifact hashes, peak RSS, decisions, and remaining risks in `PROGRESS.md`.
4. Commit only files owned by the completed batch; do not include the user's
   unrelated dirty files. If a clean commit cannot be made safely, retain the
   diff and record why.
5. Run focused tests after every change and the complete unit suite after each
   phase.
6. Run scientific/resource steps sequentially through `safe_run.py` with unique
   immutable receipts.
7. Scale only one rung after the immediately smaller rung passes both semantic
   and resource gates.
8. Classify every new finding as verified, inferred, or unresolved. Do not let
   documentation outrun evidence.

STOP:

Pause execution and write a precise blocker to `PROGRESS.md` if:

- credentials, an account, destructive action, production deployment,
  sensitive data, or legal/compliance judgment becomes necessary;
- Brian2 2.5.1 cannot be installed or made to execute in an isolated
  environment after three distinct compatibility mitigations;
- sparse/reference parity still fails after three distinct root-cause repairs;
- `safe_run.py` exits 125, the monitor fails closed, or predicted RSS exceeds
  6 GiB; reduce/chunk the workload rather than raising the ceiling;
- an immutable output path already exists with different content;
- a required upstream artifact/hash no longer matches;
- the real-only signal gate fails, in which case no E1-v2 null comparison runs;
- the same failure persists after three evidence-based mitigation attempts;
- completing the next step would require changing the frozen hypothesis,
  endpoint, null contract, or product scope; or
- work would overwrite or revert unrelated user changes.

COMPLETE:

Mark this goal complete only when every applicable PROOF OF DONE item passes
using actual command output and artifact inspection, every result is linked to
its immutable provenance/resource receipt, the full regression suite passes,
and the bounded-core conclusion is reported exactly as produced by the frozen
method. Passing engineering tests alone does not complete the scientific goal;
a blocked scientific gate remains blocked.
