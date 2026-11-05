# ResonantAudio Proof of Concept (POC) — 20-Milestone Granular Development Plan

This document is the single source of truth for tracking implementation progress across sessions.
Work is structured into **20 incremental vertical-slice Milestones**, starting from project setup and a non-functional GUI shell, then progressively wiring live audio I/O and adding each DSP node, visualizer, custom scripting API, and MCP connector one milestone at a time.

Hierarchy:
1. **Milestones (`Milestone 01` – `Milestone 20`)**: Incremental, testable product stages.
2. **Tasks / User Stories (`Task M-00X`)**: Completable functional units within a milestone.
3. **Deliverables (`- ...`)**: Concrete engineering items.
4. **Execution Subtasks (`-- [ ] ...`)**: `Plan`, `Plan review`, `Implement`, `Implementation code review`, `Write unit tests`, and multi-layered `Testing` (`Integration`, `Smoke`, `Black box`, `Manual`).

---

## 📍 Current Session Pointer

- **Active Milestone**: `Milestone 01: Project Scaffolding, Dev Toolchain & Base Interfaces`
- **Active Task**: `Task 1-001: Repository Directory Structure & Package Initialization`
- **Next Subtask**: `Create folder hierarchy and package __init__.py files -> Plan`
- **Last Completed Subtask**: *20-Milestone Granular Development Plan Complete*

> **Session Resume Rule**: Immediately upon completing any subtask, mark its `[x]` checkbox and update the **Current Session Pointer** above so work can pause at any moment (e.g. token limit or end of day) and resume effortlessly.

---

## 🔒 Mandatory Subtask Execution & SOLID OOP Inspection Protocol

Every deliverable follows a strict **SOLID OOP Microservices** design and an explicit user approval gate:

1. **Strict SOLID OOP & Microservices Rules**:
   - **Everything is a Class**: No standalone procedural functions. All logic, services, validators, constants, strings, and formulas reside inside classes or `Enum` types.
   - **Every Method Has an Output**: No `-> None` methods (except `__init__`). Every method must return an explicit typed value (at minimum `-> bool` indicating success/failure, or a typed result object).
   - **Zero Unencapsulated Literals**: Every enumeration, string literal, magic number, and mathematical formula must be explicitly named and encapsulated inside a class or `Enum`.
2. **What Happens in Each Subtask**:
   - **`Plan`**: The Agent presents the complete design blueprint to the user:
     - Every **Class** to be created/updated, its single responsibility, attributes, and full method interfaces (inputs + explicit return types).
     - Every **Enumeration (`Enum`)** and all member names/values.
     - Every **String** constant, label, key, or message.
     - Every **Magic Number / Constant** (name, value, unit, rationale).
     - Every **Formula / Algorithm** to be executed.
   - **`Plan review` (MANDATORY USER GATE)**: The Agent pauses and waits for the user. The user may approve, modify interfaces, split classes, separate functions, change constants/strings, or ask questions. **No implementation code is written until `Plan review` is signed off by the user.**
   - **`Implement`**: The Agent writes the approved classes following strict SOLID OOP.
   - **`Implementation code review`**: Review the implemented code against the approved plan, SOLID rules, and return-value rules.
   - **`Write unit tests`**: Write unit tests covering all methods, return values, and edge cases.
   - **`Testing`**: Execute `Integration testing`, `Smoke tests`, `Black box testing`, and `Manual testing`.

---

## 🗺️ 20-Milestone Overview

Detailed specifications:
- UI, Node Graph Canvas, Sockets, and Cable Routing: [`GUI_SPECIFICATION.md`](./GUI_SPECIFICATION.md)
- Audio DSP Algorithms, Equations, and Leveling Math: [`DSP_SPECIFICATION.md`](./DSP_SPECIFICATION.md)
- Microservice Contracts & Concurrency Architecture: [`ARCHITECTURE.md`](./ARCHITECTURE.md)

| # | Milestone | Focus | Status |
| :- | :--- | :--- | :--- |
| **01** | Project Scaffolding, Dev Toolchain & Base Interfaces | Directories, `pytest`/`ruff`/`mypy`, base contracts | 🟡 Next Up |
| **02** | Non-Functional Workstation GUI Shell & Dark DAW Theme | Main window, docking panels, responsive layout ($720\text{p}\text{–}1080\text{p}$) | ⚪ Pending |
| **03** | Visual Node Graph Canvas, Geometric Sockets & Cable Routing | `dpg.add_node_editor`, Square/Circle pins, adaptive docking, Bezier routing | ⚪ Pending |
| **04** | Non-Functional Settings Screen & Node Inspector Shell | Settings modal UI + empty Inspector dock | ⚪ Pending |
| **05** | Bundled Virtual Audio Cable & Hardware Enumeration | WASAPI scan, VB-Cable detector & silent installer | ⚪ Pending |
| **06** | Lock-Free Audio Engine & Live Input-to-Output Passthrough | SPSC ring buffers, live mic $\rightarrow$ virtual cable audio | ⚪ Pending |
| **07** | Live Input/Output VU Meters & Per-Step Latency Telemetry | Peak/RMS meters, nanosecond telemetry bar | ⚪ Pending |
| **08** | Topological DAG & Interactive Click-to-Audition Routing | Graph sorting + Solo / Multi-node / Input / Output monitor | ⚪ Pending |
| **09** | High-Pass Filter Node + Settings Tab + Node Editor | 2nd/4th order Butterworth HPF vertical slice | ⚪ Pending |
| **10** | Limiter Node + Settings Tab + Node Editor | Lookahead brickwall peak limiter vertical slice | ⚪ Pending |
| **11** | Compressor Node & Uniform Vocal Leveler | "Boost Whispers & Limit Yells" upward/downward leveling | ⚪ Pending |
| **12** | Noise Gate Node + Settings Tab + Node Editor | Basic & Advanced hysteresis/hold gate vertical slice | ⚪ Pending |
| **13** | Noise Profiler & RNNoise AI Denoiser Node + Editor | Speech/silence detector, noise sample, RNNoise | ⚪ Pending |
| **14** | DeepFilterNet Studio AI & Hardware Tier Simulator | `Budget`, `Mid-Tier`, `High-Tier` policy switcher | ⚪ Pending |
| **15** | Graphic EQ Node (7/10/15 & Custom Bands) + Curve Models | Drag nodes, axis locks, Bezier/B-Spline/Polyline | ⚪ Pending |
| **16** | Real-Time Vocal Spectrum (RTA) Overlay in EQ View | Live 2048-FFT voice spectrum with post-EQ filter reactivity | ⚪ Pending |
| **17** | Dynamic Node Spawning & Acoustic Noise Cancellation (ANC) | ANC Mic Input + ANC Filter 2-in/1-out subtraction engine | ⚪ Pending |
| **18** | Custom Programmable Node API for User Python Scripts | User script sandbox, custom UI controls & DSP API | ⚪ Pending |
| **19** | MCP Server Connector for AI Agent Control | Live Model Context Protocol server for external control | ⚪ Pending |
| **20** | Presets, Standalone Installer & Rust Migration Blueprint | Save/load JSON graphs, PyInstaller `.exe`, Rust handoff | ⚪ Pending |

---

## MILESTONE 01: Project Scaffolding, Dev Toolchain & Base Interfaces

### Task 1-001: Repository Directory Structure & Package Initialization
- [ ] Create folder hierarchy (`src/audio`, `src/dsp`, `src/visualizer`, `src/ui/components`, `src/scripting`, `src/mcp`, `src/config`, `installer`, `tests`) and `__init__.py` files
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Testing
    - [ ] Smoke tests (Verify all packages import without error)
- [ ] Create `pyproject.toml` configuring `pytest`, `ruff`, `black`, and `mypy`
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Initial test runner sanity check)
  - [ ] Testing
    - [ ] Smoke tests
    - [ ] Manual testing

### Task 1-002: Base `AudioNode` Contract & Data Structures (`src/dsp/base.py`)
- [ ] Define `AudioNode` abstract base class (`node_id`, `name`, `enabled`, `advanced_mode`, `process()`, `set_parameter()`, `get_parameters()`, `get_telemetry()`, `reset()`)
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Verify subclass enforcement, parameter storage, and bypass behavior)
  - [ ] Testing
    - [ ] Smoke tests
    - [ ] Black box testing

---

## MILESTONE 02: Non-Functional Workstation GUI Shell & Dark DAW Theme

### Task 2-001: Main Dear PyGui Application Lifecycle (`src/ui/app.py`, `main.py`)
- [ ] Create desktop viewport window (`1440x900`), main menu/top bar, and 60 FPS render loop
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Headless context creation / teardown check)
  - [ ] Testing
    - [ ] Smoke tests
    - [ ] Manual testing (Launch window, resize, close cleanly)
- [ ] Create workstation layout panels (Top Toolbar, Center Graph Area, Bottom/Left Node Settings Editor Panel, Right Master Meter Panel)
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Testing
    - [ ] Smoke tests
    - [ ] Manual testing

### Task 2-002: Custom Dark Audio Workstation Theme (`src/ui/theme.py`)
- [ ] Define color palette, rounded frame styling, node header color tokens, and typography
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests
  - [ ] Testing
    - [ ] Smoke tests
    - [ ] Manual testing (Visual inspection of dark theme contrast and legibility)

---

## MILESTONE 03: Visual Node Graph Canvas with Input & Output Nodes

### Task 3-001: Node Graph Editor Canvas (`src/ui/components/node_canvas.py`)
- [ ] Embed `dpg.add_node_editor()` inside the center workstation area with grid background and minimap
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests
  - [ ] Testing
    - [ ] Smoke tests
    - [ ] Manual testing
- [ ] Render default `Microphone Input` node (output pin) and `Virtual Output` node (input pin) directly connected by a link wire
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Verify default node IDs and link registration)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Manual testing (Drag nodes around canvas, disconnect and reconnect the wire)

### Task 3-002: Visual Selection & Audition State Indicator on Graph
- [ ] Track single-click and Shift-click node selection states in the UI and display a top-bar status pill (`Monitoring: Raw Input`, `Monitoring: Master Output`, `Monitoring: Selected Node(s)`)
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Selection state transitions)
  - [ ] Testing
    - [ ] Smoke tests
    - [ ] Manual testing

---

## MILESTONE 04: Non-Functional Settings Screen & Node Inspector Shell

### Task 4-001: Non-Functional Audio Settings Modal (`src/ui/components/settings.py`)
- [ ] Build Audio Settings window/tab with dropdowns for Input Device, Virtual Output Device, Monitor Headphones, Sample Rate Preset ($48\text{ kHz}$, $44.1\text{ kHz}$, $16\text{ kHz}$), Bit Depth (`32-bit float`, `24-bit`, `16-bit`), Buffer Size ($64\text{–}1024$ samples), and the primary **Workstation Mode Switcher** (Basic vs. Advanced)
  - **Mode Propagation Rule**: Switching mode in global Settings applies to all nodes across the entire chain; switching mode inside an individual node popup applies exclusively to that specific node.
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Verify UI state dictionary updates when controls change)
  - [ ] Testing
    - [ ] Smoke tests
    - [ ] Manual testing (Open settings dialog, toggle dropdowns, close dialog)
- [ ] Add Virtual Audio Driver status section and "Install Bundled Virtual Cable" button placeholder
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Testing
    - [ ] Smoke tests
    - [ ] Manual testing

### Task 4-002: Node Settings Editor Dock Shell (`src/ui/components/inspector.py`)
- [ ] Build dynamic Node Settings Editor container that switches its displayed title and tab content based on which node is clicked in the Node Graph
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Manual testing (Click Input node vs Output node and observe Inspector panel switch)

---

## MILESTONE 05: Bundled Virtual Audio Cable & Hardware Enumeration

### Task 5-001: Hardware Audio Device Discovery (`src/audio/devices.py`)
- [ ] Enumerate PortAudio / WASAPI input and output devices and filter mono-compatible endpoints
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Mock device list filtering and default device selection)
  - [ ] Testing
    - [ ] Smoke tests
    - [ ] Manual testing (Verify real microphones and speakers populate the Settings dropdowns)
- [ ] Probe device supported sample rates and bit depths to populate valid hardware presets
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Black box testing
    - [ ] Manual testing

### Task 5-002: Bundled Virtual Cable Auto-Detection & One-Click Silent Installer (`installer/setup_virtual_cable.py`)
- [ ] Detect `CABLE Input (VB-Audio Virtual Cable)` and auto-assign it as default Virtual Output
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests
  - [ ] Testing
    - [ ] Smoke tests
    - [ ] Manual testing
- [ ] Wire "Install Virtual Audio Driver" button in Settings to launch the bundled installer (`VBCABLE_Setup_x64.exe -i -h`) with UAC elevation and refresh the device list on completion
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Mocked subprocess invocation and exit code handling)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Manual testing

---

## MILESTONE 06: Lock-Free Audio Engine & Live Input-to-Output Passthrough

### Task 6-001: Lock-Free SPSC Ring Buffer (`src/audio/ring_buffer.py`)
- [ ] Implement pre-allocated `float32` circular ring buffer with non-blocking `write()` and `read()` and overrun/underrun counters
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Wrap-around, full buffer overrun, empty buffer zero-fill underrun, multithreaded stress test)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing

### Task 6-002: Streaming Resampler & Format Adapter (`src/dsp/resampler.py`)
- [ ] Convert hardware `int16`/`int24` buffers to `float32` and resample $16\text{ kHz} / 44.1\text{ kHz} \leftrightarrow 48\text{ kHz}$ with stateful filter continuity across chunk boundaries
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Sine wave continuity across chunks, zero `NaN`/`Inf` check)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing

### Task 6-003: Real-Time Audio Engine & Live Settings Binding (`src/audio/engine.py`)
- [ ] Implement `AudioEngine` streaming Mic Input $\rightarrow$ Input Ring Buffer $\rightarrow$ DSP Worker $\rightarrow$ Virtual Output & Monitor Headphones
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Mock stream start/stop/restart lifecycle)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing
    - [ ] Manual testing (Speak into mic and hear live passthrough when `Input` and `Output` nodes are linked; silence when wire is disconnected)
- [ ] Wire Audio Settings dropdowns (device selection, sample rate, buffer size) to live-restart the `AudioEngine` cleanly
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Manual testing

---

## MILESTONE 07: Live Input/Output VU Meters & Per-Step Latency Telemetry

### Task 7-001: Per-Node Nanosecond Telemetry Collector (`src/visualizer/telemetry.py`)
- [ ] Measure per-node execution time (`time.perf_counter_ns()`), total pipeline time, and buffer deadline headroom, publishing via a non-blocking SPSC telemetry queue
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Timing accuracy, drop-oldest queue behavior when UI is busy)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing

### Task 7-002: Live VU / Peak Meters & Latency Bar UI (`src/ui/components/meters.py`)
- [ ] Render smooth 60 FPS Input and Output Peak/RMS dBFS meters with peak-hold and $0\text{ dBFS}$ clip indicators in the Right Dock and on Input/Output nodes
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (dBFS math and ballistic decay calculation)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Manual testing (Speak into mic and watch meters respond instantaneously)
- [ ] Render live per-step latency telemetry readout in the Top Toolbar (`Input -> ... -> Output | Total: X.XX ms / Budget: Y.YY ms`)
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Manual testing

---

## MILESTONE 08: Topological DAG & Interactive Click-to-Audition Routing

### Task 8-001: Directed Acyclic Graph (DAG) Controller (`src/dsp/graph.py`)
- [ ] Implement `AudioGraph` managing nodes and directed edges, cycle detection, and Kahn's algorithm topological sort
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Linear chain sort, rewired node order, cycle rejection, disconnected branch handling)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing

### Task 8-002: Interactive Audition & Solo Routing Engine (`src/dsp/pipeline.py`)
- [ ] Route local monitor audio dynamically based on graph selection while keeping Virtual Cable output on Master:
  - Click `Input` node $\rightarrow$ Raw Mic Monitor
  - Click `Output` node $\rightarrow$ Complete Graph Output
  - Click single effect node $\rightarrow$ Raw Input + ONLY that selected node applied
  - Shift-click multiple nodes $\rightarrow$ Raw Input + selected nodes applied in topological graph order
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Verify all 4 selection states execute the exact expected node list)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing
    - [ ] Manual testing
- [ ] Apply short cosine crossfade ($5\text{ ms}$) when switching audition targets so live switching never clicks or pops
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Verify sample continuity across selection transition buffer)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Black box testing

---

## MILESTONE 09: High-Pass Filter Node (DSP + Settings Tab + Node Editor)

### Task 9-001: High-Pass Filter DSP Engine (`src/dsp/highpass.py`)
- [ ] Implement 2nd-order ($12\text{ dB/oct}$) and 4th-order ($24\text{ dB/oct}$) Butterworth High-Pass Biquad filter with pre-allocated state arrays
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests ($-3\text{ dB}$ accuracy at cutoff $f_c$, sub-bass attenuation, impulse stability, zero `NaN`/`Inf`)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing

### Task 9-002: High-Pass Graph Node & Node Settings Editor UI
- [ ] Add `High-Pass Filter` node to the default graph canvas with inline cutoff readout and bypass toggle
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Manual testing
- [ ] Build High-Pass Settings Editor tab in the Inspector (`Cutoff Hz` slider $20\text{–}300\text{ Hz}$, `Slope` selector $12/24\text{ dB/oct}$, frequency roll-off preview curve)
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Manual testing (Click High-Pass node to solo-audition and sweep cutoff while speaking)

---

## MILESTONE 10: Limiter Node (DSP + Settings Tab + Node Editor)

### Task 10-001: Brickwall Peak Limiter DSP Engine (`src/dsp/limiter.py`)
- [ ] Implement lookahead circular buffer ($1\text{–}3\text{ ms}$) and brickwall peak ceiling envelope follower ($-0.5\text{ dBFS}$ default)
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Verify $+12\text{ dBFS}$ transient bursts never exceed ceiling; verify release recovery)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing

### Task 10-002: Limiter Graph Node & Node Settings Editor UI
- [ ] Add `Limiter` node to the graph canvas with inline gain-attenuation bar and bypass toggle
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Manual testing
- [ ] Build Limiter Settings Editor tab in the Inspector (Basic Mode: `Ceiling dBFS`, `Release ms`; Advanced Mode: `Lookahead ms` and live attenuation meter)
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Manual testing (Clap or shout into mic while solo-auditioning Limiter and verify clipping protection)

---

## MILESTONE 11: Compressor Node (DSP + Settings Tab + Node Editor)

### Task 11-001: Dynamic Range Compressor DSP Engine (`src/dsp/compressor.py`)
- [ ] Implement Basic Mode Compressor (`Threshold`, `Ratio`, `Attack`, `Release`, `Makeup Gain`, `Gain Reduction dB` telemetry)
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Static transfer curve verification, envelope ballistics, stability check)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing
- [ ] Implement Advanced Mode Compressor (`Soft Knee Width dB` continuous quadratic curve + `Lookahead ms`)
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Verify smooth derivative across soft-knee region $T \pm W/2$)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Black box testing

### Task 11-002: Compressor Graph Node & Node Settings Editor UI
- [ ] Add `Compressor` node to the graph canvas with compact Gain Reduction meter and bypass toggle
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Manual testing
- [ ] Build Compressor Settings Editor tab in the Inspector (Sliders for Threshold, Ratio, Attack, Release, Makeup Gain; Basic/Advanced toggle for Soft Knee & Lookahead; live 2D compression curve plot with bouncing input/output dot)
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Manual testing

---

## MILESTONE 12: Noise Gate Node (DSP + Settings Tab + Node Editor)

### Task 12-001: Noise Gate DSP Engine (`src/dsp/gate.py`)
- [ ] Implement Basic Mode Noise Gate (`Threshold`, `Attack`, `Release`, `Floor Attenuation`)
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Silence muting, speech opening, attack/release timing)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing
- [ ] Implement Advanced Mode State Machine (`CLOSED`, `ATTACK`, `OPEN`, `HOLD`, `RELEASE`) with Hysteresis (`Close Threshold`) and `Hold Time ms`
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Anti-chatter hysteresis verification, exact hold sample duration)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Black box testing

### Task 12-002: Noise Gate Graph Node & Node Settings Editor UI
- [ ] Add `Noise Gate` node to the graph canvas with Open/Hold/Closed LED indicator and bypass toggle
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Manual testing
- [ ] Build Noise Gate Settings Editor tab in the Inspector (Basic & Advanced controls + live input envelope vs. open/close threshold visualizer bar)
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Manual testing

---

## MILESTONE 13: Noise Profiler & RNNoise AI Denoiser Node + Editor

### Task 13-001: Fixed-Frame FIFO Chunking Adapter (`src/dsp/denoise_fifo.py`)
- [ ] Implement pre-allocated circular FIFO translating arbitrary engine buffer sizes ($64\text{–}1024$) into fixed $480$-sample ($10\text{ ms}$) frames
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Exact sample reconstruction across all buffer size presets)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing

### Task 13-002: Gathering of Noise Samples & Speech/Silence Detection (`src/dsp/noise_profiler.py`)
- [ ] Detect user speech and silence segments (Energy + spectral flatness VAD)
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Speech vs. steady fan noise vs. keyboard clicks)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing
    - [ ] Manual testing
- [ ] Record ambient silence to create a room noise profile and auto-calibrate suppression/gate thresholds
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Noise floor RMS and spectral profile calculation)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing
    - [ ] Manual testing

### Task 13-003: RNNoise Engine, Graph Node & Settings Editor (`src/dsp/denoise_rnnoise.py`, `src/dsp/denoise.py`)
- [ ] Integrate low-CPU RNNoise inference engine with recurrent state persistence and VAD telemetry
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (SNR improvement on noisy speech test vector, <5ms frame execution)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing
- [ ] Add `AI Denoise` node to the graph canvas and build its Node Settings Editor tab (Model picker, Gaming Suitability / CPU Impact explanation card, "Record Room Noise Sample" calibration wizard)
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Manual testing

---

## MILESTONE 14: DeepFilterNet Studio AI Upgrade & Profile Switcher

### Task 14-001: DeepFilterNet Full-Band Engine (`src/dsp/denoise_deepfilter.py`)
- [ ] Integrate $48\text{ kHz}$ full-band DeepFilterNet streaming inference engine with configurable attenuation limit (dB)
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Full-band voice preservation + noise suppression verification)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing
    - [ ] Manual testing

### Task 14-002: Hot-Swappable AI Profile Selector in Settings Editor
- [ ] Wire live profile switching (`Off`, `RNNoise — Gaming Low CPU`, `DeepFilterNet — Studio High Quality`) in the AI Denoise Settings Editor with real-time CPU % and latency overhead comparison
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Hot-swap under load without audio thread crash or `NaN` output)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Manual testing

---

## MILESTONE 15: Graphic EQ Node (6/10/18-Band) + Settings Editor

### Task 15-001: Multi-Band Biquad Peaking EQ DSP Engine (`src/dsp/eq.py`)
- [ ] Implement cascaded Direct Form II Transposed Biquad Peaking EQ bank supporting 6-band, 10-band, and 18-band presets ($-15\text{ dB}$ to $+15\text{ dB}$)
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Flat $0\text{ dB}$ identity test, band boost/cut accuracy, coefficient stability)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing
- [ ] Compute composite analytical frequency response curve $|H_{\text{total}}(f)|$ across $20\text{ Hz} - 20\text{ kHz}$
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Analytical curve vs. empirical FFT impulse response match)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests

### Task 15-002: Graphic EQ Graph Node & Interactive Fader Bank UI (`src/ui/components/eq_view.py`)
- [ ] Add `Graphic EQ` node to the graph canvas with mini EQ curve preview and bypass toggle
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Manual testing
- [ ] Build Graphic EQ Settings Editor with 6 / 10 / 18 band mode switcher, vertical band gain sliders, Reset Flat button, and live composite EQ curve plot
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Manual testing

---

## MILESTONE 16: Real-Time Vocal Spectrum (RTA) Overlay in EQ View

### Task 16-001: Real-Time FFT Spectrum Analyzer Engine (`src/visualizer/rta.py`)
- [ ] Implement 2048-sample sliding window Hann-windowed `rfft` engine computing Pre-EQ and Post-EQ voice spectra in dBFS with exponential decay ballistics ($60\text{ dB/s}$)
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests ($1\text{ kHz}$ sine peak bin accuracy, decay rate verification)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing

### Task 16-002: Integrated RTA Voice Spectrum + Graphic EQ Overlay UI (`src/ui/components/eq_view.py`)
- [ ] Overlay the live Pre-EQ and Post-EQ vocal frequency spectrum directly behind the Graphic EQ response curve and band controls so the user sees their voice frequencies update dynamically as they adjust EQ bands
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Manual testing (Speak into mic, boost/cut vocal frequencies, verify real-time visual feedback)

---

## MILESTONE 17: Dynamic Node Spawning & Multi-Instance Node Editor

### Task 17-001: Multi-Instance Node Factory & Graph Context Menu
- [ ] Support spawning multiple independent instances of any node type (e.g. `Graphic EQ #1`, `Graphic EQ #2`, `Compressor #1`, `Compressor #2`), duplicating nodes, and deleting nodes via right-click canvas menu or toolbar palette
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Unique `node_id` generation, isolated state buffers per instance, clean removal from DAG)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing
    - [ ] Manual testing

### Task 17-002: Multi-Instance Node Settings Editor Routing
- [ ] Ensure each spawned node instance maintains its own isolated settings state and dedicated Node Settings Editor view/tab when selected or pinned
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Verify modifying `EQ #2` parameters never mutates `EQ #1`)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Manual testing

---

## MILESTONE 18: Custom Programmable Node API for User Python Scripts

### Task 18-001: Programmable User Script API & Sandbox (`src/scripting/api.py`, `src/dsp/custom_node.py`)
- [ ] Define `UserScriptContext` API giving custom user Python scripts safe access to:
  - Audio buffer processing (`process(samples: np.ndarray, sample_rate: int) -> np.ndarray`)
  - Built-in DSP helper primitives (Biquad filters, envelope followers, delay lines, FFT, level detectors)
  - Declarative UI parameter registration (`add_slider`, `add_toggle`, `add_dropdown`)
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Execute sample user scripts: custom overdrive/saturator, pitch/formant shifter, de-esser; verify exception catching and automatic bypass on script error)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing

### Task 18-002: Custom Script Node Editor & Hot-Reload UI (`src/ui/components/script_editor.py`)
- [ ] Build `Custom Script Node` Settings Editor featuring file picker, inline code viewer/editor, "Hot Reload Script" button, error console output, and auto-generated UI sliders for script-declared parameters
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Manual testing (Write a custom Python DSP script, hot-reload it live while speaking, and adjust its auto-generated sliders)

---

## MILESTONE 19: MCP Server Connector for AI Agent Control

### Task 19-001: Embedded Model Context Protocol (MCP) Server (`src/mcp/server.py`)
- [ ] Implement a background MCP server exposing ResonantAudio's live state and controls as MCP Tools & Resources:
  - `get_graph_topology()` / `add_node()` / `remove_node()` / `connect_nodes()`
  - `get_node_parameters(node_id)` / `set_node_parameter(node_id, param, value)`
  - `get_live_telemetry()` (Returns current vocal RTA spectrum peaks, RMS/Peak levels, gain reduction, noise floor, and per-node latency)
  - `create_custom_script_node(name, python_code)` (Allows an AI agent to write and inject a custom DSP node on the fly)
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Verify thread-safe command dispatch from MCP handler to `AudioGraph` and UI state)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing

### Task 19-002: MCP Connector Settings & Activity Log UI (`src/ui/components/mcp_view.py`)
- [ ] Add MCP Server toggle, port/transport configuration (`stdio` / `SSE`), connection status indicator, and live agent action log in the UI
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Manual testing (Connect an MCP client/agent and ask it to tune the EQ based on live voice telemetry)

---

## MILESTONE 20: Presets, Standalone Installer & Rust Migration Blueprint

### Task 20-001: Graph Topology & Preset Save/Load (`src/config/presets.py`)
- [ ] Serialize and deserialize full node graphs (all node instances, links, canvas positions, parameters, and custom script paths) to JSON preset files
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Roundtrip save/load fidelity, schema validation, corrupt file fallback)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing
    - [ ] Manual testing

### Task 20-002: Standalone Windows Bundle & Zero-Friction Installer (`installer/build_package.py`)
- [ ] Package application, ONNX models, default presets, and bundled Virtual Cable installer into a standalone Windows build via PyInstaller
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Testing
    - [ ] Smoke tests
    - [ ] Black box testing
    - [ ] Manual testing (End-to-end test with Discord and OBS Studio)

### Task 20-003: Finalize `RUST_MIGRATION_GUIDE.md` Blueprint
- [ ] Document empirical POC latency findings, multi-instance graph lessons, scripting ABI design (e.g. Lua/WASM/Rhai in Rust), and MCP server architecture for the production Rust port
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
