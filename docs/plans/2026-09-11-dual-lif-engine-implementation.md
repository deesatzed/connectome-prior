# Dual LIF Engine and E1-v2 Method Repair Implementation Plan

> **For Codex:** REQUIRED SUB-SKILL: Use executing-plans to implement this plan task-by-task.

**Goal:** Build a Brian2 2.5.1 reference engine and a bounded sparse alpha-LIF engine, prove their semantic agreement, then execute a frozen and statistically valid bounded-core E1-v2 comparison under the 8 GiB process-group limit.

**Architecture:** A shared contract module makes dynamics, graph-weight units, stimulus events, and receipts explicit. Brian2 is the small-network semantic oracle; a CSC/event-driven engine is the production implementation and cannot advance until it matches the oracle. E1-v2 freezes its optimizer, split, null, statistical, and resource protocol before any claim-bearing null result is observed.

**Tech Stack:** Python 3.13 production runtime, isolated Python 3.10/Brian2 2.5.1 reference runtime, NumPy, SciPy sparse matrices, stdlib `unittest`, JSON receipts, SHA-256 provenance, and `src/safe_run.py` resource supervision.

**Repository note:** This checkout is a Git repository at commit `28fd7d7` on `main`. The older hex-core plan's statement that Git is unavailable is stale. Preserve the user's existing modification to `results/safe-run.lock`; never stage or revert it as part of this plan.

---

### Task 1: Establish the truth ledger and invalidate the old scientific interpretation

**Files:**
- Create: `DECISIONS.md`
- Create: `PROGRESS.md`
- Create: `TASK_QUEUE.md`
- Create: `results/e1_method_invalidation_2026-09-11.json`
- Modify: `docs/06-e1-status.md`
- Modify: `docs/09-hex-core-status.md`
- Test: `tests/test_method_invalidation.py`

**Step 1: Write the failing receipt test**

Create a test that loads the invalidation receipt and asserts:

```python
self.assertEqual(receipt["status"], "METHOD_INVALID")
self.assertEqual(receipt["replacement_status"], "INCONCLUSIVE")
self.assertIn("double_weight_scaling", receipt["reasons"])
self.assertIn("dynamics_mismatch", receipt["reasons"])
self.assertIn("gain_training_absent", receipt["reasons"])
self.assertIn("invalid_statistical_decision", receipt["reasons"])
self.assertGreater(len(receipt["superseded_artifacts"]), 0)
```

Each superseded artifact entry must include a relative path and current SHA-256.

**Step 2: Run it and observe RED**

```sh
/Users/o2satz/miniforge3/envs/py313/bin/python3 -m unittest \
  tests.test_method_invalidation -v
```

Expected: FAIL because the receipt does not exist.

**Step 3: Write the immutable receipt and truth files**

Hash, but do not modify, the historical aggregate and per-seed E1-core result
files. Record only demonstrated defects. State explicitly that resource
receipts and graph hashes remain useful operational evidence even though the
scientific interpretation is superseded.

In both status documents, replace the active `UNSUPPORTED` interpretation with
`INCONCLUSIVE / METHOD-INVALID`. Preserve the old measured table and label it
historical.

`DECISIONS.md` records the approved reference-plus-production architecture.
`PROGRESS.md` records the recovery state and commands. `TASK_QUEUE.md` mirrors
the remaining task order and gates from this plan.

**Step 4: Run focused tests and documentation checks**

```sh
/Users/o2satz/miniforge3/envs/py313/bin/python3 -m unittest \
  tests.test_method_invalidation -v
rg -n 'UNSUPPORTED' docs/06-e1-status.md docs/09-hex-core-status.md
```

Expected: test PASS; remaining `UNSUPPORTED` occurrences appear only inside a
clearly labelled historical field/name quotation.

**Step 5: Commit the batch**

```sh
git add DECISIONS.md PROGRESS.md TASK_QUEUE.md \
  results/e1_method_invalidation_2026-09-11.json \
  docs/06-e1-status.md docs/09-hex-core-status.md \
  tests/test_method_invalidation.py
git commit -m "docs: invalidate method-flawed E1 interpretation"
```

Do not stage `results/safe-run.lock`.

---

### Task 2: Add canonical dynamics and graph-weight contracts

**Files:**
- Create: `src/dynamics.py`
- Modify: `src/substrate.py`
- Modify: `src/hex_core.py`
- Test: `tests/test_dynamics_contract.py`
- Test: `tests/test_graph_contract.py`
- Test: `tests/test_hex_core.py`

**Step 1: Write failing unit-contract tests**

Cover these APIs:

```python
params = AlphaLIFParams()
self.assertEqual(params.dt_ms, 0.1)
self.assertEqual(params.tau_m_ms, 20.0)
self.assertEqual(params.tau_syn_ms, 5.0)
self.assertEqual(params.refractory_ms, 2.2)
self.assertEqual(params.delay_ms, 1.8)
self.assertEqual(params.raw_synapse_mv, 0.275)

require_weight_unit("signed_mV")
with self.assertRaises(WeightUnitError):
    require_weight_unit(None)
with self.assertRaises(WeightUnitError):
    require_weight_unit("raw_synapse_count")

self.assertEqual(raw_counts_to_signed_mv(np.array([1.0]), np.array([1.0]))[0], 0.275)
```

Add graph-construction tests showing that the engine-facing value for a single
raw synapse is `0.275`, not `0.075625`.

**Step 2: Run focused tests and observe RED**

```sh
/Users/o2satz/miniforge3/envs/py313/bin/python3 -m unittest \
  tests.test_dynamics_contract tests.test_graph_contract tests.test_hex_core -v
```

Expected: FAIL because the contracts do not exist.

**Step 3: Implement immutable contract types**

Implement the minimal public surface:

```python
SIGNED_MV = "signed_mV"

@dataclass(frozen=True)
class AlphaLIFParams:
    v_rest_mv: float = -52.0
    v_reset_mv: float = -52.0
    v_threshold_mv: float = -45.0
    tau_m_ms: float = 20.0
    tau_syn_ms: float = 5.0
    refractory_ms: float = 2.2
    delay_ms: float = 1.8
    dt_ms: float = 0.1
    raw_synapse_mv: float = 0.275

    def validate(self) -> None:
        if self.delay_ms / self.dt_ms != round(self.delay_ms / self.dt_ms):
            raise ValueError("delay must be an integer number of timesteps")

def require_weight_unit(unit: str | None) -> None:
    if unit != SIGNED_MV:
        raise WeightUnitError(f"expected {SIGNED_MV}, got {unit!r}")
```

Add `weight_unit` to `Graph`. Every constructor and tiny fixture must pass it
explicitly. New persistence writes it. Existing versioned artifacts are loaded
only through a hash-bound attestation created in Task 3; never infer it from
value magnitude.

**Step 4: Run focused and regression tests**

Run the three focused modules, then the whole suite. Expected: all PASS.

**Step 5: Commit**

```sh
git add src/dynamics.py src/substrate.py src/hex_core.py \
  tests/test_dynamics_contract.py tests/test_graph_contract.py tests/test_hex_core.py
git commit -m "feat: enforce LIF dynamics and weight units"
```

---

### Task 3: Attest existing graph units without rewriting historical artifacts

**Files:**
- Create: `src/attest_graph_units.py`
- Create when run: `results/graph_weight_units_v1.json`
- Test: `tests/test_graph_unit_attestation.py`

**Step 1: Write failing attestation tests**

On temporary miniature NPZ files, assert that an attestation:

- records the artifact SHA-256;
- records `signed_mV` and upstream `0.275 mV/raw synapse` construction;
- records the upstream builder file SHA-256;
- rejects an unknown graph hash; and
- refuses to overwrite an existing receipt.

**Step 2: Observe RED, implement, then obtain GREEN**

The loader must require exact hash membership:

```python
def attested_unit(path: Path, receipt: dict) -> str:
    digest = sha256_file(path)
    match = next((x for x in receipt["artifacts"] if x["sha256"] == digest), None)
    if match is None:
        raise WeightUnitError(f"unattested graph artifact: {path}")
    require_weight_unit(match["weight_unit"])
    return match["weight_unit"]
```

**Step 3: Generate the real receipt through the guard**

This step reads full graph metadata and therefore must be guarded:

```sh
python3 src/safe_run.py --memory-mib 8192 \
  --receipt results/graph_weight_units_v1_resource.json -- \
  /Users/o2satz/miniforge3/envs/py313/bin/python3 \
  src/attest_graph_units.py --output results/graph_weight_units_v1.json
```

Expected: exit 0, all declared graph hashes attested, peak RSS below 8 GiB.

**Step 4: Commit source/tests and the immutable receipts**

---

### Task 4: Preserve and quarantine the legacy instant engine

**Files:**
- Modify: `src/lif.py`
- Test: `tests/test_legacy_lif.py`
- Modify: historical runners importing `LIF` only as necessary to select the
  legacy engine explicitly

**Step 1: Write the failing compatibility test**

Assert:

```python
self.assertIs(LIF, LegacyInstantLIF)
self.assertEqual(LegacyInstantLIF.engine_id, "legacy_instant_lif_invalid_v1")
with self.assertRaises(PermissionError):
    LegacyInstantLIF(...).scientific_receipt()
```

The exact historical output on a tiny fixture must remain reproducible.

**Step 2: Rename without altering behavior**

Rename the class, keep a documented compatibility alias, and ensure all new
runners reject its engine ID. Do not “fix” the legacy class in place because
that would make old receipts irreproducible under the same name.

**Step 3: Run all simulator and E1 regression tests**

Expected: old fixture behavior remains stable and new receipt use is blocked.

**Step 4: Commit**

---

### Task 5: Specify the isolated Brian2 2.5.1 reference environment

**Files:**
- Create: `environment-reference.yml`
- Create: `src/reference_environment.py`
- Create: `tests/test_reference_environment.py`
- Modify: `.gitignore` only if a project-local environment path needs exclusion

**Step 1: Write a failing environment-spec test**

Parse the YAML as text without adding PyYAML and require:

```text
python=3.10
brian2=2.5.1
numpy=1.22.3
scipy=1.8.1
```

Require `reference_environment.py` to emit Python, Brian2, NumPy, SciPy, OS,
architecture, and code-generation target versions as JSON.

**Step 2: Implement the smallest environment specification**

Do not copy the authors' 109-package Windows environment. Pin only the packages
needed for the reference oracle and record that it is a compatibility subset.

**Step 3: Create the isolated environment**

Use a project-scoped environment path or a specifically named Conda environment.
Do not alter the active Python 3.13 environment. If installation requires an
external download, request the normal sandbox/network approval at execution
time. If Brian2 2.5.1 cannot run on the machine, apply at most three distinct
compatibility mitigations and then stop per `GOAL.md`.

**Step 4: Capture an environment receipt**

Write `results/brian2_reference_environment_v1.json` immutably and verify that
it says Brian2 2.5.1.

**Step 5: Commit specification, code, tests, and receipt**

---

### Task 6: Implement the Brian2 reference adapter

**Files:**
- Create: `src/lif_brian.py`
- Create: `tests/test_lif_brian_contract.py`

**Step 1: Write deterministic failing tests**

Use two- and three-neuron fixtures with explicit event times. Test:

- one positive recurrent edge;
- one negative recurrent edge;
- mixed excitation/inhibition onto one target;
- exact 1.8 ms delivery delay;
- strict `v > threshold` behavior;
- reset of both `v` and `g`;
- 2.2 ms refractory behavior; and
- a direct external voltage event on a zero-refractory target.

**Step 2: Observe RED in the reference environment**

Expected: missing module/class.

**Step 3: Implement the adapter as a literal contract translation**

The Brian2 group must use:

```python
eqs = """
dv/dt = (v_rest - v + g) / tau_m : volt (unless refractory)
dg/dt = -g / tau_syn : volt (unless refractory)
rfc : second
"""

neurons = NeuronGroup(
    n,
    eqs,
    method="linear",
    threshold="v > v_threshold",
    reset="v = v_reset; g = 0*mV",
    refractory="rfc",
    dt=0.1*ms,
)
synapses = Synapses(neurons, neurons, "w: volt", on_pre="g += w", delay=1.8*ms)
```

Assign stored graph values directly as `mV`. Do not multiply by `0.275`.
Configure deterministic tests with Brian2's NumPy code-generation target and
explicit seeds/event schedules.

**Step 4: Run focused reference tests**

Expected: PASS. Save no full-network outputs.

**Step 5: Commit**

---

### Task 7: Implement the sparse alpha-LIF engine test-first

**Files:**
- Create: `src/lif_sparse.py`
- Create: `tests/test_lif_sparse.py`

**Step 1: Write failing analytic single-neuron tests**

For a nonrefractory interval with initial `x = v-v_rest` and `g`, compare one
step to:

```python
e_m = np.exp(-dt / tau_m)
e_s = np.exp(-dt / tau_syn)
x_next = x * e_m + g * tau_syn / (tau_syn - tau_m) * (e_s - e_m)
g_next = g * e_s
```

Add delay-ring, reset, refractory, inhibitory, and gain-on-outgoing-weight
tests. Require the constructor to reject any graph not marked `signed_mV`.

**Step 2: Observe RED**

Run only `tests.test_lif_sparse` and verify failure due to the missing engine.

**Step 3: Implement bounded state and event propagation**

Use CSC columns for `pre -> post`. State consists of `v`, `g`, refractory
counters, spike counts, and a fixed-delay ring. Never materialize a dense
adjacency or per-step edge matrix.

Expose deterministic `run_events(...)` separately from stochastic adapters so
oracle tests do not conflate simulator and RNG differences.

**Step 4: Run focused tests, then all unit tests**

Expected: PASS.

**Step 5: Commit**

---

### Task 8: Prove Brian2/sparse semantic parity

**Files:**
- Create: `src/verify_engine_parity.py`
- Create: `tests/test_engine_parity.py`
- Create when run: `results/lif_engine_parity_v1.json`

**Step 1: Write a failing parity-gate test**

The aggregate gate must require every named fixture and reject a result if:

- any spike count differs;
- a spike time differs by more than 0.1 ms;
- engine parameters differ;
- graph/event hashes differ; or
- the Brian2 version is not 2.5.1.

**Step 2: Implement the verifier**

Generate fixed event streams once, hash them, and send identical streams to
both engines. Include quiet, excitatory-chain, inhibitory-cancellation,
refractory-arrival, simultaneous-input, and recurrent-loop cases.

**Step 3: Run the parity verifier under the guard**

Even though fixtures are small, use a unique receipt because this is
claim-critical evidence:

```sh
python3 src/safe_run.py --memory-mib 8192 \
  --receipt results/lif_engine_parity_v1_resource.json -- \
  <reference-environment-python> src/verify_engine_parity.py \
  --output results/lif_engine_parity_v1.json
```

Expected: `ENGINE_PARITY=PASSED`, exit 0, immutable JSON. If parity fails, do
not begin Task 9.

**Step 4: Commit**

---

### Task 9: Separate and version stimulus adapters

**Files:**
- Create: `src/stimulus.py`
- Modify: `src/retina.py`
- Test: `tests/test_stimulus.py`
- Test: existing retina tests or a new `tests/test_retina.py`

**Step 1: Write failing adapter tests**

Require:

- deterministic event generation for a fixed seed;
- a stable event-stream SHA-256;
- `shiu_poisson_v1` direct voltage amplitude of `68.75 mV`;
- zero refractory only for targeted optogenetic neurons;
- `project_retina_l1l2_v1` to identify L1 as luminance and L2 as complement;
- no task label in any adapter input; and
- receipt serialization of adapter ID and parameters.

**Step 2: Implement event/adapter dataclasses**

Keep stochastic event generation outside the recurrent engine. The engine
accepts a validated, sorted event stream or a named adapter that produces one.

**Step 3: Update callers explicitly**

New code must use named adapters. Historical runners may use the compatibility
retina alias but remain tied to the legacy engine/result classification.

**Step 4: Run focused and full tests; commit**

---

### Task 10: Repair null contracts and verification

**Files:**
- Modify: `src/nulls.py`
- Modify: `src/verify.py`
- Modify: `src/phase0_core.py`
- Create or modify: `tests/test_nulls.py`
- Modify: `tests/test_graph_contract.py`
- Modify: `tests/test_phase0_core.py`

**Step 1: Write failing verifier tests**

Prove that:

- annotation arrays must match elementwise;
- a degree null must preserve in/out vectors and one biological source sign;
- a cell-sign null gives all outgoing edges from a presynaptic neuron one sign;
- neuron-level E/I counts are preserved;
- changed edge-level E/I counts are measured, not falsely asserted unchanged;
- at least two independent degree topology seeds differ; and
- ER is labelled `destructive_sensitivity_control`.

**Step 2: Implement `cell_sign_shuffled`**

Permute neuron sign identities, then apply the new source sign to each outgoing
edge magnitude. Name this null `cell_sign`, leaving the historical edge-level
`signshuf` builder available only for old receipt reproduction.

**Step 3: Add multi-topology-seed artifact naming**

Use paths containing both null version and seed. Refuse overwrite. Do not
generate full artifacts yet.

**Step 4: Run tiny tests and commit**

---

### Task 11: Add statistical, split, and gain-training contracts

**Files:**
- Create: `src/e1_protocol.py`
- Create: `src/gain_training.py`
- Create: `src/e1_statistics.py`
- Test: `tests/test_e1_protocol.py`
- Test: `tests/test_gain_training.py`
- Test: `tests/test_e1_statistics.py`

**Step 1: Write failing split tests**

Require frozen stratification, disjoint train/validation/test indices, paired
seeds across graphs, per-split majority baselines, and serialization of all
indices before execution.

**Step 2: Write failing no-leakage gain tests**

The optimizer interface receives only training/validation views. The final
test labels are not present in its object graph or callback arguments. Gain
dimensionality is derived from the frozen visual-pathway type scope and stored
in the protocol.

**Step 3: Implement a bounded optimizer interface**

Implement the predeclared choice identically for every graph. Log every
function evaluation, seed, candidate hash, validation score, elapsed time, and
checkpoint. Do not implement a hidden fallback that changes methods by graph.

Begin with a tiny fixture. Do not start the real optimizer here.

**Step 4: Implement paired statistics**

Report paired per-seed differences, bootstrap or exact confidence intervals as
predeclared, raw accuracy resolution, and baseline-relative performance. Do
not use IQR overlap as a decision rule and do not call nonsignificance
equivalence.

**Step 5: Run focused tests and commit**

---

### Task 12: Add memory estimation and progressive ladders

**Files:**
- Create: `src/resource_preflight.py`
- Create: `src/run_lif_memory_ladder.py`
- Modify: `src/e1.py`
- Test: `tests/test_resource_preflight.py`
- Test: `tests/test_ridge_memory_guard.py`
- Create when run: `results/lif_memory_ladder_v1.json`

**Step 1: Write failing refusal tests**

Require rejection when estimated peak RSS exceeds `6144 MiB`, when an engine
requests a dense `N x N` allocation, or when ridge requests a feature-square
system with features greater than samples.

**Step 2: Implement conservative estimates**

Estimate resident arrays, connectivity, delay buffers, features, solver
workspace, and a documented safety factor. Estimation is a soft gate; the 8
GiB process monitor remains the hard independent gate.

**Step 3: Strengthen ridge guard**

Retain the dual solve and add a direct assertion/refusal before any primal
feature-square allocation. Cover it with the existing 8-by-8000 regression and
the new explicit guard test.

**Step 4: Run the ladder sequentially**

Each rung is a separate guarded process and unique receipt. Suggested rungs:

1. tiny fixture;
2. 1,000-node induced graph;
3. 5,000-node induced graph;
4. the bounded core, sparse engine only;
5. progressively sized Brian2 smokes only while the previous rung is below the
   soft threshold.

Stop immediately on exit 125 or a failed preflight. Aggregate only already
completed immutable receipts.

**Step 5: Commit**

---

### Task 13: Freeze the E1-v2 protocol before claim-bearing null execution

**Files:**
- Create: `src/freeze_e1_v2_protocol.py`
- Create: `tests/test_e1_v2_protocol_receipt.py`
- Create when run: `results/e1_v2_protocol.json`
- Modify: `docs/02-experiments.md`

**Step 1: Write a failing completeness test**

The protocol cannot freeze unless it contains every field required by Proof of
Done item 6 in `GOAL.md`, exact graph hashes, all split indices, all seeds, and
hashes of the engine parity and memory gates.

**Step 2: Implement freeze/refusal behavior**

The command writes once and refuses overwrite. It must not read any E1-v2 null
outcome file. Its `status` is `FROZEN` only when predecessor gates pass.

**Step 3: Review the generated protocol without running nulls**

Verify parameter counts, retained-input coverage, sample resolution, optimizer
budget, and expected upper compute bound. If these are unacceptable, create a
new protocol version before any null outcome exists.

**Step 4: Freeze under the guard and commit**

---

### Task 14: Run the real-only E1-v2 signal gate

**Files:**
- Create: `src/e1_v2_signal.py`
- Create: `tests/test_e1_v2_signal.py`
- Create when run: `results/e1_v2_signal_seed<N>.json`
- Create when passed/blocked: `results/e1_v2_signal_gate.json`

**Step 1: Write failing predecessor and isolation tests**

The runner must require parity, memory, graph-unit, and frozen-protocol gates.
It must load only the real graph and one seed per process. Assert that no null
path or result is reachable.

**Step 2: Implement the runner**

Use the frozen gain optimizer, readout, stimulus adapter, splits, engine, and
threshold without overrides. Produce one scientific result plus one resource
receipt per seed.

**Step 3: Execute one guarded seed at a time**

Use `safe_run.py --memory-mib 8192 --receipt <unique>`. Advance only if the
previous seed passes its resource gate. Aggregate after all predeclared real
seeds complete.

**Step 4: Honor the stop rule**

If the frozen signal criterion fails, write `BLOCKED`, update `PROGRESS.md`, and
stop. Do not build/load/run E1-v2 nulls and do not tune the protocol.

---

### Task 15: Generate verified E1-v2 null artifacts sequentially

**Gate:** `results/e1_v2_signal_gate.json` must say `PASSED`.

**Files:**
- Modify or create a versioned driver in `src/phase0_core.py`
- Create only when run: versioned degree/cell-sign/ER artifacts and receipts
- Create: `results/e1_v2_null_manifest.json`

**Step 1: Run each topology seed in a separate guarded process**

Never hold real plus multiple null graphs concurrently. Generate, save, reload,
verify, write resource receipt, exit, then proceed to the next artifact.

**Step 2: Verify actual contracts**

All checks must pass before the manifest can say `PASSED`. A failed artifact is
retained as failed evidence or removed only with explicit destructive approval;
it is never silently overwritten.

**Step 3: Commit manifests and eligible artifacts deliberately**

Large artifacts may remain local if repository policy excludes them; their
hashes and reproduction commands must still be committed.

---

### Task 16: Execute and aggregate the E1-v2 bounded-core comparison

**Files:**
- Create: `src/e1_v2.py`
- Create: `src/analyse_e1_v2.py`
- Create: `tests/test_e1_v2.py`
- Create when run: one result and resource receipt per graph/topology-seed/task-seed
- Create when complete: `results/e1_v2_summary.json`
- Modify: `docs/06-e1-status.md`
- Modify: `docs/09-hex-core-status.md`
- Modify: `PROGRESS.md`

**Step 1: Write failing order, isolation, and immutability tests**

Require all predecessor gates, one graph and one seed per process, exact frozen
configuration, unique output paths, and refusal to overwrite.

**Step 2: Implement the smallest runner and pure aggregator**

The runner produces features/metrics for one declared unit of work. The
aggregator loads JSON only, never graph artifacts, and applies exactly the
frozen statistical rule.

**Step 3: Execute sequentially**

Run the real evidence first, then degree topology seeds, then cell-sign seeds,
then ER sensitivity controls. Each invocation uses the mandatory guard and a
unique resource receipt. Do not background or parallelize.

**Step 4: Aggregate without reinterpretation**

Emit exactly one of:

- `SUPPORTED_IN_BOUNDED_CORE`;
- `UNSUPPORTED_IN_BOUNDED_CORE`; or
- `INCONCLUSIVE`.

Include raw paired values, effect sizes, intervals, baselines, resolution,
engine/protocol hashes, missing/failed units, and resource peaks. State that
the whole-connectome claim remains untested.

**Step 5: Update documentation and commit**

Do not delete or rewrite historical tables. Clearly separate the v2 result from
method-invalid v1 evidence.

---

### Task 17: Final verification and goal adjudication

**Files:**
- Create: `src/verify_method_contract.py`
- Create: `tests/test_verify_method_contract.py`
- Modify: `PROGRESS.md`
- Modify: `TASK_QUEUE.md`

**Step 1: Implement a read-only aggregate verifier test-first**

It checks source contracts and immutable receipts without loading a full graph
unless invoked through the guard. It must fail closed on missing, malformed,
hash-mismatched, overwritten, blocked, or method-invalid evidence.

**Step 2: Run the full verification surface**

```sh
/Users/o2satz/miniforge3/envs/py313/bin/python3 -m unittest \
  discover -s tests -p 'test_*.py' -v
/Users/o2satz/miniforge3/envs/py313/bin/python3 -m py_compile src/*.py tests/*.py
/Users/o2satz/miniforge3/envs/py313/bin/python3 src/verify_method_contract.py
jq -e '.gate == "PASSED"' results/lif_engine_parity_v1.json
jq -e '.gate == "PASSED"' results/lif_memory_ladder_v1.json
jq -e '.status == "FROZEN"' results/e1_v2_protocol.json
jq -e '.run_status == "COMPLETE"' results/e1_v2_summary.json
git diff --check
git status --short --branch
```

Expected: every command exits 0. `git status` may still show the user's
pre-existing `results/safe-run.lock` modification; document it and do not alter
it.

**Step 3: Adjudicate honestly**

Mark `GOAL.md` complete only if every applicable proof item is satisfied. If a
scientific or resource gate is blocked, leave the goal active/blocked with the
exact receipt and next safe action; do not convert engineering progress into a
scientific completion claim.

**Step 4: Final commit**

Stage only final verifier and truth-document changes. Confirm the commit does
not include unrelated dirty files.
