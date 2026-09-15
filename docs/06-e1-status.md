# E1 status — corrected bounded-core v6 complete; historical result method-invalid

## 2026-09-15 corrected E1-v2 v6 — UNSUPPORTED_IN_BOUNDED_CORE

The corrected, frozen v6 protocol passed its real-only signal gate and all 30
serial guarded null units. Its receipt-only degree comparison reports a mean
real-minus-degree difference of -0.234375 with frozen paired-bootstrap 95% CI
[-0.2708333, -0.20625], therefore **UNSUPPORTED_IN_BOUNDED_CORE**. The
hash-bound `e1_v2_summary_v2.json` is the complete reporting successor to the
preserved initial summary. This result does not support a whole-connectome
claim; that claim remains **UNTESTED**.
Historical evidence below remains `INCONCLUSIVE / METHOD-INVALID`.

## 2026-09-11 historical bounded-core result — INCONCLUSIVE / METHOD-INVALID

> **Superseded scientific interpretation.** The historical `hex_core_v1`
> orientation receipts remain preserved and hash-bound in
> `results/e1_method_invalidation_2026-09-11.json`, but cannot support or
> refute Claim 1. They double-scaled graph weights, used non-reference
> dynamics, omitted the stated gain training, used under-resolved unstratified
> testing, and treated IQR overlap as a conclusion rule. Resource receipts and
> graph hashes remain valid operational evidence. E1-v2 is the next
> claim-bearing experiment.

The recovery plan's frozen `hex_core_v1` comparison is complete. This is a new,
bounded experiment; it does not rehabilitate the historical full-connectome E1
run described below.

Protocol: orientation, 5 fixed seeds, 40 samples per seed, 24 training / 16
test, train-size curve at 4/8/12/16/24 examples, coordinate-bearing L1/L2
drive, selected visual-projection readout, `w_syn=0.275`, and one graph per
guarded process. All graphs used the same dynamics and dual ridge path.

Median held-out accuracy:

| Graph | n=4 | n=8 | n=12 | n=16 | n=24 |
|---|---:|---:|---:|---:|---:|
| real | 0.3125 | 0.3125 | 0.3750 | 0.5625 | 0.5000 |
| degree | 0.3125 | 0.4375 | 0.5000 | 0.5000 | 0.5625 |
| signshuf | 0.3750 | 0.5000 | 0.5000 | 0.4375 | 0.5000 |
| er | 0.3750 | 0.3750 | 0.3125 | 0.3125 | 0.3750 |

Real and degree-preserving IQRs overlap at every training size, and the degree
null's median is higher at 8, 12, and 24 examples. Those descriptive values
are preserved, but IQR overlap is not an equivalence or falsification test.

Mean readout rates differed by null: real 47.08 Hz, degree 40.98 Hz,
sign-shuffle 8.70 Hz, and ER 1.56 Hz. The real-vs-degree comparison is the
primary falsifier and has the closest firing regime. Sign-shuffle and ER are
reported descriptively; their endpoint differences must not be presented as
clean rate-matched wiring effects.

The largest peak RSS across the 20 individually guarded runs was 379.6 MiB.
The aggregate result is `results/e1_core_orientation.json`; its serialized
assessment is superseded by **INCONCLUSIVE / METHOD-INVALID**. The original
165,122-neuron Claim 1 remains untested. This historical bounded evidence gives
no basis to claim or scale a connectome-specific advantage.

**2026-09-11 recovery update:** the drive implementation now forces a sensory
spike on each eligible Poisson event, matching the upstream simulator's input
semantics. Two guarded real-graph sanity seeds were run: seed 0 barely passed
(0.3125 vs 0.300 required), and seed 1 was at chance (0.2500). The aggregate
gate is therefore **BLOCKED**. No null was loaded. Separately, the frozen degree
null is invalid and must be regenerated before any future comparison.

The memory crash was also located: primal ridge regression built a square
system over 89,390 features, requiring roughly 29.8 GiB per float32 matrix plus
solver workspaces. Ridge fitting now uses the dual, sample-sized system when
features exceed samples, and is covered by a 192 MiB memory regression test.

E1 was halted mid-run. **Claim 1 is untested, not falsified.** The blocker is a
property of the simulation as built, and reporting a null result from it would
be reporting my own bug as a finding about the connectome.

## What was run

Task: 4-way orientation discrimination, readout at `visual_projection` (9,201
neurons), ridge classifier on population firing rates, 5 seeds, train sizes
15–240. The real graph completed all 5 seeds.

**Result: chance at every training size.**

```
seed 0: n=15 0.225  n=30 0.225  n=60 0.200  n=120 0.292  n=240 0.292
seed 1: n=15 0.292  n=30 0.217  n=60 0.200  n=120 0.183  n=240 0.200
seed 2: n=15 0.192  n=30 0.208  n=60 0.258  n=120 0.250  n=240 0.275
seed 3: n=15 0.275  n=30 0.242  n=60 0.183  n=120 0.192  n=240 0.250
seed 4: n=15 0.242  n=30 0.325  n=60 0.292  n=120 0.325  n=240 0.275
```

Chance is 0.250. No learning at any sample size.

The run was stopped at that point: if the real graph carries no decodable
signal, comparing it against nulls measures nothing, and letting the remaining
~40 minutes of compute finish would only have produced three more chance-level
rows to compare against a chance-level baseline.

## Why this is a blocker and not a result

**The stimulus is decodable before it enters the network and not after.**

```
raw retinal drive (L1/L2 rates)     acc 0.562   (chance 0.250)
after network, at visual_projection acc 0.250
```

Information is present at the input and absent at the readout. Something in
transit destroys it.

### Located: the signal dies inside the optic lobe

Two maximally different stimuli (left half bright vs right half bright),
correlation of the population response between them:

| stage | correlation between opposite stimuli |
|---|---|
| L1/L2 (injection site) | **−0.34** — strongly distinguishable |
| visual_projection (readout) | **+0.82** — nearly identical |

Only ~800 of 9,201 `visual_projection` neurons are active at all.

### Root cause: single synapses are suprathreshold

At the E2-calibrated operating point `w_syn = 4.27`:

```
threshold gap (v_rest -52.0 -> v_thresh -45.0)      7.00 mV
one MEDIAN synapse (1.38 counts x 4.27)            5.87 mV   = 84% of threshold
one MEAN synapse   (2.74 counts x 4.27)           11.70 mV   = 167% of threshold
external stimulus kick                             2.00 mV   = 29% of threshold
```

A single presynaptic spike nearly fires its target, while the stimulus itself
contributes less than a third of threshold. Mean in-degree onto
`visual_projection` is 67. Each neuron therefore fires on whichever recurrent
partner spikes first, and stimulus identity is irrelevant to the outcome — an
avalanche regime, not a sensory one.

**This is a defect in how I implemented external drive, not a property of the
connectome.** The upstream `flycoinrh` uses 0.275 mV per synapse — 15x smaller
— precisely so that many coincident inputs are needed to fire a cell.

### Lowering w_syn alone does not fix it

| w_syn | 1 synapse | readout rate | accuracy |
|---|---|---|---|
| 0.10 | 0.14 mV | 0.0 Hz | 0.062 |
| 0.30 | 0.41 mV | 0.0 Hz | 0.000 |
| 0.60 | 0.83 mV | 7.2 Hz | 0.312 |
| 1.00 | 1.38 mV | 9.7 Hz | 0.000 |

The network is silent below w≈0.6 and uninformative above it. There is no
setting of this one scalar that both propagates the stimulus and preserves it,
which means the drive model — not the weight — is what needs fixing.

## The conflict this exposes with E2

E2 calibrated every graph to ~40 Hz at the readout. That calibration is what
selected `w_syn = 4.27` for the real graph, and 4.27 is exactly the value that
destroys the stimulus.

**Matching firing RATE does not match information CONTENT.** A graph can sit at
a perfectly respectable 40 Hz while carrying nothing about its input. E2's
regime measurements stand on their own — the stability result is real and
independent of this — but E2's operating points are not valid for E1, and the
plan in `docs/05-e2-results.md` to reuse them is superseded.

The replacement calibration criterion must be stimulus-driven: choose the
operating point that maximises *mutual information between stimulus and
readout*, or at minimum requires the readout to distinguish stimuli at all,
with the same rule applied to every graph.

## The deeper cause: injection bandwidth

Lowering `w_syn` was not enough because the real obstacle is structural, not
parametric. Measured share of total input weight onto the 89,390
`ol_intrinsic` neurons:

| source | share of summed \|w\| |
|---|---|
| `ol_intrinsic` (itself) | **81.1%** |
| `visual_projection` (feedback) | 17.7% |
| `visual_centrifugal` | 0.7% |
| **L1/L2 (the injection site)** | **1.4%** |
| `ol_sensory` (photoreceptors) | **0.4%** |

The optic lobe is overwhelmingly self-driven. An injection confined to L1/L2
contributes 1.4% of the drive that its targets receive, so the stimulus is a
rounding error against recurrent traffic — and no value of `w_syn` changes that
ratio, because `w_syn` scales stimulus and recurrence identically.

Signal trace through the hierarchy confirms it, at w_syn=0.6 with 400 Hz drive:

```
L1L2           n= 3,555  rate 16.6 Hz  active 1,083  acc 0.562
L3             n= 1,772  rate  0.4 Hz  active    28  acc 0.188
Mi1            n= 1,773  rate  1.7 Hz  active   121  acc 0.062
```

Full information at the injection site; gone one hop later.

### Photoreceptors are not an escape route

The obvious fix — drive `ol_sensory` (R1–R6, R7, R8) instead — is worse on both
counts: they supply **0.4%** of optic-lobe input, and **0 of 4,114 carry hex
coordinates**, so they cannot be driven retinotopically at all. Only 23,720
neurons in the whole graph have column assignments (27% of `ol_intrinsic`),
and they are lamina/medulla cells, not photoreceptors.

## What must change before E1 can run

1. **Drive model.** Implemented and measured: an external Poisson event now
   forces an eligible sensory neuron to spike rather than adding a fixed 2.0 mV
   kick. Input decoding is 0.50–0.5625, but the intended readout is unstable at
   0.25–0.3125; the change is insufficient by itself.
2. **Operating point rule.** Replace rate-matching with an information-based
   criterion, applied identically to all four graphs.
3. **Sanity gate before any comparison.** The real graph must beat chance on
   the task before nulls are run at all. This run cost ~8 minutes of wasted
   compute on a baseline that could not have shown anything; that gate is cheap
   and would have caught it.

## Error log

| Error | Occurrences | Cause | Resolution |
|---|---|---|---|
| `np.eye(4, np.float32)` TypeError | 1 | second positional arg is M, not dtype | `dtype=` keyword |
| E1 at chance for the real graph | 1 | single synapse 84% of threshold; stimulus 29% | forced-spike drive implemented; full-graph validation OPEN |
| E2 operating point unusable for E1 | 1 | rate-matching does not preserve information | information-based criterion required — OPEN |
| Machine memory pressure / Python at 149 GiB | 1 | primal ridge allocated feature² matrices for 89,390 features; overlapping background jobs | dual ridge plus mandatory 8 GiB process-tree guard |

## Status

- **Claim 1: UNTESTED.** The real-graph signal gate failed across the first two
  seeds, so further seeds and all null comparisons were stopped.
- **Claim 4: REQUIRES RERUN.** The old degree null violated presynaptic signs.
- **Phase 0: REVOKED.** `signshuf` and `er` remain frozen, but `degree` is
  invalid and no four-graph comparison is authorized.
