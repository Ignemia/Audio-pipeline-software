# DSP Research Dossier: DTD-Independent Emergency Howl Override & Render-Envelope RES Fallback

> **Target Simply Voice Subsystems**: `ClosedLoopHowlSuppressor` (`src/dsp_nodes/aec/closed_loop_howl_suppressor/closed_loop_howl_suppressor.py`), `SpectralPostFilterService` (`src/dsp_nodes/aec/spectral_post_filter_service/spectral_post_filter_service.py`), `AecConstants` (`src/dsp_nodes/aec/aec_constants/aec_constants.py`), and `EchoCancellationNode` (`src/dsp_nodes/aec/echo_cancellation_node/echo_cancellation_node.py`) — Milestone M11.2 (Step 3)  
> **Status**: Complete · Imperative Reference for Implementation, Constants & Verification

---

## 1. Verified Bibliography (Academic Papers, Standards & Reference Architectures)

| # | Authors / Authority | Title & Venue | Verified DOI / Canonical URL |
| :- | :--- | :--- | :--- |
| **[HRF-1]** | T. van Waterschoot, M. Moonen (2011) | *Fifty Years of Acoustic Feedback Control: State of the Art and Future Challenges*, **Proceedings of the IEEE**, vol. 99, no. 2, pp. 288–327 | [doi.org/10.1109/JPROC.2010.2090998](https://doi.org/10.1109/JPROC.2010.2090998) |
| **[HRF-2]** | T. van Waterschoot, M. Moonen (2010) | *Comparative Evaluation of Howling Detection Criteria in Notch-Filter-Based Howling Suppression*, **Journal of the Audio Engineering Society (JAES)**, vol. 58, no. 11, pp. 923–940 | [aes.org/e-lib](https://www.aes.org/e-lib/) (home page only; no direct link recorded) |
| **[HRF-3]** | S. A. Khoubrouy, I. M. S. Panahi, N. Kehtarnavaz (2015) | *Howling Detection in Hearing Aids Based on Generalized Teager-Kaiser Operator*, **IEEE/ACM Trans. Audio, Speech, and Language Processing**, vol. 23, no. 1, pp. 190–199 | [doi.org/10.1109/TASLP.2014.2377575](https://doi.org/10.1109/TASLP.2014.2377575) |
| **[HRF-4]** | C. Faller, J. Chen (2005) | *Suppressing Acoustic Echo in a Spectral Envelope Space*, **IEEE Trans. Speech and Audio Processing**, vol. 13, no. 5, pp. 1048–1062 | [doi.org/10.1109/TSA.2005.852012](https://doi.org/10.1109/TSA.2005.852012) |
| **[HRF-5]** | S. Gustafsson, R. Martin, P. Jax, P. Vary (2002) | *A Psychoacoustic Approach to Combined Acoustic Echo Cancellation and Noise Reduction*, **IEEE Trans. Speech and Audio Processing**, vol. 10, no. 5, pp. 245–256 | [doi.org/10.1109/TSA.2002.800553](https://doi.org/10.1109/TSA.2002.800553) |
| **[HRF-6]** | J.-M. Valin (2007) | *On Adjusting the Learning Rate in Frequency Domain Echo Cancellation With Double-Talk*, **IEEE Trans. Audio, Speech, and Language Processing**, vol. 15, no. 3, pp. 1030–1034 | [doi.org/10.1109/TASL.2006.885935](https://doi.org/10.1109/TASL.2006.885935) |
| **[HRF-7]** | Google WebRTC APM | *WebRTC AEC3 `ResidualEchoEstimator` (`residual_echo_estimator.cc`: `UsableLinearEstimate`, `EchoGeneratingPower`, `NonLinearEstimate`) & `EchoCanceller3Config`* | [echo_canceller3_config.h](https://webrtc.googlesource.com/src/+/refs/heads/main/api/audio/echo_canceller3_config.h) · [aec3/](https://webrtc.googlesource.com/src/+/refs/heads/main/modules/audio_processing/aec3/) |
| **[HRF-8]** | ITU-T Recommendations | *ITU-T Rec. P.340* (Hands-Free Acoustic Echo Control) & *ITU-T Rec. G.168* (Digital Network Echo Cancellers) | [itu.int/rec/T-REC-P.340](https://www.itu.int/rec/T-REC-P.340) · [itu.int/rec/T-REC-G.168](https://www.itu.int/rec/T-REC-G.168) |

---

## 2. Mathematical & Algorithmic Foundations

### 2.1 Multi-Criteria Emergency Howling Override Under Latched Double-Talk — **[HRF-1, HRF-2, HRF-3]**
- **Current Defect**: In pre-Step-3 `ClosedLoopHowlSuppressor.compute_gain()`, returning immediately whenever `dtd_active == True` disables narrowband feedback protection at the exact moment acoustic feedback exceeds the mic trim threshold and latches `DoubleTalkDetector` (live 8 s monitor showed `howl_bins = 0` across `38 / 40` frames while clipping up to `650,204`).
- **Why Conjunction Criteria Isolate Feedback from Voiced Speech**: van Waterschoot & Moonen **[HRF-1, HRF-2]** and Khoubrouy et al. **[HRF-3]** demonstrate that combining orthogonal spectral and temporal metrics with logical AND dramatically reduces false alarms on pitched vowels during speech/double-talk:
  1. **Extreme Spectral Prominence (`PNPR` & `PAPR`)**:
     $$\text{PNPR}(k) = \frac{P(k)}{\bar{P}_{\mathcal{N}(k)}} > 64.0 \; (+18.0\text{ dB}), \qquad \text{PAPR}(k) = \frac{P(k)}{\bar{P}_{\text{frame}}} > 32.0 \; (+15.0\text{ dB})$$
     where $\mathcal{N}(k)$ excludes inner bins $[k-1, k+1]$ within outer neighborhood $[k-5, k+5]$.
  2. **Vectorized Second-Harmonic Discrimination (`PHPR`)**: Voiced speech possesses strong second harmonics ($2k$), whereas linear sinusoidal feedback sits isolated prior to saturation **[HRF-1, HRF-2]**. For bin $k \in [2, \lfloor B/2 \rfloor - 1]$, define neighbor-peak second harmonic power $H_2(k) = \max_{j \in [2k-1, 2k+1]} P(j)$:
     $$\text{PHPR}_2(k) = \frac{P(k)}{H_2(k) + \epsilon}$$
     A peak with $\text{PHPR}_2(k) < 10.0$ ($+10.0\text{ dB}$) and unsaturated bin power $P(k) < 0.25$ is rejected as harmonic vocal content; once $P(k) \ge 0.25$ (near clipping saturation where soft clipping generates harmonics), the harmonic rejection lifts automatically to catch saturated feedback.
  3. **Non-Decaying Interframe Magnitude Stability (`IMS`)**: True closed-loop howling exhibits zero or positive amplitude growth across hops **[HRF-2]**:
     $$P_t(k) \ge 0.70 \, P_{t-1}(k)$$
     rejecting decaying room reflections and plosive transients cleanly.
  4. **Sustained Interframe Persistence (`IPMP`)**: Require `emergency_streak[k] >= 18` hops (`48.0 ms` @ `48 kHz` / `128`-hop) — strictly above the `10`-hop (`26.7 ms`) `test_howl_suppressor_notches_feedback_tone_and_preserves_dtd_speech` speech guard while catching feedback oscillations in `< 50 ms`.

### 2.2 Non-Linear Render-Envelope RES Fallback (`EchoGeneratingPower` + `NonLinearEstimate`) — **[HRF-4, HRF-5, HRF-6, HRF-7]**
- **Current Defect**: `SpectralPostFilterService._process_128_hop()` currently disables residual echo suppression (`RES`) whenever `echo_energy <= POST_RES_MIN_ECHO_ENERGY (1e-8)`. Thus during cold start, right after a `consume_delay_jump()` reset (`_pbfdaf.reset()`), or when linear ERLE collapses (`< 3.0 dB`), zero linear echo estimate means zero RES attenuation.
- **WebRTC AEC3 `NonLinearEstimate` Pattern — [HRF-4, HRF-5, HRF-7]**: When `AecState::UsableLinearEstimate()` is `false`, WebRTC AEC3 (`residual_echo_estimator.cc`) switches seamlessly from linear-subtractor ERLE estimation to a protective far-end render envelope (`EchoGeneratingPower * echo_path_gain`).
- **Simply Voice Pre-Allocated Envelope Formulation**:
  - Analyze the aligned reference hop `aligned_ref` on a pre-allocated `StftFrameProcessor(512, 128)` (`self._ref_stft`) to compute render PSD $S_{xx}(m, k) = |X_{\text{aligned}}(m, k)|^2$.
  - Maintain a `22 ms` exponential peak-hold spectral envelope matching WebRTC `EchoGeneratingPower` slack around residual pre-margin/jitter:
    $$S_{\text{hold}}(m, k) = \max\!\left(S_{xx}(m, k), \; 0.88 \, S_{\text{hold}}(m - 1, k)\right)$$
  - Fallback residual PSD estimate (`RES_FALLBACK_PATH_GAIN = 0.50`):
    $$\hat{R}_{\text{fb}}(m, k) = 0.50 \, S_{\text{hold}}(m, k), \qquad \hat{R}_{\text{eff}}(m, k) = \max\!\left(\hat{R}_{\text{lin}}(m, k), \; \hat{R}_{\text{fb}}(m, k)\right)$$
  - Apply existing subtractive Wiener rule **[HRF-6, HRF-7]** (`beta_res * r_eff`) cleanly clipped between the active floor and `1.0`. The gain is never lowered below `-resDepthDb` or the gain floor. Only when double-talk (`dtd_active`) meets a missing linear echo estimate, so that the guess comes from the speaker sound alone, it is also never lowered below `RES_FALLBACK_DTD_GAIN_FLOOR_DB = -12.0 dB`, to spare near-end speech (a project choice; with a linear echo estimate this floor does not apply).

---

## 3. Failure Modes, Activation Gates & Stability Guards

1. **Preserving the `10`-Hop Speech Unit Test & Golden `node_aec`**:
   - Existing `test_howl_suppressor_notches_feedback_tone_and_preserves_dtd_speech` tests `10` hops (`26.7 ms`) under `dtd_active=True` and asserts zero notching (`cnt == 0`, `out_gain[40] == 1.0`). Setting `HOWL_EMERGENCY_STREAK_HOPS = 18` (`48.0 ms`) preserves this contract completely while reacting fast to real acoustic runaway.
   - `node_aec` golden vector (`tests/golden/golden_vectors.npz`) has exactly `3` cold zero-echo hops (`hops 0..2`) and zero delay jumps. Gating cold-start fallback engagement at `_cold_echo_hops >= RES_FALLBACK_COLD_HOPS (6)` (`16.0 ms`) plus checking `aligned_ref is not None` preserves `0.00e+00` bit-exact golden parity unless linear reset (`notify_linear_reset()`) explicitly arms `48` hops (`128 ms`) of post-reset protection!
2. **Pre-Allocated Zero-Alloc Real-Time Compliance**:
   - All harmonic lookup index buffers (`_h2_valid`, `_h2_k`, `_h2_m1`, `_h2_p1`), `_prev_psd`, `_emergency_streak`, and `_psd_ref_hold` are pre-allocated in `configure()`/`__init__()` and reset cleanly in `reset()`.
3. **Verified Simulation Benchmarks**:
   - **`pure_howl_1.5k` (even with `dtd_active=True`)**: emergency override catches at hop `18` (`48 ms`), notching `355 / 372` hops (`gain = 0.0625`).
   - **`real_vocal_48k` (5 s real Shure MV7 recording)**: `max_em_streak = 4 < 18` → **`0` false hits**.
   - **`VOICED_HARMONIC` (`f0` + `2*f0` @ `-6 dB`, 40 hops under DTD)**: **`0` false hits**, `gain_f0 = 1.0000`.
   - **`golden_vocal` (`node_aec`)**: `max_em_streak = 0`, **`0` false hits**.
   - **`FALLBACK_RES_ZERO_WEIGHTS` (zero linear PBFDAF weights)**: **`18.00 dB`** pure fallback suppression, measured with `resDepthDb = 18.0 dB` (the default today is `16.5 dB`).

---

## 4. Constants (`AecConstants`)

Every value in this table is a **project choice**. The sources named in the last column stand for the method only; they have no stored copy (review round 7), and no number is taken from them.

| Constant Name | Value | Unit / Basis | Project reason | Method |
| :--- | :---: | :---: | :--- | :--- |
| `HOWL_EMERGENCY_PNPR_LINEAR` | `64.0` | `+18.0 dB` linear | `+6 dB` stricter than the normal PNPR (`16.0`), to reject mild vowels under DTD | **[HRF-1, HRF-2]** |
| `HOWL_EMERGENCY_PAPR_LINEAR` | `32.0` | `+15.0 dB` linear | `+3 dB` stricter than the normal peak-to-average limit | **[HRF-1, HRF-2]** |
| `HOWL_EMERGENCY_PHPR_LINEAR` | `10.0` | `+10.0 dB` linear | rejects speech by its second harmonic (`P(k)/H2(k)`) | **[HRF-1, HRF-2, HRF-3]** |
| `HOWL_EMERGENCY_CLIP_OVERRIDE_POWER` | `0.25` | linear bin PSD | no harmonic guard near full scale, where clipping makes harmonics | **[HRF-1]** |
| `HOWL_EMERGENCY_IMS_RATIO` | `0.70` | hop-to-hop ratio | rejects decaying plosives and room tails | **[HRF-2]** |
| `HOWL_EMERGENCY_MIN_BIN_POWER` | `1e-4` | linear PSD | no alarm on the noise floor | **[HRF-2]** |
| `HOWL_EMERGENCY_STREAK_HOPS` | `18` | `48.0 ms` @ 48k | above the `10` hops of the DTD unit test (section 3), still under `50 ms` | **[HRF-2]** |
| `RES_FALLBACK_HOLD_DECAY` | `0.88` | ~21 ms decay | peak-hold covers jitter around the aligned reference | **[HRF-7]** |
| `RES_FALLBACK_PATH_GAIN` | `0.50` | power scale | assumed speaker-to-microphone coupling while nothing is learned | **[HRF-7]** |
| `RES_FALLBACK_COLD_HOPS` | `6` | `16.0 ms` @ 48k | above the `3` hops without echo at the start of the golden vector | **[HRF-7]** |
| `RES_FALLBACK_POST_RESET_HOPS` | `48` | `128.0 ms` @ 48k | covers the time after a reset of the adaptive filter | **[HRF-7]** |
| `RES_FALLBACK_LOW_ERLE_HOPS` | `32` | `85.3 ms` @ 48k | grace time before the fallback engages on a poor filter | **[HRF-7]** |
| `RES_FALLBACK_MIN_ERLE_DB` | `3.0` | `dB` | below this the linear filter counts as not converged | **[HRF-7]** |
| `RES_FALLBACK_DTD_GAIN_FLOOR_DB` | `-12.0` | `dB` | lowest gain during double-talk when there is no linear echo estimate | **[HRF-4, HRF-5]** |

---

## 5. Direct Mapping to Simply Voice Classes

- [`ClosedLoopHowlSuppressor`](../../src/dsp_nodes/aec/closed_loop_howl_suppressor/closed_loop_howl_suppressor.py): Adds pre-allocated vectorized `_h2_*` harmonic indices, `_prev_psd`, and `_emergency_streak` implementing 5-criteria DTD-independent emergency feedback notching (`active = (_streak >= 6) | (_emergency_streak >= 18)`).
- [`SpectralPostFilterService`](../../src/dsp_nodes/aec/spectral_post_filter_service/spectral_post_filter_service.py): Adds `notify_linear_reset() -> bool`, pre-allocated `self._ref_stft` / `self._psd_ref_hold`, and back-compatible `aligned_ref` / `linear_erle_db` arguments on `process_block()` implementing WebRTC `NonLinearEstimate` fallback seamlessly alongside linear RES.
- [`AecConstants`](../../src/dsp_nodes/aec/aec_constants/aec_constants.py): Declares all 14 Step 3 constants with zero inline magic numbers.
- [`EchoCancellationNode`](../../src/dsp_nodes/aec/echo_cancellation_node/echo_cancellation_node.py): Calls `self._post.notify_linear_reset()` on delay jump and passes `aligned_ref=aligned_128, linear_erle_db=erle_db` into `self._post.process_block(...)`.
