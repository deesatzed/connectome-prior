# E2 results — regime width and dynamic stability

**Status: PARTIALLY INVALIDATED on 2026-09-11.** The real-graph measurements
remain historical observations from the recorded protocol, but the frozen
`degree` null violated presynaptic neurotransmitter signs on 4,851,750 edges.
The comparative Claim 4 conclusion is therefore not currently accepted and
must be rerun with the corrected null and drive semantics. Raw historical data:
`results/e2_regime.json`, `results/e1_calibration.json`.

## The headline measurement

Readout population is `visual_projection` (9,201 neurons). Same stimulus, same
seed, sweeping the single free scalar `w_syn` across 73x:

| w_syn | real | degree | signshuf | er |
|---|---|---|---|---|
| 0.275 | 0.0 | 17.4 | 65.9 | 0.0 |
| 1.0 | 11.5 | 305.0 | 385.9 | 354.5 |
| 2.0 | 22.5 | 310.3 | 421.8 | 380.5 |
| 4.0 | **44.2** | 327.2 | 429.3 | 384.6 |
| 8.0 | 42.2 | 327.8 | 431.5 | 383.2 |
| 20.0 | **47.6** | 327.6 | 432.5 | 380.9 |

All rates in Hz. The refractory ceiling is **455 Hz** (1000 / 2.2 ms).

The measured connectome holds **40–48 Hz across w_syn from 1.0 to 20.0** — a
20x range of the free parameter producing a 1.2x range of output. Every null
saturates at **72–95% of the refractory ceiling** as soon as it leaves silence.

This is not the E/I ratio. `signshuf` preserves the global excitatory/inhibitory
edge ratio *exactly* (6,268,194 / 3,959,806) and still saturates at 429 Hz. It
The original degree-null comparison cannot isolate degree structure: although
both degree sequences were preserved, millions of weights no longer matched
their presynaptic neuron's biological sign. The statement that only measured
edge arrangement holds the network off the ceiling is retracted pending rerun.

## No spontaneous runaway anywhere

With zero external drive, all four graphs go completely silent (0.0 Hz at the
readout). So the nulls are not simply broken — they are quiescent without input
and saturated with it. The real graph is the only one with a usable range in
between.

## The nulls have no stable operating point

Attempting to calibrate each graph to a common ~40 Hz revealed that the nulls
do not have a regime to calibrate *to*.

**Seed sensitivity** at each graph's own best w_syn, 6 seeds, identical
stimulus:

| graph | mean Hz | std | CV | range |
|---|---|---|---|---|
| real | 50.3 | 8.4 | **0.17** | 38.3 – 60.7 |
| degree | 123.4 | 31.7 | 0.26 | 71.6 – 149.8 |
| signshuf | 35.3 | 25.6 | **0.72** | 5.7 – 82.1 |
| er | 52.6 | 37.0 | **0.70** | 0.4 – 103.3 |

`er` spans 0.4 Hz to 103 Hz on the random seed alone.

**Parameter sensitivity** — the `degree` null near its operating point:

| w_syn | readout Hz |
|---|---|
| 0.210 | 1.1 |
| 0.220 | **48.3** |
| 0.230 | 52.5 |
| 0.280 | 95.2 |

A **5% change in w_syn moves the rate 44x**. There is no plateau; the null sits
on a cliff edge between silence and saturation. Bisection at fixed w_syn
returned 23.65 Hz and 86.73 Hz on alternating iterations — the same parameter,
the same stimulus, different RNG draws.

## What this means for the 55x discrepancy

The four upstream open-source implementations chose synaptic weights 55x apart
(0.275 mV/synapse in `flycoinrh/flysim.py`, 0.005 in `webgpu-fly/src/sim.ts`)
and each reported a plausible regime. **The measurement here explains how both
could be right:** on the real connectome the usable band is genuinely wide, so
implementations can differ by orders of magnitude and both land inside it.

That is a property of the measured wiring, not of LIF dynamics in general. Any
of these implementations built on a rewired graph would have had to tune to
within a few percent.

## Honesty note

Per the constraint in `docs/02-experiments.md`, firing rates here are a
descriptive readout across a sweep, never a fitting target. No parameter was
tuned to make any of these numbers land anywhere. The operating points in
`OPERATING_POINT` (src/e1.py) were chosen by a rule fixed in advance —
calibrate every graph to the same readout rate — specifically so that E1 cannot
be won on regime rather than on structure.

## Deviation from the written plan

`docs/02-experiments.md` E1 specified a single shared `w_syn` for all graphs.
That is **superseded**: at any shared value the nulls are either silent or
saturated, so a shared scalar would hand the real graph a win on dynamics
rather than on structure. Each graph now runs at its own calibrated operating
point near 40 Hz.

This deviation makes E1 **harder** for the real graph, not easier, which is the
only direction a mid-experiment deviation may go without undermining the claim
it tests.

`degree` could not be calibrated into the ±6 Hz tolerance because of the cliff
documented above; its nearest achievable point (w=0.22, 48.3 Hz) is used and
recorded here rather than silently accepted.
