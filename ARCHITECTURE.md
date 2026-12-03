# ResonantAudio Architecture & System Design

> **Note**: *ResonantAudio* is a temporary, AI-generated working title used for the Python POC so there is something concrete to work with; an original name will be chosen during the Rust migration. The implementation is mostly vibecoded with Google Gemini, which is why the strict SOLID OOP, UML, and plan-review workflow below is enforced—human review of the UML and plans keeps the architecture coherent instead of turning into spaghetti slop.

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
4. **Interactive Plan Gate & Live As-Built Sync (`Plan` $\rightarrow$ `Plan review` $\rightarrow$ `Implement` $\rightarrow$ `Sync`)**:
   - Before any phase/milestone/class is implemented, its complete design blueprint—interactive UML class graphs, method signatures with explicit return types, enums, string catalogs, magic numbers, algorithms, formulas, and line-numbered pseudocode—is generated in `docs/plans/`.
   - Immediately upon implementation and test verification, the phase plan HTML, `docs/plans/overarching_plan.html`, and `docs/plans/index.html` are updated (`data-status="done"`, reconciled UML JSON, final constants, and passing test counts) so the plans stay strictly synchronized as live as-built architecture documentation.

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
   │ Output Lock-Free Ring Buffer    │   │ Telemetry Stream Queue (SPSC) │
   └────────────────┬────────────────┘   └───────────────┬───────────────┘
                    │ read()                             │ read() / SSE
                    ▼                                    ▼
┌──────────────────────────────────┐     ┌───────────────────────────────┐
│     Audio Output Callback        │     │  HTTP Control & API Server    │
│  (Sends audio to Virtual Cable)  │     │  (Serves design/mockup/ GUI)  │
└──────────────────────────────────┘     │  - REST State & Node Control  │
                                         │  - Live RTA & Meter Streaming │
                                         │  - Dynamic DAG & Audition API │
                                         └───────────────────────────────┘
```

### Thread Responsibilities

| Thread | Role | Latency Criticality | Typical Frequency |
| :--- | :--- | :--- | :--- |
| **Audio In Callback** | Pulls frames directly from hardware mic buffer. Writes to input ring buffer. | **CRITICAL** (Hard real-time) | Every buffer (~2.6ms @ 128 samples, 48kHz) |
| **DSP Worker** | Pops frames from ring buffer, runs sequential DSP node chain, pushes to output ring buffer, pushes telemetry. Drains the node command queue between blocks (single writer of live DSP state) and survives a failing block by counting it (`dsp_error_count`). | **CRITICAL** (Soft real-time) | Matches buffer cadence |
| **Audio Out Callback**| Pops processed frames from output ring buffer, delivers to virtual audio cable sink. | **CRITICAL** (Hard real-time) | Matches buffer cadence |
| **HTTP API & GUI Server Thread** | Serves `design/mockup/` as an impromptu live GUI, handles REST control mutations (`PUT /api/nodes/<id>`, `PUT /api/global`), and streams SSE telemetry (`/api/telemetry/stream`). It never mutates live nodes directly: it submits commands through `INodeCommandExecutor` (`src/audio/command_executor.py`), which the DSP worker applies between blocks (inline when the engine is stopped). | Non-critical | On-demand REST + 30–60 FPS telemetry stream |

---

## 3. Lock-Free SPSC Ring Buffers

To avoid audio dropouts (glitches, pops, xruns), data moving between threads uses **Single-Producer Single-Consumer (SPSC)** ring buffers.

- In Python: Implemented using pre-allocated `numpy` arrays with atomic read/write pointers (using `threading.Lock` only as a fallback, or lock-free memory views).
- In Rust: Directly mapped to `rtrb::RingBuffer` or `crossbeam-channel`.
- **Zero-Allocation in Loop**: Buffers are allocated once during audio initialization. No memory allocation occurs in the processing loop.

---

## 4. Visual Node Graph Canvas, HTTP Control API & DAG Architecture

The pipeline interface uses the interactive HTML/JS/CSS **Node Graph Canvas** in [`design/mockup/`](./design/mockup/index.html) connected directly to the Python **HTTP Control API Server** (`src/api/`), visually reminiscent of Blender Geometry Nodes and DaVinci Resolve color trees. Complete UI/UX interactions, socket shapes, docking algorithms, and cable routing physics are specified in [`GUI_SPECIFICATION.md`](./GUI_SPECIFICATION.md).

```
 [Mic Input] ──────► [ANC Filter] ──► [Noise Gate] ──► [AI Denoise] ──► [High Pass] ──► [Compressor] ──► [Graphic EQ] ──► [Limiter] ──► [Output]
      │                   ▲                │                │               │              │               │              │            │
      │   [ANC Mic In] ───┘                │                │               │              │               │              │            │
      ▼                                    ▼                ▼               ▼              ▼               ▼              ▼            ▼
   (Audition                            (Audition        (Audition       (Audition      (Audition       (Audition      (Audition    (Master Out)
   Raw Mic)                              Gate Solo)       AI Solo)        HighPass)      Comp Solo)      EQ+RTA)        Limiter)
```

### Graph Components & Socket Architecture
1. **Geometric Pin Sockets & Signal Flow**:
   - **Input Sockets = Square ($\square$)**: `border-radius: 2px`. Represents a signal sink.
   - **Output Sockets = Circle ($\bigcirc$)**: `border-radius: 50%`. Represents a signal transmitter.
   - Distinct geometry enables immediate identification of signal direction anywhere on the canvas.
2. **Adaptive Multi-Edge Pin Docking**:
   - Pins dynamically dock to `LEFT`, `RIGHT`, `TOP`, or `BOTTOM` edges based on relative node displacement ($|\Delta y| \ge 90\text{px}$ & $|\Delta y| \ge |\Delta x| \times 0.38$ docks to closer vertical edge).
   - Horizontal forward connections dock `RIGHT` $\to$ `LEFT`; reverse connections swap sides cleanly (`LEFT` $\to$ `RIGHT`).
3. **Co-Edge Pin Separation & Anti-Collision**:
   - When multiple pins share the same card edge (e.g. Graphic EQ input + output on right, or ANC Filter dual inputs), they are allocated distinct slots:
     - 2 pins: Slot 1 at $28\%$, Slot 2 at $72\%$ ($37.4\text{px}$ vertical gap or $92.4\text{px}$ horizontal gap).
     - 3 pins: Slots at $22\%$, $50\%$, $78\%$.
   - Prevents sockets and cables from ever stacking directly on top of each other.
4. **Multi-Input / Multi-Output Nodes (ANC Architecture)**:
   - ResonantAudio supports multi-input nodes: the **`ANC Filter`** is a 2-Input, 1-Output DSP node taking Input 1 (`pin-in-main`) from the primary microphone and Input 2 (`pin-in-anc`) from the secondary room noise reference mic.
   - Dynamic dependency guard: `ANC Filter` requires an active `ANC Mic Input` node in the DAG topology.
5. **Topological Execution Graph**:
   - The audio graph is represented as a Directed Acyclic Graph (DAG).
   - Any link connection, disconnection, or rearrangement automatically re-computes the execution order via topological sort:
     $$\text{DAG} \rightarrow \text{Topological Order} \rightarrow [N_1, N_2, \dots, N_k]$$
   - Default graph initializes with: $\text{Input} \rightarrow \text{Noise Gate} \rightarrow \text{AI Denoise} \rightarrow \text{High Pass} \rightarrow \text{Compressor} \rightarrow \text{Graphic EQ} \rightarrow \text{Limiter} \rightarrow \text{Output}$.

### 4.1 Basic vs. Advanced Mode Inheritance & Override Rules

The application provides two operational tiers: **Basic Mode** (safe, constrained macro-controls where users cannot mess up their audio) and **Advanced Mode** (full, deep control over low-level filter slopes, hysteresis, lookahead buffers, quantization precision, and frame hop sizes):

- **Global Scope (Application Settings Dialog)**: When the user toggles the mode in the primary Settings modal, it acts as a global master switch and applies to **all nodes across the entire pipeline**.
- **Local Scope (Individual Node Settings Dialog)**: If a user toggles the mode toggle inside an individual node's settings popup, that change applies **strictly and exclusively to that specific node instance**. Other nodes retain their existing individual or global mode configuration.

### 4.2 Hardware Tier Profiling Service (`IHardwareProfilingService`)

To ensure real-time audio safety and eliminate gaming framerate degradation, the application includes a dedicated hardware profiling microservice:
- **Tiers**: `⚡ Budget PC` (low-TDP / integrated GPU), `⚖️ Mid-Tier PC` (mid-range multi-core), `🚀 High-Tier Rig` (high-core count, discrete RTX GPU).
- **Adaptive Denoise Policy**: Automatically suggests lightweight RNNoise ($<0.5\%$ CPU load) on Budget setups and offers full-band studio DeepFilterNet on High-Tier rigs.
- Can be manually overridden via the top preview ribbon simulator.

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

### Real-Time Routing & WASAPI Loopback Reference Transport
- The DSP worker maintains two output targets:
  1. **Virtual Cable Output**: Always streams the complete Master Output graph to Discord/OBS/Games without interruption.
  2. **Local Monitor (Headphones)**: Streams the dynamically auditioned node or sub-chain with zero pops or clicks.
- If headphone monitoring is disabled, the audition state directly switches the preview to the active audition sub-graph.
- **Far-End Speaker Loopback (`LoopbackReferenceService` + `IReferenceAwareNode`)**:
  - `src/audio/loopback.py` captures shared-mode Windows speaker audio via pure-`ctypes` Core Audio COM (`AUDCLNT_STREAMFLAGS_LOOPBACK`), applies ITU 6ch/8ch virtual-surround mono mixdown without stereo level dilution, resamples to $48\text{ kHz}$, and writes into an SPSC ring buffer trimmed strictly on the consumer thread (zero-filling non-blockingly when speakers are silent or disabled).
  - `AudioEngineService._dsp_worker_loop()` executes a **single non-blocking pop** per audio block and passes `far_end_reference` to `AudioPipelineService`, which broadcasts the same array cleanly to Master and `AuditionShadowPool` clones of `IReferenceAwareNode` (`EchoCancellationNode`).
  - `BrowserAudioMonitorPlayer` (`design/mockup/mockup.js`) uses a $48\text{ kHz}$ `AudioContext` + inline `MonitorRingProcessor` `AudioWorklet` circular ring buffer (with `AudioBufferSourceNode` fallback) for click-free continuous playback even on $96\text{ kHz}$ Windows audio devices.
  - REST endpoints: `GET /api/devices` exposes `playback_outputs`, `POST /api/audio/loopback` switches/toggles the loopback target, `PUT /api/nodes/<id>` executes atomic `apply_parameter_batch()` updates preserving shadow DSP filter states via in-place `sync_from()`, and `GraphController._sync_aec_loopback()` auto-arms capture iff `aec.is_loopback_required()` is true.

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
         ▼ (Streamed via /api/telemetry/stream to Browser Canvas)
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

## 10. DSP Library Set & Dependency Rules

The DSP code is organised as a layered set of libraries so every formula and contract has exactly one home and the whole set can later be ported as units (see [`RUST_MIGRATION_GUIDE.md`](./RUST_MIGRATION_GUIDE.md) section 6; no Rust is implemented).

| Library | Responsibility | May import |
| :--- | :--- | :--- |
| `src/dsp_core` | Contracts (`AudioNode`, `ServiceResult`, `StatusCode`, capability interfaces `ICalibratable` / `ILoopbackConsumer` / `IReferenceAwareNode`), `NodeRegistry`, `NodeIds`, `NodeMeta` | nothing |
| `src/dsp_math` | Constants, dB and time-constant conversion, `LevelMeter`, `OnePoleSmoother.blend`, smoothers and filters, FFT/STFT, resampler, `SubWindowMinimum`, `ScratchBuffer`, `SlidingWindowMin`, `CascadedBoxSmoother`, `TruePeakOversampler`, `KWeightingLoudnessMeter` | `dsp_core` |
| `src/dsp_output_controls` | `GainStage`, `CeilingCap`, `HeadroomMeter`, `SafetyLimiter` (`ILevelStage`) | `dsp_core`, `dsp_math` |
| `src/dsp_nodes` | Node implementations and `DefaultNodeCatalog` (the single node list) | `dsp_core`, `dsp_math`, `dsp_output_controls` |
| `src/dsp_graph` | DAG compilation and pipeline execution with audition | `dsp_core`, `dsp_math` |
| `src/dsp_cli` | Offline runner: `py src/dsp_nodes/<node>/__init__.py -i in.wav -o out.wav -p settings.json [-r ref.wav]` | `dsp_core`, `dsp_math`, `dsp_nodes` |
| host (`src/api`, `src/audio`, `src/config`, `src/visualizer`, `main.py`) | HTTP API, device I/O, settings, telemetry, composition root | any library, but never concrete node classes |

**Rules enforced by tests** (`tests/architecture/`): the import table above, no node package importing another node package (only `io_common` is shared by `mic_input` and `virtual_output`), one class per file except an explicit allow-list of small bundles, unchanged public names of the `aec` and `gate` packages. Host code reaches nodes only through `NodeRegistry` and capability interfaces (`LoopbackTargetResolver` decides loopback capture; `ICalibratable` powers `/api/nodes/gate/calibrate`).

**Adding a node**: add one `CatalogEntry` in `src/dsp_nodes/default_node_catalog.py` (id from `NodeIds`, metadata, `*ParamKeys` class), create `src/dsp_nodes/<node>/` with `__init__.py` (re-exports plus the guarded CLI entry), add golden-vector cases, a smoke test and unit tests; no other file needs editing.

**Testing layers**: unit tests per class, golden vectors (`tests/golden`, regenerate only on intentional behaviour change with `python -m tests.golden.golden_vectors --record`), per-library smoke tests (`pytest -m smoke`), integration smokes (`pytest -m integration`), architecture guards, HTTP API tests, and a GUI contract test (`tests/test_api/test_gui_contract.py`) asserting every `/api/...` path used by `design/mockup/` is served by the backend.

---

## 11. Directory Structure

```
resonant-audio/
├── README.md
├── GUI_SPECIFICATION.md
├── ARCHITECTURE.md
├── DSP_SPECIFICATION.md
├── POC_DEVELOPMENT_PLAN.md
├── MANUAL_TESTING_PLAN.md      # Hardware verification checklist (TC 1–13)
├── KNOWN_DEFECTS.md            # Active defect register & deferred improvements (KD-001)
├── RUST_MIGRATION_GUIDE.md
├── AGENTS.md
├── CONTRIBUTING.md
├── requirements.txt
├── main.py                     # Entry point (starts HTTP API server & audio engine)
├── design/
│   └── mockup/                 # Interactive Web GUI served by Python HTTP API
│       ├── index.html
│       ├── mockup.js           # Includes MonitorRingProcessor AudioWorklet & AecEchoTestBurstPlayer
│       ├── review.html         # Side-by-side Raw vs. Selected Filter A/B review page
│       ├── review.js           # Synchronized dual-waveform & seamless A/B playback
│       └── style.css
├── docs/
│   ├── plans/                  # Interactive HTML slide-deck plan presentations (UML & pseudocode)
│   │   ├── index.html          # Presentation hub linking roadmap and phase plan decks
│   │   ├── overarching_plan.html
│   │   ├── phase1_implemented.html
│   │   ├── phase2_plan.html
│   │   ├── phase3_plan.html      # Phase 3 Architecture Plan (9-000, M09, M11, M11.1 Done; M10, M12 & M13 Review)
│   │   ├── dsp_library_set_plan.html # Library-set refactor plan (S0-S4 implemented; Rust stages out of scope)
│   │   ├── s3_dsp_core_plan.html     # S3: dsp_core, capabilities, NodeRegistry, architecture guard
│   │   ├── s4_library_split_plan.html # S4: output controls, dsp_graph, module splits, cleanups
│   │   ├── m09_io_and_aec_plan.html # M09 Deep Plan (Primitives, I/O Conditioning, Loopback & AEC)
│   │   ├── m11_noise_gate_plan.html # M11 Deep Plan (5-State Noise Gate)
│   │   ├── m11_1_idle_room_fix_plan.html # M11.1 Idle-Room Anti-Latch & KD-001/KD-002 Fix Plan
│   │   ├── m11_2_loopback_aec_fix_plan.html # M11.2 Loopback Clock Sync, Delay Lock & Howl/RES Plan
│   │   ├── m12_compressor_and_limiter_plan.html # M12 Deep Plan (12-000–002 Done; 12-002B Approved)
│   │   ├── settings_storage_plan.html
│   │   └── shared/             # Shared dark-DAW slide engine (deck.css, deck.js)
│   └── reviews/                # Tabula-rasa code review handoff briefings & engineering rationale
│       └── m09_io_and_aec_review_notes.md
├── .github/workflows/tests.yml # CI: ruff, smoke tests, full suite with coverage (Python 3.12)
├── tests/                      # unit, golden vectors, smoke, integration, architecture, API tests
│   ├── golden/                 # Deterministic golden-vector baseline (npz) and recorder
│   ├── smoke/                  # Per-library smoke tests on tests/samples/real_vocal_raw_48k.wav
│   ├── integration/            # Pipeline, CLI-chain equivalence, app-settings acceptance
│   ├── architecture/           # Dependency rules, one-class-per-file layout guards
│   ├── support/                # Shared helpers (sample audio loader)
│   └── test_*/                 # Per-library unit tests (dsp_core, dsp_math, dsp_output_controls, dsp_graph, dsp_cli, ...)
├── installer/                  # Bundled virtual audio cable & packaging
│   ├── setup_virtual_cable.py
│   └── build_package.py
└── src/
    ├── __init__.py
    ├── api/
    │   ├── server.py           # OOP HTTP server hosting mockup & REST API
    │   ├── routes.py           # Route definitions & request dispatching
    │   ├── controllers.py      # State, node, graph, device, recording & preset handlers
    │   ├── audio_stream.py     # Chunked f32le PCM monitor stream for browser Web Audio
    │   └── telemetry_stream.py # Real-time SSE / snapshot telemetry streaming
    ├── audio/
    │   ├── com_guard.py        # Windows COM MTA scope for worker-thread PortAudio WASAPI calls
    │   ├── command_executor.py # INodeCommandExecutor contract (single-writer node mutation)
    │   ├── worker_command_executor.py # Queue + non-blocking claim token drained by the DSP worker
    │   ├── inline_command_executor.py # Runs commands in place when no worker owns DSP state
    │   ├── pending_command.py  # One queued command: claim token, result slot, completion event
    │   ├── command_executor_constants.py # Timeouts and messages for the executors
    │   ├── engine.py           # sounddevice/WASAPI stream management & browser monitor feed
    │   ├── loopback.py         # Pure-ctypes Windows WASAPI loopback capture & drift-regulated SPSC ref
    │   ├── ring_buffer.py      # SPSC ring buffer implementation
    │   ├── recorder.py         # Dual-track (Raw + Selected Monitor) lock-free WAV recorder
    │   └── devices.py          # Device enumeration and virtual cable detection
    ├── dsp_core/               # Contracts: StatusCode, ServiceResult, AudioNode, NodeTelemetry, capability interfaces,
    │   │                       #   NodeRegistry, NodeIds, NodeMeta (no dependencies)
    │   └── (one class per file: audio_node.py, service_result.py, node_registry.py, calibratable.py, ...)
    ├── dsp_math/               # Single source of DSP math: constants, unit conversion, LevelMeter, one-pole blend,
    │   │                       #   ParameterSmoother, DC blocker, SOS cascade + Butterworth design, FFT/STFT, resampler,
    │   │                       #   delay line, hop framer, SubWindowMinimum, ScratchBuffer, SlidingWindowMin,
    │   │                       #   CascadedBoxSmoother, TruePeakOversampler, KWeightingLoudnessMeter (depends on dsp_core)
    │   └── (one class per file)
    ├── dsp_output_controls/    # Level stages: GainStage, CeilingCap, HeadroomMeter, SafetyLimiter behind ILevelStage
    ├── dsp_nodes/              # One package per node; each __init__.py is directly runnable (offline CLI)
    │   ├── aec/                # constants, keys, modes, presets, bulk_delay_estimator, double_talk_detector,
    │   │                       #   pbfdaf_echo_canceller, stationary_psd_tracker, closed_loop_howl_suppressor,
    │   │                       #   spectral_post_filter, node (EchoCancellationNode)
    │   ├── gate/               # constants, keys, modes, presets, gate_sidechain_filter, ambient_noise_floor_tracker,
    │   │                       #   gate_level_detector, noise_gate_state_machine, node (NoiseGateNode)
    │   ├── compressor/         # constants, keys, modes, presets, effective_profile, gain_computer, macro_mapper,
    │   │                       #   sidechain_hpf, level_detector, ballistics_smoother, node (CompressorNode)
    │   ├── limiter/            # constants, keys, modes, presets, node (PeakLimiterNode wrapping SafetyLimiter)
    │   ├── mic_input/          # MicInputNode
    │   ├── virtual_output/     # VirtualOutputNode
    │   ├── io_common/          # Constants/keys/presets shared by the two I/O nodes
    │   ├── passthrough/        # PassthroughAudioNode stub used for unimplemented filters
    │   ├── class_node_factory.py, default_node_catalog.py   # the single list of nodes (NodeRegistry entries)
    │   └── (planned: highpass/, compressor/, limiter/, vad_hook/, eq/, denoise/, anc_input/, anc_filter/, custom_node/)
    ├── dsp_graph/              # AudioGraphService (DAG, Kahn sort), AudioPipelineService (audition, crossfade) - one class per file
    ├── dsp_cli/                # Offline per-node runner (arguments, settings loader, WAV I/O, block renderer, report writer)
    ├── hardware/
    │   └── profiler.py         # Hardware tier detection & AI engine policy service
    ├── scripting/
    │   └── api.py              # User script sandbox & DSP helper API
    ├── mcp/
    │   └── server.py           # Embedded Model Context Protocol (MCP) server
    ├── config/
    │   ├── schema.py           # Versioned settings schema, defaults & migration
    │   ├── environment.py      # Implemented-only testing environment guard (--test-env)
    │   ├── storage.py          # OS-local atomic JSON repository & .bak crash recovery
    │   ├── state_store.py      # Centralized thread-safe pipeline state store & hydrator
    │   └── presets.py          # Shareable named JSON preset libraries (Phase 5)
    └── visualizer/
        ├── rta.py              # FFT analysis & frequency smoothing
        └── telemetry.py        # Per-node micro-benchmarks & dBFS meters
```

---

## 12. Cross-Reference Documentation

- For interactive UI components, geometric pin sockets, adaptive docking, and cable routing: see [`GUI_SPECIFICATION.md`](./GUI_SPECIFICATION.md).
- For mathematical formulations, transfer functions, and algorithms: see [`DSP_SPECIFICATION.md`](./DSP_SPECIFICATION.md).
- For development milestones and implementation checklists: see [`POC_DEVELOPMENT_PLAN.md`](./POC_DEVELOPMENT_PLAN.md).
- For known hardware defects & deferred improvements: see [`KNOWN_DEFECTS.md`](./KNOWN_DEFECTS.md).
- For the M09 + stabilization review handoff notes: see [`docs/reviews/m09_io_and_aec_review_notes.md`](./docs/reviews/m09_io_and_aec_review_notes.md).
- For the Rust migration blueprint (documentation only, nothing implemented): see [`RUST_MIGRATION_GUIDE.md`](./RUST_MIGRATION_GUIDE.md).
- For agent pair-programming rules: see [`AGENTS.md`](./AGENTS.md).

