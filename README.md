# ResonantAudio (Proof of Concept)

> **Real-Time Modular Microphone Audio Processing Pipeline**  
> *Python Prototype & Proof of Concept for a High-Performance Rust Implementation.*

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
  - **Noise Gate**: Dual-mode (Basic: threshold/attack/release; Advanced: hysteresis & hold).
  - **AI Noise Removal**: Selectable models (DeepFilterNet, RNNoise, or Off) with clear CPU impact and gaming suitability ratings.
  - **Peak Limiter**: Fast-attack brickwall peak protection to prevent clipping.
  - **Compressor**: Dual-mode (Basic: threshold, ratio, attack, release, makeup gain; Advanced: soft-knee & lookahead).
  - **High-Pass Filter**: Configurable cut-off frequency (Butterworth 2nd/4th order) to eliminate desk rumble and plosives.
  - **6 / 10 / 18-Band Graphic EQ**: Biquad peaking filters with real-time FFT spectrum overlay behind the faders.
  - **Multi-Instance Node Spawning**: Add any number of existing node types into the graph, each with its own isolated state and Node Settings Editor.
  - **Custom Programmable Node API**: Write custom Python DSP scripts with access to built-in filter/envelope/FFT primitives and auto-generated UI sliders.
  - **MCP Server Connector**: Built-in Model Context Protocol server enabling AI agents to inspect live audio telemetry, rewire nodes, tune EQ/dynamics, and inject custom DSP scripts in real time.
- **Real-Time Visuals (Dear PyGui)**:
  - Real-time RTA spectrum analyzer integrated into the Graphic EQ canvas.
  - Responsive Input & Output VU / Peak meters.
  - Compressor gain-reduction meter.
  - Per-node processing latency telemetry (in microseconds/milliseconds).
- **Virtual Audio Device**:
  - Bundled automated setup for Windows virtual audio routing (e.g. VB-Audio Cable silent provisioning).

---

## 🏗️ Architecture At A Glance

```
 [Hardware Mic]
        │
        ▼ (WASAPI / PortAudio)
 [Audio I/O Callback]
        │ (Lock-Free SPSC Ring Buffer)
        ▼
 [DSP Pipeline Worker] ─── (Telemetry & FFT) ───► [Dear PyGui GUI Thread]
        │                                                │
   [Reorderable Nodes]                               [RTA Curve & Sliders]
   ┌─────────────────────────────────────────────────────┐
   │ Input Resample ──► Gate ──► AI Denoise ──► Limiter   │
   │ ──► Compressor ──► High-Pass ──► Graphic EQ (Biquad)│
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

- [`ARCHITECTURE.md`](./ARCHITECTURE.md): Concurrency model, ring buffers, node graph, and rendering architecture.
- [`DSP_SPECIFICATION.md`](./DSP_SPECIFICATION.md): Mathematical formulations, algorithms, and parameters for all audio nodes.
- [`POC_DEVELOPMENT_PLAN.md`](./POC_DEVELOPMENT_PLAN.md): Phased roadmap from milestone 1 (audio loopback) to full packaging.
- [`RUST_MIGRATION_GUIDE.md`](./RUST_MIGRATION_GUIDE.md): Architecture mappings, crate choices (`cpal`, `rtrb`, `ort`, `egui`), and zero-allocation patterns.
- [`AGENTS.md`](./AGENTS.md): Operational instructions and guidelines for AI coding agents.
- [`CONTRIBUTING.md`](./CONTRIBUTING.md): Code style, environment setup, and pull request workflows.

---

## 🚀 Quickstart (Python POC)

### Prerequisites
- Python 3.10+ (64-bit)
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
python main.py
```

---

## 🗺️ Roadmap to Rust

| Phase | Technology | Target | Status |
| :--- | :--- | :--- | :--- |
| **Phase 1** | Python + Dear PyGui + NumPy | Windows POC | 🟡 In Progress |
| **Phase 2** | Python + ONNX/DeepFilterNet | DSP Tuning & UX validation | ⚪ Planned |
| **Phase 3** | Rust (`cpal` + `rtrb` + `egui`) | Native Windows MVP | ⚪ Planned |
| **Phase 4** | Rust Cross-Platform | Windows, macOS (CoreAudio), Linux (PipeWire) | ⚪ Planned |

---

## 📄 License
Licensed under Apache 2.0 / MIT Dual License.

