# DSP Research Dossier: WASAPI Loopback Synchronization, Asynchronous Clock-Drift Control & Adaptive Resampling

> **Target Simply Voice Subsystem**: `LoopbackReferenceService` + `WasapiLoopbackStream` + `WasapiSilentRenderKeeper` (`src/audio/loopback_reference_service/loopback_reference_service.py`) and `src/dsp_math/` ASRC/DLL Primitives (`ClockDriftConstants`, `PacketTimingDll`, `ClockDriftController`, `VariableRateResampler`) feeding `EchoCancellationNode` (`aec`) — **Milestone M11.2 (Step 1)**  
> **Status**: Complete · Imperative Reference for Implementation, Loopback Stability & Clock-Drift Immunity

---

## 1. Verified Bibliography (Academic Papers, Official Specs & Reference Implementations)

| # | Authors / Authority | Title & Venue | Verified DOI / Canonical URL |
| :- | :--- | :--- | :--- |
| **[LB-1]** | M. Pawig, G. Enzner, P. Vary (2010) | *Adaptive Sampling Rate Correction for Acoustic Echo Control in Voice-Over-IP*, **IEEE Trans. Signal Processing**, vol. 58, no. 1, pp. 189–199 | [doi.org/10.1109/TSP.2009.2028187](https://doi.org/10.1109/TSP.2009.2028187) |
| **[LB-2]** | S. Miyabe, N. Ono, S. Makino (2015) | *Blind Compensation of Interchannel Sampling Frequency Mismatch for Ad Hoc Microphone Array Based on Maximum Likelihood Estimation*, **Signal Processing** (Elsevier), vol. 107, pp. 185–196 | [doi.org/10.1016/j.sigpro.2014.09.015](https://doi.org/10.1016/j.sigpro.2014.09.015) |
| **[LB-3]** | G. Enzner, H. Buchner, A. Favrot, F. Kuech (2014) | *Chapter 30 — Acoustic Echo Control*, in **Academic Press Library in Signal Processing**, vol. 4, pp. 807–877 | [doi.org/10.1016/B978-0-12-396501-1.00030-3](https://doi.org/10.1016/B978-0-12-396501-1.00030-3) |
| **[LB-4]** | F. Adriaensen (2005) | *Using a DLL to Filter Time*, **Linux Audio Conference (LAC 2005)**, ZKM Karlsruhe | [kokkinizita.linuxaudio.org/papers/usingdll.pdf](https://kokkinizita.linuxaudio.org/papers/usingdll.pdf) |
| **[LB-5]** | F. Adriaensen (2012) | *Controlling Adaptive Resampling* (`zita-ajbridge` / `zita-a2j`), **Linux Audio Conference (LAC 2012)**, CCRMA Stanford | [kokkinizita.linuxaudio.org/papers/adapt-resamp.pdf](https://kokkinizita.linuxaudio.org/papers/adapt-resamp.pdf) |
| **[LB-6]** | J. O. Smith, P. Gossett (1984) | *A Flexible Sampling-Rate Conversion Method*, **Proc. IEEE ICASSP 1984**, vol. 9, pp. 112–115 | [doi.org/10.1109/ICASSP.1984.1172555](https://doi.org/10.1109/ICASSP.1984.1172555) |
| **[LB-7]** | C. W. Farrow (1988) · T. I. Laakso, V. Välimäki, M. Karjalainen, U. K. Laine (1996) | *A Continuously Variable Digital Delay Element* (**IEEE ISCAS 1988**, vol. 3, pp. 2641–2645) · *Splitting the Unit Delay: Tools for Fractional Delay Filter Design* (**IEEE Signal Processing Magazine**, vol. 13, no. 1, pp. 30–60) | [doi.org/10.1109/ISCAS.1988.15483](https://doi.org/10.1109/ISCAS.1988.15483) · [doi.org/10.1109/79.482137](https://doi.org/10.1109/79.482137) |
| **[LB-8]** | Microsoft Learn — Windows Core Audio (WASAPI) | *Loopback Recording*, `IAudioClient::Initialize`, `IAudioCaptureClient::GetBuffer`, `IAudioRenderClient::ReleaseBuffer`, `IAudioClient::GetDevicePeriod` | [Loopback Recording](https://learn.microsoft.com/en-us/windows/win32/coreaudio/loopback-recording) · [Initialize](https://learn.microsoft.com/en-us/windows/win32/api/audioclient/nf-audioclient-iaudioclient-initialize) · [GetBuffer](https://learn.microsoft.com/en-us/windows/win32/api/audioclient/nf-audioclient-iaudiocaptureclient-getbuffer) · [ReleaseBuffer](https://learn.microsoft.com/en-us/windows/win32/api/audioclient/nf-audioclient-iaudiorenderclient-releasebuffer) · [GetDevicePeriod](https://learn.microsoft.com/en-us/windows/win32/api/audioclient/nf-audioclient-iaudioclient-getdeviceperiod) |
| **[LB-9]** | Google WebRTC APM & OBS Studio | *WebRTC AEC3* (`RenderDelayBuffer`, `RenderDelayController`, `ClockdriftDetector`) & *OBS Studio `win-wasapi`* (`WASAPISource` silent render & discontinuity handling) | [webrtc/.../aec3/](https://webrtc.googlesource.com/src/+/refs/heads/main/modules/audio_processing/aec3/) · [github.com/obsproject/obs-studio/.../win-wasapi](https://github.com/obsproject/obs-studio/tree/master/plugins/win-wasapi) |

---

## 2. Live Hardware Forensics & Empirical Measurements

### 2.1 Live 8-Second Open-Speaker Capture (`http://127.0.0.1:8765`, `--test-env`)

Observed live hardware topology on Windows WASAPI:
- **Mic Capture Device (Index 39)**: `Line 1/2 (M-Audio M-Track Solo and Duo)` capturing at native `44,100 Hz` (`blocksize = 256` frames = `5.805 ms`), resampled to `48,000 Hz` internal blocks of alternating `278` / `279` samples via `StreamingResampler`.
- **AEC Loopback Render Device**: `{0.0.0.00000000}.{b994cba8-5ea6-4fb0-a486-91b0c5799240}` — `Speakers (Realtek USB2.0 Audio)` at `48,000 Hz`, 2 ch, 32-bit IEEE float (`blockAlign = 8`), driven by an **independent USB clock oscillator**.
- **Active Graph**: `input (trim +5.0 dB) -> aec (desk_speakers, 75%, tail 128 ms, auto delay, dereverb 75%) -> gate (far_noisy, -50/-56 dB) -> output (0 dB)`.

Live telemetry snapshots over an 8.0-second open-speaker monitor runaway (`MONITOR: True`) revealed the exact causal breakdown:

| Metric | Observed Live Behavior (8 s @ 5 Hz) | Root Mechanism |
| :--- | :--- | :--- |
| **Loopback Level / Active** | Dropped `-1.6 dBFS -> -120.0 dBFS` (`loopback_active: False` / `IDLE_NO_REF`) at `t = 2.8 s` and `t = 6.9 s` | `LoopbackReferenceService.read_aligned_block()` suffered ring underrun (`avail < 278`), zero-stuffed `278` samples, and failed to advance cleanly |
| **Divergence Resets (`div_rst`)** | Rose `61 -> 64` immediately after `IDLE_NO_REF` dropouts and `±6–12 ms` `skip()` timeline jumps | Hard timeline slip (`+5.8 ms` stall / `-11.6 ms` skip) invalidated all 48 PBFDAF filter partitions instantaneously |
| **ERLE (`erle_db`)** | Pinned near `0.0–1.9 dB` (brief peak `3.3 dB`) throughout the entire 8 s | Linear adaptive filter cannot track a room transfer function when the reference stream slips asynchronously |
| **AEC State & Delay** | `DOUBLE_TALK` on `33/40` frames (`estimated_delay_ms = 6.0 ms`, `delay_locked = True`) | `BulkDelayEstimator` frozen by `not (_is_locked and dtd_active)`; `Mic Input` `+5.0 dB` + `0 dB` ERLE latched DTD |
| **Clipping & Howl Guard** | `+62,432` clipped samples in 8 s (`587,772 -> 650,204`); `howl_bins_suppressed = 0` on `38/40` frames | `ClosedLoopHowlSuppressor` returned `0` whenever `dtd_active == True`, and `output_rms_dbfs` hit `-1.4..-2.0 dBFS` |

### 2.2 Direct Hardware WASAPI COM Probe (`Speakers (Realtek USB2.0 Audio)`)

Direct ctypes COM probing against the live render endpoint established the exact physical timing contract:
- **Mix Format**: `sr = 48,000 Hz`, `ch = 2`, `bits = 32`, `blockAlign = 8`, `is_float = True`.
- **`IAudioClient::GetDevicePeriod`**: `default = 10.000 ms (100,000 HNS)`, `minimum = 3.000 ms (30,000 HNS)`.
- **`AUDCLNT_STREAMFLAGS_LOOPBACK | AUDCLNT_STREAMFLAGS_EVENTCALLBACK`**: Succeeded cleanly (`HRESULT = 0x00000000`), `GetBufferSize = 1,056 frames (22.00 ms)`, `SetEventHandle` succeeded (`hr = 0`).
- **1.0-second Event-Driven Capture**: Delivered `101` packets, exact `480` frames/packet (`10.000 ms`), `pu64DevicePosition` step `= {480}`, hardware QPC delta `= 9.983..10.016 ms`, vs. coarse user-space wall wake delta `= 8.16..11.71 ms` (`±1.7 ms` OS wake jitter) and observed Windows `time.sleep(2.0 ms)` variance of `2.02..2.94 ms`.
- **QPC Clock Epoch Equivalence**: Windows `QueryPerformanceCounter` converted to nanoseconds matched Python `time.perf_counter_ns()` within **`4.20 µs`**, confirming both use the identical monotonic QPC epoch without unit conversion ambiguity.

---

## 3. Mathematical & Algorithmic Foundations

### 3.1 Sampling Rate Offset (SRO) Physics & PBFDAF ERLE Collapse — **[LB-1, LB-2, LB-3]**

When capture (mic ADC crystal $f_{\text{mic}}$) and playback (speaker DAC crystal $f_{\text{spk}} = f_{\text{nom}}(1 + \delta_{\text{clk}})$) run on separate quartz oscillators, even a typical `20–200 ppm` crystal tolerance creates a time-varying echo-path delay drift:
$$\tau_{\text{drift}}(t) = \delta_{\text{clk}} \, t, \qquad \Delta\phi(f, t) = 2\pi f \, \delta_{\text{clk}} \, t$$
At $\delta_{\text{clk}} = 100\text{ ppm}$ and $f = 4\text{ kHz}$, the echo path rotates by $\pi\text{ rad}$ (`180°` phase inversion, turning destructive cancellation into constructive reinforcement) in just `1.25 s`, completely outrunning PBFDAF tracking and causing periodic `skip()` discontinuities (`-11.6 ms`) in fixed-ratio ring buffers.

Pawig, Enzner & Vary (2010) **[LB-1]**, Miyabe et al. (2015) **[LB-2]**, and Enzner et al. (2014) **[LB-3]** prove that **fractional asynchronous resampling (ASRC)** on one branch restores true time-invariant coherence so linear FDAF convergence recovers its full `30–40+ dB` ERLE ceiling.

**Verified Simply Voice Simulation (8 s pink voice-band noise `200–4000 Hz`, 20 ms room IR @ 15 ms delay, `+200 ppm` speaker skew, `EchoCancellationNode`)**:

| Loopback Architecture | True ERLE (4–8 s) | Telemetry ERLE | Divergence Resets | Estimated Delay |
| :--- | :---: | :---: | :---: | :---: |
| **Current Loopback** (Fixed ratio + underrun zeros + hard `skip()`) | **`6.3 dB`** | `2.5 dB` | `0` *(stale correlation)* | `3.4 ms` *(corrupted)* |
| **Step 1 ASRC** (Smith-Gossett continuously interpolated rate) | **`38.2 dB` (`+31.9 dB`)** | **`32.4 dB`** | `0` | **`15.1 ms`** *(exact match)* |

---

### 3.2 Event-Driven WASAPI Loopback, Silent Render Keeper & Discontinuity Flags — **[LB-8, LB-9]**

Per Microsoft Learn **[LB-8]** and OBS `win-wasapi` **[LB-9]**:
1. **Event-Driven Wakeups**: Initialize `IAudioClient` with `AUDCLNT_STREAMFLAGS_LOOPBACK | AUDCLNT_STREAMFLAGS_EVENTCALLBACK` on Windows 10 (1703+) so the capture thread blocks cleanly in `WaitForSingleObject(event, 20 ms)` instead of polling via `time.sleep(2 ms)` (eliminating up to `2.94 ms` sleep polling quantization while remaining non-blocking on idle via the `20 ms` timeout). If `Initialize` with `EVENTCALLBACK` returns an error on legacy drivers, automatically fall back to non-event `AUDCLNT_STREAMFLAGS_LOOPBACK` polling.
2. **Silent Render Keeper (`WasapiSilentRenderKeeper`)**: Windows stops pushing loopback packets whenever no audio session is rendering to the target endpoint **[LB-8, LB-9]**. Maintaining a tiny companion shared-mode `IAudioClient` + `IAudioRenderClient` (`IID_IAUDIO_RENDER_CLIENT = {F294ACFC-3146-4483-A7BF-ADDCA7C260E2}`) that feeds zero-cost `AUDCLNT_BUFFERFLAGS_SILENT` packets keeps the endpoint's hardware DMA clock running continuously (`480` frames every `10.000 ms`) during silence, preventing startup packet starvation and `DATA_DISCONTINUITY` storms when speech or playback begins. If opening the keeper client fails (e.g., exclusive-mode contention or policy block), degrade gracefully without failing loopback capture.
3. **Full Packet Metadata (`LoopbackPacket`)**: Preserve `flags` (`AUDCLNT_BUFFERFLAGS_DATA_DISCONTINUITY = 0x1`, `AUDCLNT_BUFFERFLAGS_SILENT = 0x2`), `dev_pos` (`pu64DevicePosition`), and `qpc_ns` (`pu64QPCPosition * 100`) alongside decoded mono float32 samples. Note: under loopback mode, a burst with `SILENT` or zero-packet periods during idle no longer tears the timeline when `WasapiSilentRenderKeeper` is active.

---

### 3.3 Second-Order Producer Timing DLL (`PacketTimingDll`) — **[LB-4]**

As shown in Section 2.2, user-space packet arrival wake times exhibit `±1.7..±2.5 ms` OS scheduling jitter even when the underlying hardware QPC interval is rock-solid (`9.983..10.016 ms`). Following Fons Adriaensen (2005) **[LB-4]**, a second-order Delay-Locked Loop filters noisy arrival times into a jerk-free local clock model $(t_0, t_1, e_2)$ at packet cadence $F_{\text{pkt}} = f_{\text{src}} / P_{\text{pkt}}$ (`100 Hz` for `480`-frame packets @ `48 kHz`):

$$\omega_{\text{dll}} = \frac{2\pi B_{\text{dll}}}{F_{\text{pkt}}}, \qquad b = \sqrt{2}\,\omega_{\text{dll}}, \qquad c = \omega_{\text{dll}}^2$$

For bandwidth $B_{\text{dll}} = 0.25\text{ Hz}$ ($\zeta = 1/\sqrt{2}$, critical Butterworth damping, settling jitter from `±2.5 ms` down to `< 0.1 ms`):
1. **First Packet Initialization**:
   $$t_0 \leftarrow t_{\text{pkt}}, \qquad e_2 \leftarrow \frac{P_{\text{pkt}}}{f_{\text{src}}}, \qquad t_1 \leftarrow t_0 + e_2$$
2. **Each Subsequent Packet ($P_{\text{pkt}}$ frames at monotonic timestamp $t_{\text{pkt}}$)**:
   $$e_t = t_{\text{pkt}} - t_1, \qquad t_0 \leftarrow t_1, \qquad t_1 \leftarrow t_1 + b\,e_t + e_2, \qquad e_2 \leftarrow e_2 + c\,e_t$$

When `AUDCLNT_BUFFERFLAGS_DATA_DISCONTINUITY` occurs or a long packet pause exceeds `3 * nominal_period`, reset the DLL phase cleanly ($t_0 \leftarrow t_{\text{pkt}}$, $t_1 \leftarrow t_{\text{pkt}} + e_2$) rather than letting a jump corrupt the period estimator $e_2$. Wait-free preference uses `qpc_s = pu64QPCPosition * 1e-7` when valid, or `time.perf_counter()` fallback for mocks/non-QPC streams.

---

### 3.4 Sawtooth-Free Fill Estimator & Critically-Damped PI Controller (`ClockDriftController`) — **[LB-5]**

Per Adriaensen (2012) **[LB-5]**, discrete producer packets of size $P_{\text{pkt}}$ (`480` frames) create a `±P_pkt/2` sawtooth if you only inspect `ring.available_read()`. Because the resampler itself integrates rate offset into sample position (`1 / s`), steady-state zero delay error under constant clock skew requires one more integrator — a **Type-II PI control loop**:

1. **Sawtooth-Free Continuous Fill Estimate at Consumer Time $t_{\text{cons}}$**:
   $$f_{\text{pkt}} = \operatorname{clamp}\!\left(\frac{t_{\text{cons}} - t_0}{\max(10^{-4},\; t_1 - t_0)},\; 0.0,\; 1.5\right)$$
   $$\hat{L}(t_{\text{cons}}) = \left(L_{\text{ring}} + f_{\text{pkt}}\,P_{\text{pkt}} + L_{\text{res}}\right)\cdot \frac{f_{\text{dst}}}{f_{\text{src}}}$$
   where $L_{\text{ring}}$ is unread samples in `SpscRingBuffer` and $L_{\text{res}}$ is unread fractional source samples inside `VariableRateResampler`.
2. **Causal Target Fill Calibration**:
   $$\Delta_{\text{target}} = C_{\text{unit}} + J_{\text{guard}} + P_{\text{pkt,dst}}$$
   With $C_{\text{unit}} = 279\text{ spl}$ (`5.81 ms`), $J_{\text{guard}} = 240\text{ spl}$ (`5.0 ms` OS wake jitter guard), and $P_{\text{pkt,dst}} = 480\text{ spl}$ (`10.0 ms`), $\Delta_{\text{target}} = 999\text{ spl}$ yields a mean post-read ring fill of `~480 spl` (`10.0–12.9 ms` total buffering latency) while keeping minimum post-read ring margin `> 80 spl` even under `±2.5 ms` random scheduling jitter.
3. **Dual-Bandwidth Critically-Damped PI Update**:
   $$e[n] = \hat{L}(t_{\text{cons}}) - \Delta_{\text{target}}, \qquad \omega_n = 2\pi B_{\text{loop}}$$
   $$k_p = \frac{\sqrt{2}\,\omega_n}{f_{\text{dst}}}, \qquad k_i = \frac{\omega_n^2}{f_{\text{dst}}}, \qquad T_b = \frac{N_{\text{out}}}{f_{\text{dst}}}$$
   $$z_{\text{int}}[n] = \operatorname{clamp}\!\left(z_{\text{int}}[n-1] + k_i\,T_b\,e[n],\; -\delta_{\max},\; +\delta_{\max}\right)$$
   $$\delta r[n] = \operatorname{clamp}\!\left(k_p\,e[n] + z_{\text{int}}[n],\; -\delta_{\max},\; +\delta_{\max}\right)$$
   - **Acquisition Bandwidth (`0..3.0 s`)**: $B_{\text{init}} = 0.25\text{ Hz}$ locks crystal ppm offset within ~2 seconds.
   - **Steady-State Bandwidth (`> 3.0 s`)**: $B_{\text{steady}} = 0.05\text{ Hz}$ **[LB-5]** rejects noisy OS wake fluctuations while tracking crystal temperature drift (`±0.1..5 ppm/min`) seamlessly inside $\delta_{\max} = \pm 5000\text{ ppm}$ (`±0.005`).
   - Effective continuous resampling ratio applied by `VariableRateResampler`: $r[n] = \frac{f_{\text{src}}}{f_{\text{dst}}} \cdot (1 + \delta r[n])$.

**Verified 30-Second Clock-Skew Simulation (`480`-spl @ `10 ms ± 2.5 ms` jitter vs `44.1->48 kHz` consumer `278/279` spl)**:

| True Speaker Skew | Underruns | Hard Skips | Tracked PPM (8–30 s Mean / Final) | Mean Fill Error | Max Abs Fill Error | Min Post-Read Margin | Mean Buffering Latency |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `0.0 ppm` | **`0`** | **`0`** | `-3.67 / -3.49 ppm` | `+1.5 spl` | `105.6 spl` | `81 spl` | `12.94 ms` |
| `+50.0 ppm` | **`0`** | **`0`** | `+46.18 / +43.17 ppm` | `+1.4 spl` | `120.2 spl` | `107 spl` | `12.94 ms` |
| `-50.0 ppm` | **`0`** | **`0`** | `-54.02 / -54.50 ppm` | `+1.6 spl` | `113.7 spl` | `85 spl` | `12.94 ms` |
| `+200.0 ppm` | **`0`** | **`0`** | `+196.91 / +196.09 ppm` | `+1.3 spl` | `119.4 spl` | `111 spl` | `12.93 ms` |
| `-200.0 ppm` | **`0`** | **`0`** | `-204.43 / -202.00 ppm` | `+2.0 spl` | `108.4 spl` | `96 spl` | `12.95 ms` |
| `+500.0 ppm` | **`0`** | **`0`** | `+498.23 / +496.73 ppm` | `+0.8 spl` | `100.6 spl` | `104 spl` | `12.92 ms` |
| `-500.0 ppm` | **`0`** | **`0`** | `-505.53 / -503.96 ppm` | `+2.5 spl` | `113.0 spl` | `100 spl` | `12.96 ms` |

---

### 3.5 Variable-Ratio Resampler Trade-Off (`VariableRateResampler`) — **[LB-6, LB-7]**

Unlike rational fixed-ratio polyphase resampling (`StreamingResampler`, rational $L/M$), clock-drift compensation requires continuous, sub-ppm-adjustable fractional step $s = \frac{f_{\text{src}}}{f_{\text{dst}}}(1 + \delta r)$ every block. Two canonical families were benchmarked side-by-side at `+150 ppm` (`48 kHz`):
1. **Lagrange Polynomial Farrow Structures **[LB-7]*** (`4`-tap cubic vs `6`-tap 5th-order): simple coefficients, zero lookup table, but stopband attenuation degrades steeply above `6–8 kHz`.
2. **Smith & Gossett (1984) Linearly-Interpolated Kaiser Polyphase Table **[LB-6]*** (`P = 256` sub-phases + guard row `P`, `K = 16` taps, Kaiser $\beta = 8.5$, normalized cutoff $f_c = 0.90 \cdot \min(1, f_{\text{dst}}/f_{\text{src}})$): rows pre-normalized to exact unity DC gain, interpolated between adjacent phases $p_0, p_0+1$ with fractional weight $\alpha \in [0, 1)$.

**Verified Empirical Trade-Off Benchmark (`+150 ppm`, `48 kHz`, `278`-sample block on target Windows workstation)**:

| Frequency / Cost Metric | 4-Tap Cubic Farrow **[LB-7]** | 6-Tap 5th-Order Farrow **[LB-7]** | Smith & Gossett `(P=256, K=16)` **[LB-6]** |
| :--- | :---: | :---: | :---: |
| `1,000 Hz` SNR | `106.09 dB` | `141.97 dB` | **`90.90 dB`** |
| `4,000 Hz` SNR | `58.15 dB` | `83.23 dB` | **`87.48 dB`** |
| `8,000 Hz` SNR | `34.67 dB` *(below 45 dB ERLE)* | `48.23 dB` | **`86.37 dB`** |
| `12,000 Hz` SNR | `21.58 dB` | `28.97 dB` | **`86.86 dB`** |
| **Per-Block Median / p95 Latency** | `18.3 µs` / `28.7 µs` | `53.1 µs` / `68.2 µs` | **`25.0 µs` / `29.9 µs` (`0.43%` of 5.8 ms budget)** |

**Decision**: **Smith & Gossett (`P=256, K=16`, Kaiser $\beta=8.5$, $f_c=0.90$)** wins decisively — it delivers `> 86 dB` SNR across `1–12 kHz` (far above AEC's `45 dB` ERLE limit and well ahead of `6`-tap Farrow above `3.5 kHz`) at **less than half the CPU time** of `6`-tap Farrow (`25.0 µs` vs `53.1 µs`). A `float64` phase accumulator ensures sub-nanosecond precision across multi-hour streaming sessions.

---

## 4. Failure Modes, Causality Budget & Stability Guards

1. **Causality Budget Verification**:
   - Acoustic + DAC/ADC + browser/OS path delay on open speakers sits well above `15–90 ms` (or minimum DAC shared buffer `10–22 ms` + acoustic flight), whereas our loopback buffering sits at `10.0–12.9 ms` mean latency (`target_fill = unit + 240 + pkt_frames`). Note: for exotic zero-latency hardware electrical loopbacks `< 10 ms`, `J_guard` (`5.0 ms`) + single `pkt_frames` (`10 ms`) represents the physical minimum needed to absorb Windows `10 ms` shared-mode bursts without underruns.
2. **Startup Priming & Anti-Windup**:
   - Until `avail_src >= unit + jitter_guard + 0.5 * pkt_frames` and the timing DLL has initialized on its first packet, `LoopbackClockSynchronizer` reports that it is priming, the reference stays silent and the PI integrator stays frozen at `0.0` (anti-windup).
3. **Catastrophic Stall / Sleep-Wake Recovery**:
   - If the OS suspends the loopback thread longer than the buffer cushion (`avail_src < needed_src`), `LoopbackClockSynchronizer` drops the primed state, counts `underrun_count`, reports an underrun and primes again before it resumes, so there are no piecemeal partial slips.
   - Conversely, if the DSP consumer pauses and the ring still exceeds `emergency_max = max(0.125 s * src_rate, 8 * pkt_frames, 1.5 * prime_threshold)` after a block was read, an emergency trim resets fill to `prime_threshold` minus the source samples of that block and increments `hard_skip_count`.
4. **Lock-Free SPSC Thread Isolation**:
   - The capture thread (`LoopbackCaptureLink`) hands each packet to `LoopbackClockSynchronizer`, which writes the raw mono source samples into its `SpscRingBuffer` and only then swaps in an immutable `PacketTimingSnapshot`.
   - The consumer (the DSP worker thread) alone uses `PacketTimingDll`, `ClockDriftController`, `VariableRateResampler` and the pre-allocated scratch buffer (`ScratchBuffer`), so no state is written from two threads and the audio DSP loop takes no lock.
5. **Streams and test fakes**:
   - `ILoopbackStream` has one read method that returns a `LoopbackPacket`; the WASAPI stream and the test fakes implement it.

---

## 5. Direct Mapping to Simply Voice Classes, Modules & Architecture Rules

Strictly conforms to `tests/architecture/dependency_rules/dependency_rules.py` (`src.dsp_math` imports only `src.dsp_core`) and `tests/architecture/test_module_layout.py` (strict one class per file and folder):

| File Path | Class Name | Role / Responsibility | Literature Mapping |
| :--- | :--- | :--- | :--- |
| `src/dsp_math/clock_drift_constants/clock_drift_constants.py` | `ClockDriftConstants` | Encapsulated Smith-Gossett table dims, Kaiser $\beta$, DLL/PI bandwidths, ppm bounds, jitter guard | **[LB-4, LB-5, LB-6]** |
| `src/dsp_math/packet_timing_dll/packet_timing_dll.py` | `PacketTimingDll` | 2nd-order Adriaensen DLL filtering packet timestamps (`QPC`/monotonic) with discontinuity reset | **[LB-4]** |
| `src/dsp_math/clock_drift_controller/clock_drift_controller.py` | `ClockDriftController` | Sawtooth-free continuous fill estimator & dual-bandwidth critically-damped PI drift controller | **[LB-5]** |
| `src/dsp_math/variable_rate_resampler/variable_rate_resampler.py` | `VariableRateResampler` | Smith-Gossett (`P=256, K=16`) variable-ratio FIR resampler with `float64` phase & pre-allocated scratch | **[LB-6, LB-1]** |
| `src/audio/{loopback_packet, loopback_diagnostics, wasapi_silent_render_keeper, wasapi_loopback_stream, loopback_reference_service}/` | `LoopbackPacket`, `LoopbackDiagnostics`, `WasapiSilentRenderKeeper`, `WasapiLoopbackStream`, `LoopbackReferenceService` (one folder each) | Event-driven WASAPI capture + silent render keeper + consumer-side ASRC pull + diagnostic snapshot | **[LB-8, LB-9]** |
| `src/audio/{loopback_clock_synchronizer, loopback_capture_link}/` | `LoopbackClockSynchronizer`, `LoopbackCaptureLink` (one folder each) | Capture thread and reconnect; ring, timing, drift control and resampler behind one object | **[LB-4, LB-5, LB-6]** |
| `src/api/engine_control_controller/engine_control_controller.py` | `EngineControlController` *(via `m_get_loopback_service().m_get_status_dict()`)* | Surfaces `drift_ppm`, `fill_ms`, `target_fill_ms`, `underrun_count`, `hard_skip_count`, `discontinuity_count`, `event_driven`, `silent_keeper_active`, `primed` cleanly on `GET /api/state` | Observability |
