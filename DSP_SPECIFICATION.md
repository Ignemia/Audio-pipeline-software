# Simply Voice DSP Specification

This document details the mathematical models, parameter ranges, operational equations, and signal flow for every processing node in Simply Voice.

> **Mandatory Research Grounding**: Every filter's architecture, mathematical equations, stability guards, and scenario-specific defaults in this specification MUST be grounded in peer-reviewed academic papers and trustworthy specialist documentation archived in [`docs/dsp_research/README.md`](./docs/dsp_research/README.md).

---

## 1. Global Signal Representation

- **Data Format**: 32-bit floating point (`float32`), single-channel **mono**.
- **Nominal Range**: $[-1.0, +1.0]$ corresponding to $[-\infty\text{ dBFS}, 0\text{ dBFS}]$.
- **Internal Sample Rate ($f_s$)**: always $48{,}000\text{ Hz}$. Devices keep their own rate and go through the resampler; another internal rate in older settings becomes $48{,}000\text{ Hz}$ (schema 10).
- **Ready-made setups**: `UsageProfileCatalog` holds the only list; the settings name the one in use (`usage_profile`). Schema 12 drops `active_overarching`, the preset of the former second list. No value of a node changes in that upgrade; where such a preset had replaced a setup, the answer becomes `skipped` (**Custom** on the page). An import skips the key and says so.
- **Engine Block Size (`BufferSizePreset`)**: Power-of-two block sizes `64, 128, 256, 512, 1024, 2048, 4096, 8192` samples (`1.33 ms`–`170.67 ms` at $48\text{ kHz}$). Automatically matched to the selected microphone's native host period (`BufferSizePreset.s_ForLatency`, e.g. `512` samples for a `10 ms` WASAPI shared-mode mic) on fresh install and ad hoc whenever the input device changes, while always allowing manual override via the Settings slider. Engine, browser monitor, hardware output, and loopback SPSC rings scale cleanly up to `8192`-sample blocks.
- **Node Configuration Hierarchy**: Every node supports **Basic Mode** (safe, constrained macro-controls) and **Advanced Mode** (unrestricted low-level DSP parameters). Switching modes on the Settings tab (saved with **OK**) propagates to all nodes in the pipeline; switching modes within an individual node popup applies exclusively to that specific node instance.

### 1.1 Live Parameter Application, Atomic Batches & Fault Containment (All Nodes)

Every node inherits the same parameter and fault contract from `AudioNode` (`src/dsp_core/audio_node/audio_node.py`); it is what makes live slider drags safe while audio is flowing (M12 Task 12-002B Part 3a):

- **Single writer**: node parameters are mutated only on the DSP worker thread, through `INodeCommandExecutor` (`src/audio/i_node_command_executor/i_node_command_executor.py`) — see [`ARCHITECTURE.md`](./ARCHITECTURE.md) §2. Control-thread setters that resized detector windows or adaptive-filter partitions mid-block were the root cause of `KD-004`.
- **Validate-then-commit batches**: `m_apply_parameter_batch(params, enabled=None, mode=None) -> ServiceResult[bool]` first runs `m_validate_parameter_batch()` (every key, in order, through the node's `m_validate_parameter()`) and only then mutates. A rejected batch returns the first error and leaves every parameter and all DSP state untouched. Settings documents follow the same rule: `PUT /api/settings` runs `m_validate_parameter_batch()` for every node and answers `400` before saving, while startup and import hydration (`SettingsRuntimeHydrator`) apply the keys one at a time when a node rejects its batch, keep every key that succeeds with the saved enabled/mode, and report the others as a `MSG_SAVED_PARAMS_REJECTED` warning. A node that raises is reported and the remaining nodes are still applied. Keys that fail validation are also removed from the stored document at startup and on import (`m_strip_invalid_params`), so a later full save is not refused; keys that fail only on apply (for example a missing model) stay saved. A batch counts as one change: `AudioNode.m_get_param_version()` goes up once at its end (`NodeParameterStore` counts nothing while its `__m_batch_depth` is above 0), so audition shadow clones re-sync once per batch instead of once per key.
- **Pre-validating nodes (all implemented nodes, Task 12-003)**: every implemented node overrides `m_validate_parameter()` with a side-effect-free check that shares its parser with `m_set_parameter()`: `CompressorNode`, `PeakLimiterNode`, `HighPassFilterNode` and `SpeechGateNode` through their parameter configs, `NoiseGateNode` and `EchoCancellationNode` through `m_parse` of their parameter configs, `DenoiseNode` through its parameter config, `EqNode` through `EqParameterRules`, and `MicInputNode` / `VirtualOutputNode` through `GainStage.m_validate_gain_db` / `m_validate_smooth_ms` and `CeilingCap.m_validate_cap_db`. Unknown keys pass through, matching the setters. A rejected batch therefore applies nothing, bumps no version and resets nothing. `m_apply_parameter_batch()` itself takes back a batch that fails after validation: it re-applies only keys whose value differs, and never calls `m_clear_parameters()` / `m_reset()`; a node that switches more than single values in a batch overrides `m_apply_batch_changes()`. **Standing gate**: `tests/test_dsp/test_parameter_batch_atomicity_contract.py` runs over every implemented catalog node; a new node must add a row to `BatchContractConstants.CASES`.
- **Fault containment**: `m_process()` is a template method around the subclass `m_process_core()`. An exception costs one block: the node returns `m_fault_fallback(buffer)` — pass-through (fail-open) for every node except `PeakLimiterNode`, which returns a sanitized hard clamp (fail-safe, §5), and `MicInputNode` / `VirtualOutputNode`, which return the sanitized block at no more than the configured gain (`min(1, gain)`), clipped to $\pm 1.0$ (the output node also to `outputCap`) — and that block is reported as bypassed with $0$ execution time. The in-place output-control stages (`SafetyLimiter`, `GainStage`, `CeilingCap`) contain their own exceptions and return `False`; every node that uses them raises on `False`, so such a failure is contained and counted like any other instead of passing unprocessed audio (M12 review, 2026-12-13).
- **No click at a failed block (`KD-077`)**: nodes with a blended bypass, except the speech gate, use `FaultCoverCrossfader`. The fallback gets the input as late as the node's output is (`m_get_latency_samples`), and the step to it decays over $10\text{ ms}$, never louder than the two sounds it joins. The next good block resumes like after a bypass: the delayed input plays until the node's delay lines are full, then a $20\text{ ms}$ blend. A node that stays broken keeps its delay. The speech gate has its own delayed fault output: with `fail_open` it opens with its attack and goes on from the gain it reached, with `fail_closed` no sound gets out from the first failed block on: only the last output value decays to zero in $10\text{ ms}$ (`MUTE_TAIL_MS`), then it is exactly silent, and it comes back from silence. When a changed setting lets it try again after the breaker tripped, it goes on from there too, without its undelayed input in between (`m_resume_after_fault`).
- **Click-free bypass (Task 10-002, `KD-021`)**: `m_process` asks the node's `IBypassTransition` what to do with each block (`BypassAction`: `PASSTHROUGH`, `PROCESS`, `RESUME`).
  - `BypassCrossfader` (`src/dsp_math`; used by `hpf`, `gate`, `comp`, `limiter`, `aec`, `speech_gate`, `denoise`, `eq`, `input`, `output`): switching off keeps the node running while the output fades to the input, then skips it. Switching on first calls `m_prepare_resume()`, which clears old audio and returns a warm-up in samples; the input plays until the warm-up has passed, then the output fades to the node.
  - Fade: $y[n] = (1 - w[n])\,y_{\text{old}}[n] + w[n]\,y_{\text{new}}[n]$ with $w$ rising linearly to $1$ over $20\text{ ms}$ at any sample rate. A switch during a fade takes effect when that fade ends.
  - The first block after construction, `m_reset` or a sample-rate change takes over the switch position without a fade. A contained fault cancels a fade and starts the cover described above. Telemetry reports "bypassed" at once.
  - `HardBypassSwitch` (default; placeholder nodes) switches between two blocks. The bypassed mic input delivers the raw signal after the 20 ms fade (`KD-023`). The speech gate releases push-to-talk at once, does not press it while fading out, and comes back closed and empty. A node that returns to the chain or to the solo selection resumes like after a bypass (`m_resume_after_gap`, `KD-024`). So does a new or reset solo copy of a node with a delay, after one block of its input (`m_set_dry_start`). A solo copy of the speech gate plays its input until it has sound and could have opened: the look-ahead, or the warm-up and the minimum speech time when they take longer (about $0.42\text{ s}$ the first time). The sent voice does not wait: a gate that is switched on starts closed and empty, and the first sound out of its look-ahead rises over `attackMs`, because the gate can be open by then. A new or reset gate (app start) has no such rise.
  - Limit: $\le -50\text{ dBFS}$ above $1\text{ kHz}$ in both directions, and silence in gives silence out. **Standing gate**: `tests/test_dsp/test_bypass_click_contract.py`. Design and measurements: [`m10_002_click_free_bypass_plan.md`](./docs/plans/m10_002_click_free_bypass_plan.md).
- **Per-node circuit breaker (`NodeFaultState`)**: after `NodeFaultConstants.CONSECUTIVE_FAILURE_LIMIT = 8` consecutive failed blocks ($\approx 21\text{ ms}$ at $128$ samples / $48\text{ kHz}$) the node auto-bypasses. No timer re-arms it, because a deterministic fault only clears through a parameter change, an enable toggle or an explicit reset: a changed `AudioNode.m_get_param_version()` puts the breaker in half-open (`consecutive = limit - 1`, so one further failure re-trips) and `m_reset()` closes it while cumulative totals and the last bounded error line (`MAX_ERROR_TEXT_CHARS = 200`) are kept. Every node's `m_reset()` override calls the base `m_reset()` (the AEC, mic-input and virtual-output overrides did not until 2026-12-13).
- **Logging rule (Task 4-003)**: the DSP libraries never import the host logger. Control paths (parameter changes, reset, design maths, workers, CLI) call `DspLog.s_Debug..s_Critical` (`src/dsp_core/dsp_log`), which forwards to a host-installed `IDspLogSink` and is silent without one. **Inside `m_process` / `m_process_core` and every `self.` helper they call only `DspLog.s_RtEvent` / `s_RtException` are allowed**: they write numeric records and exception references into preallocated single-producer rings (no locks, formatting or allocation) that the host drains every 250 ms into the runtime log; `AudioNode.m_process` already reports every contained exception (with its full traceback) and every circuit-breaker trip this way, and `ScratchBuffer.s_Ensure` reports audio-thread reallocations. `tests/architecture/test_rt_logging_rule.py` (`RtLogCallScanner`) enforces it. See [`ARCHITECTURE.md`](./ARCHITECTURE.md) §6c.
- **Observability**: `GET /api/state` reports `dsp_errors = {count, last_error}` (contained node failures *plus* blocks dropped by an uncontained worker exception) and `dsp_health = {degraded, consecutive_errors, bypassed_nodes, failing_nodes, faulted_nodes}`. `PipelineFaultSummary` lists as bypassed or failing only nodes that can degrade audio: enabled and in the active chain (every other faulted node stays in `faulted_nodes` with `active: false`, and the webapp shows no badge for it). It also scans the audition shadow clones of the current selection, listed as `<node id> (audition)`; clone failures are not added to `dsp_errors.count`, which therefore never decreases.

---

## 2. Input Resampler & Format Adapter

If the hardware microphone does not natively provide $48\text{ kHz}$ float32:
- **Resampling**: Polyphase FIR interpolation/decimation or linear/cubic spline interpolation for low latency.
- **Conversion**:
  - 16-bit integer to float32: $x[n] = \frac{x_{\text{int}}[n]}{32768.0}$
  - 24-bit integer to float32: $x[n] = \frac{x_{\text{int}}[n]}{8388608.0}$
  - Writing 16-bit or 24-bit (WAV files) uses the same scale with rounding; $+1.0$ and above give the largest integer.

---

## 3. Noise Gate

The noise gate silences background ambient sound (keyboard clicks, computer fans, room hum) when the user is not actively speaking.

```
       Input Level (dB)
              │
              ├───► Level Detector (Peak / RMS with Attack/Release)
              │            │
              │            ▼
              │     State Machine (CLOSED, ATTACK, OPEN, HOLD, RELEASE)
              │            │
              ▼            ▼ Gain Factor g[n] ∈ [0.0, 1.0]
          [Multiply: y[n] = x[n] * g[n]]
```

### Modes & Parameters

| Parameter | Unit | Range | Default (Basic) | Default (Advanced) |
| :--- | :--- | :--- | :--- | :--- |
| **Threshold** (`thresh`) | dBFS | $[-80, 0]$ | $-48.0\text{ dB}$ | $-48.0\text{ dB}$ (Open) |
| **Close Threshold (Hysteresis)** (`closeThresh`) | dBFS | $[-80, 0]$ | $-54.0\text{ dB}$ *(Auto = Threshold − 6 dB)* | $-54.0\text{ dB}$ |
| **Attack Time** (`attack`) | ms | $[0.5, 50.0]$ | $2.0\text{ ms}$ | $2.0\text{ ms}$ |
| **Hold Time** (`hold`) | ms | $[0, 500]$ | $150.0\text{ ms}$ | $150.0\text{ ms}$ |
| **Release Time** (`release`) | ms | $[10, 1000]$ | $200.0\text{ ms}$ | $200.0\text{ ms}$ |
| **Floor (Attenuation)** (`floor`) | dB | $[-96, 0]$ | $-40.0\text{ dB}$ (Clean Room) | $-40.0\text{ dB}$ |
| **Detector** (`detectMode`) | Enum | `RMS` \| `Peak` | always `RMS` | `RMS` |
| **RMS Window** (`rmsWindowMs`) | ms | $[2, 50]$ | $15.0\text{ ms}$ | $15.0\text{ ms}$ |
| **Sidechain Filter** (`sidechainEnabled`) | bool | `True` \| `False` | `True` | `True` |
| **Sidechain High-Pass** (`sidechainHpfHz`) | Hz | $[20, 500]$ | $250\text{ Hz}$ | $250\text{ Hz}$ |
| **Sidechain Low-Pass** (`sidechainLpfHz`) | Hz | $[1500, 20000]$ | $4500\text{ Hz}$ | $4500\text{ Hz}$ |
| **Noise Floor Margin** (`autoFloorMargin`) | bool | `True` \| `False` | `True` | `True` |
| **Pre-Open / Lookahead (`lookaheadMs`, plan 13-001c)** | ms | $[0, 50]$ | Off / 5 / 10 / 20 / 40 | slider, step 0.5 |

**Look-ahead (pre-open), plan 13-001c (2026-12-08)**: detector, sidechain filter, floor tracker and FSM run on the undelayed input; the gain multiplies the input delayed by $D = \mathrm{round}(L \cdot f_s / 1000)$ samples (`FadingDelayLine`, pre-allocated at `50 ms`; a changed $D$ blends from the old to the new delay over `GateConstants.LOOKAHEAD_FADE_MS = 20 ms`), so the gate is open $D$ samples before the first above-threshold sample reaches the output and the quiet syllable build-up is kept. The FSM uses an effective hold of `hold + lookaheadMs` so the delayed tail is not released early. Node constant default `0 ms` (bit-identical, no `latency_samples` key, golden parity); `DefaultSettingsFactory` and the webapp default to `20 ms` (`GateConstants.CHAIN_DEFAULT_LOOKAHEAD_MS`). `latency_samples` is published once a look-ahead has been set. Research: `docs/dsp_research/noise_gate.md` addendum.

### State Machine Equations
1. **Detection**: RMS level (default), or the peak level $x_{\text{dB}}[n] = \max(20 \log_{10}(|x[n]| + \epsilon), \; x_{\text{dB}}[n-1] - R / f_s)$ with $R = 289.5$ dB/s
2. **Transition Rules (Advanced Mode)**:
   - If $x_{\text{dB}} \ge \text{Threshold}_{\text{open}}$: State $\rightarrow$ `ATTACK` $\rightarrow$ `OPEN`.
   - If $x_{\text{dB}} < \text{Threshold}_{\text{close}}$ while in `OPEN`: Start `HOLD` countdown timer.
   - While in `HOLD`: $x_{\text{dB}} \ge \text{Threshold}_{\text{open}}$ goes back to `OPEN` at once; between both thresholds the timer recovers as fast as it ran down and the state is `OPEN` again when it is full.
   - When `HOLD` expires: State $\rightarrow$ `RELEASE` $\rightarrow$ `CLOSED`.
3. **Gain Smoothing**:
   - Attack smoothing: $g[n] = \alpha_{\text{att}} g[n-1] + (1 - \alpha_{\text{att}}) \cdot 1.0$ where $\alpha_{\text{att}} = \exp\left(-\frac{1}{f_s \cdot \tau_{\text{attack}}}\right)$
   - Release smoothing: $g[n] = \alpha_{\text{rel}} g[n-1] + (1 - \alpha_{\text{rel}}) \cdot g_{\text{floor}}$ where $\alpha_{\text{rel}} = \exp\left(-\frac{1}{f_s \cdot \tau_{\text{release}}}\right)$
   - Moving the floor of a shut gate while sound runs: `CLOSED` $\rightarrow$ `RELEASE`, so the gain glides to the new floor with the release time. Before the first block it applies at once.

### As-Built Implementation Notes (`src/dsp_nodes/gate/noise_gate_node/noise_gate_node.py` — Milestone 11 + M11.1 Hardening)
Grounded in [`docs/dsp_research/noise_gate.md`](./docs/dsp_research/noise_gate.md):
- **Edge Events (Task 4-003; the speech gate reports the same way)**: every open/close edge of the gate pushes a real-time event (`GATE_OPENED` / `GATE_CLOSED`, with the input envelope and the open threshold) into the `DspLog` ring; with `--dev` it appears in the runtime log as an INFO entry, which lets onset clipping be correlated with a timestamp. No change to the gate's output (golden vectors identical).
- **Bypass (Task 10-002)**: 20 ms fade in both directions (§1.1). Coming back clears only the look-ahead delay and waits for it to refill; the open/closed state, detector and noise floor stay, so speech in progress is not cut. A running room calibration is dropped when the gate is switched off, unwired or reset.
- **Voice-Band Sidechain Conditioning (`GateSidechainFilter`)**: Optional detection-only 4th-order `250 Hz` Butterworth HPF + 2nd-order `4,500 Hz` LPF (`BiquadSosCascade`, pre-allocated `m_sc_buf`, zero audible vocal thinning) rejecting low-frequency PC fan/rumble energy (`237 Hz` hum) and HF hiss before RMS/Peak envelope tracking.
- **C-Speed `lfilter` `15 ms` RMS & Peak Detector (`GateLevelDetector`)**: Computes the followed peak level (`PeakLevelFollower`: up at once, down by 289.5 dB/s as the RMS level at 15 ms, research §2.2) or one-pole exponential `15.0 ms` RMS power (`rmsWindowMs` in `[2.0, 50.0] ms`, Reiss & McPherson 2014 ripple reduction) via `scipy.signal.lfilter` with persistent `float64` filter state (`zi`). The RMS power of both level detectors (this one and the 15 ms one of the room floor) is followed in either `detectMode`, so a switch, also from Advanced to Basic, goes on from the sound of now.
- **Stationarity-Gated Min-Stats Anti-Latch (`AmbientNoiseFloorTracker`) & 1.5 s Calibrator (`RoomNoiseCalibrator`)**: Tracks a `12 × 200 ms` Minimum-Statistics ring buffer (Martin 2001) gated by sub-window stationarity (`spread < 9.0 dB` AND level `<= -30 dBFS`) and a `30 ms` startup guard, holding `autoFloorMargin` safety floors (`open >= floor + 6.5 dB`, `close >= floor + 2.5 dB`) (plus `FLOOR_PEAK_CREST_DB = 8.5 dB` with the Peak detector, which reads noise higher; the tracker itself gets an RMS level: with the RMS detector the one of `rmsWindowMs`, with the Peak detector one of 15 ms) so continuous speech cannot pull up the noise estimate while steady room hum cannot latch the gate open. `RoomNoiseCalibrator` does the non-blocking `POST /api/nodes/gate/calibrate` P95 room-floor sampling; the call is refused (409) while the gate is off, not wired or the audio is stopped, and `calibration_result` (`CalibrationOutcome`) says how it ended. A room level of `-86 dBFS` or less (muted microphone) and one that varies by more than `16 dB` (P95 - P10 of the block levels: talking) change nothing (`SILENT`, `UNSTEADY`).
- **Basic-Mode Auto-Hysteresis (`6.0 dB`) & Research Defaults**: Default `thresh = -48.0 dB`, `closeThresh = -54.0 dB`, `hold = 150 ms`, `release = 200 ms`, and 3 specialist Muting Style floors (`Natural Broadcast -18 dB`, `Clean Room -40 dB` default, `Hard Mute -80 dB`; `-96.0 dB` snaps bit-exact `0.0`).
- **Chain order**: the default chain is `input -> gate -> aec -> ...` (below). Schema V3 had put `EchoCancellationNode` upstream of `NoiseGateNode` so PBFDAF models a strictly linear echo path and `NoiseGateNode` cleanly closes on residual echo tails without gate-modulated nonlinearity. Schema V4 kept that ordering and additionally chained the implemented dynamics nodes into the `--test-env` graph (`input -> aec -> gate -> comp -> limiter -> output`, `SettingsSchemaMigrator.V4_TEST_ENV_NODES`; the current settings schema is `CURRENT_SCHEMA_VERSION` in [`settings_version_constants.py`](./src/dsp_core/settings_version_constants/settings_version_constants.py)). **Since 2026-12-08 (user-requested base flow):** fresh defaults are 10 nodes: `input -> gate -> aec -> hpf -> speech_gate -> denoise -> eq -> limiter -> comp -> output` (`eq` joined with M14, `denoise` with M16). With `--test-env` or `--implemented-only` they are 9 nodes: the same chain without `denoise`, which can be added by hand (`EnvironmentConstants.OPT_IN_NODES`). This puts the gate upstream of AEC (the gate modulates the echo path PBFDAF must model, the trade-off Schema V3 avoided) and the limiter upstream of the compressor (compressor makeup can exceed the limiter ceiling; the output cap still applies). Kept deliberately: the default is a starting point that works best for the maintainer's setup, and the graph is open for every user to rewire (e.g. back to `aec -> gate` for heavy speaker echo). Saved graphs keep their chain; no schema bump.

---

## 4. AI Noise Removal Node

Research and measurements: [`docs/dsp_research/ai_denoise.md`](./docs/dsp_research/ai_denoise.md). Plans: [`m16_ai_denoise_plan.md`](./docs/plans/m16_ai_denoise_plan.md), [`m16_people_first_denoise_plan.md`](./docs/plans/m16_people_first_denoise_plan.md) (applies where they differ).

**Status:** implemented. The automated tests pass (2026-12-22), also live on an RTX 4070 Ti and AMD built-in graphics. The listening test is open. Intel NPU and Mac are untried.

### Devices and models

`DenoiseModelMatrix` is the only list of allowed pairs. DPDFNet never runs on a graphics card, because it fills it.

| Device | Models, preselected first | How it runs |
| :--- | :--- | :--- |
| Processor | DPDFNet-8, DPDFNet-2 | ONNX Runtime, one thread |
| Graphics card that drives the main screen | FastEnhancer-S, FastEnhancer-M, Inworld (NVIDIA, only when picked) | ONNX Runtime DirectML; Inworld in its own CUDA process |
| Any other graphics card | Inworld (NVIDIA with the runtime installed), FastEnhancer-M, FastEnhancer-S | the same |
| Intel NPU (Core Ultra 200 or newer, Windows 11 24H2) | FastEnhancer-M, FastEnhancer-S | OpenVINO through Windows ML, after `run.ps1 install-npu` |
| Mac graphics | Inworld | MLX, on one thread of the app |

- **Automatic** uses the processor on Windows. A free second card or an NPU is only recommended. On a Mac it uses the graphics part once Inworld is installed.
- **Speed check** (`DenoiseSpeedCheck`): one second of quiet noise at the pace of real audio before the model is used. For 95% of the blocks the hops of one block together must be done before the next block plays: `(block + stability buffer) / hops` per hop, and never more than the 10 ms a hop lasts (decided by the user on 2026-12-22, before that 5 and 8 ms), for every model (`DenoiseSpeedBudget`, `KD-073`). A block of 1024 samples can bring three hops: 7.1 ms each without a stability buffer, 10 ms with the default 20 ms. Up to 480 samples it is one hop. A model that is too slow is timed again, up to three times in all (`SPEED_CHECK_ATTEMPTS`), and the best run counts, so a busy moment at start does not refuse it. Above that, DPDFNet-8 gives way to DPDFNet-2. If nothing is fast enough, noise removal stays off and says so.
- **Fallback:** a device that is missing, too slow or wrong at startup is replaced by the processor for that session, with a message. Nothing changes while audio runs.
- **NPU output check** (`DenoiseOutputCheck`): speech-like sound at -20 and -55 dBFS must match the processor's result by at least 20 dB, because 16-bit NPUs can turn quiet speech into silence without an error.
- The worker thread asks Windows for the "Pro Audio" class (`AudioThreadPriority`, `src/win32`).

All engines take 480-sample hops at 48 kHz. Weights are Apache-2.0 (DPDFNet, Inworld) or MIT (FastEnhancer), and every download is hash-checked. Setup (`setup.ps1` / `setup.sh`) fetches the DPDFNet and FastEnhancer files; Inworld is installed only on request. One engine is chosen at startup and stays loaded; changing it restarts the app, and nothing switches while audio runs. Inworld works in 20 ms blocks.

### Signal path

1. The microphone goes into a lock-free ring. A worker thread resamples it to 48 kHz, cuts 480-sample hops and runs the engine. The audio thread never waits for it.
2. DPDFNet: 960-point STFT with a Vorbis window (hop 480), one ONNX call with a recurrent state, inverse STFT. A NaN resets the state and counts as a failed hop.
   FastEnhancer: 1024-point STFT with a periodic Hann window and hops of 512 (S) or 320 (M), bridged to 480 by two short queues.
3. The microphone is delayed by the same number of samples and mixed with the clean voice:

$$y[n] = g \cdot x[n - D] + (1 - g) \cdot \hat{s}[n], \qquad g = 10^{-L/20} \;\; (g = 0 \text{ at } L = 60\text{ dB})$$

**Delay** in samples at 48 kHz: $D = D_{\text{engine}} + 480 + \max(\text{block}, 480) + D_{\text{stability}}$, with $D_{\text{engine}}$ = 2400 (DPDFNet), 992 (FastEnhancer-S), 864 (FastEnhancer-M) or 3424 (Inworld). At a 512-sample block and the default 20 ms of stability that is about 91, 61, 59 and 112 ms. It is constant while a model runs and 0 without one.

**Late or failed hops** play the fail policy (delayed microphone or silence) for that moment, with 10 ms fades. The microphone starts at the level that the output had against it over the last 10 ms (`GapLevelHolder.MEMORY_MS`), so a late block between two words lets no room noise through (`KD-073`). It stays there for 100 ms (`HOLD_MS`) and rises to the full level in another 100 ms (`RISE_MS`), so that a voice is heard when the model stays away. At the start of a stream it plays in full. A crashed engine restarts with the same model, at most three times a minute; after that, and after three failed starts in a row, the health is `fault` until a restart works. The next attempt comes after a minute. A model that starts afresh while the voice goes on, after such a restart or after a frame it could not use, gives out silence until its own delay has passed; the fail policy plays for these hops too. An inner error costs its own hop, marked as failed, and the model's delay after it; the voice after that is in time. Where samples were lost, the next block restarts the stream as after a full input buffer.

**Switching on again, a larger block and a full input buffer** restart the stream but keep what the model has learned about the voice and the room. After switching on, the microphone plays until the delay is through; after the other two, the silence a model gives out while its first input is not through yet does not replace the voice. Blocks that arrive while the engine prepares the new stream are kept.

**Preview copies** (audition) run DPDFNet on the processor and never start Inworld.

**Without a model** (not downloaded, still loading, unsupported) the microphone passes through unchanged and the status says why. When the model is ready it takes over like after a bypass: the microphone plays until the delay of the node is filled, then the two are blended over $20\text{ ms}$; with "mute" as fail policy it stays silent instead. When another model runs in place of the chosen one, the app restarts once the chosen one has been downloaded; not when that one was tried at the start and refused, and never under Automatic. After a change of the device's sample rate while the model is too busy to stop, the microphone also passes through until the model runs at the new rate.

### Sleep while the speech gate is closed

The default place of AI Denoise is directly after the speech gate and before the EQ, limiter and compressor (user decision, 2026-12-22), so this rest applies without rewiring.

Active only when a speech gate sits before AI Denoise in the running chain, is on, works as a gate (not "observe") and closes to -80 dB or lower. `ChainExecutor` hands the gate's state (`IGateStateSource`) to the node (`IUpstreamGateAware`) for every block.

| State | Meaning |
| :--- | :--- |
| `ACTIVE` | normal work |
| `DRAINING` | the gate is closed; the last words still play out. Lasts the node's delay, plus the delay of nodes in between, plus 20 ms. If the gate opens, nothing was lost |
| `ASLEEP` | audio buffers and the model's memory are cleared, the output is exact silence and the model gets no work. The delay stays the same, so the first word arrives on time. Inworld's first blocks after a clear take up to 23 ms, so it runs four silent blocks right away, while nobody speaks |

`CLEAR_MODEL_MEMORY = False` keeps the model's memory, in case the listening test finds noisier sentence starts.

### Parameters

| Key | Range | Default |
| :--- | :--- | :--- |
| `model` | `auto`, `dpdfnet8`, `dpdfnet2`, `fastenhancer_s`, `fastenhancer_m`, `inworld` | `auto` |
| `limit` | 6 to 60 dB (60 = full removal) | 28 |
| `preset` | `natural` 12, `balanced` 28, `strong` 42, `maximum` 60, `custom` | `balanced` |
| `failPolicy` | `dry`, `mute` | `dry` |
| `stabilityMs` | 0 to 40 | 20 (`KD-073`; saved setups keep their value) |
| `device` | `auto`, `cpu`, `npu`, `apple`, `gpu` (the strongest card) or `gpu-…`, the identity of one card (not its number) | `auto` |
| `gpuPriority` | `auto`, `on`, `off` (`auto` = on for Inworld and FastEnhancer-M; matters only on a graphics card) | `auto` |

Settings schema V5 replaces the old RNNoise / DeepFilterNet values: both become `auto`, `Off` disables the node, the strength is kept and clamped. Schema V6 replaces `adapter` by `device`: a hand-picked Inworld keeps the strongest graphics card, everything else becomes Automatic, so DPDFNet moves to the processor.

---

## 5. Peak Limiter (`PeakLimiterNode` + `SafetyLimiter`)

> **Research Authority & Architecture Plan**: Grounded in [`docs/dsp_research/compressor_and_limiter.md`](./docs/dsp_research/compressor_and_limiter.md) (§4, §7.4) and [`docs/plans/m12_compressor_and_limiter_plan.html`](./docs/plans/_legacy/m12_compressor_and_limiter_plan.html) (`PeakLimiterNode` composing `SafetyLimiter(ILevelStage)` from `src/dsp_output_controls/`).

A brickwall lookahead true-peak limiter ensures that sudden screams, laugh transients, or microphone bumps never exceed the target digital or inter-sample ceiling (`-1.0 dBTP` default for EBU R128 / Discord Opus headroom) without injecting hard-clipping aliasing or regenerating inter-sample peaks.

### Parameters
- **Ceiling (`ceiling`)**: `[-12.0, 0.0] dBTP` (Default: `-1.0 dBTP` per EBU R128 / Apple Podcasts). Preset ceilings (`limiterPresetUiCatalog.ts`): `-1.0` `gamer_scream`, `-1.5` `opus_discord_safe`, `-3.0` `headphone_safe` (Audible ACX / IEM guard), `-1.0` `broadcast_master`, `-0.3 dBTP` `loud_max`. Basic-mode GUI chips (`frontend/webapp/src/constants/limiterPresetUiCatalog.ts` `CEILING_CHIPS`, the distinct ceilings of `LimiterPresetUiCatalog.PRESETS`): `-3.0` Headphones, `-1.5` Opus / Discord, `-1.0` Gamer / Broadcast, `-0.3` Loud Max.
- **Lookahead Smooth (`lookahead`)**: `0.5–5.0 ms` (Default: `1.5 ms` = `72` samples @ `48 kHz` for `fast`; `3.0 ms` = `144` samples for `smooth`).
- **Hold (`holdMs`)**: `0.0–5.0 ms` (Default: `0.5 ms` `fast`; `1.0 ms` `smooth`). Prevents pitch-cycle gain flutter; clamped to at least `4` samples internally when `truePeak=True` so all 4 reconstruction phases sit cleanly under the held gain minimum.
- **Release Time (`release`)**: `10.0–500.0 ms` (Default: `35.0 ms` `fast` / `75.0 ms` `smooth`).
- **Auto Program-Dependent Release (`autoRelease`)**: `bool` (Default: `True`).
- **True-Peak 4× ISP Guard (`truePeak`)**: `bool` (Default: `True`).
- **Reaction Mode (`reactionMode`)**: `"fast"` (`35 ms` / `1.5 ms` LA / `0.5 ms` hold) vs. `"smooth"` (`75 ms` / `3.0 ms` LA / `1.0 ms` hold). `reactionMode` is a **preset selector, not a fourth timing parameter**: `PeakLimiterNode.m_apply_batch_changes` applies the mode's timing triple (`LimiterParamKeys.TIMING_KEYS = (release, lookahead, holdMs)`) only when the mode actually changes, and explicit timing keys in the same batch then override those defaults — unless *every* timing key in the batch merely echoes the node's current value, which `__m_is_timing_echo()` recognises as a full-state GUI echo and drops so the mode change still takes effect. An invalid mode is rejected before any state changes. *Residual*: a mode change carrying timing identical to the current timing is treated as an echo. Loading saved settings (`m_apply_saved_batch`) and copying a node for an audition (`m_sync_from`) apply such a batch a second time, so hand-set times survive both.

### Four-Stage Zero-Overshoot Architecture (BS.1770-4 + Signalsmith `[CL-10, CL-12]`)
1. **4× Polyphase FIR True-Peak Detector (`TruePeakOversampler`)**:
   Unmodified normative ITU-R BS.1770-4 / BS.1770-5 Annex 2 Table 3 48-tap 4-phase polyphase interpolating FIR (12 taps per phase, `float64` `lfilter` state, group delay $\Delta_{\text{TP}} = 6$ base samples — raw Table 3 keeps `0..20 kHz` strictly within EBU Tech 3341 `[-0.4, +0.2] dBTP`, whereas per-phase normalization fails at `12 kHz`) combined with the aligned `6`-sample base sample `|x[n - 6]|` impulse guard:
   $$p_{\text{TP}}[n] = \max\!\left(|x[n - 6]|, \; \max_{p \in \{0,1,2,3\}} \left|\sum_{k=0}^{11} h_p[k]\, x[n - k]\right|\right), \qquad g_{\text{req,dB}}[n] = \min\!\left(0.0, \; C_{\text{dB}} - 20\log_{10}\max(p_{\text{TP}}[n], \varepsilon)\right)$$
2. **Exact Lookahead Sliding Minimum (`SlidingWindowMin`)**:
   C-speed van Herk-Gil-Werman (`scipy.ndimage.minimum_filter1d` on carried history, block by block) over length $L_{\min} = L_{\text{sm}} + N_{\text{hold,eff}}$ ($N_{\text{hold,eff}} = \max(N_{\text{hold}}, 4)$ when `truePeak=True`):
   $$m_{\text{dB}}[n] = \min_{0 \le k < L_{\min}} g_{\text{req,dB}}[n - k]$$
3. **Pre-Smooth Dual-Stage Program-Dependent Release ($\le m_{\text{dB}}[n]$)**:
   Evaluating release *before* the FIR smoother rounds off release onset naturally. With fast branch ($\tau_{R,\text{fast}}$) and optional slow charging/discharging branch ($\tau_{\text{charge}} = \max(35\text{ ms}, 0.8\,\tau_{R,\text{fast}})$, $\tau_{R,\text{slow}} = \operatorname{clamp}(5\,\tau_{R,\text{fast}}, 100, 500\text{ ms})$):
   $$r_{\text{dB}}[n] = \min\!\left(m_{\text{dB}}[n], \; \min(r_{\text{fast}}[n], r_{\text{slow}}[n])\right) \le m_{\text{dB}}[n]$$
4. **Drift-Free $K=3$ Cascaded Box FIR Smoother (`CascadedBoxSmoother`) & Aligned Audio**:
   Fixed-point `int64` (`1 << 32`) + vectorized `cumsum` over 3 box stages spanning $S = L_{\text{sm}} - 1$ samples ($C^2$ quadratic B-spline kernel $h[j] \ge 0$, $\sum h[j] = 1$, `-18 dB/oct` sideband rolloff):
   $$\tilde{g}_{\text{dB}}[n] = \sum_{j=0}^{S} h[j]\, r_{\text{dB}}[n - j], \qquad y[n] = x\!\left[n - \Delta_{\text{audio}}\right] \cdot 10^{\tilde{g}_{\text{dB}}[n]/20}$$
   where $\Delta_{\text{audio}} = S + 6$ when `truePeak=True` (total latency `78` samples = `1.625 ms` @ `48 kHz` for `1.5 ms` lookahead) or $\Delta_{\text{audio}} = S$ when `truePeak=False`. By non-negativity of $h[j]$ and Jensen's inequality in the log domain, $|y_{\text{TP}}[n]| \le C_{\text{lin}}$ holds strictly with **zero hard clipper**.

### Bypass (Task 10-002)

20 ms fade in both directions (§1.1). Coming back resets `SafetyLimiter` and waits for its latency (`78` samples by default) before the fade, so full peak protection returns after the warm-up and the fade.

### Fail-Safe Fault Output (As-Built, M12 Task 12-002B Part 3a)

`PeakLimiterNode` overrides the base `AudioNode.m_fault_fallback()`: when `m_process_core()` raises, the block returns `SampleSanitizer.s_SanitizeInto()` + `np.clip()` to $\pm$`LevelStageConstants.SAFETY_LIMIT` $= 1.0$ — a hard clamp at digital full scale with **no lookahead and no gain smoothing** — because the limiter is the last protective stage and must never fail open. Every other node keeps the fail-open pass-through (§1.1). After `8` consecutive failures the limiter's circuit breaker auto-bypasses it, leaving only `VirtualOutputNode`'s smoothed `outputCap` and $\pm 1.0$ hardware guard downstream; the condition is exposed by `GET /api/state` → `dsp_health.bypassed_nodes` / `failing_nodes`.

### Resolved Defect `KD-005` — Live Geometry-Change Overshoot (Part 3b Implemented, `6b12047`)

Changing `lookahead` (`1.5 -> 3.0 ms` or `1.5 -> 0.5 ms`) or `reactionMode` (`fast -> smooth`) **mid-stream let peaks through the ceiling before Part 3b** (pre-fix measurement): `+4.74` / `+6.20` / `+4.74 dBTP` output against a `-1.0 dBTP` ceiling with a continuous `+9.5 dBFS` tone, measured single-threaded with no race involved. `LimiterGeometryCoordinator.m_reconfigure_windows()` clears the sliding-minimum and box-smoother history while the circular delay line still holds loud audio the new windows never analysed, so those samples emerge unlimited. `holdMs`, `truePeak`, `release` and `ceiling` changes did not overshoot in the same test. A plain reset-and-resume is also insufficient — the abrupt cut from full-scale audio to silence rings in the $4\times$ true-peak filter (`-0.85 dBTP` @ `180 Hz`, `-0.40 dBTP` @ `11 kHz`), while a $\ge 0.5\text{ ms}$ fade-out before the reset plus a fade-in after it held every swept case at `-1.00 dBTP`. **Implemented in Part 3b (`6b12047`)**: `SafetyLimiter` applies geometry changes on the worker between blocks as fade-out $\rightarrow$ reset $\rightarrow$ fade-in (`GeometryFadeSequencer`); the live re-test is still on the hardware checklist. See [`KNOWN_DEFECTS.md`](./KNOWN_DEFECTS.md) `KD-005` and [`docs/dsp_research/limiter_node_validation.md`](./docs/dsp_research/limiter_node_validation.md) §4.3.

---

## 6. Compressor & Uniform Vocal Leveler (`CompressorNode`)

> **Research Authority & Architecture Plan**: Grounded in [`docs/dsp_research/compressor_and_limiter.md`](./docs/dsp_research/compressor_and_limiter.md) (§2–§3, §7.2–§7.3) and [`docs/plans/m12_compressor_and_limiter_plan.html`](./docs/plans/_legacy/m12_compressor_and_limiter_plan.html) (`src/dsp_nodes/compressor/`).

The dynamic range compressor controls vocal consistency using a **Log-Domain Feed-Forward** topology: gentle soft-knee downward compression tames shouts while a noise-safe **three-zone Upward Compression** path lifts quiet whispers in Basic Mode without swelling silent room gaps or introducing zero-crossing distortion.

```
       Output (dB)
          ▲                     / (T, T)
          │                    /   Downward Soft Knee (R:1)
          │           ========*-------
          │         /   Soft Knee (W)
          │    ---/     Upward Lift Band (R_up:1 below T_up)
  -50 dB  │   /   Raised-Cosine Silence Taper [-60, -50 dBFS]
          └──────┴──────┴─────┴───────────► Input RMS / Level (dBFS)
               -60    -50    T_up / T
```

### Modes & Calibrated Parameters (Factory Default = `balanced` @ `-18 dBFS` Normal Speech Anchor)

| Parameter (`CompressorParamKeys`) | Unit | Range | Default (`balanced`) | Notes & Mode Scope |
| :--- | :--- | :--- | :--- | :--- |
| **`thresh`** | dBFS | `[-60.0, 0.0]` | `-20.0 dBFS` | Advanced direct / Basic macro-derived |
| **`ratio`** | Ratio:1 | `[1.0, 20.0]` | `3.5 : 1` | Advanced direct / Basic macro-derived |
| **`knee`** | dB | `[0.0, 20.0]` | `6.0 dB` | $C^1$ quadratic soft-knee width (`0` = hard knee) |
| **`attack`** | ms | `[0.5, 100.0]` | `12.0 ms` | Exponential $1 - 1/e$ $\tau_A$ (`[CL-1]`) |
| **`release`** | ms | `[10.0, 1000.0]` | `100.0 ms` | Fast release $\tau_R$ (dual-stage PDR adds `4.5×` slow branch) |
| **`lookahead`** | ms | `[0.0, 5.0]` | `0.0 ms` | Default `0.0 ms` when followed by `PeakLimiterNode` |
| **`makeup`** | dB | `[-12.0, 24.0]` | `+2.5 dB` | Calibrated to `-18 dBFS` nominal GR (`balanced`) |
| **`detectMode`** | Enum | `RMS` \| `Peak` | `"RMS"` | Downward detector (`10 ms` IIR RMS vs. `\|x\|`) |
| **`rmsWindowMs`** | ms | `[2.0, 30.0]` | `10.0 ms` | C-speed `lfilter` RMS integration window |
| **`sidechainHpfHz`** | Hz | `[0.0, 250.0]` | `100.0 Hz` | 2nd-order Butterworth `SC-HPF` (`0` = bypass) |
| **`autoRelease`** | bool | `True` \| `False` | `True` | Dual-stage parallel-RC program-dependent release |
| **`whisperBoost`** | dB | `[0.0, 12.0]` | `+4.5 dB` | Basic upward compression ceiling (`0 dB` in Advanced mode) |
| **`yellTame`** | % | `[0.0, 100.0]` | `45%` | Basic downward macro |
| **`targetVol`** | dB | `[-12.0, +12.0]` | `0.0 dB` | Basic nominal loudness offset around `-16.5 dBFS` (`~-16 LUFS`) |

### 6.1 Log-Domain Feed-Forward Signal Flow & Decoupled Uniform Leveling
1. **Sidechain High-Pass Filtering (`CompressorSidechainFilter`)**:
   2nd-order Butterworth HPF (`-12 dB/oct`, default $f_c = 100\text{ Hz}$) strictly on the detector path $x_{\text{sc}}[n]$, blocking sub-`100 Hz` plosives/rumble and suppressing half-cycle fundamental ripple while keeping main audio full-bandwidth (`CircularDelayLine` applies optional lookahead).
2. **Dual Level Detection (`CompressorLevelDetector`)**:
   - **Downward path**: Causal `lfilter` exponential RMS ($\tau_{\text{rms}} = 10\text{ ms}$) or Peak ($20\log_{10}\max(|x_{\text{sc}}|, \varepsilon)$) yielding $x_{G,\text{down}}[n]$.
   - **Upward path (Basic Mode only)**: Independent slow RMS ($\tau_{\text{rms,up}} = 28\text{ ms}$) yielding $L_{\text{rms,up}}[n]$, strictly eliminating the zero-crossing AM distortion inherent to instantaneous $|x[n]|$.
3. **Downward $C^1$ Quadratic Soft-Knee Gain Computer (`SoftKneeCurve`, `src/dsp_math`)**:
   $$y_G(x_G) = \begin{cases}
   x_G, & 2(x_G - T) < -W \\
   x_G + \dfrac{\left(\frac{1}{R} - 1\right)\left(x_G - T + \frac{W}{2}\right)^2}{2W}, & 2|x_G - T| \le W \\
   T + \dfrac{x_G - T}{R}, & 2(x_G - T) > W
   \end{cases}$$
   with non-negative demand $x_L[n] = \max(0.0, \, x_G[n] - y_G(x_G[n]))$ and explicit $W = 0$ hard-knee / $R = 1$ bypass guards. Both the knee curve and the upward booster (`UpwardBoostComputer`) write into the caller's output and take a caller-owned `scratch` (input dtype), the knee curve also a boolean `mask`; `CompressorNode` passes preallocated `m_gc_tmp_buf` / `m_gc_mask`, so the per-block path allocates nothing. Results are bit-identical to the former `np.where` form (`tests/test_dsp/test_soft_knee_scratch.py`).
4. **Noise-Safe Three-Zone Upward Compression (`UpwardBoostComputer`, Basic Mode)**:
   Acts *below* $T_{\text{up}}$ (e.g. `-24 dBFS`) in Basic Mode (turned off `0.0 dB` in Advanced Mode):
   - $G_{\text{up,raw}}(L_{\text{rms}}) = \min\!\left(G_{\text{up,max}}, \; \left(1 - \frac{1}{R_{\text{up}}}\right)\max(0, \, T_{\text{up}} - L_{\text{rms}})\right)$ for $L_{\text{rms}} < T_{\text{up}}$,
   - Raised-cosine silence taper across $L_{\text{rms}} \in [T_{\text{cut}}, T_{\text{floor}}] = [-60, -50]\text{ dBFS}$:
     $w(L_{\text{rms}}) = \frac{1}{2}\!\left(1 - \cos\!\left(\pi \frac{L_{\text{rms}} - T_{\text{cut}}}{T_{\text{floor}} - T_{\text{cut}}}\right)\right)$, and $G_{\text{up,target}} = 0.0\text{ dB}$ for $L_{\text{rms}} \le -60\text{ dBFS}$.
5. **Log-Domain Smooth Decoupled Ballistics + Dual-Stage PDR (`CompressorBallisticsSmoother` sets the times, `DecoupledGainEnvelope` in `dsp_math` runs the envelopes)**:
   - **Downward**: Smooth Decoupled Peak Detector ($y_1[n] = \max(x_L[n], \alpha_R y_1[n-1] + (1 - \alpha_R) x_L[n])$ combined with optional slow charging/decay branch $\tau_{\text{charge}} = \max(35\text{ ms}, 0.5\tau_R)$, $\tau_{R,\text{slow}} = 4.5\tau_R$; followed by attack smoothing $y_L[n] = \alpha_A y_L[n-1] + (1 - \alpha_A) y_{\text{comb}}[n]$).
   - **Upward safety ballistics**: Slow entry into boost ($\tau_{\text{up,in}} = 80.0\text{ ms}$) + fast exit out of boost ($\tau_{\text{up,out}} = 10.0\text{ ms}$) so sudden yells shed whisper boost immediately.
6. **Decoupled Basic Mode Macros (`CompressorMacroMapper`)**:
   - `yellTame` ($yt \in [0, 100]\%$) drives downward compression ($T_{\text{down}} = -16 - 0.06\,yt$, $R_{\text{down}} = 2 + 2(yt/100) + 4(yt/100)^2$, $\tau_A = 22 - 18(yt/100)\text{ ms}$).
   - `whisperBoost` ($wb \in [0, 12]\text{ dB}$) drives pure upward compression ($G_{\text{up,max}} = wb$, $R_{\text{up}} = 1 + 0.20\,wb$, $T_{\text{up}} = -24\text{ dBFS}$).
   - Measured whisper lift (`KD-018`, reference chain settings, whisper `-38 dBFS` against speech `-18 dBFS`): the whisper comes out `13.8 / 11.3 / 7.7\text{ dB}` below speech at `whisperBoost 4.5 / 7 / 12`; a limit of 24 dB would only reach `5.9\text{ dB}` while lifting room noise inside speech windows by `23\text{ dB}`, so the range stays `[0, 12]`.
   - `targetVol` ($tv \in [-12, +12]\text{ dB}$) offsets `-18 dBFS` nominal auto-makeup: $G_{\text{makeup}} = \operatorname{clamp}(0.75\cdot \text{GR}_{\text{down}}(-18.0) + 1.5 + tv, \, -12, \, 18)$.
7. **Gain Application & ITU-R BS.1770-4 K-Weighted Metering (`KWeightingLoudnessMeter`)**:
   $$G_{\text{total,dB}}[n] = -y_L[n] + G_{\text{up,smooth}}[n] + G_{\text{makeup}}[n], \qquad y[n] = x_{\text{del}}[n] \cdot 10^{G_{\text{total,dB}}[n]/20}$$
   Streams `momentary_lufs` ($L_K$ over a `400 ms` K-weighted energy window), `gain_reduction_db` ($\le 0$) and `whisper_boost_db` ($\ge 0$).

### 6.2 As-Built Reset, Mode Resolution & Upward-Detector Continuity (M12 Task 12-002B)

- **Mode-scoped profile resolution (`__m_resolve_active_profile`)**: in `BASIC` mode the effective `thresh` / `ratio` / `attack` / `makeup` are re-derived **every block** by `CompressorMacroMapper.s_ResolveBasic(whisperBoost, yellTame, targetVol, knee, release)` (§6.1 item 6); the stored `thresh` / `ratio` / `attack` / `makeup` parameters are used only in `ADVANCED` mode via `s_ResolveAdvanced(...)` (which forces `upward_max_db = 0.0`).
- **Reset republishes idle meters (`CompressorNode.m_reset()`)**: the base reset clears execution timing, the peak/RMS level pair and the node's circuit breaker; the compressor then resets the sidechain filter, both detectors, the ballistics smoother, the lookahead delay and the K-weighting meter, snaps the makeup gain (`CompressorEngine.__m_makeup`) to the active profile's rest makeup, and republishes the idle meter state — `input_dbfs` / `output_dbfs` $=$ `SILENCE_DBFS`, `gain_reduction_db` $= 0.0$, `whisper_boost_db` $= 0.0$, `makeup_db` $=$ `total_gain_db` $=$ rest makeup, `momentary_lufs` from the reset meter, `is_compressing` $=$ `is_boosting_whispers` $=$ `False` — so a settings reset never shows pre-reset levels.
- **Upward detector tracks the sidechain on every block**: the `28 ms` upward RMS detector (`CompressorConstants.UPWARD_RMS_WINDOW_MS`) runs on the sidechain even while the boost is inactive (`profile.upward_max_db = 0.0`, upward target buffer filled with `0.0 dB`), so toggling `whisperBoost` or switching Basic $\leftrightarrow$ Advanced resumes from the true recent energy instead of stale pre-toggle energy and needs no warm-up. This removed a delayed boost onset that under-boosted the first whisper by up to `7.11 dB` at `100 ms` after a toggle (measured cost of the always-on detector: about `+5 µs` per `128`-sample block; dossier [`docs/dsp_research/compressor_node_validation.md`](./docs/dsp_research/compressor_node_validation.md) §5).
- **Live look-ahead change**: the delay does not jump. The old and the new read position of the delay line are blended over `20 ms` (`LOOKAHEAD_FADE_MS`); a further change waits for that blend to end.
- **Bypass (Task 10-002)**: 20 ms fade in both directions (§1.1). Coming back clears the sidechain filter, detectors, ballistics and look-ahead, and waits for the look-ahead to refill; the loudness meter and makeup gain stay.
- **Pre-validation**: `CompressorNode.m_validate_parameter()` mirrors `m_set_parameter()`'s range specs and messages, so a rejected `m_apply_parameter_batch()` leaves the compressor's parameters *and* DSP state untouched (§1.1). `m_clear_parameters()` restores the calibrated `balanced` defaults and resets DSP state before hydration.

---

## 7. High-Pass Filter (`HighPassFilterNode` — Milestone 10, Implemented 2026-12-07)

> **Research Authority & Architecture Plan**: Grounded in [`docs/dsp_research/high_pass_filter.md`](./docs/dsp_research/high_pass_filter.md) (rev. 2, audited; `[HPF-1]` .. `[HPF-30]`: Bristow-Johnson W3C Audio EQ Cookbook 2021, Smith CCRMA, SciPy, Zölzer DAFX, Wishnick DAFx-14, Laroche JAES 2007, Simper 2013, Zavalishin, WebRTC APM, Baken 2000, Neumann / Knowles / DPA / Sound On Sound) and [`docs/plans/m10_high_pass_filter_plan.md`](./docs/plans/m10_high_pass_filter_plan.md) (`src/dsp_nodes/highpass/` + `src/dsp_math/high_pass_sos_designer/`).

Removes sub-fundamental energy (mechanical vibration, desk bumps, HVAC rumble, handling noise, and the low-frequency part of plosive pops and wind) upstream of `CompressorNode`, `EqNode`, and `PeakLimiterNode`, with $0\text{ samples}$ of algorithmic buffering latency. Proximity-effect correction (a $+6\text{ dB/oct}$ shelf reaching several hundred Hz) belongs to an `eq` low shelf, and plosive energy above $\sim 100\text{ Hz}$ needs pop screens or a future de-plosive; both are out of M10 scope.

### Modes, Parameters & Presets

| Parameter (`HpfParamKeys`) | Unit | Range | Default (`close` / Standard) | Mode Scope & Notes |
| :--- | :--- | :--- | :--- | :--- |
| **`cutoff`** ($f_c$) | Hz | $[20.0, 300.0]$ | $85.0\text{ Hz}$ | Basic pills (`65` / `85` / `110 Hz`) & Advanced continuous slider |
| **`slope`** | Enum | `6` / `12` / `18` / `24 dB/oct` | `"18 dB/oct"` (3rd Order) | All 4 slopes pass strictly through $-3.0103\text{ dB}$ at $f_c$ when $Q = 1/\sqrt{2}$ |
| **`qFactor`** ($Q$) | Scalar | $[0.50, 2.00]$ | $0.707$ ($\approx 1/\sqrt{2}$) | Locked to exact $1/\sqrt{2}$ in Basic Mode; scales dominant pole pair in Advanced Mode; linear gain at $f_c$ equals $Q$ for $N \ge 2$, no effect at `6 dB/oct` |

- **Calibrated Presets (`nodePresets.ts` of the webapp)**, each with the neutral `qFactor = 0.707` (`KD-022`): `close` (`85 Hz, 18 dB/oct`, rumble & pop cleanup, default), `far` (`65 Hz, 12 dB/oct`, natural body at `30–50 cm`, singing-safe), `heavy_desk` (`110 Hz, 24 dB/oct`, steep structural/HVAC rumble cut; cuts into low male $F_0$).

### Prewarped Bilinear & RBJ Cascade Factorization (`float64` Fixed `(2, 6)` SOS)

1. **1st-Order Bilinear Section (`6 dB/oct`)**: With $K = \tan(\pi f_c / f_s)$:
   $$\bar{b}_0 = \frac{1}{1 + K}, \quad \bar{b}_1 = -\frac{1}{1 + K}, \quad \bar{b}_2 = 0, \qquad \bar{a}_0 = 1, \quad \bar{a}_1 = \frac{K - 1}{1 + K}, \quad \bar{a}_2 = 0$$
2. **2nd-Order RBJ Cookbook Biquad (`12 dB/oct`)**: With $\omega_0 = 2\pi \frac{f_c}{f_s}$ and $\alpha = \frac{\sin(\omega_0)}{2Q}$ ($a_0 = 1 + \alpha$):
   $$\bar{b}_0 = \frac{1 + \cos(\omega_0)}{2a_0}, \quad \bar{b}_1 = -\frac{1 + \cos(\omega_0)}{a_0}, \quad \bar{b}_2 = \bar{b}_0, \qquad \bar{a}_0 = 1, \quad \bar{a}_1 = \frac{-2\cos(\omega_0)}{a_0}, \quad \bar{a}_2 = \frac{1 - \alpha}{a_0}$$
3. **True 3rd- & 4th-Order Butterworth Pole Factorization & Dominant-Stage $Q$ Scaling**:
   Let $\rho_Q = Q_{\text{eff}} \cdot \sqrt{2}$ ($\rho_Q = 1$ in Basic Mode; low-$Q$ stage first, dominant stage last, matching `scipy` `zpk2sos`):
   - **`18 dB/oct` (3rd Order)**: `[1st-order @ fc]` $\oplus$ `[2nd-order RBJ @ fc, Q = 1.0 · ρ_Q]`.
   - **`24 dB/oct` (4th Order)**: `[2nd-order RBJ @ fc, Q₁ = 0.54119610]` $\oplus$ `[2nd-order RBJ @ fc, Q₂ = 1.30656296 · ρ_Q]` *(avoiding the $-6.02\text{ dB}$ Linkwitz-Riley $LR_4$ droop of cascading two identical $Q = 0.7071$ sections)*.
   - **Real-Time Click Guards (audited)**: `cutoff` (log2 domain) and $Q_{\text{eff}}$ are smoothed ($\tau = 10\text{ ms}$) and coefficients are recomputed every $\le 32$ samples **only while ramping** (per-block updates do not remove clicks); live `slope` changes use a $20\text{ ms}$ equal-gain crossfade from the warm outgoing cascade to a cold incoming one, with a pending-slope latch. The constant `(2, 6)` `float64` SOS shape (identity-row padding) is an allocation guard only, never a transition mechanism. A reset or sample-rate change applies the pending slope at once (`KD-020`).
   - **Bypass (Task 10-002)**: 20 ms fade in both directions (§1.1). Coming back starts the filter cold; no warm-up, because it has no delay.

---

## 8. Graphic EQ (visual, 3-32 bands)

The user draws a target curve with points; the node fits one filter per point to it and reports the response it
really has. Node id `eq`. Zero added latency. Research: `docs/dsp_research/graphic_eq_and_rta.md`.

### 8.1 Points and settings
- `bandCount` 3-32; `frequencies` (Hz, 20-20,000, rising, at least 4.9 Hz apart); `gains` (dB, -18 to +18);
  `outGain` (dB, -18 to +18); `curveType`; `slopes` (dB per octave, -96 to +96) and `slopeManual` (0 or 1), one per point;
  `lockHorizontal`, `lockVertical` (popup only).
- **7 bands:** 60, 150, 400, 1000, 2400, 6000, 15000 Hz. **10 bands:** 31.25, 62.5, 125, 250, 500, 1000, 2000,
  4000, 8000, 16000 Hz. **15 bands:** 25, 40, 63, 100, 160, 250, 400, 630, 1000, 1600, 2500, 4000, 6300, 10000,
  16000 Hz. **Other counts:** $f_i = 20 \cdot 1000^{i/(B-1)}$ Hz.
- Default: every gain 0 dB, 10 bands, `curveType` `pchip`.

### 8.2 Drawn curve
Gain in dB over $x = \log_2 f$, through the points that are not removed, held flat beyond the first and last.
Every type has one value per frequency. Basic mode always uses `pchip`.

| `curveType` | Definition | Passes through points |
|---|---|---|
| `pchip` | Monotone piecewise cubic (Fritsch-Carlson, as SciPy PCHIP); never overshoots | yes |
| `bezier` | Catmull-Rom: cubic Hermite, inner slope $(y_{i+1}-y_{i-1})/(x_{i+1}-x_{i-1})$, end slope = end secant | yes |
| `bspline` | Uniform cubic B-spline over the points; each end has a mirrored phantom point of equal gain | no |
| `polyline` | Straight segments | yes |
| `arc` | Two circular arcs per segment joined without a corner (biarc, equal tangent lengths), point slopes as `pchip`; circles are drawn at $\max(18, 2 s)$ dB per octave, $s$ = steepest of the segment's secant and end slopes, so no arc turns back | yes |
| `handles` | Cubic Hermite; a point's slope is `slopes[i]` where `slopeManual[i]` is 1, else the `pchip` slope | yes |

### 8.3 Removing bands
A point at -18 dB removes its band: from the geometric mean with the lower neighbour to the geometric mean with
the upper one. The first band reaches 0 Hz, the last reaches Nyquist. Neighbouring removed bands form one region.
All points removed gives silence. +18 dB is a plain boost.

### 8.4 Requirements
| Id | Requirement |
|---|---|
| EQ-R1 | All gains 0 dB and `outGain` 0: output is bit-identical to input |
| EQ-R2 | The reported response matches the measured one within 0.1 dB wherever it is above -40 dB |
| EQ-R3 | 7-32 bands: response within 1.2 dB of the drawn curve from 20 Hz to 20 kHz (0.75 dB for a curve within ±4 dB without sharp turns); 3-6 bands: 2 dB. Between a removed region and its nearest kept point the curve is not checked |
| EQ-R4 | 10 bands, one point from 125 Hz to 16 kHz at +12 dB: +12 ±1 dB at its frequency |
| EQ-R5 | Values outside the ranges in 8.1 are rejected |
| EQ-R6 | A point at +18 dB boosts; it removes nothing |
| EQ-R7 | Every frequency in a removed region is at least 48 dB below the input (`outGain` aside), whatever the neighbours' gains. Guaranteed for bands at least 1/6 octave apart |
| EQ-R8 | Kept points next to a removed region stay within the EQ-R3 tolerance of their gain |
| EQ-R9 | Neighbouring removals leave no gap; all points removed is silence |
| EQ-R10 | Curve types behave as in 8.2 |
| EQ-R11 | Basic mode uses `pchip` whatever is stored |
| EQ-R12 | A change during audio: no sample step above 1.5 times the steady maximum, new level within 0.5 dB after 60 ms, no filter design on the audio thread, no added latency, never louder than 1.1 times the loudest of the input and the two curves |
| EQ-R13 | Lists not of length `bandCount`, frequencies not rising or under 4.9 Hz apart: rejected, nothing changes |
| EQ-R14 | Saved gains equal to the old default (-14, -8, -5, -6, -2, 1, 4, 6, 2.5, 0 dB) become flat once; edited curves are kept. Schema 8: a chosen old preset becomes Custom, the curve stays |
| EQ-R15 | Band frequencies as in 8.1 |
| EQ-R16 | The A/B audition copy sounds the same as the live node |

### 8.5 Filters
- Inner bands: matched peaking biquads (Vicanek 2016). End bands: RBJ low and high shelves, $Q = 0.707$, corner at
  the geometric mean with the neighbour. $Q = 0.6 \cdot 2^{s/2} / (2^{s} - 1)$, $s$ = mean octave distance to the
  neighbours.
- Below 7 bands: shelf $Q = 0.45$, corner $f_{end}^{0.6} f_{neighbour}^{0.4}$, bell scale 0.5 instead of 0.6.
- Fit: ridge least squares on each band's +12 dB response over 200 log-spaced points (20 Hz to
  $\min(20\,\text{kHz}, 0.45 f_s)$) plus the kept band frequencies at 6 times the weight, 4 passes, filter gains limited to ±24 dB.
- `handles`: one more bell halfway to each neighbour of a hand-set point (not next to a removed one). One filter per
  point cannot bend the sound between points that keep their gain. The sound still follows a steep slope only
  approximately; the popup shows the real response.
- Removal: elliptic high-pass, low-pass or band-stop with 0.1 dB passband ripple; passband edges at the nearest
  kept points. At low sample rates a kept point above $0.495 f_s$ counts as lying there; if the removed region ends
  less than a factor 1.12 below that, it reaches the top (silence when nothing is kept below it).
- Changes: designed off the audio thread. The new filter bank starts from zero, runs unheard for 20 ms, then fades in
  over 20 ms. Filter state is never handed over: with other filters it rang up to 67 times above the input.

### 8.6 Reported response
`response` in the node state: `freqs_hz`, `target_db`, `response_db` (equal-length lists) and `removed`
(`low_hz`, `high_hz` items).

---

## 9. Live Spectrum

The live spectrum shows the user's voice behind the equalizer curve. Research: [`docs/dsp_research/realtime_spectrum.md`](./docs/dsp_research/realtime_spectrum.md).

- **Frames**: Hann window; 8192 and 2048 samples at 48 kHz (nearest power of two at other rates), ending at the same sample.
- **Bands**: centres $1000 \cdot G^{k/12}$ from 20 Hz to 20 kHz, each 1/6 octave wide and at least 4 bins.
- **Power**: $P_N = \frac{4}{N S_2} \sum_{k \in band} |X_k|^2$, $S_2 = \sum w_j^2$. A full-scale sine reads 0 dB.
- **Join**: $u = clip(\log_2(f / 1131), 0, 1)$, $P = (1-u) P_{8192} + u P_{2048}$, $L = 10 \log_{10} P$.
- **Fall**: $y_t = \max(L_t, y_{t-1} - 35 \Delta t)$: rises at once, falls at most 35 dB/s.

| Id | Requirement |
|---|---|
| RTA-R1 | A full-scale sine from 40 Hz to 18 kHz reads 0 ±0.5 dB, in the band holding its frequency or the next one |
| RTA-R2 | Harmonics 1 to 3 of a 100 Hz voice show dips of at least 20 dB between them |
| RTA-R3 | Pink noise is flat within 1.5 dB from 200 Hz to 18 kHz (30 s average) |
| RTA-R4 | Levels rise at once and fall 35 ±2 dB/s |
| RTA-R5 | A +12 dB point shows after minus before = 12 ±1 dB at its band; a removed band is at least 40 dB down |
| RTA-R6 | A bypassed equalizer shows both sides equal; an equalizer outside the chain reports inactive |
| RTA-R7 | The audio thread only copies: no allocation, lock or FFT, and nothing at all without a viewer |
| RTA-R8 | Works at 8 to 192 kHz; bands reaching above half the rate are absent |
| RTA-R9 | The debug capture and the analyzer work at the same time; a failing listener harms neither the other nor the audio |
| RTA-R10 | Silence, a stopped engine or a lost connection makes the picture fall to nothing, never freeze |
| RTA-R11 | Before and after end at the same sample: a flat gain shows exactly, within 0.1 dB |
| RTA-R12 | No visible join: on speech the step from 1 to 2.5 kHz is at most 1.5 dB above that of a typical band pair |

Both the before and the after level are measured in the live chain around the node `eq`.

---

## 10. Active Noise Cancellation (ANC) Dual-Mic Subtraction Filter

> **Planned, not implemented** (M17): the nodes `anc_input` and `anc_filter` are placeholders without processing. They are locked, in Test Environment mode and outside it: they are listed but cannot be added, wired or monitored. This section describes the design.

The ANC subsystem utilizes two physical microphones to perform real-time acoustic noise cancellation:

```
 [Main Vocal Mic: x_main[n]] ─────────┐
                                      ▼
                             [ + ] ──► ( - ) ──► [Clean Vocal: e[n]]
                               ▲
 [ANC Reference Mic: x_anc[n]] ┼──► [Adaptive Filter: h_hat[n]]
                               │          ▲
                               └──────────┴── Error Feedback (NLMS)
```

### Signal Model
- $x_{\text{main}}[n] = s[n] + v_1[n]$ (Primary mic: speech signal $s[n]$ plus ambient room noise $v_1[n]$).
- $x_{\text{anc}}[n] = v_2[n]$ (Secondary mic facing away from speaker: pure ambient noise reference).
- Acoustic path between reference mic and vocal mic is modeled as an FIR transfer function $h[n]$.

### Normalized Least Mean Squares (NLMS) Adaptive Subtraction
Let $L = 64\text{–}128$ filter taps, $\mu \in [0.01, 0.2]$ step size, $\epsilon = 10^{-6}$ regularization factor:

1. **Noise Estimate**:
   $$\hat{v}_1[n] = \sum_{k=0}^{L-1} \hat{h}_k[n] \cdot x_{\text{anc}}[n - k]$$
2. **Clean Output (Error Residual)**:
   $$e[n] = x_{\text{main}}[n] - \hat{v}_1[n]$$
3. **Weight Vector Update**:
   $$\mathbf{\hat{h}}[n+1] = \mathbf{\hat{h}}[n] + \frac{\mu}{\|\mathbf{x}_{\text{anc}}[n]\|^2 + \epsilon} \cdot e[n] \cdot \mathbf{x}_{\text{anc}}[n]$$

### Double-Talk Detection (DTD)
To prevent the adaptive filter from cancelling the user's speech when loud vocals leak into the ANC reference mic, weight updates are halted whenever vocal cross-correlation exceeds a threshold:
$$\xi[n] = \frac{|\langle x_{\text{main}}, x_{\text{anc}} \rangle|}{\|x_{\text{main}}\| \cdot \|x_{\text{anc}}\| + \epsilon} > \xi_{\text{thresh}} \implies \mu = 0$$

---

## 11. Mic Input Conditioning, Virtual Output & Optional Speaker AEC + Room Dereverb (Milestone 09 — Implemented)

### 11.1 Shared Zero-Allocation Primitives (`src/dsp_math/`)
- **`DspUnitConverter` / `DspValueValidator`**: Finite numeric clamping (rejecting `bool`/`NaN`/`Inf`), dB $\leftrightarrow$ linear conversions and exponential time constants.
- **`SampleSanitizer`**: turns `NaN` and `+/-Inf` samples into `0` (`s_SanitizeInto` into a preallocated array; `s_SanitizeNonFinite`, which also clamps to $\pm 1.0$).
- **`ParameterSmoother`**: Per-sample exponential smoother ($y[n] = \alpha y[n-1] + (1-\alpha) y_{\text{target}}$, default $\tau = 5.0\text{ ms}$, snaps immediately before first processed block or when `gainSmoothMs = 0.0`) preventing zipper noise during live slider drags.
- **`SoftStartGlide`**: Four of these smoothers in a row, each $4.352$ times faster, so a step reaches $63\%$ after the same time but starts without a kink. The compressor uses it for the make-up gain ($5.0\text{ ms}$), the microphone for `trim` and `phaseInvert` and the output for `gain` (`gainSmoothMs`; $0\text{ ms}$ jumps at once, and a new time does not interrupt a glide): with a full-scale tone below 200 Hz, a step across the whole range of `makeup` ($36\text{ dB}$), a $36\text{ dB}$ step of the other two gains and the polarity switch stay below the click limit of $-50\text{ dBFS}$ above 1 kHz.
- **`DcBlockerFilter` (`5.0 Hz`, `float64` state)**: 1st-order Smith DC formulation $H(z) = \frac{1+R}{2}\frac{1 - z^{-1}}{1 - R z^{-1}}$ with $R = \exp(-2\pi f_c / f_s)$ maintaining exact unity passband gain and zero float32 quantization drift.
- **`StftFrameProcessor` (`512`-pt / `128`-hop)**: $\sqrt{\text{Hann}}$ analysis + synthesis overlap-add (75% overlap, exact COLA unity) shared in a single STFT pass by AEC Residual Echo Suppression and Room Dereverb.
- **`AudioHopFramer`**: Zero-allocation dual-input/single-output circular FIFO framing arbitrary resampled/buffer block sizes (`64`, `139`, `140`, `256`) cleanly into constant-latency $128$-sample hops.

### 11.2 Mic Input & Virtual Output Nodes (`src/dsp_nodes/{mic_input,virtual_output}/<node>/<node>.py`)
> Research: [`docs/dsp_research/mic_input_virtual_output_conditioning.md`](./docs/dsp_research/mic_input_virtual_output_conditioning.md) (DC blocker, gain smoothing, output cap; added 2026-12-09).
- **`MicInputNode` (`input`)**: `NaN/Inf` sanitize $\rightarrow$ toggleable `5 Hz` DC blocker (`dcBlock`; switching it blends over `BypassCrossfader.FADE_MS` = 20 ms and starts the filter with empty memory) $\rightarrow$ smoothed `[-24.0, +24.0]` dB `trim` with `180°` `phaseInvert`. Emits `dc_offset_est` telemetry.
- **`VirtualOutputNode` (`output`)**: Pre-allocated smoothed master `gain` (`[-24.0, +24.0]` dB) $\rightarrow$ smoothed `outputCap` ceiling (`[-36.0, 0.0]` dBFS) $\rightarrow$ hard hardware safety guard `[-1.0, +1.0]`. Emits `cap_engaged`, `is_clipping`, `clipped_samples`, and `headroom_db`.

### 11.3 Optional Echo Cancellation Node (`aec`, `src/dsp_nodes/aec/echo_cancellation_node/echo_cancellation_node.py` + `src/audio/loopback_reference_service/loopback_reference_service.py`)
Grounded in [`docs/dsp_research/acoustic_echo_cancellation.md`](./docs/dsp_research/acoustic_echo_cancellation.md):
1. **Far-End Reference (`LoopbackReferenceService`)**: Pure-`ctypes` Windows Core Audio COM (`AUDCLNT_STREAMFLAGS_LOOPBACK`), 6 and 8 channel stereo-preserving virtual-surround mono mixdown (`SurroundDownmixer`), streaming resampler to $48\text{ kHz}$, consumer-side drift-regulated SPSC ring buffer (`m_read_aligned_block()` calls `m_skip()`), and single-pop `IReferenceAwareNode` broadcast to Master and `AuditionShadowPool` clones. Zero-fills non-blockingly when speakers are silent (`AecOperatingState.IDLE_NO_REF`).
2. **Bulk Acoustic Delay Alignment (`BulkDelayEstimator`)**: 32768-pt GCC-PHAT cross-correlation (`GccPhatSearch`: one search every `16` hops, spread over the `6` hops after its start, so a lock comes $16\text{ ms}$ later than from a search in one hop) over $[0, 250]\text{ ms}$ with `512`-sample zero-delay fast zone, `PSR 5.5 × 3` post-lock hysteresis, active-tail re-lock guard (`in_tail` prevents destructive weight resets while peak lies inside converged PBFDAF partitions), double-talk re-lock freeze (`dtd_active`), a candidate delay that is forgotten after more than `8` evaluations without a usable peak (`CORR_STREAK_MAX_MISSED`), and manual ms override (`delayMode`: `auto` / `manual`). When the applied delay moves by more than one hop (a changed manual value or a new lock), the adaptive filter, double-talk detector and echo estimate start anew, because what they learned belongs to the old delay.
3. **Valin (2007) Dual-Filter Partitioned Block FDAF (`PbfdafEchoCanceller`)**: $128$-sample hop / $256$-pt FFT ($P \in [12, 96]$ partitions covering $32\text{–}256\text{ ms}$ acoustic tail), continuous per-bin error-normalized shadow NLMS step $\mu[k] = \min(\mu_{\max}, \text{VALIN\_STEP\_SCALE} \cdot \hat{R}_{rr}[k] / (\max(S_{ee}^{\text{inst}}[k], S_{ee}[k]) + \epsilon))$ preserving `2aa4654`'s zero-lag gain-adaptive `DoubleTalkDetector` for telemetry and cold-start path-gain seeding (`[1.0, 6.0]`), shadow promotion (`SHADOW_PROMOTE_STREAK = 2`), shadow divergence reset (`DIVERGENCE_RATIO = 1.85`), and per-frame orthogonal non-amplifying projection guard ($E_{\text{out}} \le E_{\text{mic}}$ for the filter and scale of the frame). Within each hop the subtracted echo goes over from the filter and scale of the hop before to those of this hop with a raised cosine (`Aec_Subtract_Blended`); without it every change is a step of the voice at a hop edge (`KD-069`). A silent microphone switches at once.
4. **Shared-STFT Subtractive RES, MCRA Dereverb & Howl Guard (`SpectralPostFilterService`, `StationaryPsdTracker`, `ClosedLoopHowlSuppressor`)**:
   - **WebRTC AEC3 Subtractive Wiener RES**: Subband ERLE tracking reduces echo energy cleanly ($R_{\text{hat}} = S_{\text{echo}} / \max(1.5, \text{ERLE}_{\text{sub}})$) in one 512/128 STFT pass without muddying near-end voice.
   - **Cohen & Berdugo (2002) MCRA Stationary-Noise-Transparent Dereverb**: Estimates stationary room floor PSD (`MCRA_DELTA = 5.0`, `100`-hop sub-window, `MCRA_EXCESS_GAMMA = 3.0`) so steady ambient room noise is passed cleanly while exponential late-reverb tails remain strongly suppressed.
   - **Parts that are off do no work**: the noise tracker runs only while dereverb is on, the spectra of echo and speaker only while speaker cancelling runs with a suppression depth above $0$ dB. Each starts from a cleared state when it comes back.
   - **Howl Guard (`ClosedLoopHowlSuppressor`)**: two narrowband resonance paths, both only while the far-end reference is present. The normal path (van Waterschoot & Moonen 2011: `PNPR > 16.0` AND `PAPR > 16.0` AND `IPMP >= 6` hops) is gated off when `dtd_active=True`, so it does not notch harmonic singing or speech. The emergency path also runs during double talk and needs, for `18` hops: `PNPR > 64`, `PAPR > 32`, bin power above `1e-4` and at least `0.70 ×` that of the hop before, and no sign of voice (a bin less than `10 ×` above its second harmonic counts as voice, unless its power is `0.25` or more). A notched bin gets the gain `max(gain floor, 1/√PNPR)`. Both hop counts stop `8` hops above their limit, so a notch opens on the ninth hop in a row without its peak (`24 ms`), however long the tone lasted. Telemetry: `howl_bins_suppressed` & `aec_state`.
5. **Bypass (Task 10-002)**: 20 ms fade in both directions (§1.1). Coming back clears the hop queue, STFT overlap, echo estimate and the stored speaker sound (reference delay line, correlation history, filter reference spectra) and waits `AecConstants.RESUME_WARMUP_SAMPLES = 640` samples; the learned echo model and delay lock stay. When a parameter change leaves neither speaker cancelling nor dereverb in effect, or brings one back after that, the node fades out or in the same way instead of cutting. Speaker cancelling switched while dereverb stays on is blended out over the same 20 ms. Whenever cancelling starts again with a learned echo path, the speaker sound fades in from its cleared history over `AecConstants.REFERENCE_FADE_MS = 6` ms (raised cosine), and with it the echo estimate; a hard start would click once per reflection, and nothing has to wait for the end of the echo. With a silent microphone there is no older echo, and the speaker sound is taken as it is. While the canceller goes on, the 512/128 STFT stage (residual echo and dereverb) starts and stops with the same 20 ms blend, from a cleared STFT and after `AecConstants.POST_OVERLAP_SAMPLES = 384` samples.
6. **Reported delay (`ILatencyReportingNode`)**: $128$ samples for the hop queue (none while the engine delivers blocks of exactly $128$) plus $512 - 128 = 384$ for the STFT overlap-add (only while Room Dereverb is switched on with a strength above $0$ %, or echo cancellation runs with a residual suppression depth above $0$ dB); $0$ while the node passes the sound through. At $48\text{ kHz}$ this is at most $\approx 10.7\text{ ms}$. It is part of the **Total delay** and of the time a resting AI Denoise model waits for the last sound.

> **Resolved Defects (`KD-001` & `KD-002`, M11.1 and M11.2)**: the automated echo cancellation and monitor work is implemented, and both defects are `Resolved` (2026-12-12) in [`KNOWN_DEFECTS.md`](./KNOWN_DEFECTS.md); the live open-speaker check at `0 dB` and `+10 dB` gain is open in [`BACKLOG.md`](./BACKLOG.md). The browser Worklet targets `768` samples of monitor queue with a `1536` cap, raised to `buffer` / `2 × buffer + 1024` for larger engine buffers (KD-015).

#### Parameters (`AecParamKeys`, ranges and defaults of `AecConstants`)

| Parameter | Unit | Range | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `cancelSpeakerLoop` | bool | `True` \| `False` | `True` | Speaker echo cancellation on or off |
| `refDevice` | string | loopback device id | Windows default speakers | Far-end reference device |
| `aecStrength` | % | `[0, 100]` | `75` | Basic macro |
| `tailMs` | ms | `[32, 256]` | `128` | Echo tail covered by the filter partitions |
| `delayMode` | Enum | `auto` \| `manual` | `auto` | Bulk delay estimate or fixed value |
| `manualDelayMs` | ms | `[0, 250]` | `0` | Used when `delayMode` is `manual` |
| `stepSize` | scalar | `[0.20, 0.85]` | `0.721875` | Highest adaptation step $\mu_{\text{cap}}$, used as it is. Settings of schema 9 and older held a value that was multiplied by `1.65` and then limited to this range; they are converted once and sound the same |
| `dtdSensitivity` | scalar | `[0.10, 0.90]` | `0.675` | Double-talk detector |
| `resDepthDb` | dB | `[0, 36]` | `16.5` | Residual echo suppression depth |
| `gainFloorDb` | dB | `[-60, -6]` | `-24` | Lowest gain of the spectral post-filter |
| `dereverbEnabled` | bool | `True` \| `False` | `False` | Room dereverb on or off |
| `dereverbStrength` | % | `[0, 100]` | `45` | Dereverb amount |
| `roomRt60Ms` | ms | `[150, 1200]` | `450` | Assumed reverberation time: the estimated tail falls by 60 dB in power within it |
| `earlyReflectMs` | ms | `[20, 60]` | `32` | Early reflections that are kept |
| `divergenceGuard` | bool | `True` \| `False` | `True` | Resets a diverging shadow filter |

In Basic Mode `aecStrength` derives `stepSize` $= \max(0.20,\ 0.165 + 0.7425\,a)$, `resDepthDb` $= 22\,a$ and `dtdSensitivity` $= 0.45 + 0.30\,a$ with $a = \text{aecStrength}/100$; at $0\%$ adaptation and suppression are off. The defaults of these three are what the default strength gives; a saved Advanced node that does not name one keeps the former default (`0.7425`, `18` and `0.55`).

---

## 12. Shared DSP Math & Level Stages (Library Refactor — Implemented)

Formulas used by more than one node are implemented once in `src/dsp_math` and `src/dsp_output_controls`.

**Unit conversion and metering**

$$a = 10^{\,dB/20}, \qquad dB = 20\log_{10}\!\big(\max(|x|,\varepsilon)\big), \qquad dB_{pow} = 10\log_{10}(\max(p,\varepsilon))$$

- Amplitude epsilon $\varepsilon = 10^{-12}$ everywhere (`DspPrimitiveConstants.EPSILON`); displayed levels are clamped at $-120$ dBFS (`DspBaseConstants.SILENCE_DBFS`). Telemetry and the recorder use the same path as the DSP.
- $\mathrm{rms}=\sqrt{\tfrac1N\sum x_i^2}$, computed by `LevelMeter`; peak is $\max|x_i|$. There is one calculation: `s_Energy` is $\sum x_i^2$ as a dot product without a new array (in the type of the samples, or in float64 when the caller asks), `s_MeanSquare` is $\tfrac1N$ of it (all energy decisions of echo cancellation and the speech gate) and `s_Rms` its root.

**Smoothing**

- One-pole blend $y_n = \alpha\,y_{n-1} + (1-\alpha)\,x_n$ (`OnePoleSmoother.s_Blend`), coefficient from a time constant $\alpha = e^{-1/(f_s\,\tau)}$.
- `ParameterSmoother`: zipper-free gain ramp (0 ms means instant); `DcBlockerFilter`: first-order 5 Hz DC blocker with float64 state.

**Crossfades**

- `ParametricCrossfader`: equal-gain fade of any length, linear or raised cosine (`FadeCurve`). `HighPassSlopeCrossfader` uses it between two filters, `BypassCrossfader` between a node's input and output (§1.1), and the audition monitor between two selections (5 ms raised cosine).

**Level stages (`src/dsp_output_controls`)**

- `GainStage`: target $g = s\cdot 10^{dB/20}$ with $s=-1$ when polarity is inverted; ramp toward $g$; snaps to the target before the first processed block.
- `CeilingCap`: $\mathrm{cap}_n=\min(1.0,\ \text{ramp to }10^{dB_{cap}/20})$; counts samples with $|y|>1.0$ (clip hits) and $|y|>\mathrm{cap}_n$ (cap hits); output $y\leftarrow\mathrm{clip}(y,-\mathrm{cap}_n,+\mathrm{cap}_n)$.
- `HeadroomMeter`: $-20\log_{10}(\max(\mathrm{peak},\varepsilon))$.
- Mic Input, Virtual Output and the passthrough placeholder nodes are compositions of these stages.
- `SafetyLimiter` *(Implemented M12 Task 12-000 in `src/dsp_output_controls/safety_limiter/safety_limiter.py`)*: fulfills the reserved `SafetyLimiter(ILevelStage)` slot with the four-stage Signalsmith zero-overshoot lookahead brickwall engine (`TruePeakOversampler` $\to$ `SlidingWindowMin` $\to$ dual-stage PDR release $\to$ drift-free `CascadedBoxSmoother` + `CircularDelayLine`), powering `PeakLimiterNode` with zero hard clipping.

**Spectral, dynamics, and filter design primitives**

- `FftEngine` (real FFT), `WindowFactory.s_HannPeriodic`, `StftFrameProcessor` (periodic sqrt-Hann, COLA normalisation) feed the AEC.
- `BiquadDesigner.s_ButterSos` designs the Butterworth sections used by the side-chain filters of the gate and the compressor, before the DSP thread takes the settings over (`IPreparedDesignNode`); `BiquadSosCascade` runs them with persistent float64 state.
- `SubWindowMinimum` is the Cohen–Berdugo two-buffer running minimum used by the AEC's MCRA noise tracker. The gate's floor tracker (stationarity-gated median of sub-window means) is a different algorithm and stays inside the gate.
- *(Implemented M12 Task 12-000 additions in `src/dsp_math/`)*: `DspUnitConverter.s_DbToLinearInto` (vectorized $10^{\text{dB}/20}$), `SlidingWindowMin` (van Herk-Gil-Werman C-speed block min), `CascadedBoxSmoother` (drift-free `int64` `1 << 32` fixed-point + vectorized `cumsum` 3-box $C^2$ FIR smoother), `TruePeakOversampler` (unmodified normative ITU-R BS.1770-4/5 Table 3 48-tap 4-phase polyphase FIR + aligned `|x[n - 6]|` impulse guard), and `KWeightingLoudnessMeter` (BS.1770-4 / Brecht De Man bilinear 2-stage K-weighting + `400 ms` momentary LUFS).

---

## 13. Neural Speech Gate & Multi-Client API Hook Node (`speech_gate`, Milestone 13 · Tasks 13-001 / 13-001b / 13-001c / 13-001d / 13-003 **Implemented**)

> **Research Dossiers**: [`docs/dsp_research/neural_vad_gate.md`](./docs/dsp_research/neural_vad_gate.md) (Silero VAD v5 MIT, Jia et al. MarbleNet ICASSP 2021, Ding et al. Personal VAD, Zazo et al. Interspeech 2016, Tong et al. ICASSP 2016, EARS / BERSt / MUSAN / LibriSpeech / FSD50K) & [`docs/dsp_research/voice_activity_hook.md`](./docs/dsp_research/voice_activity_hook.md) (ITU-T G.729B, Sohn et al. 1999, Moattar & Homayounpour 2009, Martin 2001, Ramírez et al. 2004, ITU-T P.56 / P.340) · **Plan Deck**: [`docs/plans/m13_neural_speech_gate_plan.md`](./docs/plans/m13_neural_speech_gate_plan.md)

- **Main Neural Gate (`GATE` default / `OBSERVE` pass-through)**: `SpeechGateNode` (`speech_gate`, optional user-placeable DAG node, manually placeable; in the default chain after `hpf` and before `denoise`) classifies speech vs. non-speech and gates all downstream nodes (`y[n] = x[n - L] · g[n]` with `CircularDelayLine` lookahead `L = 120 ms` default (plan 13-001c; was `150`, then `60 ms`), any whole number of ms in `20–4000 ms`, raised-cosine attack `5 ms` / release `40 ms`, `floorDb = -120 dB`). `GateOutputMode.OBSERVE` provides zero-latency unity pass-through for external hook-only operation.
- **Minimum Voice Level (plan 13-001b, 2026-12-08, user-approved)**: `SpeechLevelGate` follows the undelayed input with a block mean-square power envelope (`LevelMeter.s_MeanSquare`, allocation-free; one-pole `5 ms` attack / `120 ms` release, per-block coefficient `a^n`). While the envelope is below `minLevelDb` (default **−50 dBFS**, range −80 = Off … −10) the hop probability is forced to `0` before smoothing and the FSM; once open the threshold drops by `6 dB` (hysteresis, as in the noise gate dossier `noise_gate.md`) so decaying syllables do not chatter. This rejects real but distant speech (a call on speakers in another room), which a speech/non-speech classifier alone cannot. Telemetry: `input_level_dbfs`, `level_gate_open`. Basic mode exposes `minLevelDb` and `hangoverMs` (Close Delay).
- **Latency budget (2026-12-08, user requirement)**: input → browser monitor delay should stay within `80–160 ms`, and with the fastest options chosen all lookaheads together (speech gate + compressor + limiter) must not exceed `80 ms`. Measured on the default chain: WASAPI input `≈22 ms`, AEC dereverb `≈10.7 ms`, limiter `1.5–5 ms`, compressor `0–5 ms`, speech gate `L`, browser monitor queue `16–32 ms` plus the AudioContext output latency. **Superseded by plan 13-001c (same day)**: the user then measured clipped word starts and decided that delay is better than a cut onset. Replaying their take showed two causes: the upstream Noise Gate (no look-ahead) muted the build-up, and `L = 60 ms` was shorter than Silero's decision on soft starts. Now: Noise Gate look-ahead (chain default `20 ms`), speech gate `L = 120 ms` default with a `20 ms – 4 s` range, presets `conversation 120 / noisy_desk 120 / whisper_sensitive 200 / fast_ptt 60 ms`. The fastest options still sum to `≤ 80 ms` (fast_ptt 60 + comp 5 + limiter 5 + gate Off); `test_fastest_lookaheads_sum_within_80ms` pins it. History: on 2026-12-08, before AI Denoise joined the default chain, it was about `205–250 ms` end to end. The present sum is what the app shows as **Total delay** (`VoiceDelayReporter`, `src/app/voice_delay_reporter/`); it depends on the AI Denoise model and the devices. **Measured 2026-12-29** (offline, a speech file through the default chain at 128 samples and 48 kHz, AI Denoise DPDFNet-8 on the processor, no audio device): the output lags the input by `239.5–240.7 ms`. That is the delay the nodes report (`239.6 ms`: speech gate 120, AI Denoise 90, Noise Gate 20, echo canceller 8, limiter 1.6). **Not measured and not in this figure**: the microphone stream, the computing time, the sound that waits for the output (target `40 ms`) and the output device buffer (`50 ms` asked of WASAPI).
- **Minimum Speech Time (`onsetMs`, 2026-12-08, user-approved)**: a level threshold cannot reject loud transients (finger snaps, key clicks are often louder than speech at the mic), so the FSM onset debounce is exposed in Basic mode: speech must be detected continuously for `onsetMs` before the gate opens. Range widened to `0–3000 ms` (UI `20 ms – 3 s`, log-scaled), default `0 → 40 ms` (the dossier value for the heuristic, also used for Silero; at a 32 ms hop it costs one extra hop). `onset_clip_risk` now adds `onsetMs` to the detection-time estimate, so values longer than the lookahead raise the clipped-onset warning.
- **Pluggable Detectors (`VadModelRunner`, LSP)**:
  - **Default (Task 13-001)**: `SileroVadRunner` wrapping MIT-licensed Silero VAD v5 (`silero_vad.onnx`, 309,633 params, 16 kHz, 512-sample / `32 ms` hop + 64-sample context, `state[2,1,128]`) via lazy-imported `onnxruntime`.
  - **No-ONNX Fallback**: `HeuristicVadRunner` (tonality from the spectral flatness of the `300–3400 Hz` band, 512-point FFT, times an SNR term above a tracked noise floor; after `voice_activity_hook.md`) keeps CI and model-less environments functional.
- **Real-Time & Offline Determinism**: Audio thread is strictly zero-allocation (copies raw host-rate mono samples into lock-free `SpscRingBuffer`, sized for two of the largest blocks a slow microphone can deliver, and drains the hop queue); `VadInferenceWorker` runs `StreamingResampler` (`48k → 16k`), `MonoHopFramer`, and `VadModelRunner.m_infer_into()`. **One decision per hop in both modes (KD-018 fix C1, 2026-12-14)**: the worker thread writes every hop's probability into a preallocated `SpscRingBuffer` hop queue (`HOP_QUEUE_CAPACITY` 256 hops; a full queue drops the new hop and counts it in telemetry `vad_hops_dropped`), and `SpeechDecisionEngine.m_run` drains it each block and runs the level condition, smoother, warm-up and FSM once per hop with `hop_ms`; inline inference fills and drains the same queue, feeding it at most `MAX_BLOCK_SAMPLES` at a time so that nothing is dropped. Before the fix the worker path read only the newest value and credited it `hop_ms × hops-since-last-read`, so at 2048-sample blocks one 32 ms spike above `onThresh` counted as 64–96 ms and passed `onsetMs` 80, while hops between reads were never judged. A new node infers inline, for deterministic CLI / golden-vector / unit testing; `AudioEngineService` starts the worker thread via `IAsyncWorkerNode`. Default `FailPolicy.FAIL_OPEN` surfaces faults in `dsp_health` without muting the user. A detector step that fails is a fault until the reset; a step without a usable answer is not read as silence, and `SpeechGateConstants.MAX_UNUSABLE_HOPS = 2` of them in a row are a fault until a usable one. A step after the detector that fails (level, smoothing, state machine) is a fault until a later step decides again: the fail policy plays instead of the last decision. `OBSERVE` never mutes, whatever the fail policy.
- **Changing the Detector**: a model is loaded before the change reaches the audio thread (`m_prepare_vad_change`, for the gate and its solo copies; `DetectorSupply` keeps it). The running inference thread then takes the new detector over, or starts over after a reset, between two hops; the audio thread never loads a model and never waits for that thread. Until then the old detector stays, and the warm-up follows. A change that was not loaded before is refused while audio runs.
- **4-State Hysteretic FSM & Multi-Client SSE Broadcast (Task 13-003)**: `SILENT → ONSET_DEBOUNCE → ACTIVE → HANGOVER → SILENT` (`on = 0.50`, `off = max(on − 0.15, 0.01) = 0.35`, neural `onsetMs = 40 ms`, `minHoldMs = 150 ms`, `hangoverMs = 300 ms`; `HANGOVER` goes back to `ACTIVE` from `on` up, and the gate closes only on a hop below `off` once the close delay is over: a hop between the two is speech). Exposed via `IVoiceActivitySource` (`src/dsp_core/`, with `speaker_id: str | None` reserved for NN-2 speaker recognition) to `VadHookBroadcasterService` (Task 13-003, **implemented**; `src/api/vad_hook_broadcaster_service/`, daemon thread polling every primary speech source each 2 ms; release held back by `L + releaseMs`): `GET /api/hooks/vad/stream` (SSE, up to 8 clients, `TCP_NODELAY`, 30-frame drop-oldest channel per client, keep-alive comment after 1 s idle, first frame = event `snapshot` with every node's state, the last `seq` sent for it and released nodes as inactive (`KD-054`), then event `vad` edges with strictly increasing `id` per node), `GET /api/hooks/vad/status` (`nodes[]` with `node_id, active, probability, state, backend, model_loaded, vad_fault, clients`, plus `clients`, `dropped`, `last_event_age_ms`) and `POST /api/hooks/vad/test` (`active` bool, `hold_ms` 0-5000, default 500: an active test edge releases itself; 0 keeps it held until an explicit `active:false`). **Fail-safe release**: `active:false` is emitted on node disable/bypass, fault, stop, when the node is unwired from the processed chain or leaves the graph, and on server stop (after the queues were flushed), so an external push-to-talk key never sticks. All hook routes require an allowed `Host`/`Origin` (`HostOriginGuard`); the stream has no CORS header. Audition shadow clones never broadcast. A built-in virtual PTT key (`PttKeySender`, SendInput) is **not built** (decision O2, 2026-12-10). Bypassing or unwiring also forgets the decision and empties the lookahead: the node comes back closed (open in `observe`), does not press the key in silence and replays nothing (`KD-025`, `KD-036`). A saved backend whose model file is missing stays selected and runs its fallback, also after previewing another one (`KD-039`, `KD-046`, `KD-050`); a later Silero download replaces a weaker fallback (`KD-042`); a source whose stopping DSP worker is stuck counts as vanished (`KD-026`).

---
- **Health, model status and explicit download (Task 13-001d, implemented)**: `GET /api/health` carries an additive `vad` block (`nodes[]` with `node_id, backend, model_loaded, vad_fault`, `any_fault`, `model_present` verified against the pinned SHA-256; built by `VadHealthReporter`). `GET /api/models/silero` reports `state` (`idle/running/done/failed`), `present`, `sha256_ok`, `size_bytes`, `error`, `loaded`, `path`; `POST /api/models/silero/download` starts a single-flight background download (HTTP 409 `StatusCode.CONFLICT` while one runs; guarded by the Host/Origin check) through `PinnedModelFetcher.m_fetch` (pinned URL and SHA-256, atomic write; as for every model, its licence text is saved first and no model is installed without it) and never starts implicitly. On success the detectors of the gates set to Silero are built on the download thread (`m_prepare_voice_models`; gates already running it are skipped) and the prepared runners are handed to the DSP command executor, which only installs them, never builds, and drops a preparation made stale by a settings change (`m_reload_voice_models` -> `DetectorRunnerHost.m_reload_runner`), so the model loads without an audio restart or a gap; `loaded` and `error` report when a fallback detector still runs (for example without `onnxruntime`). Injected (pinned) runners are never replaced. Golden vectors for the heuristic runner (`out__node_speech_gate_heuristic`) are appended to the archive (existing arrays untouched).
- **Edge events (Task 4-003)**: whenever the gate target changes (open on speech, close after hangover, fail-open/closed policy while the model warms up or faults) the node pushes `SPEECH_GATE_OPENED` / `SPEECH_GATE_CLOSED` with the speech probability and input level into the `DspLog` ring; with `--dev` they appear in the runtime log stamped with the time they happened. The output is unchanged.

#### Parameters (`SpeechGateParamKeys`, ranges and defaults of `SpeechGateConstants`)

| Parameter | Unit | Range | Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `preset` | Enum | `conversation` \| `noisy_desk` \| `whisper_sensitive` \| `fast_ptt` \| `custom` | `conversation` | Editing a preset-owned value selects `custom` |
| `sensitivity` | scalar | `[0, 100]` | `50` | Sets `onThresh` $= 0.80 - 0.60\,s/100$ and `offThresh` $= \max(0.01, \text{onThresh} - 0.15)$; a preset sets the value that belongs to its `onThresh` |
| `gateMode` | Enum | `gate` \| `observe` | `gate` | `observe` passes the sound and only reports |
| `failPolicy` | Enum | `fail_open` \| `fail_closed` | `fail_open` | Output while the detector is faulted |
| `backend` | Enum | `silero_onnx` \| `heuristic` | `silero_onnx` | Speech detector |
| `onThresh` | probability | `[0.06, 0.95]` | `0.50` | Opens above |
| `offThresh` | probability | `[0.01, 0.90]` | `0.35` | Held at least `0.05` below `onThresh` (not below `0.01`) |
| `onsetMs` | ms | `[0, 3000]` | `40` | Minimum speech time before opening |
| `hangoverMs` | ms | `[0, 1500]` | `300` | Close delay |
| `minHoldMs` | ms | `[0, 1000]` | `150` | Shortest open time |
| `pttReleaseAlign` | bool | `True` \| `False` | `True` | Hook release waits for lookahead plus `releaseMs` |
| `lookaheadMs` | ms | whole `[20, 4000]` | `120` | Delay of the gated sound |
| `attackMs` | ms | `[1, 20]` | `5` | Fade in |
| `releaseMs` | ms | `[5, 300]` | `40` | Fade out |
| `smoothMs` | ms | `[0, 100]` | `20` | Smoothing of the speech probability |
| `floorDb` | dB | `[-120, 0]` | `-120` | Level of a closed gate |
| `minLevelDb` | dBFS | `[-80, -10]` | `-50` | Minimum voice level; `-80` switches it off |

## 14. Cross-Reference Documentation

- For interactive GUI controls, geometric pin sockets, and cable routing: see [`GUI_SPECIFICATION.md`](./GUI_SPECIFICATION.md).
- For peer-reviewed DSP papers, specialist engineering references, and scenario default matrices: see [`docs/dsp_research/README.md`](./docs/dsp_research/README.md) ([`noise_gate.md`](./docs/dsp_research/noise_gate.md), [`acoustic_echo_cancellation.md`](./docs/dsp_research/acoustic_echo_cancellation.md), [`compressor_and_limiter.md`](./docs/dsp_research/compressor_and_limiter.md), [`dynamics_primitives.md`](./docs/dsp_research/dynamics_primitives.md), [`neural_vad_gate.md`](./docs/dsp_research/neural_vad_gate.md), [`voice_activity_hook.md`](./docs/dsp_research/voice_activity_hook.md)).
- For M12 and M13 interactive architecture, UML graphs, and verification plans: see [`docs/plans/m12_compressor_and_limiter_plan.html`](./docs/plans/_legacy/m12_compressor_and_limiter_plan.html) and [`docs/plans/m13_neural_speech_gate_plan.md`](./docs/plans/m13_neural_speech_gate_plan.md).
- For threading, lock-free ring buffers, and DAG execution architecture: see [`ARCHITECTURE.md`](./ARCHITECTURE.md).
- For milestone implementation schedule and testing: see [`POC_DEVELOPMENT_PLAN.md`](./POC_DEVELOPMENT_PLAN.md).
- For known operational defects and deferred improvements: see [`KNOWN_DEFECTS.md`](./KNOWN_DEFECTS.md).
- For M09 tabula-rasa review notes and stabilization rationale: see [`docs/reviews/m09_io_and_aec_review_notes.md`](./docs/reviews/m09_io_and_aec_review_notes.md).

