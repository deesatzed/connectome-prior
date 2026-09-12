# Resource safety and 2026-09-11 memory incident

## Current rule

No full-connectome workload may run outside `src/safe_run.py`.

Default invocation:

```sh
python3 src/safe_run.py --memory-mib 8192 -- \
  /Users/o2satz/miniforge3/envs/py313/bin/python3 src/example.py
```

Evidence-producing runs should also use a unique immutable receipt:

```sh
python3 src/safe_run.py --memory-mib 8192 \
  --receipt results/example_resource.json -- \
  /Users/o2satz/miniforge3/envs/py313/bin/python3 src/example.py
```

The launcher:

- holds an exclusive lock, so a second guarded experiment cannot overlap;
- forces OpenMP, Accelerate, MKL, OpenBLAS, and NumExpr to two threads;
- samples combined resident memory for the entire process group every 0.25 s;
- terminates the full group above 8 GiB and exits 125;
- fails closed and terminates the job if the memory monitor itself fails; and
- prints the observed peak RSS when a job completes.
- optionally freezes the command, ceiling, thread cap, elapsed time, exit code,
  and observed peak RSS in a JSON receipt that it refuses to overwrite.

This is an operational safety boundary, not a performance target. A job that
needs more than 8 GiB must first be redesigned, chunked, or explicitly approved
under a revised resource decision.

## Incident evidence

At 2026-09-11 18:10:08 EDT, macOS wrote
`/Library/Logs/DiagnosticReports/JetsamEvent-2026-09-11-181008.ips` under extreme
memory pressure. The report identifies:

| process | resident memory at event | lifetime peak |
|---|---:|---:|
| `python3.13` PID 54195 | 149.37 GiB | 149.44 GiB |
| `python3.13` PID 54320 | 57.37 GiB | 89.74 GiB |
| `Python` PID 16580 | 27.28 GiB | 27.29 GiB |

The two largest processes were only seconds old. They belonged to Terminal's
coalition, alongside `gtimeout` and Claude Code 2.1.268 processes. Codex itself
was approximately 0.38 GiB in the same report and was not the large allocator.

The surviving Claude Code transcript for this directory proves that earlier in
the session it launched several full-graph NumPy/SciPy analyses, including a
backgrounded `nohup python3 /tmp/trace.py`, and that an earlier hierarchy trace
ended with exit 137. The trace applied primal ridge regression to 24 samples
with 89,390 `ol_intrinsic` features. That formula allocates an approximately
89,391 by 89,391 matrix: about 29.8 GiB for each float32 copy, before the
identity, addition, and linear-solver workspaces. This is the high-confidence
allocator matching the observed 149 GiB process. The transcript stopped before
the 18:10 event, so the exact argv of the final two processes did not survive.

## Root-cause classification

Confirmed failure mechanism: high-dimensional data used the primal ridge
formula, whose memory grows with the square of feature count, while multiple
unbounded full-connectome Python processes overlapped and at least one workflow
used a background job. This allowed allocation growth far beyond physical RAM.

`ridge_fit` now selects the dual formula when features exceed samples, so its
linear system grows with sample count instead. A regression test demonstrates
an 8-sample, 8,000-feature fit below a 192 MiB process-tree ceiling. The 8 GiB
launcher remains mandatory as the independent containment layer.

## Safe resumption sequence

1. Do not resume E1 or regenerate null graphs yet.
2. Correct and unit-test graph directionality and null-model invariants on a
   tiny fixture that does not load the full graph.
3. Redesign the retinal drive/readout experiment on a bounded fixture.
4. Run one real-graph, one-seed sanity check through `safe_run.py`; require both
   peak RSS below 8 GiB and accuracy above chance before any null is loaded.
5. Add nulls one at a time, never concurrently, preserving the peak-RSS line
   with each result receipt.
6. Scale seeds or task sizes only after the immediately smaller run passes its
   scientific and resource gates.

Direct or background full-graph commands invalidate the resource gate even if
they happen to finish successfully.

## Recovery checkpoint

- Directionality and source-sign invariants pass on tiny fixtures.
- The frozen degree artifact is revoked; it was not regenerated.
- Real-graph sanity seed 0 used 630.6 MiB peak RSS and barely passed the signal
  threshold; seed 1 used 613.4 MiB and failed at chance.
- Per the scientific stop rule, seeds 2–4 and every null run remain unexecuted.
