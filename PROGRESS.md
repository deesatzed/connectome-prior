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

## Worktree truth

- Branch: `codex/dual-lif-method-repair`.
- The user-owned modification to `results/safe-run.lock` predates this batch and
  remains unstaged and untouched.
