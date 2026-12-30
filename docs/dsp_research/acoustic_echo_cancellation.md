# DSP Research Dossier: Acoustic Echo Cancellation (AEC), Room Dereverberation & Howling Control

> **Target Simply Voice Node**: `EchoCancellationNode` (`aec`, `src/dsp_nodes/aec/echo_cancellation_node/echo_cancellation_node.py` + `src/audio/loopback_reference_service/loopback_reference_service.py`) — Milestones 09 & 11.1  
> **Status**: Complete · Imperative Reference for Implementation, Topology & Presets

---

## 1. Verified Bibliography (Academic Papers, Standards & Reference Architectures)

| # | Authors / Authority | Title & Venue | Verified DOI / Canonical URL |
| :- | :--- | :--- | :--- |
| **[AEC-1]** | J.-S. Soo, K. K. Pang (1990) | *Multidelay Block Frequency Domain Adaptive Filter* (MDF / PBFDAF), **IEEE Trans. Acoustics, Speech, and Signal Processing**, vol. 38, no. 2, pp. 373–376 | [doi.org/10.1109/29.103078](https://doi.org/10.1109/29.103078) |
| **[AEC-2]** | K. Ochiai, T. Araseki, T. Ogihara (1977) | *Echo Canceler with Two Echo Path Models* (Dual Foreground/Shadow Architecture), **IEEE Trans. Communications**, vol. 25, no. 6, pp. 589–595 | [doi.org/10.1109/TCOM.1977.1093869](https://doi.org/10.1109/TCOM.1977.1093869) |
| **[AEC-3]** | J.-M. Valin (2007) | *On Adjusting the Learning Rate in Frequency Domain Echo Cancellation With Double-Talk* (SpeexDSP MDF), **IEEE Trans. Audio, Speech, and Language Processing**, vol. 15, no. 3, pp. 1030–1034 | [doi.org/10.1109/TASL.2006.885935](https://doi.org/10.1109/TASL.2006.885935) |
| **[AEC-4]** | C. H. Knapp, G. C. Carter (1976) | *The Generalized Correlation Method for Estimation of Time Delay* (GCC-PHAT), **IEEE Trans. ASSP**, vol. 24, no. 4, pp. 320–327 | [doi.org/10.1109/TASSP.1976.1162830](https://doi.org/10.1109/TASSP.1976.1162830) |
| **[AEC-5]** | J. Benesty, D. R. Morgan, J. H. Cho (2000) | *A New Class of Doubletalk Detectors Based on Cross-Correlation*, **IEEE Trans. Speech and Audio Processing**, vol. 8, no. 2, pp. 168–172 | [doi.org/10.1109/89.824701](https://doi.org/10.1109/89.824701) |
| **[AEC-6]** | K. Lebart, J.-M. Boucher, P. N. Denbigh (2001) | *A New Method Based on Spectral Subtraction for Speech Dereverberation*, **Acta Acustica united with Acustica**, vol. 87, no. 3, pp. 359–366 | Polack Statistical Late-Reverb Model · no public link recorded |
| **[AEC-7]** | E. A. P. Habets, S. Gannot, I. Cohen (2009) | *Late Reverberant Spectral Variance Estimation Based on a Statistical Model*, **IEEE Signal Processing Letters**, vol. 16, no. 9, pp. 770–773 | [doi.org/10.1109/LSP.2009.2024791](https://doi.org/10.1109/LSP.2009.2024791) |
| **[AEC-8]** | T. Nakatani, T. Yoshioka, K. Kinoshita, M. Miyoshi, B.-H. Juang (2010) | *Speech Dereverberation Based on Variance-Normalized Delayed Linear Prediction* (WPE), **IEEE Trans. ASLP**, vol. 18, no. 7, pp. 1717–1731 | [doi.org/10.1109/TASL.2010.2052251](https://doi.org/10.1109/TASL.2010.2052251) |
| **[AEC-9]** | T. van Waterschoot, M. Moonen (2011) | *Fifty Years of Acoustic Feedback Control: State of the Art and Future Challenges*, **Proceedings of the IEEE**, vol. 99, no. 2, pp. 288–327 | [doi.org/10.1109/JPROC.2010.2090998](https://doi.org/10.1109/JPROC.2010.2090998) |
| **[AEC-10]** | Google WebRTC APM | *WebRTC AEC3 Reference Implementation (`EchoCanceller3Config`, `echo_canceller3_config.h`, `residual_echo_estimator.cc`)* | [webrtc.googlesource.com/src/.../aec3/](https://webrtc.googlesource.com/src/+/refs/heads/main/modules/audio_processing/aec3/) |
| **[AEC-11]** | ITU-T Recommendations | *ITU-T Rec. P.340* (Hands-Free Acoustic Echo Control) & *ITU-T Rec. G.168* (Digital Network Echo Cancellers — ERLE, convergence, double-talk test criteria) | [itu.int/rec/T-REC-P.340](https://www.itu.int/rec/T-REC-P.340) · [itu.int/rec/T-REC-G.168](https://www.itu.int/rec/T-REC-G.168) |
| **[AEC-12]** | M. R. Schroeder (1964) | *Improvement of Acoustic-Feedback Stability by Frequency Shifting*, **Journal of the Acoustical Society of America (JASA)**, vol. 36, no. 9, pp. 1718–1724 | [doi.org/10.1121/1.1919270](https://doi.org/10.1121/1.1919270) |
| **[AEC-13]** | A. Spriet, I. Proudler, M. Moonen, J. Wouters (2005 / 2010) | *Adaptive Feedback Cancellation in Hearing Aids with Linear Prediction of the Desired Signal* (**IEEE Trans. Signal Processing**, vol. 53, no. 10, pp. 3749–3763) & *Feedback Control in Hearing Aids* (**JASA**, vol. 128, no. 3, 2010) | [doi.org/10.1109/TSP.2005.855108](https://doi.org/10.1109/TSP.2005.855108) · [doi.org/10.1121/1.3458850](https://doi.org/10.1121/1.3458850) |
| **[AEC-14]** | G. Rombouts, T. van Waterschoot, K. Struyve, M. Moonen (2007 / 2009) | *Acoustic Feedback Suppression for Long Acoustic Paths Using a Nonstationary Source Model* (PEM-AFROW, **JAES**, vol. 55, no. 11, pp. 955–966) & T. van Waterschoot, M. Moonen, **Signal Processing**, vol. 89, no. 11, pp. 2185–2201 | [doi.org/10.1016/j.sigpro.2009.04.036](https://doi.org/10.1016/j.sigpro.2009.04.036) (second paper; no public link recorded for the first) |
| **[AEC-15]** | Google WebRTC APM & Xiph SpeexDSP | *AudioProcessingImpl* (`HPF -> AEC3 -> NS/AGC`) & *SpeexDSP* (`speex_echo_cancellation` prior to `speex_preprocess_run`) Canonical LTI Pipeline Ordering Specifications | [webrtc.googlesource.com/src/.../audio_processing/](https://webrtc.googlesource.com/src/+/refs/heads/main/modules/audio_processing/) · [gitlab.xiph.org/xiph/speexdsp](https://gitlab.xiph.org/xiph/speexdsp) |

---

## 2. Mathematical & Algorithmic Foundations

### 2.1 Partitioned-Block FDAF (MDF) & Dual-Filter Shadow/Main Architecture — **[AEC-1, AEC-2, AEC-3, AEC-10]**
- **Low-Latency Partitioning**: Soo & Pang **[AEC-1]** partition a long room impulse response ($32\text{–}256\text{ ms}$) into $P$ short blocks of $M = 128$ samples (`2.67 ms` @ `48 kHz`) using `256`-pt 50% overlap-save FFTs, keeping algorithmic delay low while achieving $O(N \log N)$ complexity.
- **Dual-Filter Safety**: Ochiai et al. **[AEC-2]** and WebRTC AEC3 **[AEC-10]** run an aggressive **shadow (background)** filter alongside a guarded **foreground (main)** filter. Shadow weights are promoted only when shadow error consistently outperforms foreground error and raw mic energy; if double-talk or acoustic shock corrupts the shadow filter, it resets to foreground weights without ever injecting divergence into the output.
- **No Steps Between Blocks**: A promoted, shrunk or rescaled filter changes the echo estimate from one block to the next. SpeexDSP **[AEC-15]** blends the old and the new estimate over the block (`mdf.c`: "Apply a smooth transition so as to not introduce blocking artifacts"). `PbfdafEchoCanceller` does so in every hop, for the filter and for the scale of the projection guard.
- **Start With a Learned Path** (derived and measured here, 2026-12-29): after a bypass the filter knows the room but its speaker history is empty. A hard start of the speaker sound gives every reflection its own edge in the estimate (clicks up to -40 dBFS above 1 kHz on a 40 + 150 Hz sound). Waiting for the whole filter avoids them, but the echo is heard for about 150 ms. Instead the speaker sound fades in over 6 ms before it enters the history (`REFERENCE_FADE_MS`), so the estimate, a weighted sum of delayed copies of it, has no edge at any delay. A silent microphone holds no echo of older sound, so nothing fades then. In six simulated rooms with blocks of 128 to 2048 samples the clicks stay at or below -63 dBFS and the echo falls about as fast as after the hard start.
- **Leakage & ERLE Health Metric**: WebRTC `EchoCanceller3Config` uses small weight leakage (`leakage_converged ≈ 5e-5` to `1e-4`) to prevent drift and tracks Echo Return Loss Enhancement:
  $$\text{ERLE} = 10 \log_{10}\!\left(\frac{E[y_{\text{mic}}^2]}{E[e_{\text{res}}^2]}\right) \in [0, 45]\text{ dB}$$
  **Crucial Scope Boundary**: When no speaker audio is playing (`ref_active == False`), linear AEC has zero reference correlation and **must** output `ERLE = 0.0 dB` (`IDLE_NO_REF`). Uncorrelated room noise reduction belongs to Noise Gate (M11) and AI Denoise (M16).

### 2.2 Non-Linear Residual Echo Suppression (RES) & Suppression Floor — **[AEC-3, AEC-10, AEC-11]**
- Linear filters achieve `20–40 dB` ERLE on linear paths, but loudspeaker harmonic distortion, clipping, and late room tails require a Wiener spectral post-filter (`RES`).
- **Suppression Floor (`gainFloorDb`)**: WebRTC AEC3 **[AEC-10]** enforces a non-zero suppression floor (`-18` to `-24 dB`) rather than zeroing bins to `-inf dB`, preventing "musical noise" and unnatural "walkie-talkie" dropouts during double-talk.

### 2.3 Late Reverberant Spectral Variance (LRSV) With MCRA Stationary Noise Separation — **[AEC-6, AEC-7, NG-5]**
- **Observed Signal Model (Habets, Gannot & Cohen 2009, [AEC-7])**:
  $$S_y(m, k) = S_x(m, k) + S_{\text{late}}(m, k) + S_v(m, k)$$
  where $S_v(m, k)$ is the **stationary background noise PSD** estimated via Cohen & Berdugo (2002) **MCRA** (*Minima Controlled Recursive Averaging*, **[NG-5]**).
- **Verified MCRA & Excess Extraction Parameters (`StationaryPsdTracker`)**:
  - Sub-window minimum tracking across `MCRA_SUBWIN_HOPS = 100` (`267 ms` @ 128-spl hop / 48 kHz), speech-presence threshold `MCRA_DELTA = 5.0`, probability smoother `MCRA_ALPHA_P = 0.20`, conditional noise smoothing floor `MCRA_ALPHA_D = 0.85` ($\alpha_d(k) = \alpha_d + (1 - \alpha_d) p(k)$).
  - Stationary subtraction margin `MCRA_EXCESS_GAMMA = 3.0`:
    $$P_{\text{exc}}(m, k) = \max\!\left(0, \; S_y(m, k) - 3.0 \, \hat{S}_v(m, k)\right)$$
- **Why Stationary Noise Subtraction Is Imperative**: Under Polack's statistical room model (Lebart et al. 2001 **[AEC-6]**), omitting $\hat{S}_v(m, k)$ causes steady room noise ($S_y \approx S_v$) to be misclassified as infinite reverberation, producing a static `-3.76 dB` broadband gain drop and false `dereverb_reduction_db` telemetry (exactly as observed in `rec_20261201_152202_737_output`). With MCRA + $\gamma = 3.0$, empirical RMS delta on `rec_20261201_152202_737_output_raw.wav` drops from `-3.76 dB` to **`-0.27 dB`**, while 550 ms synthetic reverberation tail suppression remains **`+7.76 dB`**.

- **The dereverberation that the app runs (`LateReverbSuppressor`).** Per bin $k$ and hop $m$ of 128 samples. $S_y$ is the smoothed power of the sound that enters the post filter (after the linear canceller), $P_{\text{exc}}$ its excess over the noise above, $D$ is `earlyReflectMs` in hops (rounded, 1 to 31) and $s$ is `dereverbStrength` / 100:
  $$S_{\text{late}}(m, k) = a \, S_{\text{late}}(m-1, k) + (1 - a) \cdot 0.65 \cdot P_{\text{exc}}(m - D, k), \qquad a = e^{-2 \cdot 6.908 \, T_{\text{hop}} / \text{RT60}}$$
  $$G_{\text{rev}}(m, k) = \operatorname{clamp}\!\left(\frac{1}{1 + s \, S_{\text{late}}(m, k) / S_y(m, k)}, \; \max(G_{\text{floor}}, \, 1 - 0.75 \, s), \; 1\right)$$
  $G_{\text{floor}}$ is `gainFloorDb` as a factor. $G_{\text{rev}}$ is then multiplied with the echo and howl gains. The constants 0.65 (`DEREVERB_OVER_SUB`) and 0.75 (`DEREVERB_FLOOR_SPAN`) are **project choices**. The idea of a statistical late tail is that of **[AEC-6, AEC-7]**; neither has a stored copy, and the formula was not checked against them (review round 7). With this $a$ the estimated tail falls by 60 dB in power within one `roomRt60Ms`, the usual definition of RT60 ($6.908 = \ln 1000$ is the fall of an amplitude, the factor 2 makes it one of a power). Until 2026-12-29 the factor was missing and the tail fell by only 30 dB.

### 2.4 Narrowband Howling Detection & Suppression (`KD-001`) — **[AEC-9]**
- van Waterschoot & Moonen (2011) **[AEC-9]** show that unstable closed-loop acoustic feedback exhibits simultaneously high **PNPR**, **PAPR**, and sustained persistence (**IPMP**) unlike brief transients or vibrato speech harmonics.
- **Verified `ClosedLoopHowlSuppressor` Rules**:
  1. **PNPR** (*Peak-to-Neighboring Power Ratio*): bin power divided by outer 8-bin mean (`k-5..k+5` excluding inner `k-1..k+1`) exceeds `HOWL_PNPR_LINEAR = 16.0` (`+12 dB`).
  2. **PAPR** (*Peak-to-Average Power Ratio*): bin power divided by frame mean power exceeds `HOWL_PAPR_LINEAR = 16.0` (`+12 dB`).
  3. **IPMP** (*Interframe Peak Magnitude Persistence*): sustained over STFT hops with `psd_raw[k] > HOWL_MIN_BIN_POWER` (`1e-6`): a bin's streak count goes up by 1 on a hop that passes and down by 1 on a miss (never below 0), and the bin counts from `HOWL_STREAK_HOPS = 6` on (`16.0 ms` at the earliest). The count stops `HOWL_STREAK_MARGIN_HOPS = 8` above that limit, at 14, and the count of the emergency path at 26 (limit 18), so a notch opens on the ninth hop in a row without its peak (`24.0 ms`). The margin is twice the number of overlapping spectra: a click spoils four in a row, and a peak that flickers needs some reserve. It is a **project choice**, and the smallest value tried (4, 6, 8 and more) that leaves the golden vectors byte-identical. Until 2026-12-30 there was no cap, and a tone of 10 s kept its notch armed for 10 s more. The cap also means that a howl too weak for the emergency path is released a few hops after double talk starts, instead of staying cut for as long as it had lasted. That is wanted: the normal path must not cut speech.
  4. **Speech-Safe DTD Gate**: Evaluated **strictly when `has_ref and not dtd_active`** so stationary acoustic feedback howl (`KD-001`) is notched smoothly toward `gainFloorDb` (`max(gain_floor, 1 / sqrt(pnpr))`) without ever notching voiced speech formants.

### 2.5 Continuous Per-Bin Error-Normalized Learning Rate vs. Binary Geigel DTD (`KD-002`) — **[AEC-3, AEC-10, AEC-13, AEC-14]**
- **Audit of Commits `2aa4654` & `51448a7` (`KD-002`)**:
  - Commit `2aa4654` moved `DoubleTalkDetector.evaluate()` inside `PbfdafEchoCanceller._process_128_frame()` using sample-exact `echo_fg` and introduced adaptive `_path_gain_est` tracking (`DTD_COLD_START_GAIN_CAP = 16.0`, `DTD_MAX_PATH_GAIN = 25.0`), fixing the 128-sample coherence lag and 100% cold-start freeze (`150` passing tests).
  - However, live open-speaker vocal self-monitoring (`KD-002`, `51448a7`) still exhibited vocal feedback looping and divergence resets (`4–10` `div_rst`, `-5.0 dB` to `+0.2 dB` speech SNR over an `85 ms` closed loop) for two algorithmic reasons:
    1. **Binary Geigel Deadlock on Continuous Double-Talk**: During continuous speech over a delayed `85 ms` monitor loop, pure echo-only windows are scarce, leaving `_path_gain_est` stuck at `1.00`. Once `has_learned_echo` flips `True`, `effective_geigel_cap` collapses to `1.70`, causing binary `alpha_dtd = 0.0` to freeze `_w_shadow` across **all 129 frequency bins simultaneously** (`45–100%` freeze duty cycle).
    2. **Un-Normalized Near-End Speech Energy in Shadow NLMS**: Standard PBFDAF normalizes only by reference power `S_xx[k]`, omitting near-end speech error power `S_ee[k]` from the denominator. When double-talk escapes the binary DTD, weights over-step and trigger divergence resets.
- **The learning step that the app runs (`ShadowWeightAdapter`).** It is the project's own step, named after the idea of Valin (2007) **[AEC-3]**: learn less where the error holds more than echo. **[AEC-3]** has no stored copy, so this form was not checked against it (review round 7), and every constant below is a **project choice**. $E$ is the error spectrum of the shadow filter, $Y_{\text{bg}}$ its echo estimate, $X_p$ the reference spectrum of partition $p$ of $P$:
  $$S_{ee}[k] = 0.70 \, S_{ee}[k] + 0.30 \, |E[k]|^2, \qquad S_{yy}[k] = 0.70 \, S_{yy}[k] + 0.30 \, |Y_{\text{bg}}[k]|^2$$
  $$X[k] = \sum_p |X_p[k]|^2, \qquad S_{xx}[k] = 0.78 \, S_{xx}[k] + 0.22 \, X[k]$$
  - The leakage $\eta$ follows $\operatorname{clamp}\!\left(\sum_k S_{ee} / (\sum_k S_{yy} + \epsilon), \, 0.04, \, 1\right)$, keeping 0.96 of its old value when it rises and 0.85 when it falls. It starts at 0.25 and holds while $\sum_k S_{yy} \le 10^{-5}$.
  - Residual echo expected, with $g$ the path gain of `DoubleTalkDetector` clamped to $[1, 6]$:
    $$\hat{R}[k] = \eta \, \max\!\left(S_{yy}[k], \; 0.5 \, g \, X[k] / P\right) + 0.08 \, S_{xx}[k] / P$$
  - Learning rate per bin, $\mu_{\text{cap}}$ = `stepSize` $\in [0.20, 0.85]$:
    $$\mu[k] = \min\!\left(\mu_{\text{cap}}, \; \frac{0.85 \, \hat{R}[k]}{\max(|E[k]|^2, S_{ee}[k]) + 10^{-6}}\right)$$
  - Weight update, divided by the reference power, with $\delta = \max(10^{-5}, \, 0.01 \cdot \operatorname{mean}(S_{xx}))$:
    $$W_p[k] \leftarrow (1 - 10^{-4}) \, W_p[k] + \overline{X_p[k]} \, \frac{\mu[k] \, E[k]}{S_{xx}[k] + \delta}$$
    The impulse response of every partition is then cut to its first 128 samples, so the filter stays linear.
  - No binary decision freezes the shadow filter: with loud own speech $|E[k]|^2$ is large and the step small, in bins where echo dominates it stays large.
  - `DoubleTalkDetector` stays for the telemetry (`dtd_active`), the path gain $g$ and the speech gate of `ClosedLoopHowlSuppressor`.
- **Evaluated Alternatives (Intentionally Deferred for Vocal Transparency)**:
  - Schroeder (1964) **[AEC-12]** (`±3–5 Hz` frequency shifting) breaks loop phase coherence unconditionally, but audibly detunes pitch and causes comb/beating on natural speech self-monitoring.
  - PEM-AFROW **[AEC-14]** / Spriet et al. **[AEC-13]** pre-whiten via LPC prediction; Valin + WebRTC RES + `aec -> gate` + solo-audition protection already lifts `KD-002` closed-loop SNR by `+10.0` to `+13.7 dB` (`corr = 0.83–0.95`, `div_rst = 0`, `tail <= -120 dBFS`) with zero LPC whitening coloration.

### 2.6 WebRTC AEC3 Subband-ERLE Subtractive Wiener RES & Non-Destructive GCC-PHAT Hysteresis — **[AEC-4, AEC-10]**
- **Subtractive Wiener RES (`SpectralPostFilterService`)**:
  - Current multiplicative ratio `1 / (1 + beta * S_echo / S_err)` leaves `~45%` linear leakage at unity echo-to-error ratio. Following WebRTC AEC3 `residual_echo_estimator.cc` **[AEC-10]**:
    - Track conservative per-bin subband ERLE on echo-dominated bins (`psd_echo > 1e-7` and `psd_echo > 0.5 * psd_err`):
      $$\widehat{\text{ERLE}}_k \leftarrow 0.92 \, \widehat{\text{ERLE}}_k + 0.08 \, \operatorname{clamp}\!\left(\frac{S_{\text{echo}}[k] + S_{\text{err}}[k]}{S_{\text{err}}[k] + \epsilon}, \; 1.0, \; 64.0\right)$$
    - Estimate post-linear residual echo PSD and apply subtractive Wiener gain:
      $$\hat{R}[k] = \frac{S_{\text{echo}}[k]}{\max(1.5, \widehat{\text{ERLE}}_k)}, \qquad G_{\text{res}}[k] = \operatorname{clamp}\!\left(\frac{S_{\text{err}}[k] - \beta_{\text{res}} \, \hat{R}[k]}{S_{\text{err}}[k] + \epsilon}, \; G_{\text{floor,res}}, \; 1.0\right)$$
      with $\beta_{\text{res}} = 0.75 + 1.15 \cdot (\text{resDepthDb} / 36.0)$.
- **Non-Destructive `BulkDelayEstimator` Lock Hysteresis **[AEC-4]****:
  - Prevents continuous closed-loop speech (`KD-002`) from triggering spurious mid-speech GCC-PHAT re-locks that wipe converged `_weights`/`_w_shadow`:
    - **Near-Field Zero-Delay Fast Zone**: Delays `< 512` samples (`10.7 ms`, desk speakers within ~3 m) keep `applied_delay = 0` so causal filter weights converge directly without shifting.
    - **Asymmetric Lock/Re-Lock Hysteresis**: Initial acquisition requires `PSR >= 4.5` for `2` consecutive matches; re-locking after lock requires stricter `PSR >= 5.5` for `3` consecutive matches.
    - **In-Tail Coverage Guard**: Skip delay-jump weight reset whenever `erle_db >= 5.0 dB` and `applied_delay <= peak_idx < applied_delay + tail_samples - 512` (the active PBFDAF filter already spans the detected acoustic reflection).

### 2.7 Canonical Pipeline Ordering (`input -> aec -> gate` vs. `input -> gate -> aec`) — **[AEC-15]**
- **Linear Time-Invariant (LTI) Principle**: Both WebRTC APM and SpeexDSP **[AEC-15]** place **AEC upstream of non-linear noise gating / suppression (`HPF -> AEC -> Gate/NS -> AGC`)**. Putting a time-varying non-linear Noise Gate *before* AEC multiplies speaker echo leaking into the mic by a jumping `g(t) in [floor, 1.0]`, breaking the LTI acoustic transfer-function assumption of PBFDAF whenever the gate modulates or chatters.
- **Empirical 4-Scenario Lab Verification (Simply Voice `Shure MV7` WAVs + Realistic `85 ms` Loop)**:

| Scenario | HEAD `2aa4654` (`gate -> aec`) | Proposed `gate -> aec` | Proposed **`aec -> gate`** (Recommended) |
| :--- | :--- | :--- | :--- |
| **1. Idle Room (`rec_20261201_152202_737`)** | `-53.12 dBFS` (`0.19%` closed) | `-129.72 dBFS` (`100.0%` closed) | **`-129.82 dBFS` (`100.0%` closed)** |
| **1B. Dereverb Only (`100%`, No Gate)** | `-3.76 dB` flat bias | N/A | **`-0.27 dB` idle (`+7.76 dB` 550 ms reverb tail)** |
| **2. Pure Far-End Playback (`110 ms`, Silent User)** | N/A | `-54.3 / -49.5 dBFS` (`33.7 / 33.9 dB` supp) | **`-134.3 / -129.5 dBFS` (`113.7 / 113.9 dB` supp · +80 dB win!)** |
| **3A. `KD-002` Live Loop (`0–7s` speech, `trim = +0 dB`)** | `SNR +0.1 dB · corr 0.6854 · div 10 · tail -50.0` | `SNR +6.9 dB · corr 0.9008 · div 0 · tail -128.8` | **`SNR +10.1 dB · corr 0.9498 · div 0 · tail -125.7`** |
| **3B. `KD-002` Live Loop (`trim = +5 dB`)** | `SNR -5.0 dB · corr 0.4099 · div 4 · tail -48.0` | `SNR +8.5 dB · corr 0.9266 · div 0 · tail -122.8` | **`SNR +8.7 dB · corr 0.9303 · div 0 · tail -123.4`** |
| **3C. `KD-002` Live Loop (`trim = +8 dB`)** | `SNR +0.2 dB · corr 0.6344 · div 5 · tail -45.4` | `SNR +4.9 dB · corr 0.8309 · div 0 · tail -119.3` | **`SNR +4.8 dB · corr 0.8300 · div 0 · tail -120.4`** |
| **4. Real Vocal Speech (No Speakers)** | `corr = 0.999` (tail `-47.3 dBFS`) | N/A | **`corr = 0.99996 · tail -101.9 dBFS`** |

- Note: `PbfdafEchoCanceller` retains its upstream-gated silence weight-freeze guard (`e_mic <= ENERGY_ACTIVE_FLOOR`) so users who manually wire `gate -> aec` on the graph canvas remain fully supported.
- **Shipped order (maintainer's decision, 2026-12-08):** the research result above stands (`aec` before `gate`), but the maintainer chose another default chain: `input -> gate -> aec -> hpf -> speech_gate -> denoise -> eq -> limiter -> comp -> output` (`DefaultSettingsFactory`). The graph is open, so `aec -> gate` can be wired for heavy speaker echo.

---

## 3. Specialist-Recommended Default Settings Matrix

As built (the webapp's `nodePresets.ts`). Every preset uses `delayMode = auto`; `tail` is in ms at 48 kHz. The last column is what Basic mode derives from `aecStrength` $s$: `stepSize` $= \max(0.20,\ 0.165 + 0.7425\,s/100)$, `dtdSensitivity` $= 0.45 + 0.30\,s/100$, `resDepthDb` $= 22\,s/100$.

| Scenario / Preset | `cancelSpeakerLoop` | `aecStrength` | `tailMs` (Partitions) | `dereverbEnabled` / `dereverbStrength` | `roomRt60Ms` | Basic: `stepSize` / `dtdSensitivity` / `resDepthDb` | Reference Basis |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`desk_speakers` (Factory Default)** | `True` | `75` | `128 ms` (`48`) | `False` / `40` | not set | `0.721875` / `0.675` / `16.5 dB` | WebRTC AEC3 desktop window **[AEC-10]** |
| **`headphone_leak` (Near-Field Bleed)** | `True` | `55` | `64 ms` (`24`) | `False` / not set | not set | `0.573375` / `0.615` / `12.1 dB` (preset sets `resDepthDb = 12`) | Short-tail ITU-T P.340 **[AEC-11]** |
| **`living_room` (Reverberant Speakers)** | `True` | `88` | `200 ms` (`75`) | `True` / `65` | `650 ms` | `0.8184` / `0.714` / `19.4 dB` | Conference room tail **[AEC-7, AEC-11]** |
| **`dereverb_only` (Headphones + Echoey Room)** | `False` | `0` | not set | `True` / `55` | `500 ms` | cancellation off | Lebart/Habets LRSV **[AEC-6, AEC-7]** |

No preset sets `gainFloorDb` or `earlyReflectMs`, and in Advanced mode no preset sets `stepSize` or `dtdSensitivity`: these keep their current value (defaults `-24 dB`, `32 ms`, `0.721875`, `0.675`). The per-preset values this dossier first proposed for them were not built.

---

## 4. Direct Mapping to Simply Voice Classes (`src/dsp_nodes/aec/echo_cancellation_node/echo_cancellation_node.py` & Control/UI Topology)

- `BulkDelayEstimator` and `GccPhatSearch`: Implement **[AEC-4]** 32,768-pt GCC-PHAT with asymmetric PSR re-lock hysteresis (`4.5/2` unlocked, `5.5/3` locked), near-field `< 512 spl` zero-delay fast zone, and in-tail coverage protection.
- `DoubleTalkDetector`: Implements **[AEC-5]** zero-lag gain-adaptive Geigel + normalized echo coherence DTD (`2aa4654` public contract preserved) for telemetry (`dtd_active`), cold-start path-gain seeding, and howl speech gating.
- `PbfdafEchoCanceller` and `ShadowWeightAdapter`: Implement **[AEC-1, AEC-2, AEC-10]** dual-filter shadow/foreground MDF, the learning step of section 2.5 on the shadow weights (after **[AEC-3]**), the upstream-gated silence freeze, and the non-amplifying orthogonal projection guard.
- `StationaryPsdTracker`, `LateReverbSuppressor`, `ResidualEchoSuppressor` and `SpectralPostFilterService`: Implement **[AEC-6, AEC-7, AEC-10, NG-5]** the stationary floor subtraction (`delta=5.0, gamma=3.0`), the late-reverb suppression of section 2.3, the subband-ERLE subtractive residual echo suppression, and the STFT that applies them.
- `ClosedLoopHowlSuppressor` & `AecOperatingState`: Implement **[AEC-9]** DTD-gated `PNPR + PAPR + IPMP` narrowband feedback suppressor (`> 12 dB`, `>= 6` hops) and 4-state telemetry enum (`IDLE_NO_REF`, `CONVERGING`, `LOCKED`, `DOUBLE_TALK`).
- Canonical Pipeline Order (`DefaultSettingsFactory`): The research recommends `input -> aec -> gate` per **[AEC-15]**; the shipped default is `gate -> aec` (Section 2.7). Planned alongside `BrowserAudioStreamService` / `MonitorRingProcessor` latency tightening and AEC-preserving Solo Audition Guard (`keepAecOnMonitor`).
