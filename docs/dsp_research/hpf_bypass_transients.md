# Research Dossier: Click-Free Node Bypass (`KD-021`)

> Status: **rev. 2, fixed 2026-12-19** in [Task 10-002](../plans/m10_002_click_free_bypass_plan.md) · Nodes: `hpf`, `gate`, `comp`, `limiter`, `aec`
> Defect: [`KNOWN_DEFECTS.md`](../../KNOWN_DEFECTS.md) `KD-021` · Review: [`m10_code_review_2026-12-19.md`](../reviews/m10_code_review_2026-12-19.md) F2 · Base dossier: [`high_pass_filter.md`](./high_pass_filter.md)

## Debrief

- **What happened**: switching a node off or on clicked. Switching it back on could also replay old sound as a thump, even with silence at the input.
- **Why**: two separate causes in the base class `AudioNode`, not in the filter. The node's memory froze during a bypass and was replayed later (thump). The output also jumped between processed and unprocessed sound in one sample (click).
- **Fix**: clear old audio on switch-on, let delay lines refill, and blend over 20 ms in both directions. The logic is shared in the DSP library.
- **Correction to rev. 1**: rev. 1 looked at `hpf` only and suggested shipping "clear the filter only" first. That would have left the click, and the other nodes have the same problem (section 3b). The shared blend replaces both stages.

## 1. Sources

| # | Source | Used for |
| :- | :--- | :--- |
| [B1] | J. O. Smith, *Introduction to Digital Filters*, [Transient Response, Steady State, and Decay](https://ccrma.stanford.edu/~jos/filters/Transient_Response_Steady_State.html) | Filter memory keeps producing output after the input stops |
| [B2] | Steinberg, [VST 3 FAQ: Processing](https://steinbergmedia.github.io/vst3_dev_portal/pages/FAQ/Processing.html): "During bypass the process is still called"; the bypass implementation is "entirely the responsibility of the plug-in" | Precedent: processing continues during bypass |
| [B3] | JUCE 7.0.12, [`juce_AudioProcessor.h`](https://github.com/juce-framework/JUCE/blob/7.0.12/modules/juce_audio_processors/processors/juce_AudioProcessor.h), `processBlockBypassed`: one use is "to cross-fade or morph between the wet (not bypassed) and dry (bypassed) signals" | Precedent: crossfade on bypass |
| [B4] | CLAP, [`clap/plugin.h`](https://github.com/free-audio/clap/blob/main/include/clap/plugin.h), `reset()` clears filter state and keeps parameters | Meaning of a reset |
| [B5] | V. Välimäki, T. I. Laakso, IEEE Trans. Signal Process. 46(12):3408-3414, 1998, [doi:10.1109/78.735314](https://doi.org/10.1109/78.735314) (abstract only; paywalled) | Transients come from state that does not match the new condition |
| [B6] | LV2 core, [`lv2:enabled`](https://lv2plug.in/ns/lv2core): the plug-in "must provide a click-free transition" (specification text read) | Requirement in a plug-in standard |
| [B7] | Steinberg, VST 3 FAQ [B2]: the plug-in "must take care of artifact-free switching (ramping/fade-in/fade-out ...)" (read) | Same requirement, second standard |
| [B8] | CLAP, [`params.h`](https://github.com/free-audio/clap/blob/main/include/clap/ext/params.h), bypass parameter (read) | Bypass must not decide whether `process()` is called; saving CPU happens inside it |
| [B9] | A. Wishnick, [*Time-Varying Filters for Musical Applications*](https://www.dafx14.fau.de/papers/dafx14_aaron_wishnick_time_varying_filters_for_.pdf), DAFx-14, 2014 (relevant sections read) | An instant change is heard as a click even with correct filter state. Listening test with 21 people: scores follow sideband energy (r = -0.59, p = 7e-5), not transient size (r = 0.11, p = 0.48) |
| [B10] | M. Fink, M. Holters, U. Zölzer, [*Signal-Matched Power-Complementary Cross-Fading and Dry-Wet Mixing*](https://dafx.de/paper-archive/details/gUO-U6xEDk0Z_m4S-PivJQ), DAFx-16, 2016 (relevant sections read) | A linear fade keeps the level only for fully correlated signals; otherwise it can deviate by more than 1 dB |
| [B11] | [`beamer-core` 0.2.3 `BypassHandler`](https://docs.rs/crate/beamer-core/0.2.3/source/src/bypass.rs) (Rust source read) | Working example of the same four-state design |
| [B12] | U. Zölzer, B. Redmer, J. Bucholtz, [AES preprint 3714](https://www.aes.org/e-lib/browse.cfm?elib=6518), 1993 (abstract only) | Switching filter parameters directly causes audible artefacts |
| [B13] | P. F. Hoffmann, H. Møller, [doi:10.3813/AAA.918112](https://doi.org/10.3813/AAA.918112) (abstract only) | Audibility of filter switching in binaural synthesis |
| [M] | Measurements with the project's own code, 2026-12-19 (section 3) | Size of the effect, option comparison |

**No formal meta-analysis is possible**: no set of studies measures the same effect. This is an evidence review. **Gap**: no published audibility threshold fits this signal. The limit of -50 dBFS above 1 kHz is the project's own M10 limit, so a listening check stays necessary.

## 2. Mechanism

1. **Thump**. A recursive filter's memory describes the recent signal, and it decays as the filter's natural response [B1]. `AudioNode.m_process` returns the input directly while a node is disabled, so the memory neither updates nor decays. On switch-on the old decay plays from the point where it stopped. The size depends on the phase at which the bypass was pressed.
2. **Click**. Below and near the cutoff, the filter changes both level and phase. The filtered and unfiltered signals therefore differ at the moment of the switch, and a one-sample change between them is a step. A step has energy far above the bass that caused it.

A freshly reset high-pass starts almost transparent (its first output sample is nearly equal to its input), so switch-on after a reset has only a small step. Switch-off has no such help.

## 3. Measurements before the fix (`hpf`, rev. 1)

40 Hz (0.5) + 150 Hz (0.3), 48 kHz, 512-sample blocks, worst of 12 phases [M]. "Click" is the energy above 1 kHz, as in the M10 audit.

**Replayed tail into silence**

| Setting | Peak | Time above -60 dBFS |
| :--- | :-: | :-: |
| 85 Hz, 18 dB/oct (default) | 0.81 | 25 ms |
| 65 Hz, 12 dB/oct | 0.79 | 23 ms |
| 110 Hz, 24 dB/oct | 0.79 | 23 ms |
| 20 Hz, 18 dB/oct | 0.54 | 89 ms |
| 20 Hz, 24 dB/oct, Q 2 | 0.55 | 305 ms |

**Options at the default setting**

| Option | Peak from silence | Click on switch-on | Click on switch-off |
| :--- | :-: | :-: | :-: |
| Today | 0.81 | -4.8 dBFS | -4.7 dBFS |
| Reset only | 0 | -33.2 | -4.7 |
| Reset + 5 ms fade-in | 0 | -46.8 | -4.7 |
| Reset + 20 ms fade-in | 0 | -59.0 | -4.7 |
| Keep filtering during bypass, no fade | 0 | -4.2 | -4.7 |
| Keep filtering + 5 ms fades | 0 | -46.6 | -47.0 |
| Keep filtering + 20 ms fades | 0 | -58.7 | -59.1 |

The M10 limit for a slope change is -50 dBFS, so only the 20 ms blends pass. The 20 ms length also matches `SLOPE_CROSSFADE_MS`.

With signal present, the switch-on peak reached 1.47 x the input peak here and 1.68 x in T-REV-05, which uses a different bypass length and phase relation.

## 3b. Measurements of all five nodes (rev. 2, finished code)

Same tone, worst of 4 phases and of 64 / 512 / 2048-sample blocks. "Before" is the node with `HardBypassSwitch` installed, which is the old behaviour.

| Node | Click off / on before | Click off / on now | Peak from silence before → now |
| :--- | :-: | :-: | :-: |
| `hpf` | -4.5 / -4.5 | -59.0 / -59.4 | 0.71 → 0 |
| `gate` | -5.0 / -7.2 | -59.4 / -60.8 | 0 → 0 |
| `gate`, 20 ms lookahead | -5.0 / -5.0 | -59.4 / -62.1 | 0.79 → 0 |
| `comp` | -17.7 / -17.9 | -72.1 / -69.0 | 0 → 0 |
| `comp`, 5 ms lookahead | -5.5 / -5.1 | -59.0 / -57.6 | 0.60 → 0 |
| `limiter` | -7.8 / -9.0 | -61.7 / -62.1 | 0.79 → 0 |
| `limiter`, 5 ms lookahead | -4.0 / -3.8 | -58.0 / -57.4 | 0.79 → 0 |
| `aec` | 0.7 / 0.7 | -53.7 / -55.4 | 0.79 → 0 |

- **Fade length** (`hpf`, worst of 12 phases, 512-sample blocks, off / on): 2 ms -39.6 / -38.6, 5 ms -46.8 / -45.9, 10 ms -52.8 / -53.4, 20 ms -58.9 / -59.4, 50 ms -66.9 / -66.5.
- **What to clear matters**: a full reset of the echo canceller leaves -7.5 dB of echo 0.1 to 0.5 s after a 2 s bypass. Clearing only its audio buffers leaves -34.0 dB.
- **Delay matters**: limiter and AEC start with empty delay lines, so a blend without a warm-up still clicked in the prototype (-28 and -11 dBFS at worst).

**To repeat**: `pytest tests/test_dsp/test_bypass_click_contract.py`. `tests/support/bypass_probe` holds the method; T-BYP-22 installs the hard switch to reproduce the old click.

## 4. Fix options

| Option | Assessment |
| :--- | :--- |
| 1. Reset on switch-on | A few lines in the node, no contract change. Removes the thump; leaves the switch-off click |
| **2. Reset + 20 ms blend both ways (chosen)** | Removes both effects. Filtering continues only for the 20 ms after switch-off, so a bypassed node stays free of cost |
| 3. Keep filtering during bypass + 20 ms blends | Same sound, and it follows [B2]. Costs about 23 microseconds per block all the time (M10 audit figure) for a node the user switched off |

Option 2 was built once for all nodes instead of once for `hpf`.

## 5. Mapping and acceptance

- **Code**: `IBypassTransition` and `AudioNode` in `src/dsp_core`, `BypassCrossfader` in `src/dsp_math`, `m_prepare_resume` in each node. Full design: [plan document](../plans/m10_002_click_free_bypass_plan.md), section 5.
- **Automated**: T-BYP-01 to 22, T-REV-04, T-REV-05, T-REV-09, T-INT-02.
- **Manual**: Test Case 18 step 9.

## 6. Open points

- `speech_gate`, `input` and `output` still switched hard here (`KD-023`); fixed 2026-12-20 with the same fade (see [`open_defects_sweep_2026-12-20_plan.md`](../plans/open_defects_sweep_2026-12-20_plan.md)).
- Rewiring or soloing a node again replays old sound by the same mechanism (`KD-024`); fixed 2026-12-20.
