# Rust Migration & Production Implementation Guide

This guide documents the technical roadmap, library ecosystem, and architectural patterns for porting **Simply Voice** from the Python Proof of Concept to a high-performance, cross-platform **Rust** binary.

> **Naming Note**: the application is called *Simply Voice*, and the Rust version keeps this name. Names that cannot contain a space use `simply-voice` or `SimplyVoice`.

> **Licence Note**: the Rust version will be closed source and bought once per major version, without DRM; this Python version stays AGPL-3.0-or-later. Its dependencies must therefore allow closed-source use (no GPL or AGPL crates). See [`LICENSING.md`](./LICENSING.md).

---

## 1. Python to Rust Component Mapping

| Component | Python POC | Rust Production Equivalent | Rationale |
| :--- | :--- | :--- | :--- |
| **Audio I/O** | `sounddevice` (PortAudio) | [`cpal`](https://crates.io/crates/cpal) | Standard cross-platform Rust audio library (WASAPI, CoreAudio, ALSA, JACK). |
| **Speaker Loopback (AEC)** | `WasapiLoopbackStream` (`ctypes` COM + ITU 6ch/8ch mixdown) | [`wasapi`](https://crates.io/crates/wasapi) | Direct Windows Core Audio shared-mode `AUDCLNT_STREAMFLAGS_LOOPBACK` capture with zero C++ glue. |
| **Ring Buffers** | NumPy SPSC / consumer-trimmed `SpscRingBuffer` & `AudioHopFramer` | [`rtrb`](https://crates.io/crates/rtrb) | Real-time safe, wait-free, lock-free single-producer single-consumer ring buffer & fixed-hop framing. |
| **I/O Conditioning** | `MicInputNode` & `VirtualOutputNode` (`DcBlockerFilter` f64, `ParameterSmoother`) | Custom `f64` 1st-order IIR + branchless ramp | Zero-allocation trim/gain smoothing, 5 Hz DC removal, and `outputCap` ceiling telemetry. |
| **GUI Framework** | Web Mockup GUI + Python HTTP API | [`egui`](https://crates.io/crates/egui) / [`eframe`](https://crates.io/crates/eframe) (or Tauri) | Immediate-mode native GUI (or lightweight WebView) with zero-cost plots and low memory footprint. |
| **Live Audition Monitor** | `BrowserAudioMonitorPlayer` (`48 kHz` `MonitorRingProcessor` `AudioWorklet`) | Dedicated `cpal` monitor stream + `rtrb` | Eliminates browser Web Audio timing jitter and HTML5 resampling completely in native Rust. |
| **Node Graph Canvas** | `frontend/webapp/` Vue 3 2D SVG/DOM canvas | [`egui_node_graph`](https://crates.io/crates/egui_node_graph) or [`imnodes-rs`](https://crates.io/crates/imnodes) | Native immediate-mode node graph editor with geometric square/circle pins and bezier wires. |
| **Graph Topology & DAG** | Custom DAG (`AudioGraphService`, Kahn sort) | [`petgraph`](https://crates.io/crates/petgraph) | High-performance graph data structure with fast topological sort and cycle detection. |
| **High-Pass Filter (`hpf`, M10)** | `HighPassFilterNode` → `HighPassSosDesigner` + `SmoothedHighPassCascade` (32-sample DF2T coefficient ramp) + `HighPassSlopeCrossfader` (20 ms warm→cold crossfade) | Per-sample smoothed TPT-SVF (Zavalishin / Simper), fixed TPT1 + SVF A + SVF B topology | TPT-SVF stays stable under per-sample modulation (Wishnick DAFx-14), so the Python sub-block ramp and two-cascade crossfade collapse into one structure. 18 dB/oct = TPT1 + SVF (Q = 1.0·ρ); 24 dB/oct = SVF (0.5412) + SVF (1.3066·ρ), ρ = Q_eff·√2; slope morphs ramp the stage mix. Golden vectors compare static settings only. |
| **Node bypass (Task 10-002)** | `AudioNode` + `IBypassTransition` (`HardBypassSwitch`, `BypassCrossfader`, `FaultCoverCrossfader`) | `trait BypassTransition` and `enum BypassAction { Passthrough, Process, Resume }`; states as `enum { Active, BlendingOut, Bypassed, WarmingUp { left }, BlendingIn }` | One enum replaces the Python flags, so invalid combinations cannot exist. Same four-state idea as `BypassHandler` in [`beamer-core`](https://docs.rs/crate/beamer-core/0.2.3/source/src/bypass.rs) plus the warm-up. In a plugin, also report bypass to the host. |
| **Biquad Filters (EQ)** | Custom NumPy Biquads (`BiquadSosCascade`) | [`biquad`](https://crates.io/crates/biquad) or custom SIMD | Direct biquad implementation with zero allocation; vectorized via `wide` or `std::simd`. |
| **FFT for RTA & STFT** | `numpy.fft.rfft` / `StftFrameProcessor` | [`realfft`](https://crates.io/crates/realfft) / [`rustfft`](https://crates.io/crates/rustfft) | High-performance real-to-complex FFT with AVX2/NEON acceleration. |
| **Speaker AEC & Dereverb** | `EchoCancellationNode` (Dual-Filter PBFDAF + GCC-PHAT + shared-STFT Wiener) | Custom SIMD MDF (`realfft` + `wide`) | Sub-millisecond partitioned block frequency-domain adaptive filter with orthogonal energy guard. |
| **Dynamics (`comp` / `limiter`, M12)** | `CompressorNode` (`SC-HPF` + dual RMS + $C^1$ soft knee + PDR) & `PeakLimiterNode` (`SafetyLimiter` BS.1770 4× TP + `int64` 3-box FIR) | Custom `f64`-state log dynamics + `i64` box ring + SIMD `4×` FIR | Exact lookahead zero-overshoot brickwall limiting with zero drift and zero hard clipping. |
| **ANC Subtraction** | NumPy NLMS adaptive filter | Custom SIMD NLMS filter | Pure Rust vector arithmetic with double-talk detection. |
| **AI Denoise (`denoise`, M16)** | DPDFNet and FastEnhancer on ONNX Runtime (processor, DirectML or Windows ML) | [`ort`](https://crates.io/crates/ort) (ONNX Runtime bindings) | The same pinned ONNX model files run unchanged; only framing and resampling are ported. |
| **Inworld noise remover (optional, M16)** | PyTorch child process over shared memory; MLX on a Mac | Not chosen yet | Needs PyTorch and third-party GPU kernels. |
| **SIMD Vectorization**| Vectorized NumPy | [`wide`](https://crates.io/crates/wide) or `core::simd` | Explicit 4x/8x float32 parallel sample processing. |

### 1.1 Structural Mapping: SOLID OOP Microservices $\rightarrow$ Rust Traits & Structs

Because the Python POC enforces **Strict SOLID OOP with Microservices**, where everything is a class, every constant/string/magic number is encapsulated in an `Enum` or Constant class, and every method returns an explicit non-`None` value (`bool` or `Result`), the port to Rust is a direct 1:1 structural translation:

- **Abstract Base Interfaces (`ABC`)** $\rightarrow$ **Rust `trait`** (e.g., `IAudioNode` $\rightarrow$ `pub trait AudioNode: Send`).
- **Single-Responsibility Service Classes** $\rightarrow$ **Rust `struct` + `impl`** with owned state and injected trait bounds.
- **No `-> None` Return Rule (`-> bool` / `ServiceResult`)** $\rightarrow$ **Rust `Result<T, AudioError>`** or `bool` (eliminating hidden side-effects and exceptions).
- **Python `Enum` & Constant Classes** $\rightarrow$ **Rust `enum` (`#[repr(u8)]`) and module `pub const` blocks**.
- **CLI Flags & Headless Server (`-w` / `-h` / `--http <port>`, `-hh` / `--http-host <host>`, `-hl` / `--headless` / `--no-gui`)** $\rightarrow$ **Rust `clap` / `structopt`**:
  Users on Windows/Linux who do not want a graphical background process can run `simply-voice -w 8765 -hl` (or `--http 8765 --no-gui`) to launch pure lock-free DSP and an embedded HTTP server without initializing the `egui`/GPU context.

---

## 2. Hard Real-Time Audio Constraints in Rust

In Rust, the audio callback runs on a high-priority OS audio thread. Violating real-time safety causes audio clicks, pops, and stuttering.

### Real-Time Rules for `cpal` Audio Callback:
1. **NO Heap Allocation**:
   - Never call `Box::new()`, `Vec::push()`, `String::new()`, or reallocate inside the callback.
   - Pre-allocate all working buffers in an audio engine struct beforehand.
2. **NO Mutex or Locking**:
   - Never use `std::sync::Mutex` or `RwLock` inside the audio callback (risk of priority inversion).
   - Use `rtrb::Producer` / `rtrb::Consumer` for audio sample streams and `triple_buffer` or atomic values (`AtomicU32`, `AtomicBool`) for UI parameter updates.
3. **NO I/O or System Calls**:
   - No filesystem access, network sockets, or console printing (`println!`).

---

## 3. Concurrency Architecture in Rust

```rust
// Architecture Skeleton
pub struct AudioEngine {
    // Producer sending raw audio to DSP thread
    pub input_producer: rtrb::Producer<f32>,
    // Consumer receiving processed audio from DSP thread
    pub output_consumer: rtrb::Consumer<f32>,
}

// In the cpal input callback:
fn input_callback(data: &[f32], producer: &mut rtrb::Producer<f32>) {
    for &sample in data {
        let _ = producer.push(sample); // Non-blocking write
    }
}
```

### Parameter Synchronization (Triple Buffering)
For multi-parameter updates (e.g., updating 18 EQ band gains simultaneously without tearing), use the [`triple_buffer`](https://crates.io/crates/triple_buffer) crate:
- **UI Thread (Writer)**: Publishes a new configuration struct `DspConfig`.
- **DSP Thread (Reader)**: Calls `config_consumer.read()` at the start of each buffer—guaranteed lock-free, non-blocking, and coherent.

---

### Device Enumeration: All Host APIs (user requirement, 2026-12-08)

The Python POC lists only WASAPI devices (`DeviceDiscoveryService` filters to the preferred host API). The Rust build must **list devices from every available host**: iterate `cpal::available_hosts()` (WASAPI, ASIO when the `asio` feature is enabled, CoreAudio, ALSA, JACK, PulseAudio/PipeWire through ALSA) and show each device with its host label, for the mic input, the browser/native monitor, the AEC loopback reference and the virtual-input destination (Task 21-002A). Selection persists the pair `(host, device name)`; a device present on several hosts is shown once per host.

## 4. Cross-Platform Virtual Audio Driver Strategy

A major long-term objective is delivering a unified experience across Windows, macOS, and Linux without requiring users to hunt for external drivers.

### Windows (Target 1)
1. **Short Term (POC & Early Rust)**:
   - Bundle VB-Audio Cable with automated silent provisioning via `std::process::Command`.
2. **Production Rust Target**:
   - Implement a lightweight Windows Audio Server virtual endpoint using WASAPI loopback, or deploy an open-source virtual audio driver (e.g. using the Windows Driver Kit / Virtual Audio Cable open-source drivers).

### macOS (Target 2)
- **CoreAudio HAL Audio Server Plugin**:
  - Bundle or fork [BlackHole](https://github.com/ExistentialAudio/BlackHole) (open-source zero-latency macOS virtual audio driver).
  - Can be packaged directly with the macOS `.app` bundle / `.pkg` installer.

### Linux (Target 3)
- **PipeWire / PulseAudio Native Virtual Sink**:
  - On modern Linux distributions with PipeWire, virtual audio sinks require **zero kernel drivers**.
  - A virtual sink can be created dynamically via the PipeWire API (`pw-cli create-node adapter ...`) or PulseAudio loopback module (`pactl load-module module-null-sink`).

---

## 5. Performance Expectations & Latency Projections

| Metric | Python POC | Rust Production | Improvement |
| :--- | :--- | :--- | :--- |
| **DSP Loop Overhead (Non-AI)** | $0.8\text{–}2.5\text{ ms}$ | $0.02\text{–}0.08\text{ ms}$ | **~30x faster** |
| **Minimum Stable Buffer Size** | 256 samples ($5.3\text{ ms}$) | 64 samples ($1.3\text{ ms}$) | **4x lower latency** |
| **Memory Footprint** | $120\text{–}250\text{ MB}$ | $15\text{–}35\text{ MB}$ | **~80% reduction** |
| **Startup Time** | $2.0\text{–}4.0\text{ s}$ | $<0.15\text{ s}$ | **Near instantaneous** |

---

## 6. Python Library Set as the Migration Blueprint (Documentation Only)

> **Status: the Rust migration has not started and no Rust code is part of this repository.** The Python POC was reorganised into a layered library set so that a later port is a mechanical translation. This section records what that layout guarantees and what a future port must reproduce. It is reference material, not a work plan.

### 6.1 Library to Crate Mapping

| Python package | Responsibility | Future Rust unit | Depends on (enforced today by `tests/architecture/`) |
| :--- | :--- | :--- | :--- |
| `src/dsp_core` | `StatusCode`, `ServiceResult`, `AudioNode`, `NodeTelemetry`, capability traits (`ICalibratable`, `ILoopbackConsumer`, `IReferenceAwareNode`), `NodeRegistry`, `NodeIds`, `NodeMeta` | `simply-voice-dsp-core` (`rlib`) | nothing |
| `src/common` | `WorkerThread`, atomic file writing, SHA-256, checked downloads, `TextEnum`, `JsonNumber`, `PresetCatalog`, command line of the tools | std threads, `strum` (`EnumString`), `serde`, `tempfile`, `sha2`; the command helpers are not needed | core |
| `src/win32` | COM calls, GUIDs, process handles, audio thread priority | the `windows` crate replaces nearly all of it | core |
| `src/dsp_math` | constants, unit conversion, level meter, smoothing, delay line, DC blocker, SOS cascade and Butterworth design, FFT/STFT, resampler, sub-window minimum, scratch helper, `SlidingWindowMin`, `CascadedBoxSmoother`, `TruePeakOversampler`, `KWeightingLoudnessMeter` | `simply-voice-dsp-math` | core |
| `src/dsp_output_controls` | `GainStage`, `CeilingCap`, `HeadroomMeter`, `SafetyLimiter` (`ILevelStage`) | `simply-voice-dsp-output-controls` | core, math |
| `src/dsp_inference` | `OnnxSessionHost`, pinned model files, graphics adapter detection, the Inworld child process | `simply-voice-dsp-inference` (`ort`) | core, common, win32 |
| `src/dsp_nodes` | `MicInputNode`, `VirtualOutputNode`, `NoiseGateNode`, `EchoCancellationNode`, `HighPassFilterNode`, `SpeechGateNode`, `DenoiseNode`, `EqNode`, `CompressorNode`, `PeakLimiterNode`, `PassthroughAudioNode`, `DefaultNodeCatalog` | `simply-voice-dsp-nodes` | core, math, output_controls, inference, common, win32 |
| `src/dsp_graph` | `AudioGraphService`, `AudioPipelineService`, audition and crossfade | `simply-voice-dsp-graph` | core, math |
| `src/dsp_cli` | offline per-node runner (`py <node>/__init__.py -i in.wav -o out.wav -p settings.json`) | a thin binary crate over the nodes crate | core, math, nodes |
| `src/api`, `src/app`, `src/audio`, `src/config`, `src/diagnostics`, `src/visualizer`, `main.py` | host: HTTP API, composition root, device I/O, settings, telemetry, logging and probes | the application crate (`cpal`, `rtrb`, `egui`) | any library; never concrete node classes |

Python modules are one class per file (related enums may share one `enums.py`; `tests/architecture/test_standards.py` enforces both), which maps one file to one Rust module.

### 6.2 Numerical Behaviour a Port Must Reproduce

| Python source | Library behaviour relied on | Notes for a port |
| :--- | :--- | :--- |
| `ParameterSmoother`, `DcBlockerFilter` | `scipy.signal.lfilter` with carried state, float64 internals, float32 buffers | direct form II transposed; state must carry across blocks (block-split invariance) |
| `BiquadSosCascade` | `scipy.signal.sosfilt` with state | same recursion per section |
| `BiquadDesigner` | `scipy.signal.butter(order, wn, btype, output="sos")` | compare coefficients and frequency response; section order can differ |
| `StreamingResampler` | `scipy.signal.firwin` Kaiser design, polyphase bank | group delay is part of the contract |
| `FftEngine`, `StftFrameProcessor` | `numpy.fft.rfft/irfft`, periodic sqrt-Hann, COLA scale | different FFT libraries round differently: tolerance, not bit equality |
| gate level detector | `scipy.signal.lfilter` power smoothing, `log10` with explicit floors | floors and epsilon are constants, not magic numbers |
| epsilon policy | single amplitude epsilon `1e-12` (`DspPrimitiveConstants.EPSILON`) for all dB math; display floor `-120 dBFS` | telemetry and recorder use the same path |
| dynamics primitives (M12) | `SlidingWindowMin` (`f64` history block), `CascadedBoxSmoother` (`i64` `1 << 32` fixed-point), `TruePeakOversampler` (BS.1770-4 48-tap 4-phase + EBU Tech 3341 DC norm), `KWeightingLoudnessMeter` (`400 ms` MS) | zero float drift over long sessions; exact causal lookahead min; zero hard clipper in `SafetyLimiter` |

Buffers are float32; filter state and accumulators are float64. Constants have one source (`src/dsp_math/dsp_constants/`, `src/dsp_math/dsp_primitive_constants/`, `DspBaseConstants`, the per-node `*ParamKeys` classes).

### 6.3 Interface Conventions Worth Keeping

These are design intentions for a future C ABI or in-process trait boundary; nothing here is implemented.

- Handle-based objects: create, process, set parameter, snapshot telemetry, destroy.
- Every function returns a status, never throws: the Python rule "no `-> None`" maps to `Result`/status codes. Python `StatusCode` values (`OK`, `ERROR`, `WARNING`, `INVALID_PARAMETER`, `NOT_FOUND`, `NO_DATA`, `CONFLICT`) are the intended ABI table.
- Parameters cross the boundary as typed ids and `f64`; the string keys (`GateParamKeys`, `AecParamKeys`, `IoNodeParamKeys`) are the single naming source.
- No allocation, locking or I/O in `process`. Python mirrors this with pre-allocated buffers and `ScratchBuffer.s_Ensure` (growth only when a block exceeds capacity).
- Node construction goes through `NodeRegistry` and `DefaultNodeCatalog`; capabilities (`ICalibratable`, `ILoopbackConsumer`, `IReferenceAwareNode`) replace `isinstance` on concrete nodes.

### 6.4 Verification Assets Already in the Repository

A port can be judged against these without writing new Python:

- **Golden vectors** (`tests/golden/golden_vectors.npz`, 126 arrays: 22 node outputs, 9 primitives and 95 telemetry values, covering the gate, AEC, high-pass, speech gate, denoise, equalizer, limiter, compressor, mic input, virtual output and passthrough). The cases are in `tests/golden/golden_vector_suite/`; add new ones with `python -m tests.golden.golden_recorder_cli --append`, and regenerate with `--record` only when behaviour is changed on purpose. Comparison rule used throughout: relative error 1e-6 on float32 buffers, 1e-4 on telemetry scalars, exact on counters and states.
- **Real recording** `tests/samples/speaker_1_clean_48k.wav`, used by `tests/smoke/` (per library) and `tests/integration/` (full pipeline, CLI-chain equals in-process chain, default app settings accepted by every node).
- **Offline CLI** as a black-box runner: any implementation exposing the same flags can be diffed against the Python output on the same WAV.
- **Architecture tests** (`tests/architecture/`) documenting the allowed dependencies and the module layout.

### 6.5 Behaviours To Decide Before or During a Port

- `KD-003`: resolved in M11.2 Step 4 (every audio start, `AudioPipelineService.m_update_sample_rate()`, also resets the audition shadow clones via `AuditionShadowPool.m_reset_all()` — see `KNOWN_DEFECTS.md`).
- Gate floor tracker (stationarity-gated median of sub-window means) and the AEC MCRA tracker (two-buffer running minimum) are different algorithms; only the latter is a shared primitive (`SubWindowMinimum`).
- The gate envelope is a per-sample loop; a vectorised envelope follower was deliberately not introduced in Python.
- Live open-speaker verification (`KD-001`, `KD-002`) is still pending for the Python AEC/gate and should precede any port of those two nodes.
- `KD-063` (very low priority): Inworld lets room noise through behind the gates, because it learns the noise from the pauses they cut. Check whether the port still does this before fixing it.
- `KD-064` (low priority): Inworld answers late a few times in the first 6 seconds after it starts. Look for the cause when its process and warm-up are written anew.

---

## 7. Cross-Reference Documentation

- For complete UI/UX specifications, node graph interactions, and cable routing: see [`GUI_SPECIFICATION.md`](./GUI_SPECIFICATION.md).
- For mathematical formulations and DSP algorithms: see [`DSP_SPECIFICATION.md`](./DSP_SPECIFICATION.md).
- For overall microservices design and concurrency: see [`ARCHITECTURE.md`](./ARCHITECTURE.md).
- For Python POC development milestones: see [`POC_DEVELOPMENT_PLAN.md`](./POC_DEVELOPMENT_PLAN.md).
- For known defects & deferred improvements (`KD-001`): see [`KNOWN_DEFECTS.md`](./KNOWN_DEFECTS.md).
- For M09 implementation intent & stabilization rationale: see [`docs/reviews/m09_io_and_aec_review_notes.md`](./docs/reviews/m09_io_and_aec_review_notes.md).

