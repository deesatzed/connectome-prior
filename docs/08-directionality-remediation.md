# Directionality remediation — 2026-09-11

## Canonical contract

The upstream builder stores the sparse matrix as:

```text
W[postsynaptic neuron, presynaptic neuron] = signed synaptic weight
```

Therefore rows enumerate inputs to a neuron, columns enumerate outputs from a
neuron, and `sign(weight)` must equal the biological sign of the column's
presynaptic neuron for the measured and degree-preserving graphs.

The simulator's CSC propagation already followed this contract. The defects
were in `Graph.in_degree`, `Graph.out_degree`, the degree-null swap direction,
and the verifier's missing source-sign check.

## Frozen artifact audit

Read-only audit, executed through the 8 GiB resource guard:

```text
edges=10228000 presynaptic_sign_mismatches=4851750
in_degree_equal=True out_degree_equal=True
SAFE_RUN_COMPLETE exit=0 peak_rss_mib=298.3
```

The old degree null preserved both degree sequences while moving signed weights
away from their biological source neurons. It is invalid for the stated null
hypothesis. It has not been overwritten; the historical receipt is retained
and explicitly superseded.

## Remediation implemented

- Degree helpers now use row counts for in-degree and column counts for
  out-degree.
- Degree rewiring swaps postsynaptic targets while leaving each signed weight
  attached to its presynaptic column.
- Verification now requires `sign(weight) == sign[presynaptic neuron]` for the
  degree null.
- Tiny-fixture tests prove the matrix direction, spike propagation direction,
  degree preservation, and source-sign preservation.

## Remaining gate

Generate a new degree artifact only through `src/safe_run.py`, write it under a
new versioned name, and run the complete strengthened verifier before changing
Phase 0 back to passed. Do not overwrite `graphs/degree.npz` in place.
