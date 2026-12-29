# Research Dossier: High-Pass Presets Keep the Old Q (`KD-022`)

> Status: **fixed 2026-12-19** (option A plus the slider step), see [the fix plan](../plans/code_review_fixes_2026-12-19_plan.md) · Node: `hpf`
> Defect: [`KNOWN_DEFECTS.md`](../../KNOWN_DEFECTS.md) `KD-022` · Review: [`m10_code_review_2026-12-19.md`](../reviews/m10_code_review_2026-12-19.md) F3 · Base dossier: [`high_pass_filter.md`](./high_pass_filter.md)

## Debrief

- **What happens**: in Advanced mode, a high-pass preset changes cutoff and slope but keeps the old Q. After Q = 2, a "rumble cleanup" preset makes the bass at its cutoff louder.
- **Why**: the preset lists contain two of the filter's three settings.
- **How bad**: +6.0 dB at the cutoff instead of -3.0 dB, so a 9 dB error, with the peak just above it (89 Hz for the 85 Hz preset). Basic mode is not affected.
- **Fix**: add `qFactor: 0.707` to the three node presets in both the backend and the webapp, and to the six whole-pipeline presets.
- **Risk**: low. One side effect: picking a preset also replaces a custom Q stored for Advanced mode.

## 1. Sources

| # | Source | Used for |
| :- | :--- | :--- |
| [P1] | R. Bristow-Johnson, [*Audio EQ Cookbook*](https://www.w3.org/TR/audio-eq-cookbook/), W3C 2021 | Q sets the gain of a high-pass section at its cutoff |
| [P2] | Steinberg, [VST 3: Presets & Program Lists](https://steinbergmedia.github.io/vst3_dev_portal/pages/Technical+Documentation/Presets+Program+Lists/Index.html): "the data of a preset is nothing more than its state" | A preset is the full state, not a partial change |
| [P3] | Base dossier sections 3 and 5 | Project rule that gain at the cutoff equals Q; preset responses are given for neutral Q |
| [M] | Measurements with the project's own code, 2026-12-19 (section 3) | Size of the effect, fix check |

## 2. Principle

For slopes of 12 dB/oct and steeper, the project's Q rule makes the gain at the cutoff equal to Q (20 log10 of Q, in dB) [P1, P3]. Cutoff and slope alone therefore do not define the response. A preset that promises "85 Hz, 18 dB/oct" and a documented curve has to set Q as well [P2].

The compressor and speech-gate presets in this project already set their sound-shaping values in full. The high-pass presets are the exception.

## 3. Measurements

Gain at the cutoff after applying a preset in Advanced mode [M]. All three presets give the same values:

| Q left over | Gain at cutoff | Highest point of the curve |
| :-: | :-: | :--- |
| 0.5 | -6.02 dB | none |
| 0.70 | -3.10 dB | none |
| **0.707** | **-3.01 dB** | none (intended) |
| 0.75 | -2.50 dB | up to +0.10 dB |
| 1.0 | 0.00 dB | up to +1.36 dB |
| 1.5 | +3.52 dB | up to +4.10 dB |
| 2.0 | +6.02 dB | up to +6.34 dB |

- With `qFactor: 0.707` added, all three presets measure -3.012 dB at the cutoff.
- The rounded 0.707 differs from the exact value used in Basic mode by at most 0.0013 dB, so it is good enough for the presets.
- **The Q slider cannot return to neutral.** It moves in steps of 0.05 from 0.5, so it offers 0.70 or 0.75. At 0.70 the error is 0.09 dB, which is harmless; the problem is only that the display never shows 0.707 again.

## 4. Fix options

| Option | Assessment |
| :--- | :--- |
| **A. Add `qFactor` to every preset (recommended)** | Data-only change, same pattern as the other nodes. Replaces a stored custom Q, which is what applying a preset means [P2] |
| B. Presets also switch to Basic mode | Correct sound, but moves the user out of the view they are working in |
| C. Ignore Q whenever a preset is active | Hidden state; the Q slider would appear to do nothing |

**Slider**: the step at 0.70 now selects 0.707.

## 5. Mapping and acceptance

As fixed on 2026-12-19. The six whole-pipeline presets of the webapp, their file `overarchingPresets.ts` and their test T-REV-10 were removed with settings schema 12. Of the six only `far_quiet` and `far_noisy` remain, in `UsageProfileCatalog`; they get the neutral Q from the default settings of the filter.

- **Webapp**: `nodePresets.ts` (3 `hpf` entries) and `overarchingPresets.ts` (6 `apply` functions, since removed), then rebuild and restart the server.
- **Tests**: T-REV-06 (the three webapp presets), T-REV-10 (whole-pipeline presets, since removed).
- **Golden vectors**: the preset cases run in Basic mode, where the stored Q has no effect, so they should stay identical. Do not re-record them.
- **Manual**: Test Case 18 step 11.
