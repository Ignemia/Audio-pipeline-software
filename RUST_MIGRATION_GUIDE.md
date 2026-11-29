# Rust Migration & Production Implementation Guide

This guide documents the technical roadmap, library ecosystem, and architectural patterns for porting **ResonantAudio** from the Python Proof of Concept to a high-performance, cross-platform **Rust** binary.

> **Naming Note**: *ResonantAudio* is just an AI-generated placeholder name used during the Python POC so there is something to work with. Coming up with an original, creative product name is part of the Rust migration.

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
| **Node Graph Canvas** | `design/mockup/mockup.js` 2D SVG/DOM | [`egui_node_graph`](https://crates.io/crates/egui_node_graph) or [`imnodes-rs`](https://crates.io/crates/imnodes) | Native immediate-mode node graph editor with geometric square/circle pins and bezier wires. |
| **Graph Topology & DAG** | Python `networkx` / custom DAG | [`petgraph`](https://crates.io/crates/petgraph) | High-performance graph data structure with fast topological sort and cycle detection. |
| **Biquad Filters (EQ)** | Custom NumPy Biquads (`BiquadSosCascade`) | [`biquad`](https://crates.io/crates/biquad) or custom SIMD | Direct biquad implementation with zero allocation; vectorized via `wide` or `std::simd`. |
| **FFT for RTA & STFT** | `numpy.fft.rfft` / `StftFrameProcessor` | [`realfft`](https://crates.io/crates/realfft) / [`rustfft`](https://crates.io/crates/rustfft) | High-performance real-to-complex FFT with AVX2/NEON acceleration. |
| **Speaker AEC & Dereverb** | `EchoCancellationNode` (Dual-Filter PBFDAF + GCC-PHAT + shared-STFT Wiener) | Custom SIMD MDF (`realfft` + `wide`) | Sub-millisecond partitioned block frequency-domain adaptive filter with orthogonal energy guard. |
| **ANC Subtraction** | NumPy NLMS adaptive filter | Custom SIMD NLMS filter | Pure Rust vector arithmetic with double-talk detection. |
| **DeepFilterNet** | `df.enhance` (Python package) | [`deep_filter`](https://crates.io/crates/deep_filter) | Official native Rust implementation provided by the DeepFilterNet authors! |
| **RNNoise Inference** | ONNX Runtime / `nnnoiseless` | [`nnnoiseless`](https://crates.io/crates/nnnoiseless) | Pure Rust port of RNNoise with zero external dependencies. |
| **SIMD Vectorization**| Vectorized NumPy | [`wide`](https://crates.io/crates/wide) or `core::simd` | Explicit 4x/8x float32 parallel sample processing. |

### 1.1 Structural Mapping: SOLID OOP Microservices $\rightarrow$ Rust Traits & Structs

Because the Python POC enforces **Strict SOLID OOP with Microservices**, where everything is a class, every constant/string/magic number is encapsulated in an `Enum` or Constant class, and every method returns an explicit non-`None` value (`bool` or `Result`), the port to Rust is a direct 1:1 structural translation:

- **Abstract Base Interfaces (`ABC`)** $\rightarrow$ **Rust `trait`** (e.g., `IAudioNode` $\rightarrow$ `pub trait AudioNode: Send`).
- **Single-Responsibility Service Classes** $\rightarrow$ **Rust `struct` + `impl`** with owned state and injected trait bounds.
- **No `-> None` Return Rule (`-> bool` / `ServiceResult`)** $\rightarrow$ **Rust `Result<T, AudioError>`** or `bool` (eliminating hidden side-effects and exceptions).
- **Python `Enum` & Constant Classes** $\rightarrow$ **Rust `enum` (`#[repr(u8)]`) and module `pub const` blocks**.
- **CLI Flags & Headless Server (`-w` / `-h` / `--http <port>`, `-hh` / `--http-host <host>`, `-hl` / `--headless` / `--no-gui`)** $\rightarrow$ **Rust `clap` / `structopt`**:
  Users on Windows/Linux who do not want a graphical background process can run `resonant-audio -w 8765 -hl` (or `--http 8765 --no-gui`) to launch pure lock-free DSP and an embedded HTTP server without initializing the `egui`/GPU context.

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
| **RNNoise Inference** | $2.0\text{–}4.0\text{ ms}$ | $0.2\text{–}0.5\text{ ms}$ | **~8x faster** |
| **Minimum Stable Buffer Size** | 256 samples ($5.3\text{ ms}$) | 64 samples ($1.3\text{ ms}$) | **4x lower latency** |
| **Memory Footprint** | $120\text{–}250\text{ MB}$ | $15\text{–}35\text{ MB}$ | **~80% reduction** |
| **Startup Time** | $2.0\text{–}4.0\text{ s}$ | $<0.15\text{ s}$ | **Near instantaneous** |

---

## 6. Cross-Reference Documentation

- For complete UI/UX specifications, node graph interactions, and cable routing: see [`GUI_SPECIFICATION.md`](./GUI_SPECIFICATION.md).
- For mathematical formulations and DSP algorithms: see [`DSP_SPECIFICATION.md`](./DSP_SPECIFICATION.md).
- For overall microservices design and concurrency: see [`ARCHITECTURE.md`](./ARCHITECTURE.md).
- For Python POC development milestones: see [`POC_DEVELOPMENT_PLAN.md`](./POC_DEVELOPMENT_PLAN.md).
- For known defects & deferred improvements (`KD-001`): see [`KNOWN_DEFECTS.md`](./KNOWN_DEFECTS.md).
- For M09 implementation intent & stabilization rationale: see [`docs/reviews/m09_io_and_aec_review_notes.md`](./docs/reviews/m09_io_and_aec_review_notes.md).

