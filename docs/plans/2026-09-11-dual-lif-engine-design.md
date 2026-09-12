# Dual LIF Engine and E1-v2 Method Repair Design

Date: 2026-09-11  
Status: approved by user

## Objective

Replace the ambiguous simulator path with two deliberately different
implementations of one declared dynamics contract:

1. a Brian2 reference engine that is authoritative for semantics; and
2. a sparse production engine that is authoritative for bounded execution.

The engines must agree on deterministic miniature networks before the sparse
engine may produce scientific evidence. Historical bounded-core E1 results are
retained as execution evidence but reclassified as method-invalid because the
implemented dynamics, weight units, training procedure, and statistical
decision rule did not match their stated interpretation.

## Confirmed defects being repaired

### Weight scaling

The upstream graph builder already multiplied signed synapse counts by
`0.275 mV`. The legacy simulator multiplied the stored values by `0.275`
again, yielding an effective per-synapse increment of `0.075625 mV`.

New code has one canonical graph-weight unit: `signed_mV`. An engine must reject
a graph whose weight unit is missing or different. Raw synapse counts, if ever
loaded, use a different explicit unit and conversion function.

### Dynamics mismatch

The legacy engine applies instantaneous voltage jumps and passive voltage
decay. It has no synaptic state, no 5 ms synaptic decay, and no 1.8 ms axonal
delay. It also allowed recurrent input to change refractory neurons. Those
semantics are not the Shiu et al. model.

The repaired contract is:

```text
dv/dt = (v_rest - v + g) / tau_m       unless refractory
dg/dt = -g / tau_syn                   unless refractory
spike when v > v_threshold
reset v = v_reset and g = 0
recurrent presynaptic event: g_post += signed_weight after delay
```

The reference constants are fixed at:

| parameter | value |
|---|---:|
| timestep | 0.1 ms |
| resting/reset voltage | -52 mV |
| threshold | -45 mV |
| membrane time constant | 20 ms |
| synaptic time constant | 5 ms |
| refractory period | 2.2 ms |
| recurrent delay | 1.8 ms |
| weight per raw synapse | 0.275 mV |
| reference trial duration | 1000 ms |

The official model does not explicitly set a clock, so it inherits Brian2's
0.1 ms default. The repaired engines set 0.1 ms explicitly so dependency
defaults cannot silently change the protocol.

### Protocol drift

The predeclared E1 method trains visual-pathway type gains plus an identical
linear readout. The completed bounded-core runner trained only the readout.
That run therefore did not execute its stated learning problem.

The repaired E1-v2 protocol separates:

- gain optimization on training and validation data;
- readout fitting on training data;
- model selection on validation data; and
- one final evaluation on untouched test data.

Null identity and test outcomes must remain unavailable to optimization and
hyperparameter selection.

### Statistical overclaim

IQR overlap is descriptive and is not an equivalence test. Sixteen test
examples provide only 0.0625 accuracy resolution, and the historical splits
were not stratified.

E1-v2 uses stratified frozen splits, paired seeds, per-split majority and chance
baselines, multiple topology seeds, confidence intervals, and a predeclared
paired comparison. It reports effect sizes whether positive or negative. It
does not translate failure to reject into equivalence.

## Architecture

### 1. Canonical dynamics and weight contracts

`src/dynamics.py` defines immutable parameter, weight-unit, stimulus-event,
and result types. Every engine receipt includes:

- engine ID and implementation version;
- dynamics parameters and timestep;
- graph artifact and SHA-256;
- graph weight unit;
- stimulus adapter ID;
- random seed or deterministic event-stream hash;
- recorded population and duration; and
- code revision and resource receipt.

Existing graph artifacts are not silently relabelled. A versioned weight-unit
attestation records the hashes whose source construction proves `signed_mV`.
New graph artifacts persist the unit directly.

### 2. Brian2 reference engine

`src/lif_brian.py` is a narrow adapter around Brian2. It transcribes the
published equations and parameter values, explicitly sets `dt=0.1 ms`, uses
`method="linear"`, and assigns graph values directly as millivolts.

The reference environment is isolated and pins Brian2 2.5.1, matching the
authors' archived environment. The current Python 3.13 environment does not
contain Brian2 and will not be modified globally.

The reference engine is an oracle, not the default full-core runner. It is used
for deterministic tiny-network parity and progressively sized reference
smokes. A full 27,954-neuron Brian2 run is forbidden until its preceding memory
ladder passes.

### 3. Sparse alpha-LIF engine

`src/lif_sparse.py` stores connectivity in CSC form, maintains one vector each
for voltage, synaptic state, and refractory state, and propagates only fired
columns. A bounded ring buffer holds delayed events. It must not allocate a
dense neuron-by-neuron or feature-by-feature array.

Between events the linear two-state system is advanced analytically for one
0.1 ms interval. Event ordering is matched to Brian2 through oracle tests,
including threshold strictness, reset timing, refractory behavior, and delayed
inhibitory and excitatory events.

### 4. Legacy compatibility

The current implementation becomes `LegacyInstantLIF`. The import name `LIF`
may remain as a deprecation alias only for historical reproduction. Every new
runner must select an engine explicitly, and no new receipt may use the bare
legacy ID.

Historical artifacts are never overwritten. A new invalidation receipt lists
their hashes and the reasons they cannot support a scientific conclusion.

### 5. Stimulus adapters

`src/stimulus.py` separates external events from recurrent dynamics.

- `shiu_poisson_v1` models the published optogenetic forcing: direct voltage
  events of `w_syn * 250`, with zero refractory time for targeted neurons.
- `project_retina_l1l2_v1` retains the project's luminance/complement mapping
  as an explicit experimental assumption.
- deterministic scripted events are used for exact cross-engine tests.

The phrase “paper-faithful” applies to dynamics only unless the complete input
protocol also uses the published optogenetic adapter.

### 6. Null-model roles

- Degree-preserving rewires remain the primary topology null, but E1-v2 uses
  multiple independent topology seeds.
- Sign perturbations operate at the presynaptic-neuron transmitter level so
  every outgoing edge from one neuron retains one sign. Neuron-level E/I counts
  are preserved; any edge-level E/I change is measured and reported.
- Erdos-Renyi remains a destructive sensitivity control. It is not interpreted
  as isolating wiring alone because it also changes degree structure and firing
  regime.

Verifier checks compare annotation arrays elementwise, not merely their number
of unique labels.

### 7. E1-v2 scope

The first claim-bearing rerun is explicitly a corrected bounded
`hex_core_v2` experiment. It cannot establish the original 165,122-neuron
whole-connectome Claim 1.

Before execution, an immutable protocol receipt freezes:

- anatomical graph selection and retained-input coverage;
- task and stimulus adapter;
- trainable gain types and parameter count;
- optimizer and function-evaluation budget;
- stratified splits and paired seeds;
- null families and topology seeds;
- primary endpoint and comparison statistic;
- success, negative, inconclusive, and abort rules; and
- resource ladder.

No method or threshold may be changed after a null result is inspected. A new
hypothesis requires a new versioned protocol.

## Verification gates

1. **Contract gate:** weight-unit and graph-direction tests pass, including a
   one-synapse `0.275 mV` fixture.
2. **Equation gate:** analytic decay, membrane integration, strict threshold,
   reset, refractory, and 1.8 ms delay fixtures pass.
3. **Oracle gate:** Brian2 and sparse engines agree on deterministic tiny
   networks within one 0.1 ms step and on exact spike counts.
4. **Memory gate:** progressively sized guarded smokes complete below the
   8 GiB hard ceiling and the 6 GiB preflight refusal threshold.
5. **Signal gate:** the real graph demonstrates a predeclared, nontrivial
   train/validation signal before any null evaluation.
6. **Protocol gate:** frozen splits, gain budget, null seeds, and statistics are
   validated before claim-bearing execution.
7. **Comparison gate:** graphs run sequentially with one graph resident per
   process and immutable result/resource receipts.

Failure at a gate blocks later gates. It is not repaired by increasing memory,
adding unplanned retries, or tuning against null/test outcomes.

## Resource containment

Every graph or scientific workload is launched as:

```sh
python3 src/safe_run.py --memory-mib 8192 --receipt <unique.json> -- \
  /Users/o2satz/miniforge3/envs/py313/bin/python3 <script> <args>
```

Additional invariants:

- one workload at a time;
- no `nohup`, background jobs, joblib parallelism, or `n_proc=-1`;
- launcher thread limits remain in force;
- preflight rejects estimated peak RSS above 6 GiB;
- linear algebra rejects a primal feature-by-feature solve when features exceed
  samples;
- every scale step requires the immediately smaller step to pass; and
- exit 125 is a failed resource gate, never a reason to raise the ceiling.

## Completion boundary

Engineering is complete only when both engines pass their contract and oracle
tests, the sparse engine passes the memory ladder, legacy results are correctly
reclassified, and a frozen E1-v2 protocol exists. Scientific E1-v2 completion
additionally requires all signal and comparison gates to execute without
method or resource invalidation.

Supported, unsupported, and inconclusive are all acceptable scientific
outcomes. Method-invalid is not a completed scientific experiment.
