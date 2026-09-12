# Progress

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

## Worktree truth

- Branch: `codex/dual-lif-method-repair`.
- The user-owned modification to `results/safe-run.lock` predates this batch and
  remains unstaged and untouched.
