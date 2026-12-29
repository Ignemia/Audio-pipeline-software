# DSP Research Dossier: Butterworth & Variable-Q High-Pass Filter (`hpf`)

> **Target node**: `HighPassFilterNode` (`NodeIds.HPF = "hpf"`, `src/dsp_nodes/highpass/`) + `src/dsp_math/` SOS primitives. Milestone 10 (`Task 10-001`).
> **Status**: Complete, audited (rev. 2, 2026-12-07). Rev. 1 (Gemini, `ffb7b8f`) was independently audited. The filter mathematics was confirmed. The time-varying (click) guidance, several numbers, the vocal-application sourcing and the citation metadata were corrected. Plan: [`../plans/m10_high_pass_filter_plan.md`](../plans/m10_high_pass_filter_plan.md) v2.1.
> **[AUDIT]**: numerical checks were run with scipy 1.18.1 / numpy 2.5.4 / Python 3.12. The scripts are kept in local agent research storage and are not committed. Every result this dossier relies on is encoded as a unit test in M10 (plan §6).

---

## 1. Bibliography (one ID per work, used everywhere)

### 1.1 Relied on

| # | Source | DOI / URL | Access | Role |
| :- | :--- | :--- | :- | :- |
| **[HPF-1]** | S. Butterworth, "On the Theory of Filter Amplifiers", *Experimental Wireless & the Wireless Engineer* 7:536–541, 1930 | archival (no public link recorded) | — | Historical origin |
| **[HPF-2]** | R. Bristow-Johnson, *Audio EQ Cookbook*, W3C Audio WG Note, ed. R. Toy, 2021 (`#HPF-coef`) | https://www.w3.org/TR/audio-eq-cookbook/ | Open | Core: biquad HPF + prewarp |
| **[HPF-3]** | J. O. Smith III, *Introduction to Digital Filters with Audio Applications*, W3K, 2007 (bilinear transform, Butterworth, transposed direct forms, SOS) | https://ccrma.stanford.edu/~jos/filters/ | Open | Core |
| **[HPF-4]** | SciPy reference: `signal.butter`, `zpk2sos` (section pairing/ordering), `sosfilt` | https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.zpk2sos.html | Open | Core: parity reference |
| **[HPF-5]** | U. Zölzer (ed.), *DAFX: Digital Audio Effects*, 2nd ed., Wiley, 2011 | https://doi.org/10.1002/9781119991298 | Paywalled | Core textbook |
| **[HPF-6]** | U. Zölzer, *Digital Audio Signal Processing*, 2nd ed., Wiley, 2008 | https://doi.org/10.1002/9780470680018 | Paywalled | Core textbook |
| **[HPF-7]** | V. Välimäki, J. D. Reiss, "All About Audio Equalization: Solutions and Frontiers", *Appl. Sci.* 6(5):129, 2016 | https://doi.org/10.3390/app6050129 | CC BY | Supporting review |
| **[HPF-8]** | S. H. Linkwitz, "Active Crossover Networks for Noncoincident Drivers", *JAES* 24(1):2–8, 1976 | https://www.aes.org/e-lib/browse.cfm?elib=2649 | Paywalled | Historical: origin of the LR alignment |
| **[HPF-9]** | S. Cecchi, V. Bruschi, S. Nobili, A. Terenzi, V. Välimäki, "Crossover Networks: A Review", *JAES* 71(9):526–551, 2023 | https://doi.org/10.17743/jaes.2022.0100 | Paywalled | Supporting |
| **[HPF-10]** | A. Wishnick, "Time-Varying Filters for Musical Applications", *Proc. DAFx-14*, 2014 | https://dafx.de/paper-archive/2014/dafx14_aaron_wishnick_time_varying_filters_for_.pdf | Open | Core: TV stability, listening test |
| **[HPF-11]** | J. Laroche, "On the Stability of Time-Varying Recursive Filters", *JAES* 55(6):460–471, 2007 | https://www.aes.org/e-lib/browse.cfm?elib=14168 | Paywalled | Core |
| **[HPF-12]** | V. Välimäki, T. I. Laakso, "Suppression of Transients in Variable Recursive Digital Filters with a Novel and Efficient Cancellation Method", *IEEE Trans. Signal Process.* 46(12):3408–3414, 1998 (conference version: ICASSP 1998, doi:10.1109/ICASSP.1998.679646) | https://doi.org/10.1109/78.735314 | Paywalled | Supporting |
| **[HPF-13]** | L. H. Zetterberg, Q. Zhang, "Elimination of Transients in Adaptive Filters with Application to Speech Coding", *Signal Processing* 15(4):419–428, 1988 | https://doi.org/10.1016/0165-1684(88)90060-6 | Paywalled | Supporting |
| **[HPF-14]** | A. Simper, trapezoidal-integration (TPT) SVF technical note `SvfLinearTrapOptimised2.pdf`, Cytomic, 2013 (rev. 2016; exact title not re-verified) | https://cytomic.com/files/dsp/SvfLinearTrapOptimised2.pdf | Free (not peer-reviewed) | Core: Rust target |
| **[HPF-15]** | V. Zavalishin, *The Art of VA Filter Design*, rev. 2.1.x (TPT / ZDF SVF) | rev. 2.1.2 via https://www.kvraudio.com/forum/viewtopic.php?p=4931534 (the old NI PDF link returns 404) | Free | Core: Rust target |
| **[HPF-16]** | V. Lazzarini, J. Timoney, "Improving the Chamberlin Digital State Variable Filter", *JAES* 70(6):446–456, 2022 (Crossref-verified) | https://doi.org/10.17743/jaes.2022.0001 · arXiv:2111.05592 | arXiv open | Supporting (LTI SVF only) |
| **[HPF-17]** | JUCE `dsp::StateVariableTPTFilter` documentation | https://docs.juce.com/master/classdsp_1_1StateVariableTPTFilter.html | Open | Industry precedent |
| **[HPF-18]** | N. Redmon, "Cascading filters", EarLevel Engineering, 2016 | https://www.earlevel.com/main/2016/09/29/cascading-filters/ | Open | Practitioner: Butterworth stage Qs |
| **[HPF-19]** | WebRTC Audio Processing Module: capture high-pass filter (90 Hz) placed before AEC3 (commits `a806731`, `bcce453`, `09226fc`) | https://webrtc.googlesource.com/src/+/a806731feaeed38dff0ef738f70efb8a9441aa38 | Open | Production precedent |
| **[HPF-20]** | R. J. Baken, *Clinical Measurement of Speech and Voice*, 2nd ed., 2000, citing Fitch & Holbrook, *Arch. Otolaryngol.* 92:379–382, 1970 | (book) | Paywalled | Speaking F0 ranges |
| **[HPF-21]** | Normative speaking-F0 data, n = 2,472 adults (authors and year not recorded) | https://pubmed.ncbi.nlm.nih.gov/27370073 | Abstract | Supporting F0 |
| **[HPF-22]** | Habitual speaking F0, 154 adults (authors and year not recorded) | https://pmc.ncbi.nlm.nih.gov/articles/PMC8478519 | Open | Supporting F0 |
| **[HPF-23]** | Neumann, *U 87 Ai Operating Manual* (low-cut use against proximity, structure-borne, wind and pop noise) | https://www.neumann.com/globalassets/digizuite/16474-en-opin0134_u87ai_06-10.pdf | Open | Supporting |
| **[HPF-24]** | Knowles, *AN-21: Microphone Wind Noise*, Rev. B, 2018 | https://www.knowles.com/docs/default-source/default-document-library/an-21-microphone-wind-noise.pdf | Open | Supporting: wind is LF-dominated |
| **[HPF-25]** | S. Inglis, "Proximity Effect", *Sound On Sound*, Nov. 2021 | https://www.soundonsound.com/techniques/proximity-effect | Open | Supporting (specialist press) |
| **[HPF-26]** | DPA Mic University, "Source-dependent proximity effect in microphones" | https://www.dpamicrophones.com/mic-university/source-dependent-proximity-effect-in-microphones | Open | Supporting |
| **[HPF-27]** | S. Shiota et al., "Voice Liveness Detection Algorithms Based on Pop Noise Caused by Human Breath", *Interspeech* 2015, pp. 239–243 | https://doi.org/10.21437/interspeech.2015-92 | Open | Supporting: pop duration |
| **[HPF-28]** | M. Abkarian et al., "Speech can produce jet-like transport relevant to asymptomatic spreading of virus", *PNAS* 117(41), 2020 | https://doi.org/10.1073/pnas.2012156117 | arXiv open | Context: plosive airflow only |
| **[HPF-29]** | D. Mirabilii, E. A. P. Habets, "Simulating Multi-Channel Wind Noise Based on the Corcos Model", *IWAENC* 2018 | https://doi.org/10.1109/IWAENC.2018.8521302 | arXiv open | Context: fan-generated wind |
| **[HPF-30]** | H. J. Butterweck et al., "Finite Wordlength Effects in Digital Filters: A Review", EUT Report 88-E-205, 1988 | https://research.tue.nl/files/4420316/9109523.pdf | Green OA (bot-blocked) | Background |

### 1.2 Reviewed, not relied on

| Source | Reason |
| :--- | :--- |
| Okoniewski & Piskorowski, *Appl. Sci.* 15(12):6512, 2025 | Deliberately time-varying coefficients to shorten step-response settling; not audio parameter changes. Rev. 1 misattributed the DF2T spike claim to it |
| Yu et al., DAFx-24 (arXiv:2404.07970) | Differentiable training of all-pole filters |
| Cardarilli et al., Asilomar 2023 (doi:10.1109/ieeeconf59524.2023.10476741) | Precision claims superseded by [AUDIT] measurements |
| Liski & Välimäki, WASPAA 2019 | Graphic-EQ design; relevant to M14 only |
| Kim et al., *PNAS* 2022; Derrick et al., *JASA* 2009 | Skin-sensor plosive study; microphone claim unverifiable (paywalled) |
| **Dropped**: Rybakov & Shermatov 2026 (continuous-time modelling method); Colonel et al. 2022 and Pepe et al. 2022 (ML filter design); Shiota et al. 2016 (no spectral data); Tammen et al. 2022 (no HPF-relevant numbers); the Shure/DPA/FabFilter landing-page bundle (numbers not traceable) | Tangential or unverifiable |

---

## 2. Vocal Application (what the HPF is for, and what it is not)

1. **Speaking F0**: male about 90–155 Hz and female about 165–255 Hz modal ranges [HPF-20]. Some individual male means sit as low as about 78 Hz [HPF-22], and older men average about 112 Hz [HPF-21]. The 85 Hz / 18 dB/oct default cuts 80 Hz by 3.9 dB and 100 Hz by 1.4 dB, so it touches only the lowest voices. Bass singing reaches C2 ≈ 65 Hz, where the default is −7.8 dB. `far` (65 Hz / 12 dB/oct, −3.0 dB at 65 Hz) is the singing-safe setting.
2. **Plosive pops**: close-mic breath pops last about 20–100 ms with strong very-low-frequency energy [HPF-27]. That paper's "0–40 Hz" figure is its detector band, chosen below F0, not a measured spectral peak. Pop energy also extends into the speech band, so **an HPF is necessary but not sufficient**: pop screens or windscreens (20–30 dB) remain the primary fix, and a de-plosive stage is out of M10 scope. Speech airflow is about 1–5 m/s, with a measured "P" peak of 1.2–1.5 m/s [HPF-28].
3. **Wind and handling**: wind noise is low-frequency dominated and trades directly against low-frequency roll-off [HPF-24]. The Corcos work used fan-generated wind; its "99.5 % below 1 kHz" figure is second-hand [HPF-29].
4. **Proximity effect is not an HPF job**: for a cardioid, G(f, r) = 10·log₁₀(1 + (c/(2ωr))²) with corner c/(4πr) [HPF-25, HPF-26]. That is 546 Hz at 5 cm and 273 Hz at 10 cm. It gives +14.9 dB at 100 Hz and +9.3 dB at 200 Hz at 5 cm; a figure-8 at 5 cm exceeds 20 dB [HPF-25]. This +6 dB/oct shelf reaches several hundred Hz, while an 85 Hz / 18 dB/oct HPF removes only 1.4 dB at 100 Hz. The HPF removes the sub-F0 energy that proximity also amplifies [HPF-23]; correcting the boom itself is an `eq` low-shelf task (M14).
5. **Chain placement**: a *user-variable* HPF sits after `aec` so that sweeping it does not perturb the echo path the AEC has converged on. This is a choice, not a requirement: WebRTC runs a *fixed* 90 Hz HPF before AEC3 [HPF-19]. Simply Voice already applies a fixed 5 Hz DC blocker in `MicInputNode` ahead of `aec`. Placing it before `comp` removes low-frequency headroom load from the audio path; the compressor (100 Hz) and gate (250 Hz) also have detection-only sidechain HPFs.

---

## 3. Filter Design (confirmed by [AUDIT])

1. **Butterworth sections** [HPF-1, HPF-3, HPF-4, HPF-18]: stage Q values come from the analog poles, Q = 1/(2 sin((2m−1)π/2N)), paired as follows.

   | Slope | N | Sections (low-Q first, dominant last; scipy `zpk2sos` order) | at f_c/2 |
   | :- | :-: | :--- | :-: |
   | 6 dB/oct | 1 | identity + 1st-order bilinear | −6.99 dB |
   | 12 dB/oct | 2 | identity + biquad Q 0.70710678 | −12.30 dB |
   | 18 dB/oct | 3 | 1st-order + biquad Q 1.0 | −18.13 dB |
   | 24 dB/oct | 4 | biquad Q 0.54119610 + biquad Q 1.30656296 | −24.10 dB |

   - Every order is −3.0103 dB at f_c.
   - The closed-form cascade matches `scipy.signal.butter` to ≤ 1.7e-7 dB over 1 Hz–24 kHz (N = 3–4), and to ≤ 8e-12 dB for N ≤ 2.
   - Two cascaded Q 0.7071 biquads form an LR4 alignment [HPF-8, HPF-9], which is −6.02 dB at f_c, so it is not used.
2. **Coefficients** [HPF-2]:
   - 1st order: K = tan(πf_c/f_s), giving [1/(1+K), −1/(1+K), 0, 1, (K−1)/(1+K), 0].
   - RBJ biquad: ω₀ = 2πf_c/f_s, α = sin ω₀/(2Q), giving b = [(1+cos ω₀)/2, −(1+cos ω₀), (1+cos ω₀)/2]/(1+α) and a = [1, −2cos ω₀/(1+α), (1−α)/(1+α)].
   - Below 300 Hz the prewarp correction is at most 0.013 %.
3. **Dominant-stage Q law** (project design decision; the cookbook defines Q only for a single biquad): with Q_eff ∈ [0.5, 2.0], scale only the highest-Q stage by ρ = Q_eff·√2.
   - **Invariant**: |H(f_c)| = Q_eff for every N ≥ 2 (−6.02 / −3.01 / 0 / +3.52 / +6.02 dB at Q = 0.5 / 0.707 / 1 / 1.5 / 2).
   - The peak at Q = 2 is +6.30 / +6.33 / +6.34 dB for N = 2 / 3 / 4.
   - Scaling both 4th-order stages instead would give +15.33 dB at 87.8 Hz.
   - At N = 1, Q has no effect. The worst-case stage Q is 3.70 (N = 4, Q = 2).
4. **Precision at 20 Hz / 48 kHz**:
   - 1 − cos ω₀ = 3.43e-6, only about 57 float32 ulps, so float32 loses about 18 bits; float32 cos alone is off by 0.86 %.
   - Pole distance 1 − |p| is 1.85e-3 for a neutral biquad, 2.42e-3 / 1.00e-3 for the neutral N = 4 stages, and 3.54e-4 for the Q 3.70 stage.
   - Magnitude drift from casting float64-designed coefficients to float32 is 0.016 dB at 20 Hz and 0.079 dB at 10 Hz.
   - Runtime error in float32 is about −80 dBFS for DF1/DF2T, against −113 dBFS for a TPT-SVF [HPF-14].
   - The DC zero survives float32 rounding exactly.
   - **Decision**: float64 coefficients and state in the POC. For Rust, f64 biquads or an f32 TPT-SVF; never f32 DF1/DF2T biquads below about 50 Hz.
   - TDF-II places zeros before poles [HPF-3]. Rev. 1 called it "optimal"; that claim is withdrawn.

---

## 4. Time-Varying Behaviour (rewritten; rev. 1 conclusions withdrawn)

| Issue | Finding ([AUDIT] unless cited) | Guard |
| :--- | :--- | :--- |
| Abrupt downward cutoff jump (300 → 20 Hz) on LF-energised input | Peak depends on switch phase. For a 2nd-order DF2T: worst case 2.75 (+8.8 dBFS) at Q 0.707 and 5.37 (+14.6 dBFS) at Q 2; median 1.57 / 3.47. DF1 is no better. A TPT-SVF cuts the overshoot 2–4× [HPF-10, HPF-14]. No instability for 20–300 Hz modulation in any structure | Smoothed parameters plus a fast coefficient update rate (below) |
| Residual peak during smoothed sweeps at Q = 2 | Mostly the requested resonance passing over LF content (frozen-time bound 1.65 near 38 Hz), not a state artefact | None needed |
| Clicks while a parameter moves | Update rate matters more than structure. Peak click level: abrupt −32 dBFS; per 512-sample block −33; per 64 samples −47; per 32 −51; per 16 −59; per sample −66 to −80. Wishnick found audibility tracks sideband energy (r = −0.59), not transient size [HPF-10]; JUCE's TPT filter still recommends smoothing [HPF-17] | Recompute coefficients every ≤ 32 samples while ramping (τ = 10 ms, log2 cutoff); one `sosfilt` per block when static |
| Slope change (section count / structure change) | `BiquadSosCascade.m_set_sos()` (project code, not scipy) zeroes state when the section count changes, giving about −12 to −14 dBFS clicks, and it allocates (`np.zeros`, `copy()`). **Identity-row padding is not a fix**: reusing rows across slopes gave peaks of 18–24× | 20 ms equal-gain crossfade from the warm outgoing cascade to a cold incoming one (≈ −60 dBFS; 5 ms gives ≈ −48 dBFS), with a pending-slope latch. Keep the `(2, 6)` shape only to avoid allocation |
| Rust target | A TPT-SVF stays stable under arbitrary modulation [HPF-10, HPF-11, HPF-15] | Per-sample smoothed TPT1 + SVF + SVF chain; slope morph by ramping the stage mix |
| Classic transient-cancellation literature | State-update and transient-cancellation methods [HPF-12, HPF-13]; Wishnick's listening test rated the "perfect switch" ideal poorly [HPF-10] | Not adopted; smoothing plus fast update is sufficient |

Unverified and therefore not relied on: rev. 1's "+1 to +3.5 dB crest-factor expansion" from HPF phase rotation. The limiter downstream covers any peak change regardless.

---

## 5. Presets (values unchanged; response computed by [AUDIT], Butterworth Q)

| Preset | f_c / slope | @100 Hz | @80 Hz | @40 Hz | @20 Hz | Group delay @ f_c | Use |
| :--- | :-: | :-: | :-: | :-: | :-: | :-: | :--- |
| `close` (default) | 85 / 18 | −1.4 | −3.9 | −19.7 | −37.7 | 4.68 ms | Close mic: rumble, thumps, sub-F0 pop energy |
| `far` / Gentle | 65 / 12 | −0.7 | −1.6 | −9.0 | −20.5 | 3.46 ms | Desk distance; singing-safe |
| `heavy_desk` / Heavy | 110 / 24 | −5.0 | −11.4 | −35.2 | −59.2 | 5.35 ms | Structural / HVAC rumble; **cuts low male F0** |
| overarching `broadcast_pro` | 75 / 12 | −1.2 | −2.5 | −11.3 | −23.0 | 3.00 ms | Gentle studio roll-off (rev. 1's "SM7B emulation" claim is unverified) |
| overarching `close_noisy` | 90 / 18 | −1.9 | −4.8 | −21.2 | −39.2 | 4.42 ms | Close mic near fans / keyboard |
| overarching `close_construction` | 100 / 24 | −3.0 | −8.4 | −31.8 | −55.9 | 5.88 ms | Heavy exterior rumble; **cuts low male F0** |

The 0.5–2.0 Q range and the 20–300 Hz cutoff range are project choices, not sourced norms.

---

## 6. Mapping to Simply Voice Classes

See plan v2.1 §2–§3:
- `dsp_math`:
  - new `HighPassSosDesigner` and `ParametricCrossfader`;
  - in-place `BiquadSosCascade.m_set_sos`;
  - `ParameterSmoother.m_advance`.
- `dsp_nodes/highpass`:
  - `HpfParameterConfig`;
  - `SmoothedHighPassCascade` (`dsp_math`, ≤ 32-sample ramp);
  - `HighPassSlopeCrossfader` (`dsp_math`, 20 ms crossfade + latch);
  - `HighPassFilterNode`;
  - constants, keys, presets and enums.
