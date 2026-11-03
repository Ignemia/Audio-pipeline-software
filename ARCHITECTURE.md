# ResonantAudio Architecture & System Design

## 1. Overview & Architectural Principles

ResonantAudio is designed as a **real-time audio processing pipeline** with a strict separation of concerns:
1. **Real-Time Safety**: The low-level audio callback must never block on disk I/O, network, lock contention, or heavy UI rendering.
2. **Modular Node Pipeline**: Every DSP block (Gate, Compressor, EQ, Denoise) implements a uniform interface, allowing nodes to be dynamically reordered, bypassed, or soloed without stopping audio streams.
3. **Rust Prototyping Parity**: The Python codebase mimics the structural conventions, thread synchronization models, and ownership semantics of modern audio Rust (e.g. `cpal`, `rtrb`, `crossbeam`).
4. **Visual-First Ergonomics**: Visualizers (RTA spectrum, peak meters, gain reduction) receive downsampled telemetry via dedicated lock-free queues to keep UI rendering completely isolated from audio computation.
5. **Strict SOLID OOP & Microservices Design**: Every domain responsibility is isolated into a single-responsibility service class with explicit interfaces, zero procedural functions, zero raw magic numbers/strings, and mandatory explicit return values on every method.

---

## 1.1 Strict SOLID OOP & Microservices Rules

The entire codebase adheres to a strict **Object-Oriented Microservices** pattern:

1. **Everything Is a Class**:
   - No module-level standalone functions are permitted.
   - Domain logic is partitioned into decoupled services (`DeviceDiscoveryService`, `VirtualCableInstallerService`, `AudioStreamService`, `GraphTopologyService`, `AuditionRouterService`, `TelemetryService`, `RtaSpectrumService`, `McpConnectorService`, etc.).
   - All constants, magic numbers, UI strings, and formulas are encapsulated inside dedicated `Enum` classes, `Constants` classes, or `Formula` utility classes.
2. **Every Method Has an Explicit Output (No `-> None`)**:
   - Every method (aside from Python's `__init__`) must return an explicit typed value.
   - Commands, state mutators, setters, and lifecycle hooks return `bool` (indicating operation success/failure) or a typed `ServiceResult` data object. This eliminates silent failures and maps directly to Rust's `Result<T, E>`.
3. **SOLID Principles Enforcement**:
   - **S (Single Responsibility)**: Each class handles a single cohesive responsibility. If a class handles both DSP math and parameter validation, it is split into two classes.
   - **O (Open/Closed)**: Services and DSP nodes can be extended without modifying existing orchestrators.
   - **L (Liskov Substitution)**: Any `IAudioNode` or service implementation is 100% substitutable for its abstract base class.
   - **I (Interface Segregation)**: Lean, role-specific abstract base classes (`IAudioNode`, `ITelemetryProvider`, `IUiComponent`).
   - **D (Dependency Inversion)**: Microservices depend strictly on abstract interfaces injected via constructors.
4. **User Inspection Gate (`Plan` $\rightarrow$ `Plan review`)**:
   - Before any class is implemented, its complete interface (class hierarchy, method signatures, return types, enums, string constants, magic numbers, and mathematical formulas) is presented for user review, splitting, or modification.

---

## 2. Concurrency & Threading Model

```
┌────────────────────────────────────────────────────────────────────────┐
│                        Audio Callback Thread                           │
│  (Triggered by OS Audio Server: WASAPI / PortAudio / sounddevice)       │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ write(input_samples)
                                    ▼
                 ┌──────────────────────────────────────┐
                 │    Input Lock-Free SPSC Ring Buffer  │
                 └──────────────────┬───────────────────┘
                                    │ read()
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                          DSP Worker Thread                             │
│                                                                        │
│   ┌────────────────────────────────────────────────────────────────┐   │
│   │                 Reorderable Node Pipeline                      │   │
│   │                                                                │   │
│   │  [Input Resample] ──► [Noise Gate] ──► [AI Denoise Node]*      │   │
│   │          ▲                 ▲                  ▲                │   │
│   │          └───────(Nodes dynamically reorderable)───────┘       │   │
│   │                                                                │   │
│   │  ──► [Limiter] ──► [Compressor] ──► [High Pass] ──► [EQ (RTA)] │   │
│   └────────────────────────────────────────────────────────────────┘   │
│                                   │                                    │
│   *Heavy AI model runs in-thread or via parallel dedicated worker      │
│   Calculates per-node execution time (nanoseconds)                     │
└───────────────────┬─────────────────────────────────┬──────────────────┘
                    │ write(processed)                │ write(telemetry)
                    ▼                                 ▼
   ┌─────────────────────────────────┐   ┌───────────────────────────────┐
   │ Output Lock-Free Ring Buffer    │   │ GUI Telemetry Queue (SPSC)    │
   └────────────────┬────────────────┘   └───────────────┬───────────────┘
                    │ read()                             │ read()
                    ▼                                    ▼
┌──────────────────────────────────┐     ┌───────────────────────────────┐
│     Audio Output Callback        │     │     Dear PyGui Thread         │
│  (Sends audio to Virtual Cable)  │     │  - RTA Spectrum Rendering     │
└──────────────────────────────────┘     │  - VU / Gain Reduction Meters │
                                         │  - Dynamic Node Reordering    │
                                         │  - Parameter Controls         │
                                         └───────────────────────────────┘
```

### Thread Responsibilities

| Thread | Role | Latency Criticality | Typical Frequency |
| :--- | :--- | :--- | :--- |
| **Audio In Callback** | Pulls frames directly from hardware mic buffer. Writes to input ring buffer. | **CRITICAL** (Hard real-time) | Every buffer (~2.6ms @ 128 samples, 48kHz) |
| **DSP Worker** | Pops frames from ring buffer, runs sequential DSP node chain, pushes to output ring buffer, pushes telemetry. | **CRITICAL** (Soft real-time) | Matches buffer cadence |
| **Audio Out Callback**| Pops processed frames from output ring buffer, delivers to virtual audio cable sink. | **CRITICAL** (Hard real-time) | Matches buffer cadence |
| **GUI Main Thread** | Runs Dear PyGui event loop, drains telemetry queue, updates RTA plots, meters, and controls. | Non-critical | 60 FPS (~16.6ms) |

---

## 3. Lock-Free SPSC Ring Buffers

To avoid audio dropouts (glitches, pops, xruns), data moving between threads uses **Single-Producer Single-Consumer (SPSC)** ring buffers.

- In Python: Implemented using pre-allocated `numpy` arrays with atomic read/write pointers (using `threading.Lock` only as a fallback, or lock-free memory views).
- In Rust: Directly mapped to `rtrb::RingBuffer` or `crossbeam-channel`.
- **Zero-Allocation in Loop**: Buffers are allocated once during audio initialization. No memory allocation occurs in the processing loop.

---

## 4. Visual Node Graph Canvas & DAG Architecture

The pipeline interface is built around a visual **Node Graph Editor** (utilizing Dear PyGui's native `dpg.add_node_editor()`), visually reminiscent of Blender Geometry Nodes and DaVinci Resolve color trees.

```
 [Mic Input] ──► [Noise Gate] ──► [AI Denoise] ──► [Limiter] ──► [Compressor] ──► [High Pass] ──► [Graphic EQ] ──► [Output]
      │               │                │               │              │               │               │              │
      ▼               ▼                ▼               ▼              ▼               ▼               ▼              ▼
   (Audition       (Audition        (Audition       (Audition      (Audition       (Audition       (Audition      (Master Out)
   Raw Mic)         Gate Solo)       AI Solo)        Limiter)       Comp Solo)      HighPass)       EQ+RTA)
```

### Graph Components
1. **Nodes & Attributes**:
   - Each node contains an input pin (`dpg.add_node_attribute(attribute_type=mvNode_Attr_Input)`) and an output pin (`attribute_type=mvNode_Attr_Output`).
   - Dynamic parameters (e.g. threshold sliders, bypass switches) can be tuned directly on the node or inside a docked **Inspector Panel**.
2. **Topological Execution Graph**:
   - The audio graph is represented as a Directed Acyclic Graph (DAG).
   - Any link connection, disconnection, or rearrangement automatically re-computes the execution order via topological sort:
     $$\text{DAG} \rightarrow \text{Topological Order} \rightarrow [N_1, N_2, \dots, N_k]$$
   - Default graph initializes with: $\text{Input} \rightarrow \text{Noise Gate} \rightarrow \text{AI Denoise} \rightarrow \text{Limiter} \rightarrow \text{Compressor} \rightarrow \text{High Pass} \rightarrow \text{Graphic EQ} \rightarrow \text{Output}$.

---

## 5. Audition & Monitoring Matrix (Interactive Solo Routing)

A signature capability of ResonantAudio is the **Selection Audition Engine**: users can immediately hear and A/B test any part of the chain by simply clicking nodes in the graph editor.

### Audition Behavior Rules

| Selection State | Monitored Output Signal | Purpose |
| :--- | :--- | :--- |
| **Select `Input` Node** | Raw, unprocessed microphone input. | Immediate reference check / mic level check. |
| **Select `Output` Node** (Default) | Full graph processed output ($\text{All connected nodes}$). | Production output sent to virtual cable. |
| **Select a Single DSP Node** (e.g. `Noise Gate`) | $\text{Input} \rightarrow \text{Selected Node} \rightarrow \text{Monitor}$ | **Solo Audition**: Hear *only* the effect of that individual node in isolation. |
| **Shift-Click Multi-Selection** (e.g. `Gate` + `AI Denoise`) | $\text{Input} \rightarrow \text{Selected Nodes (in graph order)} \rightarrow \text{Monitor}$ | Audition sub-chains (e.g. test Gate + Denoise combo before adding EQ). |

### Real-Time Routing Implementation
- The DSP worker maintains two output targets:
  1. **Virtual Cable Output**: Always streams the complete Master Output graph to Discord/OBS/Games without interruption.
  2. **Local Monitor (Headphones)**: Streams the dynamically auditioned node or sub-chain with zero pops or clicks.
- If headphone monitoring is disabled, the audition state directly switches the preview to the active audition sub-graph.

---

## 6. Telemetry & Per-Node Benchmarking

Each node execution is wrapped in a high-resolution timing harness:

$$\Delta t_{\text{node}} = t_{\text{end}} - t_{\text{start}} \quad (\text{via } \texttt{time.perf\_counter\_ns()})$$

Every cycle produces a `PipelineTelemetry` packet:
- `timestamp`: Monotonic cycle time.
- `node_latencies`: Mapping of `NodeName -> execution_time_microseconds`.
- `total_dsp_latency`: Cumulative processing time.
- `buffer_headroom`: Remaining time before deadline ($T_{\text{deadline}} = \frac{N_{\text{samples}}}{f_s}$).
- `underrun_count`: Cumulative count of buffer underruns.

---

## 6. Real-Time Analyzer (RTA) Spectrum Visualization Pipeline

A core requirement is displaying the user's voice spectrum **directly over the Graphic EQ**:

```
[DSP Buffer: 48kHz, mono]
         │
         ▼
[Downsample / Windowing Buffer (e.g., 2048 samples)]
         │
         ▼ (Hann Window applied)
[Fast Fourier Transform (np.fft.rfft)]
         │
         ▼
[Magnitude to Decibels: 20 * log10(abs(fft) + 1e-7)]
         │
         ▼
[Frequency Bin Grouping / Smoothing (Exponential Moving Average)]
         │
         ▼ (Rendered via Dear PyGui Canvas / Plot Series)
[EQ Overlay Plot: Frequencies vs dB with interactive EQ Faders]
```

### Visual Smoothing
- **Attack / Decay**: Instantaneous rise on vocal transients, smooth exponential decay (~300ms release) to avoid visual jitter.
- **Logarithmic Frequency Scale**: Ranging from $20\text{ Hz}$ to $20\text{ kHz}$ aligned with the graphic EQ center frequencies ($31\text{ Hz}, 63\text{ Hz}, 125\text{ Hz}, \dots, 16\text{ kHz}$).

---

## 7. Virtual Audio Device Integration (Windows POC)

### Automated Bundling Strategy
To satisfy the requirement that users should **not need to manually download or configure external software**:
1. **Bundled Driver Installer**: Package VB-Audio Cable's official silent driver setup executable (`VBCABLE_Setup_x64.exe -i -h`).
2. **Auto-Detection**: On startup, ResonantAudio scans audio devices via PortAudio/WASAPI.
   - If `"CABLE Input (VB-Audio Virtual Cable)"` is found, it automatically selects it as the default output destination.
   - If not found, it prompts the user with a single-click "Install Virtual Audio Driver" button that runs the bundled installer elevated (`runas`).
3. **Audio Routing**:
   - ResonantAudio captures: `Hardware Microphone` $\rightarrow$ Processes audio $\rightarrow$ Outputs to `CABLE Input`.
   - User configures Discord / OBS / Game mic input as: `CABLE Output`.

---

## 8. Multi-Instance Nodes & Custom Programmable Node API

### Multi-Instance Node Spawning
- Users are not restricted to a fixed single instance of each effect. Any number of existing nodes (e.g., two separate Graphic EQs, pre- and post-compressors, or multiple gates) can be spawned from the canvas context menu or toolbar.
- Each node receives a unique `node_id` (e.g., `eq_01`, `eq_02`) with isolated filter state histories and its own dedicated Node Settings Editor view.

### Custom Programmable Node API (`src/scripting/api.py`)
Power users can write custom Python DSP nodes directly inside the application:
- **DSP Primitives Exposure**: User scripts receive access to pre-built, real-time safe DSP building blocks (`BiquadFilter`, `EnvelopeFollower`, `DelayLine`, `RfftAnalyzer`, `LevelDetector`).
- **Declarative UI Controls**: Scripts can declare UI controls in `setup(ctx)` (e.g. `ctx.add_slider("drive_db", 0.0, 24.0, 6.0)`), which automatically populate the node's Settings Editor tab.
- **Fault Isolation**: If a user script throws an exception or outputs `NaN`/`Inf`, the `CustomScriptNode` wrapper catches it, logs the traceback to the script console, and automatically falls back to clean audio passthrough without crashing the audio thread.

---

## 9. Model Context Protocol (MCP) Connector (`src/mcp/server.py`)

ResonantAudio includes a built-in **MCP Server** allowing external AI assistants (Claude, Cursor, Antigravity, etc.) to inspect and control the audio pipeline in real time:
- **Tools**:
  - Graph manipulation: `get_graph_topology`, `spawn_node`, `remove_node`, `connect_nodes`, `set_audition_selection`.
  - Parameter tuning: `get_node_parameters`, `set_node_parameter`.
  - Live Scripting: `create_or_update_script_node` (lets an agent write custom DSP algorithms on the fly).
- **Resources / Telemetry**:
  - Live voice RTA spectrum summary, RMS/Peak levels, ambient noise floor profile, compressor gain reduction, and per-node microsecond latency.
- **Thread Safety**: All MCP tool invocations push lock-free command messages to the graph/UI controller queue, never blocking the real-time audio thread.

---

## 10. Directory Structure

```
resonant-audio/
├── README.md
├── ARCHITECTURE.md
├── DSP_SPECIFICATION.md
├── POC_DEVELOPMENT_PLAN.md
├── RUST_MIGRATION_GUIDE.md
├── AGENTS.md
├── CONTRIBUTING.md
├── requirements.txt
├── main.py                     # Entry point
├── installer/                  # Bundled virtual audio cable & packaging
│   ├── setup_virtual_cable.py
│   └── build_package.py
└── src/
    ├── __init__.py
    ├── audio/
    │   ├── engine.py           # sounddevice/WASAPI stream management
    │   ├── ring_buffer.py      # SPSC ring buffer implementation
    │   └── devices.py          # Device enumeration and virtual cable detection
    ├── dsp/
    │   ├── graph.py            # DAG audio graph & topological sort controller
    │   ├── pipeline.py         # Sequential & audition sub-graph evaluator
    │   ├── base.py             # AudioNode abstract base class
    │   ├── resampler.py        # Input format & sample rate adapter
    │   ├── gate.py             # Basic & Advanced Noise Gate
    │   ├── denoise_fifo.py     # Fixed-frame FIFO hop adapter
    │   ├── noise_profiler.py   # Speech/silence VAD & room noise sampler
    │   ├── denoise_rnnoise.py  # Lightweight RNNoise engine
    │   ├── denoise_deepfilter.py # Full-band DeepFilterNet engine
    │   ├── denoise.py          # Unified AI Denoiser node
    │   ├── limiter.py          # Peak Limiter
    │   ├── compressor.py       # Basic & Advanced Compressor
    │   ├── highpass.py         # 2nd/4th Order Butterworth High-Pass
    │   ├── eq.py               # 6/10/18 Band Graphic EQ (Biquad filters)
    │   └── custom_node.py      # Programmable user script node wrapper
    ├── scripting/
    │   └── api.py              # User script sandbox & DSP helper API
    ├── mcp/
    │   └── server.py           # Embedded Model Context Protocol (MCP) server
    ├── config/
    │   └── presets.py          # JSON graph & preset serialization
    ├── visualizer/
    │   ├── rta.py              # FFT analysis & frequency smoothing
    │   └── telemetry.py        # Per-node micro-benchmarks
    └── ui/
        ├── app.py              # Dear PyGui main window & loop
        ├── theme.py            # Dark modern UI styling
        └── components/
            ├── node_canvas.py  # Visual node graph editor (dpg.add_node_editor)
            ├── inspector.py    # Multi-instance node settings editor
            ├── eq_view.py      # Integrated EQ faders + RTA plot
            ├── script_editor.py# Custom programmable node editor & console
            ├── mcp_view.py     # MCP connector status & activity log
            ├── meters.py       # VU and Gain Reduction widgets
            └── settings.py     # Audio device, buffer size, & latency dialog
```

