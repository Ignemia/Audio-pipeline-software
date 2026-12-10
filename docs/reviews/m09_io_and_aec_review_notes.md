# Milestone 09 + Live Audio Stabilization — Tabula-Rasa Review Notes & Intent Guide

> **HISTORICAL (2026-12-09)**: written for the then-uncommitted M09 working tree (base `60251a6`); M09 has long been committed and the code was refactored to one class per directory, so file paths and commands below are historical. Current as-built description: [`docs/plans/m09_io_and_aec_asbuilt.md`](../plans/m09_io_and_aec_asbuilt.md).

> **Audience**: Reviewer Agent inspecting the uncommitted changes on branch `main` (relative to commit `60251a6`).  
> **Purpose**: Explain *what* changed, *why* each structural and DSP decision was made, *what invariants* the code relies on, and *what known limitation* (`KD-001`) was explicitly accepted for post-M09 follow-up so you can audit the diff accurately from first principles without guessing prior debugging context.

---

## 1. Review Scope & How to Inspect the Changeset

- **Repository State**: Branch `main`, base commit `60251a6` (**uncommitted** working tree — prepared for review before committing).
- **Files Changed**: 26 modified tracked files + 9 new code/test files + documentation/review notes added in this prep pass.
- **Suggested Inspection Commands**:
  ```powershell
  # Overview of everything in the review changeset
  git status --short
  git diff --stat 60251a6

  # Inspect code diffs (excluding plan HTML decks if reviewing logic first)
  git diff 60251a6 -- main.py src/ design/ tests/
  ```
- **New Source & Test Modules (`??` Untracked)**:
  - `src/dsp_math/` — Shared zero-alloc DSP utilities, `ParameterSmoother`, `DcBlockerFilter`, `CircularDelayLine`, `StftFrameProcessor`, `BiquadSosCascade`, `AudioHopFramer`.
  - `src/dsp_nodes/{mic_input,virtual_output}/node.py` — `MicInputNode` (`input`) and `VirtualOutputNode` (`output`).
  - `src/audio/loopback.py` — Pure-`ctypes` Windows Core Audio (`IAudioClient` / `IAudioCaptureClient`) WASAPI loopback capture & SPSC reference transport.
  - `src/dsp_nodes/aec/node.py` — `EchoCancellationNode` (`aec`) combining GCC-PHAT delay estimator, Double-Talk Detector, Dual-Filter PBFDAF linear echo canceller, and shared-STFT Wiener RES + Room Dereverb post-filter.
  - `tests/test_dsp/test_primitives.py`, `tests/test_dsp/test_io_nodes.py`, `tests/test_audio/test_loopback.py`, `tests/test_dsp/test_aec.py`, `tests/test_api/test_m09_io_and_aec_api.py`.

---

## 2. High-Level Architectural Intent

Milestone 09 delivers three tightly coupled capabilities inside the **Phase 3 `--test-env` (`implemented_only`) harness** while preparing a zero-allocation blueprint for the future Rust rewrite:

1. **Task `9-001` — Real-Time I/O Conditioning & Shared Primitives**:
   Replace the Phase 2 `PassthroughAudioNode` stubs on `input` and `output` with real `MicInputNode` (`5 Hz` DC offset blocker, `[-24, +24] dB` smoothed trim, `180°` phase invert) and `VirtualOutputNode` (`[-24, +24] dB` master gain, smoothed `[-36, 0] dBFS` `outputCap` ceiling, hard `[-1, +1]` safety guard, clip/cap telemetry).
2. **Task `9-002` — Non-Blocking Windows Speaker Loopback + Dual-Filter Speaker AEC & Room Dereverb**:
   Capture far-end speaker audio on Windows using pure-`ctypes` COM (`AUDCLNT_STREAMFLAGS_LOOPBACK`) with zero native compiler/wheel dependencies, downmix stereo or 5.1/7.1 spatial virtual surround safely to mono, and feed a single-pop far-end reference buffer cleanly into both the Master `aec` node and any `AuditionShadowPool` clone. Process `aec` inside constant `128`-sample hops (`AudioHopFramer`) via GCC-PHAT alignment, dual-filter PBFDAF, Geigel + coherence DTD, and a single shared `512/128` STFT Wiener post-filter (RES + optional RT60 Room Dereverb).
3. **Task `9-003` + Hardware Stabilization — Optional `+ Add Filter` UI, Continuous `AudioWorklet` Monitor & Live Control**:
   Keep `EchoCancellationNode` hidden from the default `Mic Input -> Virtual Cable` canvas until added via `+ Add Filter` (auto-spliced downstream of `Mic Input`), expose Basic + Advanced controls with live telemetry + a built-in `AecEchoTestBurstPlayer`, make segmented popup toggles trigger immediate live preview (`applyPopupToggle`), and upgrade `BrowserAudioMonitorPlayer` to an inline Blob `AudioWorklet` (`MonitorRingProcessor`) at `48 kHz` so live monitoring does not click or alias on `96 kHz` OS playback devices.

### Governing Coding Constraints (`AGENTS.md`)
- **Strict SOLID OOP & Microservices**: All functions, math formulas, validators, constants, and string catalogs live inside classes or `Enum`s (no module-level procedural functions; minimal inline literals inside method bodies).
- **Non-`None` Return Contract**: Every method except `__init__` returns an explicit typed value (`bool`, numeric count/dB, or `ServiceResult[T]`).
- **Audio Real-Time Safety**: No locks, disk/network I/O, or per-block heap growth inside DSP `_process_core()` or audio callbacks. All scratch arrays and circular FIFOs are pre-allocated and resized only if block size exceeds initial capacity (`1024`).

---

## 3. File-by-File Ownership Map (Recommended Reading Order)

| Order | File | Responsibility / Role in This Diff |
| :--- | :--- | :--- |
| 1 | `src/dsp_core/` | Adds `IReferenceAwareNode`, `AudioNode.apply_parameter_batch()` (`_batch_depth` single version bump), and in-place `AudioNode.sync_from()` (no longer calls `clear_parameters()`). |
| 2 | `src/dsp_math/` | Reusable zero-alloc DSP kernels: `DspUnitConverter`, `DspValueValidator`, `ParameterSmoother`, `CircularDelayLine`, `DcBlockerFilter` (`f64`), `StftFrameProcessor` (512/128 COLA), `BiquadSosCascade`, and `AudioHopFramer`. |
| 3 | `src/dsp_nodes/{mic_input,virtual_output}/node.py` | Concrete `MicInputNode` (`input`) and `VirtualOutputNode` (`output`) with clip/cap/DC telemetry and shadow-safe cloning. |
| 4 | `src/audio/ring_buffer.py` | Adds `SpscRingBuffer.skip(count)` for consumer-side drift trimming without breaking single-writer SPSC invariants. |
| 5 | `src/audio/loopback.py` | Pure-`ctypes` COM WASAPI loopback device enumeration + capture + ITU 6ch/8ch mono downmix + `LoopbackReferenceService`. |
| 6 | `src/dsp_nodes/aec/node.py` | `BulkDelayEstimator` (GCC-PHAT), `DoubleTalkDetector`, dual-filter `PbfdafEchoCanceller` with orthogonal energy guard, `SpectralPostFilterService`, and `EchoCancellationNode`. |
| 7 | `src/dsp_graph/audio_pipeline_service.py` & `src/audio/engine.py` | Single-pop far-end reference read in `AudioEngineService._dsp_worker_loop()` injected once into Master and `AuditionShadowPool` nodes; loopback target lifecycle management. |
| 8 | `src/audio/recorder.py` | Records optional `aec_avg_erle_db` and `loopback_device_name` metadata cleanly into A/B `RecordingManifest`. |
| 9 | `main.py` & `src/config/schema.py` & `src/config/state_store.py` | Registers `MicInputNode`, `VirtualOutputNode`, and optional `EchoCancellationNode` in `DefaultPipelineCatalog`, ensures legacy `settings.json` stays valid, and uses `sync_from()`/batching during hydration. |
| 10 | `src/api/routes.py`, `src/api/controllers.py`, `src/api/server.py` | Adds `playback_outputs` on `/api/devices`, `POST /api/audio/loopback`, optional `aec` `--test-env` unlock, atomic `apply_parameter_batch()` in `PUT /api/nodes/<id>`, `_sync_aec_loopback()` gated by `is_loopback_required()`, and HTTP `begin_session()` ordering fix. |
| 11 | `design/mockup/index.html`, `style.css`, `mockup.js` | Optional `#node-aec` + `#mon-btn-aec`, Basic/Adv AEC popups, live ERLE/Delay/Loopback/DTD card, `.aec-loop-warning` banner, `AecEchoTestBurstPlayer`, immediate `applyPopupToggle()`, and `MonitorRingProcessor` `AudioWorklet`. |
| 12 | `tests/**` | Updated existing tests + 27 new M09 tests (`123 / 123` total passing). |

---

## 4. Deep Dive: Non-Obvious Design Choices & *Why* the Code Looks Like This

If you read the code *tabula rasa*, several invariants and guards will look unusually defensive. Every one of them was introduced to fix a real audio artifact or concurrency bug observed on real hardware (`44.1 kHz` / `96 kHz` Windows devices, 7.1 virtual surround headsets, and open desktop speakers).

### Decision 1 — `AudioHopFramer` Primed with `hop_size` Zeros (`src/dsp_math/`, `src/dsp_nodes/aec/node.py`)
- **Why it exists**: PBFDAF uses `PBFDAF_BLOCK_SIZE = 128` (`N_FFT = 256`), and the shared STFT uses `DEFAULT_STFT_HOP = 128` (`N_FFT = 512`). On `44.1 kHz` Windows microphones resampled to `48 kHz`, audio callbacks arrive with alternating **`139` and `140` samples** (not multiples of `128`). Similarly, `BufferSizePreset` supports `64`-sample callbacks.
- **Why naive chunking failed**: Leaving trailing modulo samples (`n % 128`) bypassed or raw-copied caused massive sample jumps (`23.7×` jump ratio) every `~3 ms`, which sounded like crackly static whenever AEC or Dereverb was enabled.
- **What `AudioHopFramer` does**:
  - When `n == 128` and the framer has no queued fractional tail (`is_clean_aligned()`), `EchoCancellationNode._process_core()` takes the zero-latency direct path (`_run_128_hop_pipeline()`).
  - For any other block size (`64`, `139`, `140`, `256`), it pairs mic + aligned reference into `AudioHopFramer`, pops exact `128`-sample hops through `_run_128_hop_pipeline()`, pushes processed hops to `_out_fifo`, and pops exactly `n` continuous samples out.
  - **Why `reset()` primes `_out_w = self._hop_size` (`128` zeros)**: Ensures `_out_fifo` always has at least `n` samples ready after the first callback even when `n < 128` or `139`/`140` alternates against `128`, trading a constant 1-hop (`2.67 ms`) structural delay for 100% glitch-free continuity (`jump_ratio = 0.775×`).

### Decision 2 — Dual-Filter Shadow/Foreground `PbfdafEchoCanceller` + Orthogonal Energy Guard (`src/dsp_nodes/aec/node.py`)
- **Why it exists**: Single-filter PBFDAF failed catastrophically in two scenarios:
  1. Unconverged / mis-delayed speaker echo during cold start or loud-speaker double-talk added anti-correlated errors onto near-end voice, blowing up RMS (`5.50×` noise blowup) — the literal *"angry lava"* distortion the user hit.
  2. Tight single-filter divergence resets wiped weights prematurely on natural speech pauses.
- **How Dual-Filter + Orthogonal Guard solves it**:
  - **Shadow filter (`_w_shadow`)** adapts continuously via regularized constrained MDF (`NLMS_REG_FRACTION = 0.01 * mean(_sxx)`, `NLMS_OVERLAP_COMPENSATION = 1.25`, `NLMS_MAX_NORM_STEP = 0.90`) using `err_bg`.
  - **Foreground filter (`_weights`)** produces the actual output `err_fg` and is **only promoted** from `_w_shadow` when shadow error stays genuinely lower than both foreground error (`SHADOW_PROMOTE_RATIO = 0.94`) and raw mic energy (`SHADOW_PROMOTE_MIC_RATIO = 0.96`) for `SHADOW_PROMOTE_STREAK = 3` consecutive frames.
  - **Separate divergence guards**:
    - Shadow resets back to `_weights` only if smoothed shadow error exceeds `1.85×` smoothed mic energy for `4` blocks (`DIVERGENCE_RATIO = 1.85`, `DIVERGENCE_PATIENCE_BLOCKS = 4`). Earlier tighter thresholds (`1.35×` / `2` blocks) falsely triggered `7` resets during normal amplitude valleys and crippled ERLE to `10.5 dB`; relaxing to `1.85` / `4` restored synthetic RIR ERLE well past `20 dB`.
    - Foreground softly decays (`FG_DIV_DECAY = 0.25`) if `e_err_fg > 1.25 * e_mic`.
  - **Hard Per-Frame Orthogonal Projection Guard (`_process_128_frame`, lines 671–687)**:
    Before emitting `err_out` and `echo_out`, if `e_err_fg > e_mic`, the node projects `mic_128` onto `echo_fg` with $\beta = \operatorname{clamp}(\frac{\langle \text{mic}, \hat{e} \rangle}{\|\hat{e}\|^2 + \epsilon}, 0, 1)$ and outputs $\text{mic} - \beta \hat{e}$. By Pythagorean orthogonality, **$E_{\text{out}} \le E_{\text{mic}}$ holds mathematically on every single 128-sample frame**, even if speakers blast loud audio directly into live browser self-monitoring.

### Decision 3 — `DoubleTalkDetector`: 256 ms Geigel Tail + Stage-2 `erle_db >= 4.0` Gate (`src/dsp_nodes/aec/node.py`)
- **Why Stage 1 uses a 96-block ring (`DTD_TAIL_BLOCKS = 96`)**: `96 × 128` samples `@ 48 kHz` equals **`256 ms`**, covering the entire acoustic delay + RIR tail. Checking instantaneous block energy ratio `e_mic / e_ref` alone fails whenever speaker audio lags by `50–150 ms` across a room.
- **Why Stage 2 (`inst_corr` + excess ratio) is gated by `erle_db >= 4.0`**: When testing cold-start echo convergence without near-end voice, `_echo_est` initially is weak/uncorrelated (`erle_db ≈ 0`). When Stage 2 ran un-gated from frame 0, it triggered ~392 false double-talk freezes and stalled convergence. Keeping Stage 2 gated at `erle_db >= 4.0` relies safely on the dual-filter + orthogonal guard during initial convergence, then engages Stage 2 protection cleanly once the foreground filter is locked onto the speaker echo path.

### Decision 4 — `SpectralPostFilterService`: 3-Bin + Temporal PSD Smoothing & `DEREVERB_OVER_SUB = 0.65` (`src/dsp_nodes/aec/node.py`)
- **Why it looks conservative**: Computing raw per-bin Wiener gains directly from single-frame DFT magnitudes produced tonal "musical noise" grain (*"possessed sand"*) when Dereverb or RES was active, and high dereverb over-subtraction hollowed out close-mic vocals.
- **As-built design**:
  - Single shared `512/128` $\sqrt{\text{Hann}}$ STFT (`_err_stft`) serves both RES and RT60 Dereverb (`zero` extra transform latency).
  - Instantaneous PSDs are 3-bin smoothed (`[0.2, 0.6, 0.2]`) and EMA-smoothed temporally (`POST_PSD_SMOOTH = 0.72`).
  - Dereverb uses delayed late-reverb tail estimation with `DEREVERB_OVER_SUB = 0.65` and a strength-scaled gain floor `max(gain_floor, 1.0 - 0.75 * strength_scale)` followed by asymmetric attack/release smoothing (`POST_GAIN_ATTACK = 0.78`, `POST_GAIN_RELEASE = 0.50`).

### Decision 5 — `AudioNode.apply_parameter_batch()`, In-Place `sync_from()`, and Basic Mode Macro Priority (`src/dsp_core/`, `src/dsp_nodes/aec/node.py`, `src/api/controllers.py`)
- **Why `sync_from()` stopped calling `clear_parameters()`**: Previously, `AudioNode.sync_from()` cleared parameters and reset internal filter objects (`DcBlockerFilter`, `ParameterSmoother`), causing audible clicks and DC bias resets whenever the user solo-auditioned or tweaked a slider live. Now `sync_from()` pops only obsolete keys and delegates to `apply_parameter_batch(..., enabled=..., mode=...)`, updating targets in place while keeping `DcBlockerFilter` IIR `zi` state and `ParameterSmoother._current` intact (`immediate=False` during live sync; immediate only on `create_audition_clone` / constructor init).
- **Why `_batch_depth` exists**: `AuditionShadowPool` synchronizes clones lazily in `O(1)` when `source.get_param_version() != clone.get_param_version()`. Without `_batch_depth`, applying 10 parameters in a single `PUT /api/nodes/<id>` bumped version 10 times mid-update, allowing the audio worker thread to observe half-updated parameter states (e.g., `mode: basic` before `aecStrength: 0`). `_batch_depth` guarantees **one** atomic `_param_version` increment at the end of `apply_parameter_batch()`.
- **Why `apply_basic_macros()` leaves `self._parameters["stepSize"] = 0.10` when `aecStrength = 0%`**:
  - Earlier, Basic Mode presets in `settings.json` / UI payloads still carried stale Advanced keys (e.g. `stepSize = 0.45`, `resDepthDb = 18.0`), so setting `Basic` Strength to `0%` didn't silence AEC if `stepSize` happened to be processed before or after `aecStrength`.
  - `EchoCancellationNode.apply_parameter_batch()` explicitly calls `apply_basic_macros()` *after* the batch whenever `mode == BASIC` and `aecStrength` is present.
  - At `0%`, `self._step_size` and `self._res_depth_db` are zeroed internally AND `is_aec_effective()` returns `False`, **while** `self._parameters[AecParamKeys.STEP_SIZE]` keeps `BASIC_MIN_STEP_SIZE` (`0.10`, inside valid schema `[0.05, 0.85]`) so settings persistence / schema validators never reject saved Basic `0%` configs.

### Decision 6 — Pure-`ctypes` `WasapiLoopbackStream`, ITU 6ch/8ch Downmix & Consumer-Side SPSC `skip()` (`src/audio/loopback.py`)
- **Why pure `ctypes`**: `sounddevice 0.5.6` / PortAudio does not expose WASAPI loopback capture without custom `pyaudiowpatch` native builds. Talking directly to `ole32` + `IMMDeviceEnumerator` + `IAudioClient::Initialize(..., AUDCLNT_STREAMFLAGS_LOOPBACK)` inside `WindowsComApartmentScope` adds zero native build friction and maps 1:1 to Rust's `wasapi` crate.
- **Why ITU 6ch/8ch weights (`ITU_DOWNMIX_6CH` / `ITU_DOWNMIX_8CH`)**: Windows virtual-surround headset endpoints (e.g., Razer/SteelSeries/DTS/Windows Sonic 7.1 devices) expose 6 or 8 channels where stereo playback populates only FL/FR (`ch 0, 1`) while surround channels are `0.0`. Uniform `mean(axis=1)` (`1/8`) attenuated speaker reference by **`-12 dB`** (`-18 dB` power), starving GCC-PHAT and PBFDAF. Explicit ITU weights `(0.5, 0.5, 0.35, 0.0, 0.25, 0.25, ...)` preserve stereo unity level cleanly.
- **Why drift trimming (`skip()`) moved from `_capture_loop()` to `read_aligned_block()`**: Initially `_capture_loop()` (the producer thread) called `self._ring.skip(excess)` when loopback queued past `MAX_FILL_BLOCKS = 6`. In a lock-free SPSC ring buffer (`SpscRingBuffer`), **`_read_pos` may ONLY be written by the consumer thread**, otherwise producer and consumer race and corrupt sample framing! Moving `skip(avail - target_queued)` strictly inside `read_aligned_block()` restores strict SPSC single-writer safety.

### Decision 7 — Single-Pop Far-End Reference Broadcast (`src/audio/engine.py`, `src/dsp_graph/audio_pipeline_service.py`)
- **Why**: Both Master DAG (`VirtualOutput`) and `AuditionShadowPool` (`Solo` / `Multi` Monitor / Track B A/B Recording) need the exact same speaker reference block simultaneously. Popping `LoopbackReferenceService.read_aligned_block()` **once per block** in `AudioEngineService._dsp_worker_loop()` and broadcasting that immutable slice via `AudioPipelineService._inject_reference()` prevents double-consuming the loopback ring (which previously ran both pipelines at `2×` speed / phase-torn echo cancellation whenever headphones monitor or A/B recording was active).

### Decision 8 — `HttpControlServerService` `begin_session()` Before Headers (`src/api/server.py`)
- **Why**: `/api/audio/monitor.pcm` sends continuous HTTP chunked `f32le` frames (`_stream_browser_monitor_pcm`). Previously, if the browser toggled nodes rapidly and opened a replacement monitor stream before `begin_session()` superseded the old `session_id`, both threads could briefly stay alive or miss termination ordering cleanly. Calling `session_id = stream_svc.begin_session()` on line `160` *before* writing HTTP response headers guarantees any previous stream exits its loop immediately cleanly.

### Decision 9 — Continuous `48 kHz` `AudioWorklet` (`MonitorRingProcessor`) (`design/mockup/mockup.js`)
- **Why `AudioBufferSourceNode` scheduling clicked on hardware**: Scheduling tiny `128`-sample (`2.67 ms`) one-shot `AudioBufferSourceNode`s at JS timer granularity caused micro-gaps on `96 kHz` Windows playback hardware whenever sample-rate conversion (`48 -> 96 kHz`) met browser timer jitter.
- **Why inline Blob `AudioWorklet`**:
  - `MonitorRingProcessor` is bundled directly in `BrowserAudioMonitorPlayer.WORKLET_CODE` via `URL.createObjectURL(new Blob(...))`, requiring zero separate static file route or MIME edge cases while working seamlessly in Chrome/Edge/Firefox on `http://127.0.0.1:8765/`.
  - `prepareAudioContext()` prefers `sampleRate: 48000` (matching the DSP output) and falls back gracefully to native OS rate with linear fractional-phase interpolation (`this.fracPhase`) + prime/drift hysteresis (`primeSamples = 1536`, `targetQueued = 2048`, `maxQueued = 6144`) and soft `0.92` decay on underrun rather than harsh zero-step pops. An `AudioBufferSourceNode` fallback remains if `audioWorklet` is unavailable.

### Decision 10 — Optional `#node-aec`, Immediate Segmented Previews & Loopback Safety UX (`design/mockup/`)
- `aec` starts `hidden: true` (`connections` defaults cleanly to `Mic Input -> Virtual Cable`) so default baseline testing stays uncluttered, and unlocks inside `+ Add Filter` (even under `--test-env`) where adding it auto-splices `src -> aec -> dst` and removing re-bridges `src -> dst`.
- Clicking any segmented toggle (`dcBlock`, `phaseInvert`, `cancelSpeakerLoop`, `dereverbEnabled`, `delayMode`, `divergenceGuard`) calls `applyPopupToggle()`, which immediately cancels stale debounce timers, pushes live preview via `syncNodeParams(..., true)`, and updates speaker loopback activation without requiring the user to click **OK** first.
- `.aec-loop-warning` warns users about browser-monitor-through-open-speakers positive feedback, and `AecEchoTestBurstPlayer` temporarily pauses browser monitor playback during its `2.5 s` chirp + modulated speech-band burst so testing AEC convergence on open speakers does not self-oscillate.

---

## 5. Approaches Tried & Abandoned During Stabilization

| Abandoned Approach | Why It Failed on Hardware | Replacement in Final Code |
| :--- | :--- | :--- |
| Producer-thread `self._ring.skip()` in `_capture_loop()` | Violated SPSC single-writer `_read_pos` contract; corrupted read framing under drift | Moved `skip()` strictly into consumer-side `read_aligned_block()` |
| Un-gated Stage-2 DTD correlation from frame 0 | Froze adaptation `~392` times on unconverged echo before ERLE built up | Gated Stage 2 behind `erle_db >= 4.0`; dual-filter + orthogonal guard handle cold start |
| Tight single-filter / `1.35×` 2-block shadow divergence reset | Reset weights `7×` during natural amplitude valleys; dropped ERLE to `10.5 dB` | Shadow/foreground dual filters with `DIVERGENCE_RATIO = 1.85` / `4` blocks + `1.25` FG guard |
| Per-bin raw Wiener post-filter gains + `1.0` dereverb over-sub | Created harsh "musical noise" grain and hollowed near-end vocals | 3-bin + `0.72` temporal PSD smoothing, `DEREVERB_OVER_SUB = 0.65`, asymmetric attack/release |
| `AudioNode.sync_from()` calling `clear_parameters()` | Wiped live `DcBlockerFilter` & smoother state on clone sync, causing audible clicks | In-place key reconciliation + `apply_parameter_batch()` with `_batch_depth` |
| Short `128`-sample `AudioBufferSourceNode` monitor playback | Timer jitter & `48 -> 96 kHz` resampling clicks in browser monitor | `48 kHz` `AudioContext` + `MonitorRingProcessor` `AudioWorklet` (16k ring + linear interp fallback) |

---

## 6. Known Defects & Next Prioritized Work

- **`KD-001` (Logged in [`KNOWN_DEFECTS.md`](../../KNOWN_DEFECTS.md))**:
  `Mic Input -> Echo Cancellation` works decently across normal gains (`trim <= -8 dB`), **but pushing `Mic Input` trim above `-8 dB`** makes an acoustic/monitor feedback tail audible even from idle ambient room noise alone. Accepted as deferred room for improvement (workaround: keep trim `<= -8 dB` on open speakers or use headphones).
- **Next Milestone**: **Milestone 11 (`5-State Noise Gate` — `src/dsp_nodes/gate/node.py`)** has been prioritized ahead of `M10` (`High-Pass Filter`) per user direction, both to deliver gating next and to silence idle ambient floor feeding into AEC (`KD-001`).

---

## 7. Verification Evidence

### Automated Test Suite (Post-Final Code Edit)
- **`.venv\Scripts\pytest.exe -q`**: **`123 passed` in `14.57s`** (`0` failures, `0` warnings).
  - `tests/test_dsp/test_primitives.py`: **8 / 8** (converters, validators, smoother, delay wraparound, 5 Hz DC blocker, STFT COLA unity, SOS cascade, `AudioHopFramer` across `64`/`139`/`140`/`256` blocks).
  - `tests/test_dsp/test_io_nodes.py`: **3 / 3** (`MicInputNode` trim/DC/phase/reset, `VirtualOutputNode` cap/clip/clone isolation, `sync_from()` preserving DC & smooth gain state).
  - `tests/test_audio/test_loopback.py`: **4 / 4** (PCM16/24/32/float decoding & 6ch/8ch ITU downmix, non-blocking silent fallback & consumer-side drift regulation, single-pop parity between Master & Shadow).
  - `tests/test_dsp/test_aec.py`: **7 / 7** (validation & Basic/Adv priority, `>= 20 dB` synthetic RIR ERLE + GCC-PHAT auto-delay lock, DTD voice preservation, Room Dereverb `> 4 dB` tail reduction, shadow isolation + real-time CPU budget, `44.1 kHz` `139/140` & `64` continuity, near-end speech over louder speakers & self-loopback non-amplification).
  - `tests/test_api/test_m09_io_and_aec_api.py`: **5 / 5** (devices + loopback HTTP endpoints, `--test-env` optional `aec` unlock/rewire/solo, settings roundtrip hydration, static UI contracts, Basic Mode `0%` strength overriding stale Adv keys).
- **`node --check design/mockup/mockup.js`**: Exit code `0`.

### Acoustic & Performance Diagnostics Recorded After Stabilization
- **`44.1 kHz -> 48 kHz` (`139`/`140`-sample blocks, AEC + Dereverb ON)**: `jump_ratio = 0.775×`, `hf_grit = 0.775×` (eliminated `23.7×` / `3.79×` boundary discontinuities).
- **Near-end speech over louder speakers**: `rms_ratio = 0.951×`, `hf_grit = 0.794×`, `jump_ratio = 0.986×` (eliminated `5.50×` RMS blowup).
- **Real-time dual-filter solo AEC latency (`input` + `aec` + shadow)**: `min = 0.50 ms`, `median = 0.55 ms`, `p95 = 1.46 ms`, `max = 1.82 ms` (inside `2.67 ms` per-128-sample deadline).

---

## 8. Suggested Review Checklist for the Tabula-Rasa Reviewer

Please scrutinize the uncommitted code directly against these critical invariants:

1. **Real-Time & Allocation Audit (`_process_core` / `_dsp_worker_loop`)**:
   - Confirm no locks, disk/network calls, or unbounded per-block allocations sneak into `MicInputNode._process_core()`, `VirtualOutputNode._process_core()`, `EchoCancellationNode._process_core()`, `PbfdafEchoCanceller._process_128_frame()`, `SpectralPostFilterService._process_128_hop()`, or `AudioHopFramer`.
   - Note any NumPy temporary allocations (`np.fft.rfft`, sliced arithmetic) in `src/dsp_nodes/aec/node.py` that are bounded/acceptable for the Python POC vs. worth noting for future C/Rust porting or minor pre-allocation polish.
2. **Thread Safety & SPSC / COM Lifecycle**:
   - Verify `LoopbackReferenceService` only mutates `_read_pos` (`skip`, `read_into`) on the audio engine consumer thread (`read_aligned_block`) and `_write_pos` on `_capture_loop`, and cleanly closes COM pointers & joins thread on `stop()`.
   - Verify `HttpControlServerService._stream_browser_monitor_pcm()` cannot interleave superseded sessions on rapid reconnects.
3. **SOLID OOP & Non-`None` Method Rule (`AGENTS.md`)**:
   - Check all new classes/methods for: (a) zero module-level `def`, (b) every method except `__init__` returns a non-`None` typed value, (c) constants/strings encapsulated in Constants/`Enum` classes rather than scattered literals.
4. **Parameter Batching, Hydration & Rollback Edge Cases**:
   - Verify `PUT /api/nodes/<id>` with `"preview": true` vs commit vs Cancel rollback on `input`, `output`, and `aec` (`Basic` `0%` strength overriding stale `Adv` params without breaking schema ranges).
5. **Frontend / Backend Schema Parity (`design/mockup/` <-> `src/api/controllers.py`)**:
   - Verify all DOM IDs (`#node-aec`, `#mon-btn-aec`), parameter keys (`AecParamKeys`, `IoParamKeys`), telemetry keys (`AecTelemetryKeys`, `IoTelemetryKeys`), and REST responses match cleanly.
