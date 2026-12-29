# DSP Research Dossier: Real-Time Voice Activity Detection (VAD) & Low-Latency Event Hook Broadcasting

> **SUPERSEDED (2026-12-09)**: the standalone `vad_hook` node described below was never built. Voice-activity detection shipped as the `speech_gate` node (`src/dsp_nodes/speech_gate/`, research: [`neural_vad_gate.md`](./neural_vad_gate.md)). This file stays as the heuristic-runner / FSM / hangover bibliography (VAD-1..7); code paths below predate the one-class-per-directory refactor and are historical. The multi-client hook was built as Task 13-003 on 2026-12-17: `VadHookBroadcasterService` (`src/api/vad_hook_broadcaster_service/`) serves `/api/hooks/vad/stream`, and `VadHookController` serves `/api/hooks/vad/status` and `/api/hooks/vad/test`; its SSE layer is shared with M04 (see [`telemetry_streaming_and_metering.md`](./telemetry_streaming_and_metering.md)). The detector formula of the shipped heuristic backend is in section 2.4; sections 2.1-2.3 and 3-5 are the original proposal.

> **Target Simply Voice Node**: `VoiceActivityHookNode` (`vad_hook`, `src/dsp_nodes/vad_hook/node.py`) + `IVoiceActivitySource` (`src/dsp_core/i_voice_activity_source/i_voice_activity_source.py`) + `VadHookBroadcasterService` (`src/api/vad_hook_stream.py`) — Milestone 13 (`Task 13-001`)  
> **Status**: Proposal; the `vad_hook` node was not built (see the note above and section 2.4)

---

## 1. Verified Bibliography (Academic Papers, Standards & Specialist Authorities)

| # | Authors / Authority | Title & Venue | Verified DOI / Canonical URL |
| :- | :--- | :--- | :--- |
| **[VAD-1]** | A. Benyassine, E. Shlomot, H.-Y. Su, D. Massaloux, C. Lamblin, J.-P. Petit (1997) | *ITU-T Recommendation G.729 Annex B: A Silence Compression Scheme for Use with G.729 Optimized for V.70 Digital Simultaneous Voice and Data Applications*, **IEEE Communications Magazine**, vol. 35, no. 9, pp. 64–73 | [doi.org/10.1109/35.620527](https://doi.org/10.1109/35.620527) |
| **[VAD-2]** | J. Sohn, N. S. Kim, W. Sung (1999) | *A Statistical Model-Based Voice Activity Detection*, **IEEE Signal Processing Letters**, vol. 6, no. 1, pp. 1–3 (Likelihood-Ratio Test & Hangover HMM) | [doi.org/10.1109/97.736233](https://doi.org/10.1109/97.736233) |
| **[VAD-3]** | M. H. Moattar, M. M. Homayounpour (2009) | *A Simple but Efficient Real-Time Voice Activity Detection Algorithm*, **17th European Signal Processing Conference (EUSIPCO 2009)**, pp. 2549–2553 (3-feature real-time VAD: short-term energy, spectral flatness, most dominant frequency component) | [eurasip.org/Proceedings/Eusipco/Eusipco2009](https://www.eurasip.org/Proceedings/Eusipco/Eusipco2009/contents/papers/1569192958.pdf) |
| **[VAD-4]** | R. Martin (2001) | *Noise Power Spectral Density Estimation Based on Optimal Smoothing and Minimum Statistics*, **IEEE Trans. Speech and Audio Processing**, vol. 9, no. 5, pp. 504–512 | [doi.org/10.1109/89.928915](https://doi.org/10.1109/89.928915) |
| **[VAD-5]** | J. Ramírez, J. C. Segura, C. Benítez, Á. de la Torre, A. Rubio (2004) | *Efficient Voice Activity Detection Algorithms Using Long-Term Speech Information*, **Speech Communication**, vol. 42, no. 3–4, pp. 271–287 (Long-term SNR & hangover window design) | [doi.org/10.1016/j.specom.2003.10.002](https://doi.org/10.1016/j.specom.2003.10.002) |
| **[VAD-6]** | ITU-T Rec. P.56 / P.340 | *Objective Measurement of Active Speech Level* (P.56) & *Transmission Parameters for Hands-Free Terminals* (P.340) — speech passband `300–3400 Hz`, activity hangover time `200 ms` | [itu.int/rec/T-REC-P.56](https://www.itu.int/rec/T-REC-P.56) · [itu.int/rec/T-REC-P.340](https://www.itu.int/rec/T-REC-P.340) |
| **[VAD-7]** | WHATWG / W3C HTML Living Standard | *Server-Sent Events (`text/event-stream`)* — standard unidirectional HTTP/1.1 low-latency event push protocol with named events, monotonic `id:`, and native reconnect (`Last-Event-ID`) | [html.spec.whatwg.org/multipage/server-sent-events.html](https://html.spec.whatwg.org/multipage/server-sent-events.html) |

---

## 2. Mathematical & Algorithmic Foundations

### 2.1 Zero-Alteration Pass-Through Observer Invariant
- `VoiceActivityHookNode` is a **pure signal observer**:
  $$y[n] = x[n] \quad \forall n$$
- It adds **zero samples of audio latency** to the vocal signal path and never mutates the audio buffer. Users can place it anywhere in the DAG (recommended downstream of `aec → gate → hpf` so speaker echo, room hum, and desk thumps are already suppressed before speech detection).

### 2.2 Multi-Feature Real-Time Speech Detector — **[VAD-1, VAD-3, VAD-4, VAD-6]**
A pure amplitude threshold (like a basic noise gate) fails for **Push-to-Talk (PTT) key-press emulation** because mechanical keyboard clicks, desk bumps, breath pops, and PC fan surges cross amplitude thresholds and trigger spurious key presses. Like **ITU-T G.729B [VAD-1]** and **Moattar & Homayounpour [VAD-3]**, the proposal combines several cheap features. **[VAD-3]** uses short-term energy, spectral flatness and the most dominant frequency component; this proposal takes energy and flatness from it and puts a speech-band ratio of its own in place of the third. The **three complementary zero-allocation features** are computed over a speech-band sidechain (`300–3400 Hz`, 4th-order Butterworth HPF + 2nd-order Butterworth LPF via `src/dsp_math/biquad_designer/biquad_designer.py` & `BiquadSosCascade`, **[VAD-6]**):

1. **Speech-Band Energy & Adaptive SNR ($\text{SNR}_{\text{sb}}$)** — **[VAD-1, VAD-4]**:
   - Compute full-band RMS $L_{\text{full}}$ and speech-band (`300–3400 Hz`) RMS $L_{\text{sb}}$ in dBFS using `LevelMeter` (`src/dsp_math/`).
   - Track the stationary background noise floor $\hat{F}_{\text{amb}}$ using `SubWindowMinimum` (`src/dsp_math/`, Martin 2001 **[VAD-4]**) updated only during low-variance stationary windows (`spread < 9.0 dB`, `mean <= -30.0 dBFS`):
     $$\text{SNR}_{\text{sb}} = L_{\text{sb}} - \hat{F}_{\text{amb}}$$
   - Speech requires both absolute level $L_{\text{sb}} \ge T_{\text{abs}}$ (default `-45.0 dBFS`) and relative SNR $\text{SNR}_{\text{sb}} \ge T_{\text{snr}}$ (default `8.0 dB`).

2. **Speech-Band Energy Ratio ($\text{SBR}$)** — project choice, no source:
   - Ratio of energy inside the vocal core (`300–3400 Hz`) to total broadband energy:
     $$\text{SBR} = \frac{E_{\text{sb}}}{E_{\text{full}} + \varepsilon} \in [0, 1]$$
   - Desk thumps and sub-bass rumble concentrate below `250 Hz` ($\text{SBR} < 0.25$); high-frequency hiss/cymbal bleed concentrates above `4 kHz`. Human speech vowels and formants consistently yield $\text{SBR} \ge 0.35$.

3. **Spectral Flatness Measure ($\text{SFM}$) & Zero-Crossing Rate ($\text{ZCR}$)** — **[VAD-1, VAD-3]**:
   - Over a `512`-sample (`10.67 ms @ 48 kHz`) Hann-windowed `rfft` frame via `FftEngine` & `WindowFactory` (`src/dsp_math/`) restricted to speech bins $k \in [k_{300}, k_{3400}]$:
     $$\text{SFM} = \frac{\exp\!\left(\frac{1}{K}\sum_{k} \ln(P[k] + \varepsilon)\right)}{\frac{1}{K}\sum_{k} P[k] + \varepsilon} \in [0, 1]$$
     $$\text{SFM}_{\text{dB}} = 10 \log_{10}(\max(\text{SFM}, 10^{-10}))$$
   - Voiced speech has strong harmonic formants ($\text{SFM} \ll 1$, typically $\text{SFM}_{\text{dB}} < -6\text{ dB}$), whereas broadband stationary noise (fans, AC, mic self-noise) approaches white noise ($\text{SFM} \to 1$, $\text{SFM}_{\text{dB}} \approx -1\text{ to }-3\text{ dB}$).
   - **Zero-Crossing Rate ($\text{ZCR}$)** over the speech-band signal provides a fast secondary check: speech lies in $\text{ZCR} \in [0.01, 0.35]$ crossings/sample at `48 kHz` (`480–16,800` crossings/s), rejecting DC thumps and ultrasonic whine.

4. **Composite Speech Confidence ($C_{\text{vad}} \in [0, 1]$)**:
   - Proposed, not built (see section 2.4). Smoothly combines normalized SNR margin, SBR score, and harmonic tonality ($1 - \text{SFM}$), exposed in telemetry and hook events so external clients can also inspect speech confidence:
     $$C_{\text{vad}} = \operatorname{clamp}\!\left(0.50 \cdot \sigma_{\text{snr}} + 0.25 \cdot \sigma_{\text{sbr}} + 0.25 \cdot \sigma_{\text{sfm}}, \; 0.0, \; 1.0\right)$$
   - A frame is classified as **frame-speech** when $L_{\text{sb}} \ge T_{\text{abs}}$, $\text{SNR}_{\text{sb}} \ge T_{\text{snr}}$, $\text{SBR} \ge T_{\text{sbr}}$, and $\text{SFM} \le T_{\text{sfm}}$.

### 2.3 Four-State PTT-Safe Hysteresis, Onset Debounce & Hangover FSM — **[VAD-2, VAD-5, VAD-6]**
For triggering external button presses (e.g., holding a Push-to-Talk key in games), naive frame-by-frame decisions cause two catastrophic UX failures: **(a) transient false triggers** from keyboard/mouse clicks, and **(b) rapid key chattering** between syllables. We solve both with a 4-state deterministic FSM:

- **`SILENT`** (`active = False`): Waiting for frame-speech evidence. When speech is detected, transitions to `ONSET_DEBOUNCE` and resets `onset_samples = 0`.
- **`ONSET_DEBOUNCE`** (`active = False`): Requires continuous (or majority) frame-speech for `onsetMs` (default **`40 ms`**, range `0–150 ms`).
  - Mechanical keyboard clicks last `5–18 ms` and drop back to `SILENT` without ever emitting `active = True`!
  - Real speech syllables exceed `40 ms` and transition to `ACTIVE`, immediately emitting an edge event (`active = True`, `reason = "speech_start"`).
- **`ACTIVE`** (`active = True`): Speech is ongoing. Tracks `active_samples` to enforce `minHoldMs` (default **`200 ms`**). When frame energy drops below close hysteresis ($L_{\text{sb}} < T_{\text{abs}} - H$ or $\text{SNR}_{\text{sb}} < T_{\text{snr}} - H$, where $H = \text{hysteresisDb}$, default **`4.0 dB`**), transitions to `HANGOVER`.
- **`HANGOVER`** (`active = True`): Holds `active = True` for `max(hangoverMs, remaining_min_hold)` (default **`350 ms`**, ITU-T P.56 minimum `200 ms` **[VAD-6]**; Ramírez et al. **[VAD-5]**).
  - If speech resumes before hangover expires, returns immediately to `ACTIVE` without releasing the PTT button.
  - When hangover expires, transitions to `SILENT` and immediately emits an edge event (`active = False`, `reason = "speech_end"`).

### 2.4 As built: `HeuristicVadRunner` (`src/dsp_nodes/speech_gate/heuristic_vad_runner/`)
The model-free backend of the `speech_gate` node scores one `320`-sample hop (`20 ms @ 16 kHz`) with a periodic Hann window, zero-padded to a `512`-point `rfft`. With the bins of `300-3400 Hz` and $\varepsilon = 10^{-20}$:
- $P = \operatorname{mean}_k |X[k]|^2$. If $P \le 10^{-12}$, then $p = 0$ and the noise floor is not updated.
- $\text{SFM} = \exp\!\left(\operatorname{mean}_k \ln(|X[k]|^2 + \varepsilon)\right) / (P + \varepsilon)$, $\quad \text{tonality} = \operatorname{clamp}\!\left((0.45 - \text{SFM}) / (0.45 - 0.10), 0, 1\right)$.
- $F$ is the minimum of $P$ over sub-windows of `25` hops (`0.5 s`, current and previous), $\text{SNR} = 10\log_{10}\!\left((P + \varepsilon)/(F + \varepsilon)\right)$, $\quad s = \operatorname{clamp}\!\left((\text{SNR} - 3) / (12 - 3), 0, 1\right)$.
- $p = \text{tonality} \cdot s$.

There is no band-energy ratio and no weighted sum. No literature source is recorded for the constants (`SpeechGateConstants`). Whispers are unvoiced and are under-detected.

---

## 3. Failure Modes & Stability Guards (PTT Stuck-Key Prevention)

| Failure Mode | Cause | Mandatory Guard |
| :--- | :--- | :--- |
| **Stuck PTT Key on Node Bypass / Removal** | User disables or deletes `vad_hook` while `active == True`. | `VoiceActivityHookNode.set_enabled(False)` and `VadHookBroadcasterService` immediately emit `active: false` (`reason: "node_bypassed"` or `"node_removed"`). |
| **Stuck PTT Key on Audio Engine Stop / Crash** | Audio stream stops or server shuts down while `active == True`. | `AudioEngineService.stop()` & `HttpControlServerService.stop()` invoke `broadcaster.force_inactive("engine_stopped")` before closing SSE sockets; clients also treat missing heartbeats (`> 2.5 × broadcastRateMs`) as `active = False`. |
| **Nagle Buffering Latency (40–200 ms jitter)** | Default TCP Nagle algorithm coalesces small SSE JSON chunks. | `SimplyVoiceHttpRequestHandler` sets `socket.TCP_NODELAY = 1` on `/api/hooks/vad/stream` connections, delivering edge transitions in `< 5 ms`. |
| **Slow / Hung Client Stalling DSP Thread** | A connected external script stops reading its HTTP socket. | Strictly decoupled: DSP writes to a lock-free latest-state / bounded ring; `VadHookBroadcasterService` fans out to per-client bounded queues (`maxsize = 32`, drop-oldest on overflow) on the HTTP server thread. Zero locks or I/O ever touch the audio thread. |
| **Mechanical Keyboard Click False Triggers** | High-peak `5–18 ms` transients cross amplitude threshold. | `onsetMs = 40 ms` debounce + `300–3400 Hz` speech-band filter + `sfmThreshold` rejects broadband impulsive clicks. |
| **Audition Shadow Clone Double-Broadcast** | Solo-auditioning `vad_hook` runs a shadow clone in `AuditionShadowPool`. | Only the **Master DAG primary instance** (`is_shadow = False`) is wired to `VadHookBroadcasterService`; shadow clones run in silent analysis mode (`broadcast_enabled = False`) so solo auditioning never double-fires external hooks. |

---

## 4. Specialist-Recommended Default Settings Matrix

| Scenario / Preset (`VadPresetId`) | `thresholdDb` | `snrThresholdDb` | `hysteresisDb` | `onsetMs` | `hangoverMs` | `minHoldMs` | `sfmThreshold` | Target Use Case |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`gaming_ptt` (Factory Default)** | `-44.0 dB` | `8.0 dB` | `4.0 dB` | `40 ms` | `350 ms` | `200 ms` | `0.65` | Game Push-to-Talk emulation; rejects clicks, smooth word tails |
| **`noisy_keyboard`** | `-38.0 dB` | `11.0 dB` | `5.0 dB` | `60 ms` | `400 ms` | `220 ms` | `0.55` | Mechanical switches + PC fans; strict click & broadband rejection |
| **`sensitive_whisper`** | `-52.0 dB` | `5.5 dB` | `3.5 dB` | `25 ms` | `450 ms` | `200 ms` | `0.75` | Late-night quiet speech / whispers in treated room |
| **`fast_trigger`** | `-42.0 dB` | `8.0 dB` | `3.5 dB` | `20 ms` | `200 ms` | `120 ms` | `0.65` | Ultra-low-latency callouts & tight PTT release |

---

## 5. Direct Mapping to Simply Voice Classes

- **Contracts (`src/dsp_core/`)**:
  - `NodeIds.VAD_HOOK = "vad_hook"` (`src/dsp_core/node_ids/node_ids.py`)
  - `VoiceActivityEvent` (`src/dsp_core/voice_activity_event/voice_activity_event.py`) — immutable event DTO (`active`, `state`, `confidence`, `snr_db`, `level_dbfs`, `reason`, `seq`, `timestamp_ns`, `node_id`)
  - `IVoiceActivitySource(ABC)` (`src/dsp_core/i_voice_activity_source/i_voice_activity_source.py`) — DIP capability interface (`consume_vad_events() -> list[VoiceActivityEvent]`, `get_vad_snapshot() -> VoiceActivityEvent`)
- **DSP Node Package (`src/dsp_nodes/vad_hook/`)** (one class per file per S4 library rules):
  - `VadState(Enum)` & `VadPresetId(Enum)` & `VadEventReason(Enum)` (`enums.py`)
  - `VadHookConstants` & `VadHookParamKeys` & `VadPresetCatalog` (`constants.py`)
  - `VoiceActivityFeatureExtractor` (`feature_extractor.py`) — reuses `BiquadDesigner`, `BiquadSosCascade`, `FftEngine`, `WindowFactory`, `LevelMeter`, `SubWindowMinimum` from `src/dsp_math/`
  - `VoiceActivityStateMachine` (`state_machine.py`) — 4-state `SILENT / ONSET_DEBOUNCE / ACTIVE / HANGOVER` FSM
  - `VoiceActivityHookNode(AudioNode, IVoiceActivitySource)` (`node.py`)
- **API Broadcast Microservice (`src/api/`)**:
  - `VadHookBroadcasterService` (`src/api/vad_hook_stream.py`) — multi-client SSE fan-out, `TCP_NODELAY`, heartbeat timer, fail-safe `force_inactive()`
  - `VadHookController` (`src/api/controllers.py`) — `GET /api/hooks/vad/status`, `POST /api/hooks/vad/test`
  - `SimplyVoiceHttpRequestHandler` (`src/api/server.py`) — streams `GET /api/hooks/vad/stream` (`text/event-stream`)
