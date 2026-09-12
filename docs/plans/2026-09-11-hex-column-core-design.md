# Hex-column core redesign

Date: 2026-09-11  
Status: approved

## Objective

Test whether measured optic-lobe wiring preserves task-relevant visual
information without allowing the unannotated recurrent majority of the full
connectome to swamp the retinotopic input.

## Frozen anatomical selection rule

Select neurons without consulting task labels, firing rates, or classifier
accuracy:

1. Include every neuron with both `assignedOlHex1` and `assignedOlHex2` in the
   upstream MaleCNS annotation table.
2. Add every `visual_projection` neuron receiving at least one direct edge from
   that hex-coordinate core.
3. Keep the induced edges whose presynaptic and postsynaptic endpoints are both
   selected.

Measured before implementation:

| component | count |
|---|---:|
| neurons with complete hex coordinates | 23,720 |
| directly reached `visual_projection` neurons | 4,234 |
| selected neurons | 27,954 |
| induced edges | 250,592 |

The selection rule is now frozen. These counts are verification expectations,
not tuning targets.

## Simulation and task boundary

- Preserve the canonical matrix contract `W[post, pre]`.
- Drive only coordinate-bearing L1/L2 neurons using the corrected forced-spike
  Poisson semantics.
- Read only the selected `visual_projection` population.
- Use dual ridge whenever feature count exceeds sample count.
- Do not introduce task labels or image-derived signals anywhere downstream of
  L1/L2.

## Null models

Generate nulls from the selected subgraph, not by slicing the already-invalid
full-graph degree artifact.

- `degree`: preserve each neuron's in-degree and out-degree, the signed weight
  multiset, and `sign(weight) == sign[presynaptic neuron]`.
- `signshuf`: preserve topology, magnitudes, and the global edge-sign ratio.
- `er`: preserve node count, edge count, and signed weight multiset.

Each new artifact must have a versioned name. Historical full-graph artifacts
remain untouched.

## Gates and stop rules

1. Tiny-fixture tests must prove node selection, induced indexing, annotation
   alignment, directionality, and null invariants.
2. A guarded real-subgraph build must match the frozen counts or stop for
   diagnosis.
3. Two real-only sanity seeds must each beat four-class chance by at least five
   percentage points before any null is generated.
4. Every full-data command must run through `src/safe_run.py` with the 8 GiB
   process-tree ceiling and no background execution.
5. Nulls run sequentially. Any failed scientific or resource gate stops the
   sequence; it is not retried until it passes.

## Rejected alternatives

- Plain forward-hop reachability expands to 98,529 neurons and recreates the
  recurrent-background problem.
- A hand-curated list of named visual cell types risks investigator selection
  bias and silent omission.
- Reading directly from L1/L2 measures input encoding rather than information
  carried by connectome wiring.
- Broadly injecting coordinate-bearing downstream neurons risks label leakage
  and changes the tested mechanism.

## Deliverables

- A deterministic subgraph builder with provenance.
- Strengthened structural tests and a versioned Phase 0 receipt.
- A real-only subgraph sanity receipt with peak-RSS evidence.
- Null artifacts and comparative runs only if all preceding gates pass.
