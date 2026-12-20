# Research Dossier: Waiting Slope Change Lost on Reset (`KD-020`)

> Status: **fixed 2026-12-19** with option B in [Task 10-002](../plans/m10_002_click_free_bypass_plan.md) (re-measured: 0 of 256 sequences wrong for reset and for rate change) · Node: `hpf`
> Defect: [`KNOWN_DEFECTS.md`](../../KNOWN_DEFECTS.md) `KD-020` · Review: [`m10_code_review_2026-12-19.md`](../reviews/m10_code_review_2026-12-19.md) F1 · Base dossier: [`high_pass_filter.md`](./high_pass_filter.md)

## Debrief

- **What happens**: change the slope twice while the engine is stopped, then start it. The filter can run at the first slope while the screen shows the second.
- **Why**: the second change waits for the first crossfade to end. Starting the engine resets the filter, and the reset throws the waiting change away.
- **How often**: for two changes made while stopped, 36 of 64 combinations end at the wrong slope. One change is always safe.
- **Fix**: on reset, apply the waiting slope before clearing it. A few lines in one class; 0 of 256 combinations fail with it.
- **Risk**: low. No parameter, API or sound change in normal use.

## 1. Sources

| # | Source | Used for |
| :- | :--- | :--- |
| [L1] | CLAP plug-in API, [`clap/plugin.h`](https://github.com/free-audio/clap/blob/main/include/clap/plugin.h), `reset()`: "performs a full reset of the processing state (filters, oscillators, envelopes, lfo, ...)" and "The parameter's value remain unchanged" | What a reset may and may not clear |
| [L2] | JUCE [`juce_SmoothedValue.h`](https://github.com/juce-framework/JUCE/blob/master/modules/juce_audio_basics/utilities/juce_SmoothedValue.h): `reset (int numSteps)` calls `setCurrentAndTargetValue (this->target)` | A reset finishes a pending transition at its target |
| [M] | Measurements with the project's own code, 2026-12-19 (section 3) | Frequency of the fault, fix check |

Both are API documentation and source code, not peer-reviewed papers. The question is about state handling, which the filter literature does not cover.

## 2. Principle

Two kinds of state must be kept apart:

- **Signal state** (filter memory, fade position): a reset clears it.
- **Requested configuration** (cutoff, Q, slope): a reset must keep it and may apply it at once, because there is no audio left to protect from a click.

[L1] states the rule directly and [L2] implements it. The M10 code follows it for cutoff and Q: `SmoothedHighPassCascade.m_reset` snaps both to their targets. Only the slope breaks it. `HighPassSlopeCrossfader.__m_pending` holds requested configuration, but `m_reset` and `m_configure` clear it as if it were signal state.

## 3. Measurements

Every starting slope and every sequence of changes while stopped, followed by a reset or a sample-rate update [M]:

| Changes while stopped | Wrong slope today | With the fix |
| :-: | :-: | :-: |
| 1 | 0 / 16 | 0 / 16 |
| 2 | 36 / 64 | 0 / 64 |
| 3 | 180 / 256 | 0 / 256 |

- `m_reset` and `m_set_sample_rate` fail identically (180 / 256 each).
- An end-to-end run over HTTP gave the same result: after start, stop, `24`, `6` and start, the node reports `6 dB/oct` but measures -24.09 dB at fc/2 instead of -6.99 dB.
- The fault also needs no stopped engine: a reset within 20 ms of a second slope change hits the same path.

## 4. Fix options

| Option | Change | Assessment |
| :--- | :--- | :--- |
| A | The node requests its stored slope again after each reset and rate change | Works (checked after a rate update: 0 / 256 wrong). Every other user of the crossfader must remember to do the same |
| **B (recommended)** | `HighPassSlopeCrossfader.m_reset` and `m_configure` set the waiting order on the active cascade, then clear it | Works (0 / 256 wrong for both paths). The class that owns the waiting value keeps its own promise |
| C | Never latch while stopped: apply slope changes at once when no audio flows | Needs the node to know the engine state. Breaks the layering |

## 5. Mapping and acceptance

- **Change**: `src/dsp_math/high_pass_slope_crossfader/high_pass_slope_crossfader.py` only. No public signature changes.
- **Order matters**: apply the waiting order before the cascades reset, so that they rebuild their coefficients with it.
- **Tests**: remove the `xfail` markers from T-REV-03 (two cases) and T-INT-05. Add one crossfader unit test for `m_reset` and one for `m_configure` with a waiting order.
- **Must stay green**: T-HSX-01 to 05, T-TR-03 to 05, golden vectors unchanged.
- **Manual**: Test Case 18 step 10.
