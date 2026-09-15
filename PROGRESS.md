# Progress

## 2026-09-15 — Corrected E1-v2 v6 conclusion

Status: scientific matrix and receipt-only aggregation complete.

- All 30 frozen v6 null units completed separately through `safe_run.py`; no
  resource receipt exceeded 563.5 MiB or failed its 8 GiB guard.
- The hash-bound successor `results/e1_v2_summary_v2.json` reports
  `UNSUPPORTED_IN_BOUNDED_CORE`: the frozen degree paired-bootstrap 95% CI is
  [-0.2708333, -0.20625].
- This is not a whole-connectome conclusion; that claim remains `UNTESTED`.
- The initial summary is preserved and hash-bound by
  `results/e1_v2_summary_v1_supersession.json`; it is superseded only for its
  incomplete reporting schema. The v2 successor independently recomputes the
  same frozen conclusion and carries 74 input hashes, every resource peak,
  topology-level paired values, and an explicit empty missing/failed inventory.
- The preserved v1 summary SHA-256 is
  `78bd95d7c009a3873987ca54e4520365bb3363867ff533d09a70a28bef3f53e2`;
  the complete v2 successor SHA-256 is
  `f6eced394435e8ed4e7f53877317490b7f7c2e613187420164f0664cfe1749e4`.
  Focused aggregation and verifier suites both passed with exit 0 before the
  v2 receipt was committed. The retained unrelated dirty state is
  `results/safe-run.lock`.
- Final verification on 2026-09-15: the production command
  `python3 -m unittest discover -s tests -p 'test_*.py' -v` ran 113 tests with
  5 isolated-Brian2 skips and exit 0; `py_compile`, the read-only method
  verifier, all six frozen-result `jq` gates, and `git diff --check` also
  exited 0. `git status --short --branch` showed only the preserved dirty
  `results/safe-run.lock`.

## 2026-09-11 — Task 1: historical-method invalidation

Status: complete

Verified facts:

- The legacy bounded-core E1 comparison has a hash-bound supersession receipt
  at `results/e1_method_invalidation_2026-09-11.json`.
- Historical scientific result files were hashed and preserved without edits.
- Historical resource and graph identity evidence remains retained separately.
- Both E1 status documents now classify that comparison as
  **INCONCLUSIVE / METHOD-INVALID**.
- TDD evidence: `test_method_invalidation.py` failed first because the
  receipt/classification did not exist, then passed after the receipt and
  documents were added.
- Full unit-suite evidence: 34 tests passed with
  `/Users/o2satz/miniforge3/envs/py313/bin/python3 -m unittest discover -s
  tests -p 'test_*.py' -v`.

Next: Task 2 — introduce the canonical alpha-LIF parameter and graph-weight
unit contracts with failing tests first.

## 2026-09-11 — Task 2: dynamics and weight contract

Status: complete

- Added `src/dynamics.py` with the explicit alpha-LIF reference constants,
  whole-timestep delay validation, `signed_mV` contract, and one-time raw-count
  conversion.
- `Graph` and newly saved core artifacts now carry an explicit `weight_unit`.
- TDD evidence: the focused test first failed because `dynamics` was absent;
  after implementation, its 5 tests passed.
- Regression evidence: 39 tests passed, all source/test files compiled, and
  `git diff --check` passed.

Next: Task 3 — hash-attest existing historical graph artifacts before a new
engine is allowed to load them.

## 2026-09-11 — Task 3: graph-weight attestation

Status: complete

- Added a streaming, hash-bound attestation path that refuses unknown or
  overwritten graph-unit receipts.
- The guarded attestation covered the upstream measured graph and all four
  `hex_core_v1` graph artifacts. It completed with exit 0 and 0.2 MiB observed
  peak RSS; `results/graph_weight_units_v1.json` records `signed_mV` and the
  upstream builder SHA-256.
- TDD evidence: the focused test failed first because the attestation module
  was absent, then its 2 tests passed after implementation.
- Regression evidence: 41 tests passed, all source/test files compiled, and
  `git diff --check` passed.

Next: Task 4 — preserve the legacy instant implementation under an explicit
non-scientific engine ID before introducing the reference engine.

## 2026-09-12 — Tasks 4–6a: legacy quarantine and Brian2 reference adapter

Status: complete for the legacy/reference setup; sparse-engine and full parity
work remain open.

- The old simulator is now `LegacyInstantLIF` with engine ID
  `legacy_instant_lif_invalid_v1`. `LIF` remains an explicit compatibility
  alias, while `scientific_receipt()` fails closed.
- Added a repository-local, Git-ignored `.reference-brian2` environment pinned
  to Python 3.10, Brian2 2.5.1, NumPy 1.22.3, SciPy 1.8.1, and setuptools
  67.8.0. It does not modify the production Python 3.13 environment.
- Added `BrianReferenceLIF`, a small deterministic oracle that uses the
  declared alpha-LIF equations, `method="linear"`, 0.1 ms clock, 1.8 ms delay,
  direct stored signed-mV weights, and explicit NumPy code generation.
- TDD evidence: legacy, environment, and adapter tests each failed first for
  their missing API/receipt conditions, then passed after implementation.
- Environment note: v1 captured metadata before an actual Brian2 import. It is
  preserved and superseded by v2 after adding setuptools and successfully
  importing Brian2 2.5.1.
- Regression evidence: production Python ran 47 tests successfully (4 correctly
  skipped because Brian2 is isolated); the isolated reference environment ran
  all 5 environment/adapter tests successfully. Source/test compilation and
  `git diff --check` passed.

Next: implement the sparse alpha-LIF engine and then require fixture-level
cross-engine parity before any graph-scale work.

## 2026-09-12 — Task 7: bounded sparse alpha-LIF engine

Status: implementation complete; Brian2 semantic-parity gate remains open.

- Added `SparseAlphaLIF`, which retains the graph as CSC outgoing columns and
  uses only vector neuron state plus sparse delayed-event buckets. It has no
  dense adjacency or per-step edge matrix allocation.
- `advance_alpha_lif` implements the exact declared passive one-timestep
  solution. The engine rejects any graph without the `signed_mV` contract and
  never rescales stored weights.
- Deterministic fixture coverage now includes analytic integration, unit
  rejection, direct drive, sparse storage, delayed recurrent delivery,
  refractory behavior, inhibitory drive, and outgoing source gains.
- TDD evidence: the focused suite first failed because `lif_sparse` was
  absent; after implementation all 8 focused tests passed. The production
  regression suite then passed 55 tests (4 expected Brian2-isolation skips),
  `py_compile` passed, and `git diff --check` passed.
- No graph-scale simulation, null generation, or unguarded experimental batch
  was run for this implementation checkpoint.

Next: Task 8 — compare every named deterministic fixture with the pinned
Brian2 reference under a guarded, immutable parity receipt. No graph-scale
work is authorized until that gate passes.

## 2026-09-12 — Task 8: Brian2/sparse semantic parity

Status: complete for the fixture-level semantic gate.

- Added `verify_engine_parity.py`, which sends a single hashed graph and event
  stream to both engines and refuses a fixture if counts, spike times (beyond
  0.1 ms), parameter dictionaries, graph/event hashes, or the pinned Brian2
  version differ.
- The immutable receipt `results/lif_engine_parity_v1.json` records a passed
  gate for quiet, excitatory-chain, inhibitory-cancellation,
  refractory-arrival, simultaneous-input, and recurrent-loop fixtures.
- The parity work found and repaired two real adapter defects: Brian2 must
  deactivate a zero-edge `Synapses` object, and sparse direct arrivals during
  refractory must not survive to create a delayed phantom spike.
- Guarded receipt `results/lif_engine_parity_v1_resource.json` records exit 0,
  101.8 MiB peak RSS, two forced numeric threads, and the 8 GiB ceiling.
- Regression evidence: production Python passed 58 tests (5 expected isolated
  Brian2 skips), the pinned reference environment passed all 4 adapter tests,
  source/test compilation passed, and `git diff --check` passed.

Next: Task 9 — version stimulus adapters and repair null-model causal
contracts. The parity result licenses only the named tiny fixtures; it does
not authorize full-graph or null-batch execution.

## 2026-09-12 — Task 9: versioned stimulus adapters

Status: complete for the adapter boundary.

- Added task-label-free, versioned adapters: `project_retina_l1l2_v1` declares
  L1 luminance and L2 complement encoding; `shiu_poisson_v1` produces seeded,
  clock-aligned direct-voltage events with the declared 68.75 mV amplitude.
- Every event stream validates ordering and clock alignment, has a stable
  SHA-256, and serializes its adapter ID and parameters. Targeted zero
  refractory is explicit adapter metadata rather than a global engine change.
- `Retina.project_v1` now exposes the named projection while the historical
  `drive` mapping remains a compatibility path for legacy-only callers.
- TDD evidence: focused tests first failed because `stimulus` was absent, then
  all 3 adapter tests passed. The production suite passed 61 tests (5 expected
  Brian2-isolation skips); source/test compilation and `git diff --check`
  passed.

Next: Task 10 — repair and verify causal null contracts on tiny fixtures only.

## 2026-09-12 — Task 10: causal null contracts

Status: complete for code and tiny-fixture verification; no null artifact was
generated.

- Added `cell_sign`, the scientific sign null: it permutes E/I identity across
  presynaptic neurons, assigns each outgoing edge that source's one shuffled
  sign, preserves neuron-level E/I counts, and records the resulting edge-level
  E/I counts instead of falsely asserting they are invariant.
- The old edge-level `signshuf` builder remains only for historical receipt
  reproduction. New Phase-0 order uses `degree`, `cell_sign`, then the ER
  destructive sensitivity control.
- Verification now requires `bodies`, types, superclass, subclass, and
  neurotransmitter annotations to match elementwise. It also requires two
  independent degree seeds to yield distinct topology on the fixture.
- Future Phase-0 artifact, provenance, and receipt paths include the null
  version and topology seed (for example `hex_core_degree_v2_seed9.npz`) and
  refuse overwrite. The Phase-0 CLI accepts `--seed`.
- TDD evidence: imports/paths first failed for the absent cell-sign builder and
  seed-aware naming, then focused contracts passed. The complete production
  suite passed 66 tests (5 expected Brian2-isolation skips), compilation and
  `git diff --check` passed.
- No graph was loaded and no null was generated: the historical real-only
  signal gate remains stopped at a failed seed, so the goal's no-null stop rule
  still applies.

Next: Task 11 — add frozen E1-v2 split, gain-training, statistical, and
resource-preflight contracts before attempting any new signal evidence.

## 2026-09-12 — Task 11a: E1-v2 role, gain, and statistics primitives

Status: implementation primitives complete; they are not yet bound into a
claim-bearing runner or frozen protocol.

- `FrozenSplits` creates deterministic, class-stratified, disjoint
  train/validation/test assignments from a paired seed and serializes all
  indices plus per-role majority baselines.
- `BoundedGainOptimizer` exposes only train/validation inputs, fixes its type
  scope, seed, and candidate budget, and logs candidate hashes, validation
  scores, and elapsed times. It intentionally has no test-role argument or
  state.
- `paired_summary` reports raw paired differences, accuracy resolution,
  baseline-relative performance, and a seeded bootstrap interval; it has no
  IQR-overlap conclusion path.
- TDD evidence: each module was absent at first focused invocation, then its
  focused contract passed. The full production suite passed 69 tests (5
  expected Brian2-isolation skips), compilation and `git diff --check` passed.

Next: Task 12 — make resource preflight and progressive memory ladders reject
unsafe configurations, then bind all primitives into the frozen protocol.

## 2026-09-12 — Task 12a: resource and ridge refusal primitives

Status: preflight/solver safety primitives complete; sequential memory-ladder
evidence remains required.

- `preflight_lif` estimates sparse connectivity, neuron state, bounded delayed
  arrivals, workspace, and a 2.5x safety factor without allocating workload
  arrays. It rejects dense connectivity and any predicted peak above 6,144 MiB.
- `ridge_solver_kind` now makes the dual formulation mandatory whenever
  features exceed samples and explicitly refuses a forced primal,
  feature-square solve.
- TDD evidence: preflight imports first failed because the module was absent;
  focused refusal and ridge tests then passed. The production suite passed 72
  tests (5 expected Brian2-isolation skips), compilation and `git diff --check`
  passed.
- No memory-ladder rung or graph-loading workload has run in this checkpoint;
  the ladder must use separate guarded processes and immutable receipts.

Next: implement the sequential ladder runner and execute only its tiny fixture
rung after its own preflight passes.

## 2026-09-12 — Task 12b: guarded tiny memory-ladder rung

Status: tiny rung passed; larger induced/core/reference rungs remain unrun and
are not represented as passed.

- Added a one-rung runner that permits only the tiny sparse fixture, runs its
  preflight before simulation, produces immutable JSON, and refuses overwrite.
- Guarded evidence `results/lif_memory_ladder_tiny_v1.json` and matching
  `results/lif_memory_ladder_tiny_v1_resource.json` record sparse-engine
  success, exit 0, forced two-thread execution, and 0.6 MiB observed peak RSS
  under the 8 GiB process-group limit.
- The runner intentionally rejects all larger rungs until their graph scope,
  preflight inputs, and per-rung receipt contracts are implemented. This is a
  partial ladder, not the `lif_memory_ladder_v1.json` proof gate.
- Regression evidence: full production suite passed 73 tests (5 expected
  Brian2-isolation skips), compilation and `git diff --check` passed.

Next: implement the frozen protocol receipt, which must refuse to claim a
frozen state until the complete parity and memory-ladder predecessors exist.

## 2026-09-12 — Task 13a: fail-closed protocol freezer

Status: refusal behavior complete; no E1-v2 protocol has been frozen.

- Added `freeze_protocol`, which refuses to write an output when either the
  exact passed parity receipt or a complete passed memory-ladder receipt is
  absent. It also refuses overwrite before reading any input.
- The current partial tiny ladder is intentionally insufficient: the required
  `results/lif_memory_ladder_v1.json` does not exist, so a frozen protocol
  cannot be truthfully created yet.
- TDD evidence: the focused test first failed because the freezer module was
  absent, then passed by proving the missing-ladder refusal leaves no output.

Next: define and execute the remaining sequential ladder rungs, or stop at a
preflight/resource failure; only then can protocol completeness be evaluated.

## 2026-09-12 — Task 12c: sparse induced/core ladder rungs

Status: sparse rungs through the bounded core passed; Brian2 smoke and final
ladder aggregation remain required.

- Sequential guarded sparse runs passed for the 1,000-node induced rung
  (126.2 MiB), 5,000-node induced rung (112.2 MiB), and 27,954-node bounded
  core (0.6 MiB observed by the 0.25-second sampler). Each result and matching
  resource receipt is immutable and separately named.
- The initial core attempt failed safely before simulation because its frozen
  v1 sidecar predated `weight_unit`. Its immutable failed resource receipt is
  retained. The retry reads `signed_mV` only through the hash-bound v1 graph
  attestation; it does not infer the unit or rewrite the historical artifact.
- All three rungs use the sparse engine only. No null graph, E1 result, or
  Brian2 scale-up has been run.
- Regression evidence: full production suite passed 77 tests (5 expected
  Brian2-isolation skips), compilation and `git diff --check` passed.

Next: add a tiny Brian2 memory-ladder smoke under the same guard, then
aggregate only the completed receipts into a truthful ladder status.

## 2026-09-12 — Task 12d: complete recorded memory ladder

Status: passed for the defined six-rung ladder.

- Brian2 tiny and induced-1,000 reference smokes passed in the pinned isolated
  environment under `safe_run.py`, at 89.0 MiB and 265.1 MiB observed peak
  RSS respectively. The first reference receipt-serialization attempt failed
  safely at 87.7 MiB and remains preserved as evidence.
- `results/lif_memory_ladder_v1.json` is an immutable passed aggregate of the
  six successful sequential guarded rungs: sparse tiny/1k/5k/core and Brian2
  tiny/1k. It requires each rung result, matching successful resource receipt,
  and a peak below 8 GiB.
- This gate does not claim that arbitrary Brian2 graph scales are safe; it
  records only the explicitly measured rungs and retains the 6 GiB preflight
  refusal plus 8 GiB hard process monitor for future scope changes.
- Regression evidence: full production suite passed 78 tests (5 expected
  Brian2-isolation skips), compilation and `git diff --check` passed.

Next: expand the protocol freezer's completeness contract and freeze the
E1-v2 protocol before any claim-bearing outcome is observed.

## 2026-09-12 — Task 13: frozen E1-v2 protocol

Status: frozen before any E1-v2 real or null outcome.

- `results/e1_v2_protocol.json` is immutable and `FROZEN`; its guarded
  resource receipt records exit 0 and 0.6 MiB peak RSS.
- It binds upstream-real and bounded-core graph hashes, exact class-balanced
  384-sample split indices, visual-pathway type gain scope, named stimulus
  adapters, validation-only optimizer budget, paired and topology seeds,
  per-role baselines, paired-bootstrap uncertainty, abort rules, and hashes of
  the passed engine-parity and memory-ladder receipts.
- The freeze command reads no E1-v2 result or null outcome. It uses the core's
  historical artifact only after hash-bound unit attestation.
- Regression evidence: full production suite passed 80 tests (5 expected
  Brian2-isolation skips), compilation and `git diff --check` passed.

Next: implement the real-only E1-v2 signal runner, enforcing every frozen
predecessor and producing one guarded receipt per real seed. No null work is
authorized unless that signal gate passes.

## 2026-09-12 — Task 14a: real-only signal-gate isolation

Status: predecessor/isolation gate complete; scientific execution remains
unimplemented rather than falling back to the invalid legacy runner.

- Added `e1_v2_signal.run_real_seed`, which requires passed parity and ladder,
  frozen protocol, and graph-unit attestation before the sole real-core load.
  It validates the loaded core hash against the frozen protocol.
- A missing/blocked predecessor provably prevents any graph loader call; the
  source contains no null loader or null-graph argument.
- The runner currently stops before simulation because the frozen sparse
  stimulus/readout execution pipeline is not yet wired. No result receipt was
  created and no null work can be reached.
- Regression evidence: full production suite passed 82 tests (5 expected
  Brian2-isolation skips), compilation and `git diff --check` passed.

Next: wire the frozen event adapter, sparse execution/readout, and
validation-only gain application into this runner, then run exactly one guarded
real seed. Do not substitute `lif.py` or the historical E1 decision rule.

## 2026-09-12 — Protocol v2 clarification before real execution

Status: v2 frozen; v1 preserved as an incomplete-but-valid predecessor record.

- Review found that `e1_v2_protocol.json` named the input adapter but omitted
  simulation duration and event-clock granularity. Using an implicit runtime
  default would violate the freeze boundary.
- Before any E1-v2 outcome, froze
  `results/e1_v2_protocol_v2.json` with explicit 15.0 ms duration and 0.1 ms
  event clock; its guarded resource receipt passed at 0.6 MiB.
- The real-only runner now defaults to protocol v2. Neither v1 nor v2 has
  produced a real or null outcome.

Next: implement the sparse image-to-event/readout pipeline against protocol v2
and retain all execution settings in each one-seed result receipt.

## 2026-09-12 — Protocol v3 input-rate correction

Status: frozen before any E1-v2 outcome; v3 is the active real-only runner
protocol.

- Review of the image-to-event boundary found that the retinal projection rate
  was still an implicit `Retina.project_v1` method default. A frozen protocol
  cannot leave that input setting to a code default.
- TDD evidence: focused E1-v2 protocol/signal tests first failed because
  `rate_hz` was absent from the protocol and event-helper interface; all six
  focused tests passed after making the rate explicit.
- `results/e1_v2_protocol_v3.json` is an immutable `FROZEN` successor that
  records a 120.0 Hz retinal drive alongside the existing duration, clock,
  adapter, graph, split, optimizer, and abort contracts. Its matching guarded
  resource receipt passed with exit 0 and 0.7 MiB observed peak RSS.
- No E1-v2 real result, null result, gain-selection result, or test outcome
  was read or written. Protocol v1 and v2 remain preserved immutable records.

Next: wire the v3 image-to-event, sparse execution, readout, and
validation-only gain pipeline; then attempt exactly one guarded real seed.

## 2026-09-12 — Gain-selection objective correction

Status: optimizer primitive repaired; no gain optimization or graph execution
has run.

- The prior bounded optimizer recorded a constant placeholder validation score.
  That would not be a valid basis for selecting gains, even though it did not
  leak test labels.
- It now accepts only an explicit finite `validation_objective(candidate)`;
  the future runner must construct that objective from its frozen train and
  validation roles. The optimizer has no test-data parameter or retained test
  state and logs the actual score for every frozen candidate.
- TDD evidence: the focused test first failed because the objective interface
  did not exist, then the gain and E1-v2 focused suites passed (7 tests).

Next: implement the runner-owned train-fitted, validation-scored objective and
sparse feature extraction on a tiny fixture before a guarded real-core seed.

## 2026-09-12 — E1-v2 execution-contract completion

Status: v5 is frozen before any E1-v2 outcome; sparse feature primitives pass
on a fixture only.

- Audit found that v3 still left per-image Poisson seeding, dataset generation,
  readout fitting, candidate bounds, and multi-seed signal aggregation partly
  implicit. No scientific outcome existed, so these omissions were repaired by
  immutable successors rather than rewriting an earlier protocol.
- `results/e1_v2_protocol_v5.json` is the active frozen protocol. It records
  the 384-image orientation dataset and seed, the `paired_seed*1000000 +
  sample_index` event-seed schedule, train-only standardized ridge readout
  (`alpha=1.0`), `[0.5, 1.5]` gain-candidate bounds, and the rule requiring
  every paired real seed to clear its test baseline by 0.05. Its guarded
  resource receipt passed with exit 0 and 0.6 MiB peak RSS.
- Added fixture-tested helpers which expand only frozen visual-type outgoing
  gains (all other sources remain unity) and turn a named event stream into
  sparse-engine visual-projection spike rates. These helpers accept no labels,
  no graph-path argument, and load no graph themselves.
- TDD evidence: each added protocol/default/feature behavior failed first;
  the focused E1-v2 suite then passed.

Next: add a runner-owned train-fitted/validation-scored ridge objective on a
tiny fixture, then bind it to the real-only guarded runner without reading the
test labels during gain selection.

## 2026-09-12 — Train/validation readout primitive

Status: fixture-level primitive complete; it has not run against the core.

- Added `train_fitted_validation_accuracy`, which derives normalization and
  ridge weights from the declared train role only, then evaluates only the
  declared validation role. Its interface has no final-test inputs.
- TDD evidence: its focused test first failed for the absent helper, then the
  E1-v2 signal suite passed. No graph, outcome, or gain candidate was run.

Next: compose this helper with frozen candidates and sparse features in the
real-only runner, retaining explicit receipt and preflight checks before the
first guarded core seed.

## 2026-09-12 — Seed-admission guard

Status: complete for runner admission; no graph was loaded.

- `run_real_seed` now rejects any seed not present in the active frozen
  `paired_seeds` list before graph-unit attestation or graph loading.
- TDD evidence: the focused test initially reached unit attestation for seed
  99; it now receives the expected declared-seed refusal and proves no graph
  loader call occurs.

Next: compose the declared seed with output immutability, preflight, sparse
features, gain optimization, and the train/test receipt boundary.

## 2026-09-12 — Immutable real-seed receipt boundary

Status: complete for output admission; no graph was loaded.

- `run_real_seed` now derives a unique `e1_v2_signal_seed<N>.json` path and
  refuses a caller-supplied or default path that already exists before any
  predecessor check or graph loader call.
- TDD evidence: the focused test first failed because the runner had no output
  argument; it now proves the overwrite refusal and zero loader calls.

Next: introduce preflight and the composed, frozen sparse execution path under
the same one-graph/one-seed boundary.

## 2026-09-12 — E1-v2 real-only signal seed 0

Status: passed its per-seed scientific and resource gates; no null was loaded.

- The committed `sparse_alpha_lif_v1` runner completed the frozen v5 real-core
  seed 0 under `safe_run.py`. It loaded only `hex_core_v1`, passed a 39.856 MiB
  conservative preflight estimate, and wrote immutable scientific and resource
  receipts.
- Observed peak RSS was 480.9 MiB (under the 8,192 MiB hard limit); elapsed
  time was 724.204 seconds. Held-out accuracy was 0.4895833 against the frozen
  0.25 test-role majority baseline, clearing the per-seed +0.05 margin.
- This is one of five required paired real seeds. The v5 rule requires every
  declared real seed to pass before the real-only signal gate can permit any
  null artifact or null result.

Next: run real seed 1 through the same single guarded invocation and retain
its separate immutable receipts. Do not load a null graph.

## 2026-09-12 — E1-v2 real-only signal seed 1

Status: passed its per-seed scientific and resource gates; no null was loaded.

- The sequential guarded real-only seed 1 completed with exit 0, 528.9 MiB
  observed peak RSS, and 721.888 seconds of runner time.
- Its frozen held-out accuracy was 0.4583333 on 96 test samples, again above
  the 0.25 test-role baseline plus the fixed 0.05 margin.
- Seeds 0 and 1 are individually valid but do not constitute a passed
  multi-seed signal gate. Seeds 2–4 remain required and null work is still
  prohibited.

Next: run real seed 2 through one new guarded invocation with unique receipts.

## 2026-09-12 — E1-v2 real-only signal seed 2

Status: passed its per-seed scientific and resource gates; no null was loaded.

- The sequential guarded real-only seed 2 completed with exit 0, 541.0 MiB
  observed peak RSS, and 731.996 seconds of runner time.
- Its frozen held-out accuracy was 0.4583333 on 96 test samples, above the
  fixed test-role baseline plus margin.
- The delayed visibility of the immutable receipts was an observation race,
  not a live or failed workload: the resource receipt records normal exit 0.
  Three of five real seeds now pass; null work remains prohibited.

Next: run real seed 3 through one new guarded invocation with unique receipts.

## 2026-09-12 — E1-v2 real-only signal seed 3

Status: passed its per-seed scientific and resource gates; no null was loaded.

- The sequential guarded real-only seed 3 completed with exit 0, 489.9 MiB
  observed peak RSS, and 741.646 seconds of runner time.
- Its frozen held-out accuracy was 0.4583333 on 96 test samples, above the
  fixed test-role baseline plus margin.
- Four of five real seeds now pass. One last real-only seed is required before
  a signal-gate receipt may be adjudicated; null work remains prohibited.

Next: run real seed 4 through one new guarded invocation with unique receipts.

## 2026-09-12 — E1-v2 real-only signal seed 4

Status: passed its per-seed scientific and resource gates; no null was loaded.

- The sequential guarded real-only seed 4 completed with exit 0, 497.8 MiB
  observed peak RSS, and 729.041 seconds of runner time.
- Its frozen held-out accuracy was 0.4270833 on 96 test samples, above the
  fixed test-role baseline plus margin.
- All five declared real-only seeds have now passed individually. The next
  step is a receipt-only adjudication of the frozen all-seed rule; null work
  remains prohibited until that immutable gate receipt says `PASSED`.

## Worktree truth

- Branch: `codex/dual-lif-method-repair`.
- `results/safe-run.lock` remains unstaged. Its contents were refreshed as the
  normal side effect of this task's mandatory guarded attestation run; it is
  never staged or manually restored.

## 2026-09-14 — Corrected E1-v2 v6 signal gate, analysis plan, and degree checkpoint

Status: v6 predecessor gates passed and frozen; 6 of 30 required v6 null
units are complete. No conclusion is authorized until the entire frozen matrix
and receipt-only aggregation are complete.

- The corrected v6 real-only gate at `results/e1_v2_signal_gate_v6.json`
  passed all five frozen paired seeds at the 0.30 threshold. The outcome-free
  `results/e1_v2_analysis_plan_v2.json` binds the v6 protocol, signal gate,
  and null manifest hashes before null interpretation.
- The v5 results remain separately preserved as `METHOD_INVALID` because their
  event seeds were indexed by role-local position. No v5 outcome is a v6 input.
- Degree topology 0 completed paired seeds 0–4; degree topology 1 completed
  paired seed 0. Each unit ran in its own foreground `safe_run.py` process,
  produced a committed scientific/resource receipt pair, exited 0, retained
  `signed_mV` and v6 protocol/analysis-plan bindings, and loaded one graph.
- Observed degree-unit peaks through this checkpoint were 480.7, 510.0,
  548.5, 550.2, 542.7, and 563.5 MiB, all below the unchanged 8,192 MiB
  ceiling. Resource receipts forced two numeric threads.
- The next frozen unit is degree topology 1, paired seed 1. Continue exactly
  one guarded unit at a time; do not interpret, tune against, or aggregate
  partial outcomes.

## 2026-09-14 — Corrected E1-v2 v6 degree matrix complete

Status: all 10 required primary degree units are complete and committed; the
cell-sign sensitivity matrix is next. No bounded-core conclusion is authorized
until all 30 units and the receipt-only frozen analysis are complete.

- Degree topology 1 paired seeds 1–4 completed after the preceding checkpoint.
  Each was a separate foreground guarded process with one graph loaded,
  `signed_mV`, the frozen v6 protocol/analysis-plan hashes, exit code 0, and
  two forced numeric threads.
- Their observed peaks were 557.7, 550.4, 557.1, and 552.5 MiB. Together with
  topology 0 and topology 1 seed 0, the completed degree matrix peak is 563.5
  MiB, below the unchanged 8,192 MiB ceiling.
- The next frozen unit is `cell_sign`, topology 0, paired seed 0. Its role is
  mechanistic sign sensitivity only; do not treat it as an isolated primary
  topology comparison.

## 2026-09-15 — Corrected E1-v2 v6 cell-sign matrix complete

Status: all 10 required cell-sign sensitivity units are complete and committed;
the final 10-unit ER destructive-sensitivity matrix is next. No bounded-core
conclusion is authorized until all 30 units and the frozen receipt-only
analysis are complete.

- Cell-sign topology 0 and topology 1 each completed paired seeds 0–4 as
  distinct guarded foreground processes. Each result records one graph loaded,
  `signed_mV`, the frozen v6 protocol/analysis-plan hashes, and its declared
  `mechanistic_sign_sensitivity` role.
- Every cell-sign resource receipt exited 0 with two forced numeric threads.
  Observed peaks ranged from 524.2 to 562.0 MiB, below the unchanged 8,192 MiB
  ceiling.
- The next frozen unit is `er`, topology 0, paired seed 0. ER is a destructive
  sensitivity control and must not be treated as an isolated topology-effect
  comparator.

## 2026-09-12 — E1-v2 frozen topology-null manifest

Status: passed; this admits the bounded-core comparison runner but does not
yet provide any null outcome.

- The immutable `results/e1_v2_null_manifest.json` binds all six corrected
  null artifacts: degree, cell-sign, and destructive ER controls at each
  frozen topology seed 0 and 1. Every artifact reloaded and passed its
  declared causal-contract checks against the attested `hex_core_v1` graph.
- The finalizer itself ran serially via `safe_run.py` at 171.6 MiB observed
  peak RSS under the unchanged 8,192 MiB process-group ceiling.
- A prior degree retry and the original invalid cell-sign-v2 attempt remain
  preserved as immutable failed receipts. The finalizer selects exactly one
  successful resource receipt for a graph/seed pair rather than erasing that
  history.
- TDD evidence: focused finalizer tests first failed on its old one-seed,
  historical-manifest behavior and then passed after the seed-aware immutable
  finalizer and retry-receipt selection were implemented.

Next: implement a one-graph/one-paired-seed E1-v2 comparison runner that is
admitted only by both the real-only signal gate and this null manifest. It must
reuse frozen splits and gain-selection roles, run serially through `safe_run`,
and aggregate paired effects without treating ER as an isolated wiring test.
