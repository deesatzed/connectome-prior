# Phase 0 results — null construction and verification

**Gate: REVOKED on 2026-09-11.** The historical manifest reported 35/35 checks
in-process and 29/29 on reload, but the verifier encoded matrix direction
backwards and omitted the per-presynaptic-neuron sign invariant. The frozen
`degree` null has **4,851,750 / 10,228,000** source-sign mismatches. See
`docs/08-directionality-remediation.md` and
`results/phase0_invalidation_2026-09-11.json`.

The original results below are retained as historical evidence; they are not a
current pass and do not authorize E1.

## Artifacts

Three frozen nulls in `graphs/`, each with a sidecar provenance JSON recording
seed, method, and build parameters so any later result traces to the exact
graph it ran on. The real graph is **not** copied — it stays a read-only
upstream input in the `flycoinrh` checkout.

| Graph | Size | Build | Preserves | Destroys |
|---|---|---|---|---|
| `degree` | 38.6 MB | 176s, 102,280,000 swaps attempted, 99.21% accepted | in/out-degree elementwise, signed weight multiset | which-connects-to-which |
| `signshuf` | 36.5 MB | 0.2s | topology, magnitudes, global E/I ratio | sign assignment |
| `er` | 39.8 MB | 4.6s | node/edge count, signed weight multiset | degree heterogeneity, topology |

All three match the real graph on node count (165,122), edge count
(10,228,000), and type labels (11,914) — so parameter count, FLOPs, and memory
access volume are identical by construction. Only edge arrangement varies.

Key measurements:
- `degree`: only **0.29%** of edges remain in their original position after
  rewiring, with degree sequences preserved elementwise.
- `signshuf`: **47.4%** of edges changed sign while the global ratio held at
  6,268,194 E / 3,959,806 I.
- `er`: out-degree std collapsed from **100.6 to 7.8**, max from **9,181 to
  103**, mean unchanged at 61.94.

## Three findings from the gate

The gate failed on its first run. All three causes are recorded because two
were my errors and one is a property of the data that changes later design.

### 1. The measured connectome contains 42 self-loops — real, not corruption

Autapses in the EM data. Among them **APL** (the giant inhibitory interneuron
of the mushroom body) with a negative self-weight, and motor neurons MN8 and
MN3L. Biologically plausible; not an artifact of the upstream build.

The original check asserted a simple graph and failed on the *real* graph,
which is how it was caught. Corrected to: nulls must not **introduce** self-
loops beyond the real graph's 42. `degree` and `er` introduce none;
`signshuf` preserves exactly the original 42 since it never touches topology.

### 2. The weight-multiset check contradicted `signshuf`'s definition

The check hashed the sorted multiset of **signed** weights. Permuting signs
necessarily changes that multiset — a `+5` becomes a `-5` — so the check was
asserting something the null is defined to violate. Corrected to compare on the
axis each null actually claims to preserve: **magnitudes** for `signshuf`,
**signed values** for every other graph.

A check that contradicts the thing it validates is worse than no check, because
it reads as evidence.

### 3. Frozen artifacts could not attest to their own provenance

On reload, `degree` failed its swap-budget check: provenance had been written
with `repr()`, which is not round-trippable. A frozen artifact that cannot
state the seed and swap count it was built with is not traceable, so this was
fixed rather than waived — provenance is now JSON in a sidecar file, and
reload verification passes 29/29.

## Deviation from the written plan

`docs/02-experiments.md` E0 specified "no self-loops" as an unconditional
check. That was written before the data was measured and is **superseded** by
finding 1: the correct invariant is "no self-loops introduced." The spec was
wrong about the data; the data wins. Recorded here rather than silently edited.

## Error log

| Error | Occurrences | Cause | Resolution |
|---|---|---|---|
| `TypeError: expected a sequence of integers` | 1 | fractional `swaps_per_edge` in a timing run produced a float target | `int()` cast on target |
| Gate FAIL: self-loops | 1 | check assumed simple graph; real data has 42 autapses | invariant changed to "not introduced" |
| Gate FAIL: weight multiset on `signshuf` | 1 | signed-weight hash contradicts a sign-permuting null | magnitude-based fingerprint for that null |
| Reload FAIL: swap budget | 1 | `repr()` provenance not round-trippable | JSON sidecar |
| `TypeError: bool is not JSON serializable` | 2 | numpy scalars in manifest; first fix covered only the check list, not provenance dicts | single `_jsonable()` coercion at the serialisation boundary |

The JSON error recurring twice is the one to note: the first fix treated a
symptom (one field) rather than the boundary. Per the repeated-error rule, the
second fix was applied at the serialisation boundary so no future numpy scalar
in any nested structure can reintroduce it.

## Historical E1 readiness statement — superseded

Confirmed by measurement in `src/pathways.py`:
- trainable budget for the visual pathway is **633 gains** (11 + 276 + 346)
- readout must be taken at `visual_projection`, not at descending neurons —
  vision reaches DNs through central brain (54,787 edges) rather than directly
  (561 edges). See the addendum in `docs/02-experiments.md`.

This readiness statement is revoked until a corrected degree null is generated
and passes the strengthened verifier. Regeneration must use `src/safe_run.py`.
