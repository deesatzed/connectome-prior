# Experiment guide

Every experiment states its hypothesis, its null, its measurement, and the
result that would falsify it — written before the run, not after.

Standing rules:
- No mock data, no synthetic connectome, no placeholder weights. The real
  `graph.npz` or nothing.
- Every number reported is measured in-repo and reproducible from a seed.
- A negative result is a result and gets written up identically to a positive
  one. Nothing is retried until it passes.
- Claim 2 (parameter compression) is never cited as evidence for Claim 1.

---

## E0 — Null model construction and verification

**Purpose.** Everything downstream depends on nulls that differ from the real
graph in exactly one respect. Build them first, verify them, freeze them.

Four graphs, all 165,122 nodes / 10,228,000 edges / 11,914 type labels:

| ID | Graph | What it destroys | What it preserves |
|---|---|---|---|
| `real` | measured connectome | — | everything |
| `degree` | degree-preserving rewire (double-edge swap) | which-connects-to-which | in/out degree per neuron, weights, signs |
| `signshuf` | signs permuted across neurons | E/I assignment per cell | topology, weights, 63/35 global ratio |
| `er` | Erdos-Renyi, matched density | degree heterogeneity + topology | node/edge count, weight distribution |

**Verification gate — all must pass before E1:**
- `degree`: in-degree and out-degree vectors identical to `real` elementwise
- `signshuf`: global E/I counts identical (103,718 / 57,261 / 4,143)
- all: nnz == 10,228,000 exactly; no self-loops introduced
- all: weight multiset identical to `real` (permutation only)
- swap count for `degree` >= 10x nnz, with acceptance rate logged

**Falsifies nothing** — this is infrastructure. But a failed gate invalidates
every later experiment, so it is gated.

---

## E1 — Sample efficiency on a visual task  [DECIDES THE PROJECT]

**Hypothesis (Claim 1).** `real` reaches target accuracy in fewer training
examples than `degree`, `signshuf`, and `er`, at identical parameter count and
identical compute.

**Task.** Retinotopic visual discrimination, using the hex-column machinery
that already exists in `flycoinrh/flyeye.py`:
- inject patterned drive into L1 (ON) and L2 (OFF) lamina cells across the 892
  hex columns
- read spike rates from the 9,201 `visual_projection` neurons
- classify: orientation (4-way), motion direction (4-way), looming vs receding
- these are primitives the fly optic lobe demonstrably computes, so `real` is
  given a fair chance to win; a task the fly has no circuit for would rig the
  outcome toward the null

**Trained parameters.** Per-cell-type gains on the visual pathway only:
11 + 276 + 346 = **633 scalars**. Plus a linear readout, identical across all
four graphs. Readout parameters are held constant and reported separately so
they cannot silently carry the result.

**Training.** Gains are not differentiable through the spiking LIF, so use
either (a) CMA-ES / evolution strategies on the 633-vector, or (b) a
rate-linearised surrogate for gradients with spiking evaluation. Method must be
identical across all four graphs. Log wall-clock and function evaluations.

**Measurement.** Examples-to-threshold at matched accuracy. Report the full
learning curve, 5 seeds per graph, median and IQR — not a single endpoint.

**Falsification.** If the `degree` null's curve overlaps `real` within seed
IQR, Claim 1 is dead for this task family. Write it up as such. The likely
honest follow-up finding would be "sparsity and E/I balance carry the benefit,
specific wiring does not" — which still leaves Claim 4 and the deployment story
standing.

**Cost.** Runnable on this machine. Data is already on disk (1.05 GB feather +
37 MB graph.npz).

---

## E2 — The 55x discrepancy

**Purpose.** Four open-source implementations picked synaptic weights 55x
apart and each reported a plausible regime. Either the usable regime is very
wide (supports Claim 4) or the implementations are not comparable (invalidates
cross-project comparison). Currently nobody knows which.

**Method.** Sweep the single free scalar across 4+ orders of magnitude on the
`real` graph. At each point record: population firing rates by superclass,
Kenyon-cell sparsity, silence fraction, runaway onset, descending-neuron rate.

**Reported as.** The width of the band in which the network is neither silent
nor saturated. A wide band supports Claim 4 directly.

**Critical honesty constraint.** `webgpu-fly/LIMITATIONS.md` §3 documents that
its KC sparsity was *tuned to land in the canonical 5-15% band and then
reported as validation*. This experiment must not repeat that. Sparsity here is
a **descriptive readout across the sweep**, never a fitting target. If a
parameter is tuned, the quantity it was tuned to is disqualified as evidence.

---

## E3 — Gain-space composability

**Hypothesis (mechanism B of the ensemble design).** Because topology, signs,
and E/I balance are fixed, two specialists trained on different tasks can be
combined arithmetically in gain space and the result remains a valid,
stable network.

**Method.** Train specialists A and B (from E1's task set). Evaluate
interpolations `alpha*g_A + (1-alpha)*g_B` and the task-arithmetic form
`g_A + g_B - g_baseline`. Measure: stability (no silence, no runaway) and
retained per-task performance.

**Why it might work here and not elsewhere.** Weight-space arithmetic on
conventional networks can destabilise them. Here the sign vector and sparsity
pattern are untouched by any gain-space operation, so the E/I ratio is
structurally invariant. If that translates to empirical stability, it is an
unusual and useful property.

**Falsification.** Interpolants go silent, saturate, or lose both tasks.

---

## E4 — Transfer between specialists

**Hypothesis.** Initialising from a trained specialist's gains reaches a new
task in materially fewer samples than initialising from uniform gains.

This is the sharpest operational form of Claim 1: it says the topology plus a
neighbouring task's gains carry most of the information.

**Measurement.** Examples-to-threshold from scratch vs from transfer, on both
`real` and `degree`. The interesting quantity is the *ratio*: if transfer helps
equally on the rewired null, the benefit is from the parameterisation, not the
connectome.

---

## E5 — Ensemble feasibility (gated on E1)

**Only run if E1 or E4 gives `real` a measured advantage.** Otherwise the
ensemble is 100 copies of a substrate with no demonstrated prior, and the
honest move is to stop.

**What it tests.** Memory model and the descending-neuron interface:
- one shared read-only CSC matrix (~40 MB) memory-mapped across N instances
- per-instance state: 11,914 gains + membrane + refractory
- measured: actual resident memory at N = 1, 10, 100; throughput scaling
- interface: does instance A's 1,314-dim descending output plug into instance
  B's sensory input without adapters, as the shared-topology argument predicts?

**Deliverable.** A measured memory/throughput table. Not a claim that 100
brains do anything useful — that requires E1 first.

---

## Sequencing

```
E0 (nulls) ──> E1 (sample efficiency) ──┬──> E3 (composability)
   │                                    ├──> E4 (transfer)
   └──> E2 (regime width, independent)  └──> E5 (ensemble, gated on E1/E4)
```

E2 is independent of E1 and can run in parallel; it tests Claim 4, which
survives E1 failure.

**The decision point is E1.** If the degree-preserving null matches the real
connectome, the scientific spine of this project is gone, and what remains is
the deployment story (fixed graph + swappable small gain vectors) which needs a
different and more modest justification.

---

## Addendum — measured pathway structure (Phase 0 finding)

Measured from the real graph via `src/pathways.py`, before E1 was written.
Two facts change the experiment's design.

### The trainable budget is 633, not 11,914

```
ol_sensory           neurons   4,114   types    11
ol_intrinsic         neurons  89,390   types   276
visual_projection    neurons   9,201   types   346
TOTAL                neurons 102,705   trainable gains 633
```

E1 optimises a 633-dimensional vector over a 102,705-neuron subnetwork. That
is a stronger sample-efficiency claim than the original 11,914 scoping and a
far cheaper optimisation.

### Vision reaches the motor bottleneck through the central brain, not directly

Edges into the 1,314 descending neurons, by source:

```
visual_projection    ->  DN       561 edges   density 4.64e-05
ol_intrinsic         ->  DN       169 edges   density 1.44e-06
visual_centrifugal   ->  DN     2,685 edges   density 3.63e-03
cb_intrinsic         ->  DN    54,787 edges   density 1.30e-03
```

The direct visual->descending channel is **561 edges** — two orders of
magnitude thinner than the central-brain route. Ranked by summed |w|, the
dominant inputs to DNs are `vnc_intrinsic` (416k) and `cb_intrinsic` (184k);
`visual_projection` does not appear in the top eight.

**Consequence for E1.** A readout taken at the descending neurons would measure
the central brain, not the visual pathway, and would confound the two. E1
therefore reads at `visual_projection` (9,201 neurons) as specified, and any
later DN-level readout must include `cb_intrinsic` in its trained scope and say
so.

**Consequence for the ensemble design.** The claim that descending neurons are
a clean universal interface is weaker than stated in the brainstorm: for visual
modules the interface is real but thin, and genuine visuomotor routing passes
through central brain. Phase 4 must either include a central-brain tier or
restrict the interface claim to modules that natively drive DNs.
