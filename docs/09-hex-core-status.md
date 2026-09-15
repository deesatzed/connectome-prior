# Hex-column core status

## Corrected E1-v2 v6 conclusion

`results/e1_v2_summary_v2.json` records **UNSUPPORTED_IN_BOUNDED_CORE** under the
frozen degree paired-bootstrap rule (95% CI [-0.2708333, -0.20625]). It is
bounded-core evidence only; the original whole-connectome Claim 1 is
**UNTESTED**. Historical results below remain method-invalid.

Date: 2026-09-11

## Current gate

`E1_CORE_HISTORICAL=INCONCLUSIVE_METHOD_INVALID`

The anatomy-selected `hex_core_v1` artifact is frozen. The historical signal,
null, and five-seed comparison receipts remain reproducible execution evidence,
but their scientific interpretation is superseded by
`results/e1_method_invalidation_2026-09-11.json`. The previous conclusion
cannot support or refute a sample-efficiency advantage because it used
double-scaled weights, non-reference dynamics, no gain training, under-resolved
unstratified tests, and an invalid IQR-overlap decision rule. E1-v2 must pass
new engine, protocol, and resource gates before a claim-bearing comparison.

## Frozen artifact

- Graph: `graphs/hex_core_v1.npz`
- Provenance: `graphs/hex_core_v1.provenance.json`
- Manifest: `results/hex_core_v1_manifest.json`
- Graph SHA-256: `1309de43761f0aab3d29ed6c2f56efb7a955d91d410b70f0481b1bd5ce266171`
- Provenance SHA-256: `4ea5c69793c9334d806fc785f1c6241fcd8f89c6a4522591189f24369487bfda`
- Nodes: 27,954
- Edges: 250,592
- Complete-coordinate neurons: 23,720
- Direct visual-projection targets: 4,234
- `W[post, pre]` source-sign mismatches: 0
- Guarded build peak RSS: 411.2 MiB

Selection is anatomy-only: every neuron with complete `assignedOlHex1` and
`assignedOlHex2`, plus directly reached `visual_projection` targets. The saved
NPZ contains its own aligned annotations; it is not loaded by reattaching the
full-graph arrays used by historical null artifacts.

## Real-only signal gate

Both invocations used the orientation task, 40 samples, 24 train / 16 test,
150 recorded steps, 30 burn-in steps, `w_syn=0.275`, 3,534 coordinate-bearing
L1/L2 drive neurons, and 4,234 selected visual-projection features. The gate
required accuracy >= 0.30 against 0.25 chance.

| Seed | Accuracy | Peak RSS | Receipt |
|---:|---:|---:|---|
| 0 | 0.5625 | 366.6 MiB | `results/e1_core_sanity_seed0.json` |
| 1 | 0.5000 | 358.2 MiB | `results/e1_core_sanity_seed1.json` |

Aggregate receipt: `results/e1_core_signal_gate.json` (`gate: PASSED`). Every
receipt records `null_graphs_loaded: false`.

## Core-only Phase 0 v2

Manifest: `results/phase0_v2_manifest.json` (`gate: PASSED`). Nulls were built
and reloaded in the enforced order `degree`, `signshuf`, `er`.

| Null | Specific checks | Peak RSS |
|---|---:|---:|
| degree | 11/11 passed | 267.5 MiB |
| signshuf | 10/10 passed | 106.5 MiB |
| er | 9/9 passed | 119.2 MiB |

The degree null preserved both degree sequences and presynaptic biological
signs exactly, attempted 2,505,920 swaps, accepted 99.35%, and retained only
0.3105% of original edge positions. Historical full-graph null artifacts
remain revoked and were neither reused nor overwritten.

## Historical bounded E1 result — INCONCLUSIVE / METHOD-INVALID

Aggregate: `results/e1_core_orientation.json`. Five seeds were evaluated at
train sizes 4, 8, 12, 16, and 24, with one graph resident per process.

| Graph | Median accuracy at n=24 | Peak RSS |
|---|---:|---:|
| real | 0.5000 | 376.8 MiB |
| degree | 0.5625 | 372.6 MiB |
| signshuf | 0.5000 | 379.6 MiB |
| er | 0.3750 | 378.4 MiB |

Real and degree-preserving IQRs overlap at all five train sizes. This is a
descriptive historical observation, not a falsification or equivalence result.
The result is scoped to `hex_core_v1`; the original full-connectome Claim 1
remains untested. The sign-shuffle and ER firing rates were substantially lower
than real, so they are not clean rate-matched evidence.

## Verification checkpoints

Task 1 selector and graph-contract checks passed:

```sh
/Users/o2satz/miniforge3/envs/py313/bin/python3 -m unittest discover -s tests -p 'test_hex_core.py' -v
/Users/o2satz/miniforge3/envs/py313/bin/python3 -m unittest discover -s tests -p 'test_graph_contract.py' -v
```

The full-data build ran once under the mandatory supervisor:

```sh
python3 src/safe_run.py --memory-mib 8192 -- \
  /Users/o2satz/miniforge3/envs/py313/bin/python3 src/build_hex_core.py
```

Result: `CORE_GATE=PASSED`; peak RSS 411.2 MiB.

The signal checks also ran one at a time under the 8 GiB supervisor. Seed 1
was not started until seed 0 passed.

Final verification after the comparison completed:

- 32/32 unit tests passed;
- every source and test file compiled;
- all build, signal, Phase 0 v2, comparison, and resource receipts passed JSON
  assertions;
- all 20 comparison resource receipts recorded exit 0 below the 8 GiB limit;
  and
- a fresh guarded reload passed 11 degree, 10 sign-shuffle, and 9 ER checks at
  153.3 MiB peak RSS.

## Next decision boundary

1. Do not advance E1-gated ensemble claims on the basis of this result.
2. Preserve the negative bounded result; do not tune or rerun it to seek a
   positive ordering.
3. If work continues, choose an independent question such as a corrected E2
   stability rerun, or explicitly design a new hypothesis rather than silently
   widening this bounded experiment.

This checkout is a Git repository. The historical documents predate the
current branch-based recovery work; immutable receipts and commits now provide
the durable checkpoint.
