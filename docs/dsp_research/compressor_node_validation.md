# DSP Research Dossier Addendum: `CompressorNode` Numerical Validation (`Task 12-001`)

> **Target**: `src/dsp_nodes/compressor/` (`CompressorNode`, `SoftKneeGainComputer`, `CompressorBallisticsSmoother`, `CompressorSidechainFilter`, `CompressorLevelDetector`, `CompressorMacroMapper`)
> **Parent Dossier**: [`compressor_and_limiter.md`](./compressor_and_limiter.md) (equations §3, presets §7, mapping §8) · **Primitives**: [`dynamics_primitives.md`](./dynamics_primitives.md)
> **Status**: Complete — every equation the node implements was prototyped in Python 3.12 (`numpy` / `scipy`, 48 kHz) and benchmarked before implementation. Prototype source: session scratch script `comp_proto.py` (not shipped).

This addendum does **not** replace the parent dossier. It records what was empirically confirmed, and **three corrections** the implementation must apply.

---

## 1. Bibliography (additions to parent `[CL-*]` / `[DP-*]` references)

All equations remain governed by `[CL-1]` Giannoulis, Massberg & Reiss (2012) *Digital Dynamic Range Compressor Design — A Tutorial and Analysis*, JAES 60(6):399–408 (soft knee §3.4, log-domain ballistics §3.5), `[CL-7]`/`[CL-14]` (parallel-RC program-dependent release), and `[DP-1]` ITU-R BS.1770 (K-weighting for LUFS telemetry, already implemented as `KWeightingLoudnessMeter`). No new external source was introduced.

---

## 2. Confirmed Results (reproducible with the parent-dossier equations)

| # | Check | Observed | Verdict |
| :-: | :--- | :--- | :--- |
| 1 | $C^1$ soft knee, $T=-20$, $R=3.5$, $W=6$ | max slope step `1.19e-5` (grid artifact); slope `1.0` below the knee, `0.2857 = 1/R` above | **Confirmed** (§3.4) |
| 2 | Static in→out monotonicity, `-70..+6 dBFS` @ `0.25 dB`, all six presets in Basic mode (macro-derived $T$, $R$, makeup + upward lift) | strictly monotonic for all six | **Confirmed** (§7.6) |
| 3 | Reproduction of §7.6 table (`-60/-36/-18/-8/+6 dBFS`) | Basic: `balanced` `-57.88/-29.38/-16.71/-13.69/-9.92`; `uniform` `-57.03/-26.03/-16.99/-14.96/-12.35`; `whispers` `-57.83/-26.12/-16.72/-12.76/-8.38`. Advanced: `balanced` `-57.5/-33.5/-16.99/-14.07/-10.07`; `uniform` `-56.0/-32.0/-18.67/-16.44/-13.33`; `whispers` `-55.5/-31.5/-19.21/-16.36/-12.36` | **§7.6 recomputed per mode** (its first version added the upward lift to the stored $T$ / $R$, a state no mode produces) |
| 4 | Upward compression driver: instantaneous $\lvert x\rvert$ vs `28 ms` RMS on a `150 Hz`, `-30 dBFS` tone | harmonic distortion **`-23.7 dB`** (instantaneous) vs **`-58.3 dB`** (`28 ms` RMS) | **Confirmed** (§3.6): the slow RMS driver is mandatory (`+34.6 dB` improvement) |
| 5 | Sidechain 2nd-order Butterworth HPF (`100 Hz`) + `10 ms` causal RMS + dB, 128-sample block | `24.5 µs` / block | Fits the real-time budget (`2667 µs` @ 48 kHz) |
| 6 | Per-sample dual-stage ballistics loop in pure Python (`tolist()` loop, as `SafetyLimiter`), 128-sample block | `20.1 µs` / block (`~0.8 %` of budget) | No vectorized recursion is needed |

---

## 3. Corrections the Implementation MUST Apply

### 3.1 Dual-stage PDR: the slow branch must NOT use the instantaneous `max(x_L, …)` form

The parent dossier §3.5 item 3 writes the slow detector as $y_{1,\text{slow}}[n] = \max(x_L[n],\ \alpha_{R,\text{slow}} y_{1,\text{slow}}[n-1] + (1-\alpha_{R,\text{slow}})x_L[n])$. Prototyping it (`τ_R,fast = 100 ms`, `τ_R,slow = 450 ms`, `τ_A = 12 ms`, `x_L = 12 dB` burst, gain reduction measured after the burst) shows the **`max(x_L, …)` makes the slow branch jump to the peak instantly**, so a `3 ms` spike is indistinguishable from a `500 ms` shout:

| Burst | `single` release, GR @ +100 / +300 ms | **Draft form** (`max` on slow branch) | **Charge form** (below) |
| :-: | :-: | :-: | :-: |
| `3 ms` | `5.01 / 0.68 dB` | `9.87 / 6.33 dB` | `6.19 / 4.66 dB` |
| `20 ms` | `5.01 / 0.68 dB` | `9.87 / 6.33 dB` | `7.10 / 5.27 dB` |
| `100 ms` | `5.01 / 0.68 dB` | `9.87 / 6.33 dB` | `10.07 / 7.18 dB` |
| `500 ms` | `5.01 / 0.68 dB` | `9.87 / 6.33 dB` | `11.26 / 7.94 dB` |

The draft form is **identical for every burst length** (no program dependence) and also ducks isolated plosives for `~300 ms`. The **charge form** — already stated in parent §8.1 item 1 for the compressor — is the one to implement:

$$a = \begin{cases}\alpha_{\text{charge}}, & y_{1,\text{fast}}[n] > y_{1,\text{slow}}[n-1]\\ \alpha_{R,\text{slow}}, & \text{otherwise}\end{cases}\qquad y_{1,\text{slow}}[n] = a\,y_{1,\text{slow}}[n-1] + (1-a)\,y_{1,\text{fast}}[n],\qquad y_{\text{comb}}[n]=\max(y_{1,\text{fast}}[n],\,y_{1,\text{slow}}[n])$$

with $\tau_{\text{charge}} = \max(35\text{ ms}, 0.5\,\tau_R)$ and $\tau_{R,\text{slow}} = 4.5\,\tau_R$. Charge-form GR at `+300 ms` rises monotonically with burst length (`4.66 → 5.27 → 7.18 → 7.94 dB`), which is the required program-dependent behaviour. **Test contract**: GR@`+300 ms` for a `500 ms` burst must exceed GR@`+300 ms` for a `3 ms` burst.

> The `0.5 · τ_R` charge ratio was only exercised at `τ_R = 100 ms`. The implementation plan should treat `τ_charge` as the single tunable if the short/long gap needs widening; the unit test above is the acceptance criterion.

### 3.2 Basic macro makeup anchor check (`-16.71 dBFS`)

With the canonical §7.2 Basic macro formula (`T_down = -16.0 - 0.06·yt`, `R_down = 2 + 2(yt/100) + 4(yt/100)²`, `W = 6.0`) at `yt = 45 %`, `tv = 0`, `wb = 0`: `T_down = -18.70 dBFS`, `R_down = 3.71`, `GR(-18) = 0.833 dB`, `makeup = 0.75·0.833 + 1.5 = 2.125 dB`, landing `-18 dBFS` speech at **`-16.71 dBFS`** (within `0.21 dB` of the quoted `-16.5 dBFS` anchor). *(An earlier prototype run accidentally substituted `-20 - 0.06·yt` and got `-17.36 dBFS`; the implementation uses the canonical `-16.0 - 0.06·yt` formula and asserts `-16.71 ± 0.2 dBFS`.)*

### 3.3 Reuse, don't duplicate

- RMS detector, dB conversion: `DspUnitConverter.power_to_db_into` (floor `-120`), no new `log10` outside `dsp_math`.
- Sidechain HPF: `BiquadDesigner.butter_sos(FilterKind.HIGHPASS, 2, wn)` + `BiquadSosCascade` (as the gate does).
- RMS smoothing: single-pole `scipy.signal.lfilter` with persistent `zi` (no per-sample Python loop).
- Makeup/total gain to linear: `DspUnitConverter.db_to_linear_into`; LUFS telemetry: `KWeightingLoudnessMeter`.
- Only the branching ballistics recursion needs a per-sample loop (`20.1 µs` / block measured).

---

## 4. Verification Targets Derived From This Addendum

1. Soft knee: value and slope continuity at `T ± W/2`; `W = 0` hard knee; `R = 1` is exact bypass (`GR = 0`).
2. Static monotonicity across `-70..+6 dBFS` for all `6` presets in Basic mode, whisper at `-36 dBFS` stays `7–19 dB` below speech at `-18 dBFS` (`9.0 dB` for `uniform` to `17.8 dB` for `gentle`), silence at `-60 dBFS` receives makeup only.
3. THD of a `150 Hz`, `-30 dBFS` tone under `uniform` stays below `-50 dB` (prototype: `-58.3 dB`).
4. PDR program dependence: GR@`+300 ms` (`500 ms` burst) `>` GR@`+300 ms` (`3 ms` burst).
5. Basic macro `balanced` @ `yt=45` settles speech at `-16.71 ± 0.2 dBFS`.

---

## 5. Addendum (M12 review finding #9): Reset and Detector State Across Toggles

> Added after code review. Scope: `CompressorNode.reset()` and the `28 ms` upward RMS detector in `CompressorLevelDetector`.

### 5.1 Sources

- `[CL-1]` Giannoulis, Massberg & Reiss (2012), JAES 60(6):399-408, AES E-Library [elib=16354](https://www.aes.org/e-lib/browse.cfm?elib=16354) *(the DOI `10.17743/jaes.2012.0001` previously listed here does not resolve (404 via doi.org handle API, 2026-12-09); no DOI registered for this paper was found)* ([AES E-Library](https://www.aes.org/e-lib/browse.cfm?elib=16354)): the level detector and the gain-smoothing ballistics are recursive filters with memory. The paper does not prescribe reset or toggle behaviour, so the rule below is our engineering decision, not a quote from it.
- Zölzer, *DAFX* (2nd ed., 2011), ch. 4 "Dynamic range control", and Reiss & McPherson, *Audio Effects: Theory, Implementation and Application* (CRC, 2014), ch. 6 "Dynamic range compression": the envelope follower is an IIR filter whose state is its signal history. A disabled gain stage does not stop the detector from being a function of the input signal. (Textbook context; not re-quoted here.)
- Practice (informal, secondary): the open-source Rust `dhvani` compressor (docs.rs) stores bypass as a flag only, and `reset()` returns the envelope to its floor (`-120 dB`) with zero gain reduction. Hosts differ on whether a bypassed plugin keeps receiving audio (JUCE forum, "Current state of bypass management"), so a plugin cannot assume the detector was fed while bypassed.

### 5.2 Measurements (48 kHz, 128-sample blocks, 150 Hz tone, Basic mode, `whisperBoost = 12`)

Sub-issue (a), stale meters: after `-6 dBFS` audio then `reset()`, base execution time (`145300 ns`) and every compressor custom metric (`input_dbfs -8.25`, `output_dbfs -12.79`, `momentary_lufs -14.74`, `gain_reduction_db -6.67`, ...) stayed at pre-reset values because `CompressorNode.reset()` never called `AudioNode.reset()` and never republished the idle meters.

Sub-issue (b), stale `_zi_up`: the detector ran only while `upward_max_db > 0`. Loud speech (`-12 dBFS`), boost disabled (`whisperBoost = 0` or Advanced mode) over `0.5-2 s` of silence, boost re-enabled with a `-40 dBFS` whisper: the detector resumed from the `-12 dBFS` energy. The `-24 dBFS` upward threshold was not crossed for about `100 ms`, so the published boost was:

| t after re-enable | stale detector | tracking detector | deficit |
|---|---|---|---|
| 25 ms | 0.00 dB | 2.89 dB | -2.89 dB |
| 50 ms | 0.00 dB | 5.25 dB | -5.25 dB |
| 100 ms | 1.31 dB | 8.42 dB | -7.11 dB |
| 200 ms | 7.75 dB | 10.99 dB | -3.24 dB |
| 500 ms | 11.90 dB | 11.98 dB | -0.08 dB |

The error is an **under-boost** (delayed onset, bounded, about `0.3 s`), not an over-boost: a stale loud state can only make the detector read louder than the signal. It occurs once per toggle and only when the signal level changed while boost was off. It is real and audible as a late lift of the first whisper after an A/B toggle, but minor and conservative.

### 5.3 Decisions Derived

1. `CompressorNode.reset()` calls `super().reset()` first (clears execution timing and the peak/RMS level pair, as `PeakLimiterNode.reset()` does), then republishes the idle meter state: `input_dbfs = output_dbfs = momentary_lufs = -120`, `gain_reduction_db = whisper_boost_db = 0`, `makeup_db = total_gain_db =` rest makeup, both activity flags `False`.
2. The upward `28 ms` RMS detector is advanced on **every** block; only the boost gain computation is gated by `upward_max_db > 0`. The detector then always reflects the recent sidechain energy, so toggling `whisperBoost` or Basic/Advanced needs no warm-up or reset. Output is unchanged while boost is inactive (the detector output was unused then). Measured cost: about `+5 µs` per `128`-sample block while boost is inactive (about `3 %` of the node's `~170 µs`), well inside the `2.67 ms` block budget.
3. Rejected alternative: zeroing the detector while inactive. It is free but makes the first `~28 ms` after re-enable read as silence (small over-boost on loud speech); continuous tracking is exact in both directions.

### 5.4 Verification Targets

`tests/test_dsp/test_compressor.py`: `test_reset_clears_base_and_published_telemetry`, `test_clear_parameters_also_clears_published_telemetry`, `test_upward_detector_tracks_signal_while_boost_inactive_whisper_toggle`, `test_upward_detector_tracks_signal_while_boost_inactive_mode_toggle` (all four fail on the pre-fix node).
