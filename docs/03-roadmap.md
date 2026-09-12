# Roadmap

Ordered by dependency, not by appeal. Each phase has an explicit gate; a failed
gate stops the phase after it rather than being retried until it passes.

Per workspace rules: no time estimates, no cost projections, no revenue
figures. Phases are sized by deliverable and gate, not duration.

---

## Phase 0 — Substrate and nulls

**Build**
- read-only loader over `flycoinrh/build/graph.npz` (no writes to that repo)
- null-graph generators: `degree`, `signshuf`, `er`
- structural verification suite

**Gate**
All four graphs pass E0's verification checks: exact nnz, exact degree
preservation where claimed, exact weight multiset, exact E/I counts, no
self-loops, logged swap acceptance rate.

**Exit artifact** — four frozen `.npz` graphs with a manifest recording seed,
swap count, and verification output.

---

## Phase 1 — The decisive experiment

**Build**
- visual task battery on the existing 892-hex-column retina
- readout + gain optimiser, identical across graphs
- learning-curve harness, 5 seeds per graph

**Gate — this is the project's decision point**
E1 produces separated learning curves with non-overlapping IQRs, or it does
not.

- **`real` wins** -> Phase 2 proceeds; the structural prior is real and
  measured
- **nulls match** -> Claim 1 is falsified. Write it up. Phases 2-4 are
  cancelled; Phase 5 (deployment) may proceed on Claim 4 alone, rescoped and
  without any sample-efficiency claim.

Run E2 alongside; it tests Claim 4 and is unaffected by E1's outcome.

**Exit artifact** — learning curves, seed variance, and a written verdict on
Claim 1 stating which way it went.

---

## Phase 2 — Characterise the prior  [gated on Phase 1]

Knowing *that* topology helps is weaker than knowing *what it encodes*.

**Build**
- E4 transfer experiments, `real` vs `degree`
- pathway ablations: which superclass, which cell types carry the advantage
- task-family boundary: find tasks where `real` loses. A prior that helps
  everywhere is more likely a bug than a finding.

**Gate** — the advantage localises to identifiable structure, and at least one
task is found where the connectome prior *hurts*. Both halves matter: the
second is what makes the first credible.

---

## Phase 3 — Composition  [gated on Phase 2]

**Build**
- E3 gain-space arithmetic and interpolation
- descending-neuron interface: A's 1,314-dim output into B's sensory input
- two-module composite on a task neither module solves alone

**Gate** — composites remain stable and retain measurable per-task
performance. Falsified if interpolants go silent or saturate.

---

## Phase 4 — Ensemble  [gated on Phase 3]

E5. Memory model, throughput scaling at N = 1/10/100, specialist allocation
across the pathway structure (visual / chemosensory / mechanosensory /
integrator / motor), embodiment via `flybody` or `flygym` for the motor tier.

**Gate** — measured resident memory and throughput at N=100 on this hardware,
with the shared-graph model confirmed rather than assumed.

**Note on the headline.** "100 fly brains" is an architecture, not a result.
It earns a claim only after Phases 1-3; before that it is a memory-layout
demo.

---

## Phase 5 — Deployment story  [depends only on Claim 4]

Survives Phase 1 failure, in rescoped form.

The property: one shared read-only graph plus a ~48 KB gain vector per
behaviour. Swapping the small file changes what the device does, with no
architecture search and no structural retraining.

**Gate** — a measured comparison against a tiny conventional network at matched
task performance, reporting **both** the storage/swap advantage **and** the
inference-cost disadvantage (Claim 3 is expected to lose; it gets reported
anyway).

---

## Publication shape, by outcome

| E1 outcome | The paper |
|---|---|
| `real` beats nulls | "Connectome topology as a structural prior: measured sample-efficiency gains at matched parameters and compute." ML venue. The fly is the substrate, not the subject. |
| nulls match `real` | "Connectome-constrained sample efficiency is explained by sparsity and E/I balance, not by measured wiring." Negative result, and a direct explanation for why four independent connectome demos all needed hand-engineered decoders. |
| mixed by task | Most likely, and most useful: a map of which task families the topology is a prior for. |

All three are publishable. That property is the reason for this design — and
the reason it differs from the four demo projects upstream, each of which had
to claim biological fidelity and then retract it in a limitations file.

---

## Standing constraints

- Upstream repos (`flycoinrh`, `flybody`, `flygym`, `flyvis`, `FlyConnectome`)
  are open-source inputs, not ours, and are never modified. All original work
  stays in `connectome-prior/`.
- Connectome data is CC-BY 4.0 and is not redistributed; attribution to HHMI
  Janelia FlyEM, Cambridge Connectomics, and Google Research travels with every
  result.
- No mock, simulated, or placeholder data at any phase.
- Any tuned parameter disqualifies the quantity it was tuned to as evidence.
  This is the specific failure documented in `webgpu-fly/LIMITATIONS.md` §3 and
  it is not to be repeated.
- Test results below 100% get a written gap plan or an explicit waiver.
