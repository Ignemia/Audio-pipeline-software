# DSP Research Dossier: Shared Dynamics Primitives & Brickwall `SafetyLimiter` (`Task 12-000`)

> **Target Simply Voice Components**: `src/dsp_math/` (`DspUnitConverter.db_to_linear_into`, `SlidingWindowMin`, `CascadedBoxSmoother`, `TruePeakOversampler`, `KWeightingLoudnessMeter`) & `src/dsp_output_controls/` (`SafetyLimiter`) — Milestone 12, Task `12-000`  
> **Companion Dossier**: [`compressor_and_limiter.md`](./compressor_and_limiter.md) (Full Vocal Compression, Limiter & Preset Physics)  
> **Status**: Complete (Numerically Benchmarked & Verified in Python 3.12)

---

## 1. Verified Bibliography (Academic Papers, Standards & Specialist Authorities)

| # | Authors / Authority | Title & Venue | Verified Reference / URL |
| :- | :--- | :--- | :--- |
| **[DP-1]** | ITU-R Recommendation BS.1770-4 / BS.1770-5 | *Algorithms to Measure Audio Programme Loudness and True-Peak Audio Level* (Tables 1–2 K-weighting biquads; Annex 2 Table 3 48-tap 4-phase polyphase True-Peak FIR) | [itu.int/rec/R-REC-BS.1770](https://www.itu.int/rec/R-REC-BS.1770) |
| **[DP-2]** | EBU R 128 / EBU Tech 3341 | *Loudness Metering: ‘EBU Mode’ metering to supplement EBU R 128 loudness normalization* (True-Peak compliance tolerance `[-0.4, +0.2] dBTP`, `400 ms` Momentary LUFS window) | [tech.ebu.ch/publications/r128](https://tech.ebu.ch/publications/r128) |
| **[DP-3]** | B. De Man (2018) | *Evaluation of Implementations of the EBU R128 Loudness Measurement* (145th AES Convention / `libebur128` bilinear K-weighting analog prototype parameters for arbitrary sample rates) | [github.com/jiixyj/libebur128](https://github.com/jiixyj/libebur128) · [aes.org](https://www.aes.org/) |
| **[DP-4]** | G. Luff / Signalsmith Audio (2021 / 2022) | *Box-Filters Without Accumulating Errors*, *Cascaded Box-Filter Smoothing Filters*, and *Designing a Straightforward Limiter* | [box-sum-cumulative](https://signalsmith-audio.co.uk/writing/2021/box-sum-cumulative/) · [cascaded-box-filter-smoothing](https://signalsmith-audio.co.uk/writing/2022/cascaded-box-filter-smoothing/) · [limiter](https://signalsmith-audio.co.uk/writing/2022/limiter/) |
| **[DP-5]** | M. van Herk (1992) & J. Gil, M. Werman (1993) | *A fast algorithm for local minimum and maximum filters on rectangular and octagonal kernels*, **Pattern Recognition Letters** 13(7):517–521; *Computing 2-D min, median, and max filters*, **IEEE TPAMI** 15(5):504–507 | `DOI: 10.1016/0167-8655(92)90069-C` · `DOI: 10.1109/34.211471` |
| **[DP-6]** | D. Lemire (2006) | *Streaming Maximum-Minimum Filter Using No More than Three Comparisons per Element*, **Nordic Journal of Computing** 13(4):328–339 | [arXiv:cs/0610046](https://arxiv.org/abs/cs/0610046) |

---

## 2. Mathematical & Algorithmic Foundations + Empirical Verification Benchmarks

### 2.1 `TruePeakOversampler` (`src/dsp_math/true_peak_oversampler/true_peak_oversampler.py`)

Uses the normative **ITU-R BS.1770-4 / BS.1770-5 Annex 2 Table 3** 48-tap 4-phase polyphase interpolating FIR (`float64`, 12 taps/phase, 4 persistent `scipy.signal.lfilter` state vectors $\mathbf{z}_{i,p} \in \mathbb{R}^{11}$):
- **Interleaved Prototype Symmetry Verified**: Reconstructing the 48-tap prototype `h[4k + p] = phase_p[k]` yields `max|h - h[::-1]| = 0.0` (exact linear-phase group delay $23.5 / 4 = 5.875$ base samples), `0..20 kHz` passband ripple `[-0.111, +0.101] dB`, and `28..96 kHz` stopband attenuation `<= -39.852 dB`.
- **Critical Empirical Finding #1 — Do NOT Per-Phase DC-Normalize Table 3**:
  Phase DC sums of raw Table 3 are `[1.0015869, 0.9730225, 0.9730225, 1.0015869]` (`+0.0138 dB` on Phases 0/3, `-0.2375 dB` on Phases 1/2). Scaling each phase individually by $1 / \sum_k h_p[k]$ skews inter-phase balance at high frequencies:

  | Variant | `0 Hz` (DC) | `1 kHz` | `6 kHz` | `12 kHz` ($45^\circ$ ISP) | `16 kHz` | `20 kHz` | EBU `[-0.4, +0.2] dBTP` |
  | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
  | **BS.1770-4 Raw Table 3 (Selected)** | **`+0.0138`** | **`+0.0067`** | **`-0.0423`** | **`+0.0447`** | **`-0.2654`** | **`-0.1397`** | **PASS (all bands)** |
  | BS.1770-4 Per-Phase DC Normalized | `+0.0000` | `+0.0578` | `-0.0561` | **`+0.2822`** | `-0.2706` | `+0.0978` | **FAIL (`+0.282 > +0.2`)** |
  | Kaiser-10 48-tap (`fc=0.25`) | `+0.0001` | `-0.0012` | `-0.0420` | `-0.1731` | `-0.3203` | **`-0.5501`** | **FAIL (`-0.550 < -0.4`)** |

  Because `max(|y_0|, |y_1|, |y_2|, |y_3|)` naturally selects Phase 0/3 on DC (`+0.0138 dBTP`), unmodified normative Table 3 passes EBU Tech 3341 across the entire `0 Hz – 20 kHz` band.

- **Critical Empirical Finding #2 — Include `6`-Sample Aligned Base Sample `|x[n - 6]|`**:
  Because Table 3's four phases sit at half-step delays `{5.125, 5.375, 5.625, 5.875}` relative to input $x[n]$, the largest single tap weight is `0.9721679687500` (`-0.2452 dB`). Evaluating a `+12 dBFS` single-sample impulse without `|x[n - 6]|` produces an output true peak of `-1.0000 dBTP` yet a discrete sample peak of **`-0.7548 dBFS`** (`+0.245 dB` overshoot above `-1.0 dBFS`!). Including the integer-aligned base sample via carried 6-sample history `_x_hist6`:
  $$p_{\text{TP}}[n] = \max\!\left(|x[n - 6]|, \; |y_0[n]|, \; |y_1[n]|, \; |y_2[n]|, \; |y_3[n]|\right)$$
  guarantees **both** `out_TP <= ceiling_db` and `sample_peak <= ceiling_db`:
  - `+12 dBFS` single impulse (`C = -1.0`): `out_TP = -1.2452 dBTP`, `sample_pk = -1.0000 dBFS`.
  - `+12 dBFS` Nyquist alternation (`[+4, -4]`): `out_TP = -1.0000 dBTP`, `sample_pk = -1.8848 dBFS`.
  - `+6 dBFS` `12 kHz` $45^\circ$ ISP sine: `out_TP = -1.0000 dBTP`, `sample_pk = -4.0768 dBFS`.
  - Real speech `real_vocal_raw_48k.wav` (`+18 dB` boost, `3 s`): `out_TP = -0.9999 dBTP`, `sample_pk = -1.0051 dBFS`, `0.00e+00` block-split diff (`64` vs `128`).

### 2.2 `KWeightingLoudnessMeter` (`src/dsp_math/k_weighting_loudness_meter/k_weighting_loudness_meter.py`)

Implements ITU-R BS.1770-4 / BS.1770-5 `[DP-1]` two-stage K-weighting (`BiquadSosCascade`, `float64` DF2T state) and a drift-free `400 ms` momentary mean-square window (`[DP-2]`):
- **Critical Empirical Finding #3 — Arbitrary Sample Rate Bilinear Transform (`[DP-3]`)**:
  - **Stage 1 (Spherical Head High-Shelf)**: $f_0 = 1681.974450955533\text{ Hz}$, $G = 3.999843853973347\text{ dB}$, $Q = 0.7071752369554196$:
    $$K = \tan\!\left(\frac{\pi f_0}{f_s}\right), \quad V_h = 10^{G / 20}, \quad V_b = V_h^{0.4996667741545416}, \quad a_0 = 1 + \frac{K}{Q} + K^2$$
    $$b_0 = \frac{V_h + V_b \frac{K}{Q} + K^2}{a_0}, \quad b_1 = \frac{2(K^2 - V_h)}{a_0}, \quad b_2 = \frac{V_h - V_b \frac{K}{Q} + K^2}{a_0}, \quad a_1 = \frac{2(K^2 - 1)}{a_0}, \quad a_2 = \frac{1 - \frac{K}{Q} + K^2}{a_0}$$
    Verified at `48 kHz`: matches BS.1770-4 Table 1 within **`8.88e-16`**.
  - **Stage 2 (RLB High-Pass)**: $f_0 = 38.13547087602444\text{ Hz}$, $Q = 0.5003270373238773$, $K_2 = \tan(\pi f_0 / f_s)$, $a_0 = 1 + K_2/Q + K_2^2$:
    $$b = [1.0, \; -2.0, \; 1.0], \qquad a_1 = \frac{2(K_2^2 - 1)}{a_0}, \qquad a_2 = \frac{1 - \frac{K_2}{Q} + K_2^2}{a_0}$$
    Verified at `48 kHz`: matches BS.1770-4 Table 2 within **`2.22e-16`**.
  - **Calibration Verification (`997 Hz` `0 dBFS` Sine)**: Because K-weighting exhibits `+0.6910 dB` gain at `997 Hz`, BS.1770's `-0.691` offset cancels it so a `0 dBFS` sine (RMS `-3.0103 dBFS`) measures **`-3.0103 LUFS`** (verified: `-3.0079` @ `44.1 kHz`, `-3.0107` @ `48 kHz`, `-3.0281` @ `96 kHz`).
  - **Drift-Free `400 ms` Window**: Fixed-point `int64` energy ring buffer of length $N_{400} = \max(1, \operatorname{round}(0.4 \cdot f_s))$ (`SCALE = 1 << 30`, exact running subtraction/addition with zero cumulative `float` drift).

### 2.3 `SlidingWindowMin` (`src/dsp_math/sliding_window_min/sliding_window_min.py`)

- **Critical Empirical Finding #4 — Hybrid van Herk-Gil-Werman + Lemire Architecture (`[DP-5, DP-6]`)**:
  - **`process_block_into(src, dst, count)` (Block Fast Path)**: Copies `[(W-1) carried history, src[:count]]` into pre-allocated scratch and runs C-speed `scipy.ndimage.minimum_filter1d(work, size=W)` sliced at `[W // 2 : W // 2 + count]`. Empirically verified **bit-exact** against brute-force causal minima $\min_{0 \le k < W} x[n-k]$ for both even and odd window lengths (`W = 4, 5, 72, 73, 96, 97`), executing at **`2.22 µs/block`** (`128` samples, `W = 97`).
  - **`push_and_min(value)` (Scalar Path)**: Implements Lemire's (2006) $O(1)$ monotonic increasing ring-deque (`_idx: int64`, `_val: float64`, $\le 3$ comparisons/sample), sharing synchronized history with block calls.

### 2.4 `CascadedBoxSmoother` (`src/dsp_math/cascaded_box_smoother/cascaded_box_smoother.py`) & `SafetyLimiter` (`src/dsp_output_controls/safety_limiter/safety_limiter.py`)

- **Cascaded `int64` Fixed-Point Box Smoother (`[DP-4]`)**:
  Splits span $S = L_{\text{sm}} - 1$ across $K=3$ stages ($s_1 = S // 3$, $s_2 = (S - s_1) // 2$, $s_3 = S - s_1 - s_2$, $L_i = s_i + 1$) to form a $C^2$ quadratic B-spline FIR kernel (`-18 dB/oct` sideband rolloff, non-negative weights summing to `1.0`). Each stage quantizes inputs to `int64` (`FIXED_SCALE = 1 << 32`) and computes exact block sliding averages via `np.cumsum` over carried `(L_i - 1)`-sample integer history (`box = (cs[L:] - cs[:n]) // L`).
  - *Conservatism of `// L` on Non-Positive dB Signals*: Because limiter gain targets satisfy $r_{\text{dB}}[n] \le 0$, Python's floor division `// L` truncates downward by at most $1 / 2^{32}\text{ dB} \approx 2.3 \times 10^{-10}\text{ dB}$ toward more attenuation, keeping $\tilde{g}_{\text{dB}}[n] \le g_{\text{true}}[n] \le g_{\text{req,dB}}$ strictly safe without floating-point accumulation drift.
- **`SafetyLimiter(ILevelStage)`**: Combines (1) `TruePeakOversampler` (or `|x[n]|`), (2) `ParameterSmoother`-ramped ceiling $\to$ required attenuation $g_{\text{req,dB}}[n] \le 0$, (3) `SlidingWindowMin` over $L_{\min} = S + 1 + N_{\text{hold,eff}}$ ($N_{\text{hold,eff}} = \max(N_{\text{hold}}, 4)$ when `true_peak=True`), (4) pre-smooth dual-stage PDR ($\tau_{\text{charge}} = \max(35\text{ ms}, 0.8\,\tau_R)$, $\tau_{R,\text{slow}} = \operatorname{clamp}(5\,\tau_R, 100, 500\text{ ms})$), and (5) `CascadedBoxSmoother` + `DspUnitConverter.db_to_linear_into()` + `CircularDelayLine` ($\Delta = S + 6$ when `true_peak=True`, else $S$). Runs at `~107–147 µs/block` (`< 5.5%` of `2667 µs` 128-sample budget) with **zero hard clipper**.

---

## 3. Failure Modes & Stability Guards

1. **Single-Sample Impulse Sample-Peak Leakage**: Guarded by including `|x[n - 6]|` alongside the 4 fractional BS.1770 phases in `TruePeakOversampler`.
2. **EBU Upper-Bound Breach (`+0.28 dBTP` at `12 kHz`)**: Guarded by keeping raw unmodified BS.1770-4 Table 3 coefficients (no per-phase normalization).
3. **Int64 Overflow in `CascadedBoxSmoother` & `KWeightingLoudnessMeter`**: Clamp input dB range before `FIXED_SCALE` quantization (`[-144.0, +48.0] dB`) and guard extreme signals in squared-energy ring (`1 << 30`, safe up to `> +30 dBFS` for `400 ms` @ `192 kHz`).
4. **Long-Runtime Drift**: Eliminated by fixed-point integer box prefix sums and fixed-point LUFS energy accumulators (zero cumulative `sum += new - old` float rounding).
5. **Non-Finite / Degenerate Geometry**: `NaN`/`Inf` scrubbed at entry (`DspUnitConverter.sanitize_into`); `span_samples <= 0` or `window_len <= 1` cleanly pass through as `O(1)` identity without divide-by-zero; `ScratchBuffer.ensure` prevents per-block allocations in steady state.

---

## 4. Benchmark & Parameter Matrix (`48 kHz`, `128`-Sample Block)

| Component | Key Config / Constant | Measured Benchmark / Accuracy | Norm / Paper Bound |
| :--- | :--- | :--- | :--- |
| **`TruePeakOversampler`** | 48-tap 4-phase BS.1770 Table 3 + `\|x[n-6]\|` | `0..20 kHz` error `[-0.265, +0.045] dBTP`; group delay `6` smp | EBU Tech 3341 `[-0.4, +0.2] dBTP` (`[DP-1, DP-2]`) |
| **`KWeightingLoudnessMeter`** | Bilinear Stage 1/2 + `400 ms` MS (`-0.691`) | `997 Hz` `0 dBFS` $\to$ `-3.0107 LUFS` (`48k`), `-3.0079` (`44.1k`), `-3.0281` (`96k`) | Target `-3.0103 LUFS` (`[DP-1, DP-3]`) |
| **`SlidingWindowMin`** | `minimum_filter1d` (block) + Lemire deque (scalar) | `2.22 µs / 128-smp blk` (`W = 97`), bit-exact `slice [W//2:W//2+n]` | `<= 3` cmp/smp scalar (`[DP-5, DP-6]`) |
| **`CascadedBoxSmoother`** | `FIXED_SCALE = 1 << 32`, `DEFAULT_STAGES = 3` | Unity DC `1.0 ± 1e-9`; zero float drift; `-18 dB/oct` rolloff | `[DP-4]` |
| **`SafetyLimiter`** | `N_hold_eff = max(N_hold, 4)` (TP), dual PDR | Impulse/Nyquist/`12 kHz`/vocal `<= -1.00 dBTP` & `dBFS`; `~110–147 µs/blk`; `0.00e+00` split diff | Zero hard clipping (`[DP-1, DP-4]`) |

---

## 5. Direct Mapping to Simply Voice Classes (`Task 12-000`)

| Library | Module Path | Class & Contract (`->` non-`None` returns) | Unit Test Target |
| :--- | :--- | :--- | :--- |
| `src/dsp_math` | `unit_converter.py` | `DspUnitConverter.db_to_linear_into(db_buf, out) -> bool` | `tests/test_dsp_math/test_dsp_unit_converter.py` |
| `src/dsp_math` | `sliding_window_min.py` | `SlidingWindowMin` (`configure`, `push_and_min`, `process_block_into`, `get_window_len`, `reset`) | `tests/test_dsp_math/test_sliding_window_min.py` |
| `src/dsp_math` | `cascaded_box_smoother.py` | `CascadedBoxSmoother` (`configure`, `process_block_into`, `get_span_samples`, `get_kernel_length`, `reset`) | `tests/test_dsp_math/test_cascaded_box_smoother.py` |
| `src/dsp_math` | `true_peak_oversampler.py` | `TruePeakOversampler` (`detect_peaks_into`, `get_group_delay_samples`, `reset`) | `tests/test_dsp_math/test_true_peak_oversampler.py` |
| `src/dsp_math` | `k_weighting_loudness_meter.py` | `KWeightingLoudnessMeter` (`configure`, `process_block`, `get_momentary_lufs`, `reset`) | `tests/test_dsp_math/test_k_weighting_loudness_meter.py` |
| `src/dsp_output_controls` | `safety_limiter.py` | `SafetyLimiter(ILevelStage)` (setters, `configure`, `process_inplace`, getters, `reset`) | `tests/test_dsp_output_controls/test_safety_limiter.py` |
