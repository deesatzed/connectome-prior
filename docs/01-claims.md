# What is actually being claimed, and what would falsify it

## Provenance note

This project consumes four open-source repositories. None are ours; none are
modified. They are read-only inputs, each under its own license:

| Repo | Origin | License | Role here |
|---|---|---|---|
| `flycoinrh` | github.com/fruitflydev/flycoinrh | MIT (code) | LIF core, retinotopic eye |
| `flybody` | github.com/TuragaLab/flybody | Apache-2.0 | MuJoCo body, RL policy |
| `flygym` | github.com/NeLy-EPFL/flygym | Apache-2.0 | NeuroMechFly v2 embodiment |
| `flyvis` | github.com/TuragaLab/flyvis | custom | connectome-constrained vision baseline |
| `FlyConnectome` | github.com/seung-lab/FlyConnectome | — | FlyWire data access |

Connectome data is **CC-BY 4.0** (HHMI Janelia FlyEM, Cambridge Connectomics,
Google Research) and is not redistributed by this project. Any published result
must carry that attribution.

All original work here lives in this directory only.

---

## The four claims, separated

An earlier framing said the connectome "learns faster." That conflated three
distinct claims with three different truth values. They are separated here
because only one of them is both non-trivial and unproven.

### Claim 1 — Sample efficiency  [THE OPEN QUESTION]

> Holding parameter count, sparsity, and compute fixed, a network whose edges
> follow the measured connectome reaches a target performance in fewer training
> examples than the same network with rewired edges.

This is the only claim that requires the *specific* arrangement of edges to
carry information. It is the one worth an experiment.

**Falsified if:** matched-null rewirings reach the same performance in the same
number of samples, within seed variance.

### Claim 2 — Parameter efficiency  [TRUE BY CONSTRUCTION, NOT A DIFFERENTIATOR]

> 10,228,000 edges are controlled by 11,914 per-cell-type gains: 858x
> compression.

Measured, real, and **equally available to every null model**, since a rewired
graph keeps its type labels and therefore its 11,914 gains. This is a property
of the per-type parameterisation, not of the connectome. It must not be
reported as evidence for Claim 1.

### Claim 3 — Compute efficiency  [LIKELY FALSE]

> The connectome is cheaper to run than a dense network of equal capacity.

Almost certainly false. A 10.2M-edge irregular sparse gather is
memory-bandwidth-bound. Published measurements on one M2 Pro, all below the
1 kHz biological target:

| Implementation | Rate |
|---|---|
| NEST 3.10 (C++) | 0.67 kHz |
| hand-written multicore Rust | 0.45 kHz |
| WebGPU | 0.25 kHz |

Source: `webgpu-fly/LIMITATIONS.md` §1. A dense 12k-parameter MLP is two small
matmuls and saturates the hardware. **Do not claim speed.** The cost argument,
if there is one, is about *training* samples and *storage*, never FLOPs.

### Claim 4 — Stability without tuning  [PROBABLY TRUE, CHEAP TO TEST]

> Because sign is set by neurotransmitter identity rather than fitted, the
> network occupies a usable dynamic regime across a wide range of the single
> free scalar, with no spectral-radius tuning.

Measured composition: 103,718 excitatory (acetylcholine), 57,261 inhibitory
(GABA + glutamate), 4,143 silent (modulatory / low-confidence) — 63/35/2.5.

Suggestive evidence: four independent open-source implementations each found a
working regime by tuning one scalar, though they landed 55x apart on its value
(0.275 mV/synapse in `flycoinrh/flysim.py`; 0.005 in `webgpu-fly/src/sim.ts`).
That spread is itself a finding: it means the regime is wide, or that the
implementations are not comparable. Experiment E2 decides which.

This claim may survive even if Claim 1 fails, and it is the one with a direct
engineering payoff.

---

## Why the null models are rewirings, not dense networks

The critical design decision. To isolate "does *this* wiring matter," every
null must match the connectome on everything except which edges exist:

- same node count (165,122)
- same edge count (10,228,000)
- same parameter budget (11,914 gains)
- same sparsity pattern cost (identical FLOPs and memory access volume)
- same LIF dynamics, same integration timestep

Only the **edge arrangement** varies. A dense-MLP baseline answers a different
and less interesting question, and confounds Claims 1 and 3.

---

## Measured substrate facts

From `flycoinrh/build/graph.npz`, verified directly:

```
neurons              165,122
edges             10,228,000
density             3.75e-04
mean degree               61.9
median out-degree         44
p99 out-degree           340
max out-degree         7,749
zero-out-degree neurons  3.9%
distinct cell types   11,914
```

Superclass composition:

```
ol_intrinsic        89,390     visual_projection    9,201
cb_intrinsic        32,160     vnc_sensory          6,365
vnc_intrinsic       13,151     cb_sensory           4,868
ol_sensory           4,114     ascending_neuron     1,846
descending_neuron    1,314     vnc_motor              708
```

Two structural facts drive everything downstream:

**The descending bottleneck.** 1,314 neurons carry the entire brain->body
channel. Every behaviour the 152k-neuron brain produces must be expressible in
that 1,314-dimensional command. Prior demos treated this as a limitation to
apologise for; here it is the fixed interface that makes modules composable.

**Type counts are pathway-local.** A vision task does not train 11,914 gains:

```
ol_sensory            11 types
ol_intrinsic         276 types
visual_projection    346 types
descending_neuron    481 types
```

A visual experiment therefore trains roughly **633 parameters**, not 11,914.
That is a far stronger sample-efficiency claim than originally scoped — and a
far cheaper experiment.
