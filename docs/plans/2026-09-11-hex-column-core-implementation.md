# Hex-Column Core Implementation Plan

> **For Codex:** REQUIRED SUB-SKILL: Use executing-plans to implement this plan task-by-task.

**Goal:** Build and evaluate a frozen, anatomy-selected optic-lobe subgraph without exceeding the 8 GiB process-tree limit or running invalid null comparisons.

**Architecture:** A pure selector derives parent-neuron indices from complete hex coordinates plus directly reached visual-projection targets, then an induced-subgraph builder preserves `W[post, pre]` and aligned annotations. A versioned artifact and manifest freeze the selection before real-only sanity seeds run. Null construction and E1 remain locked behind both structural and signal receipts.

**Tech Stack:** Python 3.13, NumPy, SciPy sparse matrices, pandas/Feather, stdlib `unittest`, JSON receipts, existing `src/safe_run.py` macOS memory supervisor.

**Repository note:** `connectome-prior` is not a Git repository. Commit steps are replaced by explicit file/receipt checkpoints; do not initialize Git or overwrite historical artifacts.

---

### Task 1: Pure anatomical selector and induced-graph contract

**Files:**
- Create: `src/hex_core.py`
- Create: `tests/test_hex_core.py`
- Reference: `src/substrate.py`
- Reference: `docs/plans/2026-09-11-hex-column-core-design.md`

**Step 1: Write the failing selection test**

Create a tiny `Graph` stored as `W[post, pre]` with:

- two coordinate-bearing core neurons;
- one non-coordinate intrinsic neuron;
- two visual-projection neurons, only one directly reached from the core; and
- one unrelated central neuron.

Assert that:

```python
selected = select_hex_core_indices(graph, h1, h2)
np.testing.assert_array_equal(selected, [0, 1, 3])
```

The rule must depend only on complete coordinates, superclass, and direct
connectivity. Do not pass labels, images, rates, or accuracy into the selector.

**Step 2: Run the test and verify RED**

Run:

```sh
/Users/o2satz/miniforge3/envs/py313/bin/python3 -m unittest \
  discover -s tests -p 'test_hex_core.py' -v
```

Expected: FAIL because `hex_core.py` or `select_hex_core_indices` is missing.

**Step 3: Implement the minimal selector**

In `src/hex_core.py`:

```python
def select_hex_core_indices(graph, hex1, hex2):
    hexed = ~(np.isnan(hex1) | np.isnan(hex2))
    reached = np.asarray(abs(graph.csr) @ hexed.astype(np.float32)).ravel() > 0
    direct_vp = reached & (graph.superclass == "visual_projection")
    return np.flatnonzero(hexed | direct_vp)
```

Validate that coordinate arrays match `graph.n` and reject empty selections.

**Step 4: Write the failing induced-subgraph test**

Assert that `induced_graph(real, selected, name="hex_core_v1")`:

- returns `real.csr[selected][:, selected]`;
- slices every annotation array in the same order;
- stores `parent_indices` in provenance;
- preserves `W[post, pre]`; and
- gives a source-to-target LIF spike on a two-node selected path.

**Step 5: Run the test and verify RED**

Expected: FAIL because `induced_graph` is missing.

**Step 6: Implement the minimal induced builder**

Construct a new `Graph` directly. Never use `real.with_csr`, because that would
retain full-graph annotations against a smaller matrix.

**Step 7: Run Task 1 tests and the existing graph-contract suite**

Run:

```sh
/Users/o2satz/miniforge3/envs/py313/bin/python3 -m unittest \
  discover -s tests -p 'test_hex_core.py' -v
/Users/o2satz/miniforge3/envs/py313/bin/python3 -m unittest \
  discover -s tests -p 'test_graph_contract.py' -v
```

Expected: all PASS.

**Step 8: Checkpoint**

Record the passing command and file list in `docs/09-hex-core-status.md`. No Git
commit is possible in this directory.

---

### Task 2: Versioned artifact persistence and frozen-count manifest

**Files:**
- Modify: `src/hex_core.py`
- Create: `src/build_hex_core.py`
- Modify: `tests/test_hex_core.py`
- Create when verified: `graphs/hex_core_v1.npz`
- Create when verified: `graphs/hex_core_v1.provenance.json`
- Create when verified: `results/hex_core_v1_manifest.json`

**Step 1: Write failing round-trip tests**

On the tiny fixture, save and reload a core artifact. Assert equality of:

- CSR shape, `indptr`, `indices`, and data;
- `bodies`, `types`, `superclass`, `subclass`, `nt`, and `sign`;
- parent indices and provenance; and
- source-sign consistency.

Use `tempfile.TemporaryDirectory`; do not write test artifacts into `graphs/`.

**Step 2: Run and verify RED**

Expected: FAIL because versioned save/load functions are missing.

**Step 3: Implement persistence**

Store all subgraph-aligned arrays in the NPZ because the full real graph cannot
be reattached by `load_null`. Store human-readable provenance in the sidecar.
Reject an existing output path unless an explicit `overwrite=False` invariant
confirms it is absent; production calls must never overwrite.

**Step 4: Run and verify GREEN**

Expected: round-trip tests PASS.

**Step 5: Implement `build_hex_core.py`**

The driver must:

1. load the real graph and annotation Feather file;
2. derive the selection with the pure function;
3. build the induced graph;
4. verify exact frozen expectations—27,954 nodes, 250,592 edges, 23,720
   coordinate-bearing core neurons, and 4,234 direct visual-projection targets;
5. verify `W[post, pre]` source signs for the measured subgraph;
6. write only versioned v1 outputs; and
7. emit a JSON manifest with hashes, counts, source paths, and status.

If any expected count differs, exit nonzero before writing artifacts.

**Step 6: Run the full-data build through the guard**

Run exactly:

```sh
python3 src/safe_run.py --memory-mib 8192 -- \
  /Users/o2satz/miniforge3/envs/py313/bin/python3 src/build_hex_core.py
```

Expected: exit 0, `CORE_GATE=PASSED`, peak RSS below 8 GiB. If exit 125 or any
count mismatch occurs, stop and diagnose; do not rerun with a higher ceiling.

**Step 7: Checkpoint**

Update `docs/09-hex-core-status.md` with artifact names, hashes, exact counts,
and peak RSS.

---

### Task 3: Real-only core signal gate

**Files:**
- Create: `src/e1_core_sanity.py`
- Create: `tests/test_e1_core_sanity.py`
- Create only when run: `results/e1_core_sanity_seed0.json`
- Create only when run: `results/e1_core_sanity_seed1.json`
- Create only when both pass: `results/e1_core_signal_gate.json`

**Step 1: Write failing scope tests**

Assert that the runner configuration:

- loads `hex_core_v1` only;
- drives coordinate-bearing L1/L2 only;
- reads selected `visual_projection` only;
- runs one seed per invocation;
- uses dual ridge through `e1.ridge_fit`; and
- contains no call to `load_null`.

Prefer dependency injection over mocks: expose a pure `sanity_scope(graph)`
returning source and readout indices, then test it on a tiny graph.

**Step 2: Run and verify RED**

Expected: FAIL because the core sanity module is missing.

**Step 3: Implement the minimal runner**

Accept `--seed` and `--output`. Use the same orientation dataset, 40 samples,
24 training samples, 150 steps, 30 burn-in steps, `w_syn=0.275`, and a required
accuracy of 0.30. Record sample count, feature count, rate, accuracy, elapsed
time, graph hash, and `null_graphs_loaded=false`.

**Step 4: Run tests and verify GREEN**

Run the new tests plus `test_e1_signal_gate.py`. Expected: all PASS.

**Step 5: Run seed 0 through the guard**

```sh
python3 src/safe_run.py --memory-mib 8192 -- \
  /Users/o2satz/miniforge3/envs/py313/bin/python3 \
  src/e1_core_sanity.py --seed 0 --output results/e1_core_sanity_seed0.json
```

If it fails the signal gate, stop. Do not run seed 1.

**Step 6: Run seed 1 through the guard only after seed 0 passes**

Use the same command with seed/output changed to 1. If either seed is below
0.30, write a BLOCKED aggregate receipt and stop before Task 4.

**Step 7: Write the aggregate signal receipt**

Only when both seeds pass, write `results/e1_core_signal_gate.json` with
`gate: PASSED`, both accuracies, both peak-RSS values, and artifact identity.

---

### Task 4: Core-only Phase 0 v2 nulls

**Gate:** Do not begin unless `results/e1_core_signal_gate.json` says `PASSED`.

**Files:**
- Create: `src/phase0_core.py`
- Create: `tests/test_phase0_core.py`
- Create when verified: `graphs/hex_core_degree_v1.npz`
- Create when verified: `graphs/hex_core_signshuf_v1.npz`
- Create when verified: `graphs/hex_core_er_v1.npz`
- Create when verified: `results/phase0_v2_manifest.json`

**Step 1: Write failing gate tests**

Assert that missing or blocked signal receipts prevent every null builder from
being called. Assert that each output path is versioned and must not exist.

**Step 2: Run and verify RED**

Expected: FAIL because `phase0_core.py` is missing.

**Step 3: Implement the gated driver**

Load the core artifact, require the passed signal receipt, build nulls in order
`degree`, `signshuf`, `er`, and verify each before starting the next. Adapt the
existing verifier expectations to the core graph without weakening source-sign
or degree invariants.

**Step 4: Run unit tests and verify GREEN**

Expected: all Phase 0 core tests PASS on tiny fixtures.

**Step 5: Run each null sequentially under the guard**

Use one `safe_run.py` invocation per null. Preserve peak RSS and elapsed time in
the v2 manifest. Never use `nohup`, `&`, or parallel workers.

**Step 6: Verify frozen artifacts by reload**

The manifest can say `PASSED` only after all artifacts reload and all specific
checks pass. Any failure leaves the manifest `BLOCKED` and prevents Task 5.

---

### Task 5: Core E1 comparison

**Gate:** Require both `e1_core_signal_gate.json` and `phase0_v2_manifest.json`
to say `PASSED`.

**Files:**
- Create: `src/e1_core.py`
- Create: `tests/test_e1_core.py`
- Create when run: `results/e1_core_<task>.json`
- Modify: `docs/06-e1-status.md`
- Modify: `docs/09-hex-core-status.md`

**Step 1: Write failing dual-gate and serial-order tests**

Prove that no graph runs when either receipt is missing/blocked and that the
order is `real`, `degree`, `signshuf`, `er` with one graph resident at a time.

**Step 2: Implement the smallest comparison runner**

Reuse the frozen task, source/readout, dual ridge, and resource rules. Do not
reuse historical full-graph operating points or results.

**Step 3: Run unit tests**

Expected: all PASS.

**Step 4: Execute incrementally under the guard**

Begin with the smallest predeclared sample/seed setting. Preserve one receipt
per graph. Scale only after the immediately smaller run passes its scientific
and resource gates.

**Step 5: Update project truth**

Report Claim 1 as supported, unsupported, or still untested based strictly on
the frozen gate. Do not revive the historical Phase 0 or E2 claims without a
corrected rerun.

---

### Final verification

Run:

```sh
/Users/o2satz/miniforge3/envs/py313/bin/python3 -m unittest \
  discover -s tests -p 'test_*.py' -v
/Users/o2satz/miniforge3/envs/py313/bin/python3 -m py_compile src/*.py tests/*.py
jq -e . results/hex_core_v1_manifest.json
```

Additionally validate any receipts produced by gates that were actually
reached. The truthful stopping state may be BLOCKED; passing unit tests do not
override a failed scientific gate.
