# ResonantAudio *(Working Title — Python POC)*

> **Real-Time Modular Microphone Audio Processing Pipeline**  
> *Python Prototype & Proof of Concept for a High-Performance Rust Implementation.*

> [!NOTE]
> **About the Name & Development Workflow**  
> - **Placeholder Name**: *ResonantAudio* is just an AI-generated working title used for prototyping so there is something concrete to reference. An original, creative name will be chosen during the Rust migration.  
> - **How This Is Built**: This project is mostly **vibecoded with Google Gemini**. My role as the developer is primarily **reviewing the interactive UML diagrams, architecture specs, and milestone plans** (in `docs/plans/` and `POC_DEVELOPMENT_PLAN.md`) to keep the design coherent and prevent the codebase from turning into spaghetti slop.

ResonantAudio is an audio processing application designed to capture raw microphone input, route it through a flexible, user-reorderable DSP pipeline (featuring AI noise suppression, noise gate, compressor, limiter, high-pass filter, and a real-time spectrum-visualized graphic EQ), and output the enhanced signal to an OS virtual audio device for use in Discord, OBS, games, and streaming software.

---

## 💡 Motivation & Background

ResonantAudio was born out of frustration with the current state of consumer and prosumer microphone software:

- **The SteelSeries Sonar Trap**: I used SteelSeries GG Sonar for a long time for its vocal processing, but wanting to abandon the brand and bloatware revealed a desert of alternatives.
- **Overcomplicated & Archaic Alternatives**: Tools like VoiceMeeter Banana/Potato are notoriously confusing and difficult to configure for everyday voice chat.
- **Fragile Workarounds**: Virtual audio cables patched through OBS Studio filters are clunky, prone to breaking, and introduce unwanted latency.
- **Hardware Ecosystem Blindspots**: High-end headsets (like new models from Sony) don't ship with dedicated microphone DSP processing software; USB microphone companion apps often completely drop feature support when you plug into an audio interface via XLR.
- **Expensive or Non-Existent Solutions**: Professional broadcast audio software is either locked behind expensive subscription paywalls, tied to proprietary hardware, or overly complex.

**ResonantAudio's Mission**: Create a clean, lightweight microphone processing app that **very simply just works** out of the box—no bloatware, no multi-hour setup guides, zero hardware lock-in, and full freedom to change every single setting, audition individual effects, and rewire the processing pipeline in a visual node graph.

---

## 🎯 Project Goals

1. **Vocal Enhancement**: Provide studio-grade voice processing tailored for communication, streaming, and gaming.
2. **Visual-First EQ & Tuning**: Users see their actual voice frequency distribution rendered as a real-time analyzer (RTA) directly on the Graphic EQ, updating dynamically as EQ bands are boosted or cut.
3. **Node Graph Pipeline Canvas**: A modular node editor (inspired by Blender Geometry Nodes and DaVinci Resolve) where users visually link, arrange, and rewire audio nodes.
4. **Interactive Audition & Solo Monitoring**:
   - Select **Input Node**: Audition raw, unprocessed microphone monitor.
   - Select **Output Node**: Audition the complete master pipeline.
   - Select **Single Node**: Solo audition (hear raw microphone input processed *only* by that specific node).
   - **Shift-Click Multi-Selection**: Chain any arbitrary subset of selected nodes in graph topological order.
5. **Zero Third-Party Hassle**: All necessary virtual cable drivers and dependencies are packaged and automated out-of-the-box.
6. **Blueprint for Rust**: Serve as a sandbox to lock down GUI ergonomics, node editor interactions, DSP algorithms, and visualizer pipelines before committing to the production Rust implementation.

---

## 🎛️ Pipeline Features

- **Audio Engine**:
  - Default: 48 kHz @ 32-bit floating point.
  - Hardware fallback presets (16 kHz, 44.1 kHz, 16/24-bit PCM) for gaming headsets and legacy hardware.
  - User-configurable buffer sizes (64 to 1024 samples) with live latency indicators.
  - Strict mono signal path for maximum efficiency.
- **Dynamic Reorderable DSP Chain**:
  - **Basic vs. Advanced Mode Control**: Global Settings sets the default mode across all pipeline nodes; switching a specific node to Advanced inside its popup overrides the mode for that node only.
  - **Mic Input & Virtual Output Conditioning *(Implemented in M09)***: 5 Hz `float64` DC offset blocker, zipper-free smoothed `±24 dB` trim/gain, `180°` polarity invert, and smoothed `outputCap` brickwall safety guard with Clip/Cap LED telemetry.
  - **Optional Speaker Echo Cancellation (AEC) & Room Dereverb *(Implemented in M09)***: Pure-`ctypes` Windows Core Audio speaker loopback capture feeding a GCC-PHAT + Dual-Filter PBFDAF echo canceller + shared-STFT Wiener post-filter and late-reverb room suppressor.
  - **Noise Gate *(Next Milestone — M11)***: Dual-mode (Basic: threshold/floor macro; Advanced: 5-state hysteresis & hold).
  - **AI Noise Removal**: Selectable models (DeepFilterNet, RNNoise, or Off) with clear CPU impact and gaming suitability ratings adapted to the detected hardware tier.
  - **Peak Limiter**: Fast-attack brickwall peak protection to prevent clipping.
  - **Compressor & Limiter Uniform Vocal Leveler**: Dual-mode vocal leveling designed to "Boost Whispers" (upward expansion) and "Limit Yells" (downward clamping) to a uniform target loudness.
  - **High-Pass Filter**: Configurable cut-off frequency (Butterworth 2nd/4th order) to eliminate desk rumble and plosives.
  - **Customizable Graphic EQ (7 / 10 / 15 / Custom Bands)**: Biquad peaking filter bank with customizable center frequencies, horizontal & vertical axis locks, selectable curve interpolation (Cubic Bezier, B-Spline, Polyline, Catmull-Rom), and real-time FFT spectrum overlay behind the faders.
  - **Active Noise Cancellation (ANC) Dual-Mic Subtraction**: Secondary ambient room microphone input feeding a 2-in / 1-out adaptive acoustic subtraction filter.
  - **Multi-Instance Node Spawning**: Add any number of existing node types into the graph, each with its own isolated state and Node Settings Editor.
  - **Custom Programmable Node API**: Write custom Python DSP scripts with access to built-in filter/envelope/FFT primitives and auto-generated UI sliders.
  - **MCP Server Connector**: Built-in Model Context Protocol server enabling AI agents to inspect live audio telemetry, rewire nodes, tune EQ/dynamics, and inject custom DSP scripts in real time.
- **Visual Node Graph Canvas (Web Mockup GUI + Python HTTP Control API)**:
  - Interactive browser GUI (`design/mockup/`) served and controlled live via the Python HTTP API server (`src/api/`).
  - Free 2D drag-and-drop persistent node placement and interactive patch cable rewiring.
  - **Geometric Pin Sockets**: Square Inputs ($\square$) and Circular Outputs ($\bigcirc$) providing instant visual signal flow readability.
  - **Adaptive Multi-Edge Docking**: Sockets dynamically dock to top, bottom, left, or right edges based on relative node displacement to eliminate awkward diagonal wires.
  - **Co-Edge Pin Separation**: Automatically spaces multiple pins sharing the same edge to prevent stacking or overlap.
  - **Smooth $C^\infty$ Bezier Cable Routing**: Tangent-aligned physical cable curves with clamped tension (zero pretzel knots) and inter-row channel routing.
  - Bottom-left circular `+` button opening a glassmorphic drop-up catalog with auto-arrange tools.
  - Hardware Tier Environment Simulator (`⚡ Budget PC`, `⚖️ Mid-Tier PC`, `🚀 High-Tier Rig`) in the preview ribbon with adaptive denoise recommendations.
- **Real-Time Visuals & Meters**:
  - Filter-interactive RTA spectrum analyzer integrated into the Graphic EQ canvas responding directly to EQ boosts/cuts.
  - Responsive Input & Output VU / Peak meters.
  - Compressor gain-reduction & makeup meters.
  - Per-node processing latency telemetry (in microseconds/milliseconds).
- **Virtual Audio Device**:
  - Bundled automated setup for Windows virtual audio routing (e.g. VB-Audio Cable silent provisioning).

---

## 🏗️ Architecture At A Glance

```
 [Hardware Mic]                 [ANC Reference Mic]
        │                                │
        ▼ (WASAPI / PortAudio)           ▼ (WASAPI / PortAudio)
 [Audio I/O Callback]            [ANC Aux I/O Callback]
        │ (Lock-Free SPSC)               │ (Lock-Free SPSC)
        ▼                                ▼
 [DSP Pipeline Worker] ─── (Telemetry & FFT) ───► [HTTP API Server & Web Mockup GUI]
        │                                                       │
   [Reorderable Nodes]                                     [RTA Curve & Sliders]
   ┌─────────────────────────────────────────────────────┐
   │ Input Resample ──► ANC Filter ──► Gate ──► Denoise │
   │ ──► High-Pass ──► Compressor ──► EQ ──► Limiter     │
   └─────────────────────────────────────────────────────┘
        │ (Lock-Free SPSC Ring Buffer)
        ▼
 [Audio Output Callback]
        │ (WASAPI / PortAudio)
        ▼
 [Virtual Audio Cable] ──► [Discord / OBS / Games]
```

---

## 📚 Project Documentation

- [`GUI_SPECIFICATION.md`](./GUI_SPECIFICATION.md): Comprehensive UI/UX guide, node graph canvas, geometric sockets, adaptive edge docking, cable routing, EQ visualizer, and hardware tier simulator.
- [`ARCHITECTURE.md`](./ARCHITECTURE.md): Concurrency model, ring buffers, DAG microservices, audition matrix, ANC topology, and the DSP library set with its dependency rules.
- [`DSP_SPECIFICATION.md`](./DSP_SPECIFICATION.md): Mathematical formulations, algorithms, and parameters for all audio nodes (including uniform vocal leveling and ANC subtraction).
- [`POC_DEVELOPMENT_PLAN.md`](./POC_DEVELOPMENT_PLAN.md): Phased roadmap from milestone 1 (audio loopback) to full packaging.
- [`MANUAL_TESTING_PLAN.md`](./MANUAL_TESTING_PLAN.md): Hardware manual verification steps (Test Cases 1–13) and `--test-env` testing guide.
- [`KNOWN_DEFECTS.md`](./KNOWN_DEFECTS.md): Active defect log (`KD-001`, `KD-002`, `KD-003`) and deferred room-for-improvement items.
- [`docs/plans/index.html`](./docs/plans/index.html): Interactive 2-axis UML & pseudocode architecture presentations.
- [`docs/reviews/m09_io_and_aec_review_notes.md`](./docs/reviews/m09_io_and_aec_review_notes.md): Tabula-rasa code review briefing for Milestone 09 & audio stabilization changes.
- [`RUST_MIGRATION_GUIDE.md`](./RUST_MIGRATION_GUIDE.md): Migration blueprint (documentation only; the Rust port has not started): component mappings, library-to-crate table, numerics to reproduce, verification assets.
- [`AGENTS.md`](./AGENTS.md): Operational instructions and guidelines for AI coding agents.
- [`CONTRIBUTING.md`](./CONTRIBUTING.md): Code style, environment setup, and pull request workflows.

---

## 🚀 Quickstart (Python POC)

### Prerequisites
- Python 3.12 (64-bit)
- Windows 10/11 (for initial POC)

### Installation
```bash
# Clone the repository
git clone https://github.com/your-org/resonant-audio.git
cd resonant-audio

# Create and activate virtual environment
python -m venv .venv
.venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Running the Application
```bash
# Run with desktop GUI window (default)
python main.py

# Run in background daemon / headless mode with HTTP Control API server
python main.py --http 8765 --no-gui

# Launch isolated Implemented-Only Testing Environment (recommended during POC)
.venv\Scripts\python.exe main.py -w 8765 -hl --test-env

# Run the full automated suite (unit, golden vectors, smoke, integration, architecture, API)
.venv\Scripts\pytest.exe -q

# Fast per-module checks on the real vocal sample / multi-module integration checks
.venv\Scripts\pytest.exe -m smoke -q
.venv\Scripts\pytest.exe -m integration -q
```

### Offline Node Testing (no audio device, no GUI)

Every implemented node can be run on a recording from its package `__init__.py`:

```bash
# Echo cancellation with the speaker loopback as reference
python src/dsp_nodes/aec/__init__.py -i recording-1.wav -o recording-1_aec.wav -p aec_settings.json -r speaker_loopback.wav

# Other nodes: gate, mic_input, virtual_output (settings file: flat parameters, a per-node object, or the app settings.json)
python src/dsp_nodes/gate/__init__.py -i recording-1.wav -o recording-1_gate.wav -p gate_settings.json --report gate_report.json
```

Flags: `-i/--input`, `-o/--output`, `-p/--params`, `-r/--reference`, `--block` (default 128), `--bit-depth` (16, 24, 32f), `--report`, `--overwrite`. Exit codes: `0` OK, `2` usage, `3` settings, `4` audio I/O, `5` processing.

### Continuous Integration

`.github/workflows/tests.yml` runs on every push and pull request (Python 3.12): ruff checks, the smoke tests, then the full suite with coverage. Windows is the required job; Ubuntu is informational.

---

## 🗺️ Roadmap to Rust

| Phase | Technology | Target | Status |
| :--- | :--- | :--- | :--- |
| **Phase 1** | Python HTTP API + Web Mockup GUI + NumPy | Windows POC | 🟡 In Progress |
| **Phase 2** | Python + ONNX/DeepFilterNet | DSP Tuning & UX validation | ⚪ Planned |
| **Phase 3** | Rust (`cpal` + `rtrb` + `egui`) | Native Windows MVP & Original Name / Rebrand | ⚪ Planned (documentation only; not started) |
| **Phase 4** | Rust Cross-Platform | Windows, macOS (CoreAudio), Linux (PipeWire) | ⚪ Planned |

---

## 📄 License
Licensed under Apache 2.0 / MIT Dual License.

