# Decisions

## 2026-09-11 — Dual-engine simulator repair

**Decision:** Use a Brian2 2.5.1 reference engine as the semantic oracle and a
separate sparse alpha-LIF engine as the production runner.

**Why:** The legacy instant-voltage implementation double-scaled weights and
does not implement the published synaptic decay, delay, or refractory dynamics.
The reference engine prevents the optimized path from becoming its own
unverified definition of correctness.

**Consequences:** New evidence requires explicit engine and weight-unit IDs.
The legacy simulator remains only for historical reproduction. Brian2 runs are
isolated, serial, and gated by the 8 GiB supervisor.

## 2026-09-11 — Historical bounded E1 classification

**Decision:** Classify the completed `hex_core_v1` orientation comparison as
**INCONCLUSIVE / METHOD-INVALID**.

**Why:** Its result combined double weight scaling, non-reference dynamics,
missing gain optimization, under-resolved unstratified testing, and an invalid
IQR-overlap conclusion rule.

**Consequences:** Preserve all receipts and graph hashes, but do not use the
result to support or refute Claim 1. A new frozen E1-v2 protocol is required.

## 2026-09-11 — Resource boundary

**Decision:** Retain the 8 GiB process-group limit and add a 6 GiB preflight
refusal threshold.

**Why:** The earlier 149 GiB incident came from an 89k-by-89k primal ridge
allocation plus overlapping unbounded workloads.

**Consequences:** No background scientific jobs, no `n_proc=-1`, no raised
ceiling, and no feature-square ridge solve when features exceed samples.

## 2026-09-12 — Isolated Brian2 compatibility environment

**Decision:** Pin the reference oracle in the repository-local
`.reference-brian2` environment: Python 3.10, Brian2 2.5.1, NumPy 1.22.3,
SciPy 1.8.1, and setuptools 67.8.0.

**Why:** Brian2 2.5.1 requires `pkg_resources`; the first metadata-only
environment receipt did not prove that import. The v2 receipt follows an
actual successful Brian2 import.

**Consequences:** New Brian reference work uses that environment and explicit
NumPy code generation. The production Python 3.13 environment remains
dependency-free with respect to Brian2.
