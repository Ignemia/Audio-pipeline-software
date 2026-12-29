# Simply Voice *(Python POC)*

> **Real-Time Modular Microphone Audio Processing Pipeline**  
> *Python Prototype & Proof of Concept.*

> [!NOTE]
> **About the Name & Development Workflow**  
> - **Name**: the application is called *Simply Voice*, written *SimplyVoice* where a space is not possible. Until December 2026 it used the placeholder name *ResonantAudio*.  
> - **How This Is Built**: Built via **agentic coding**—primarily **Google Gemini**, with **Claude** and **Qwen** helping occasionally (especially when Gemini tokens run low). I stay hands-on across the pipeline, enforcing strict code-quality standards and reviewing plans and UML diagrams (`docs/plans/`) so it stays clean.

Simply Voice captures raw microphone input, runs it through a user-rewirable DSP node graph (noise gate, speaker echo cancellation and dereverb, high-pass filter, neural speech gate, peak limiter, compressor, AI denoise and a graphic EQ with live spectrum), and streams the result into a virtual audio input for Discord, OBS, games and streaming software. A Python HTTP control server hosts the Vue 3 workstation GUI, so every node can be tuned, soloed and A/B-recorded live in the browser.

> [!IMPORTANT]
> **Status (2026-12-28): first pre-alpha release, [`v0.1.0-pre-alpha.1`](./docs/releases/v0.1.0-pre-alpha.1.md).** Python POC, Phases 1–3 of 5 completed (some manual hardware checks are in [`BACKLOG.md`](./BACKLOG.md)). Phase 3 nodes `mic_input`, `virtual_output`, `aec`, `hpf`, `gate`, `comp`, `limiter` and `speech_gate` are implemented; M13 also ships the push-to-talk hook and the model download. Of Phase 4, the graphic EQ with live spectrum (M14/M15), AI Denoise (M16) and the new interface (M-GUI) are implemented; dual-mic ANC (M17) is not built. Live status: [`POC_DEVELOPMENT_PLAN.md`](./POC_DEVELOPMENT_PLAN.md) and the docs deck (`docs/plans/index.html`).

---

## 💡 Motivation & Background

Simply Voice was born out of frustration with the current state of consumer and prosumer microphone software:

- **The SteelSeries Sonar Trap**: I used SteelSeries GG Sonar for a long time for its vocal processing, but wanting to abandon the brand and bloatware revealed a desert of alternatives.
- **Overcomplicated & Archaic Alternatives**: Tools like VoiceMeeter Banana/Potato are notoriously confusing and difficult to configure for everyday voice chat.
- **Fragile Workarounds**: Virtual audio cables patched through OBS Studio filters are clunky, prone to breaking, and introduce unwanted latency.
- **Hardware Ecosystem Blindspots**: High-end headsets (like new models from Sony) don't ship with dedicated microphone DSP processing software; USB microphone companion apps often completely drop feature support when you plug into an audio interface via XLR.
- **Expensive or Non-Existent Solutions**: Professional broadcast audio software is either locked behind expensive subscription paywalls, tied to proprietary hardware, or overly complex.

**Simply Voice's Mission**: Create a clean, lightweight microphone processing app that **very simply just works** out of the box—no bloatware, no multi-hour setup guides, zero hardware lock-in, and full freedom to change every single setting, audition individual effects, and rewire the processing pipeline in a visual node graph.

---

## 👥 Who It Is For

If you talk into a microphone, this is for you. Six people keep our decisions honest:

| Person | What they need |
| :--- | :--- |
| **The after-work League player** with an old PC and a cheap microphone | to be understood without the game slowing down |
| **The cinematic streamer** with a great microphone and a fully used graphics card | the last bit of noise gone, the voice untouched |
| **The Discord streamer** who plays competitively | good sound without losing frames |
| **The headset gamer** whose friends complain about the noise | whispers kept, shouting tamed, noise gone |
| **The meeting engineer** who shares CAD models all day | every word understood through a meeting-room microphone |
| **The therapist** on a Mac Studio with a webcam microphone or earbuds | a calm, natural voice for every client |

They are examples, not a limit. Their full stories, and what is still missing for each, are in [`docs/USER_STORIES.md`](./docs/USER_STORIES.md).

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

---

## 🎛️ Pipeline Features

Status legend: ✅ implemented · 🟡 partial · ⚪ planned.

### Audio engine
- ✅ Mono float32 path at 48 kHz (devices at other rates are converted), lock-free SPSC ring buffers, streaming resampler, buffer sizes 64–8192 samples with per-node latency telemetry.
- ✅ Device discovery (`GET /api/devices`) that prefers a real, non-virtual microphone on a fresh install.
- ✅ The engine starts with the server, so outputs get audio immediately; a microphone that opens but does not start is reported as a failed start.
- ✅ Server-side output routing: the master output streams into an existing virtual input (VB-Audio CABLE, VoiceMeeter, Sonar Microphone, Steam Streaming Microphone, …) with drift-corrected resampling, plus an optional server-side monitor on a hardware device (Task 21-002A).
- ✅ In-browser monitor with output device selection (`setSinkId`, Task 6-004).
- ✅ Microphone unplug and replug recovery: the engine notices a lost mic and reopens it by name when it comes back, without restarting the app (`KD-017`).

### DSP nodes (default chain `input → gate → aec → hpf → speech_gate → denoise → eq → limiter → comp → output`, fully rewirable)
- ✅ **Mic Input / Virtual Output conditioning** (M09): 5 Hz DC blocker, smoothed ±24 dB trim/gain, polarity invert, `outputCap` safety ceiling with clip/cap LEDs.
- ✅ **Speaker echo cancellation and room dereverb** (M09, M11.2): `ctypes` WASAPI loopback reference, GCC-PHAT delay search, dual-filter PBFDAF echo canceller, shared-STFT Wiener post-filter and late-reverb suppressor (Windows). A lost speaker capture is reopened by itself.
- ✅ **High-pass filter** (M10): 6/12/18/24 dB/oct Butterworth and variable-Q RBJ, click-free coefficient ramp and slope crossfade.
- ✅ **Noise gate** (M11): Basic macro and Advanced 5-state hysteresis/hold gate, idle-room calibration, 0–50 ms lookahead.
- ✅ **Peak limiter and compressor** (M12): "boost whispers, limit yells" leveler, soft-knee compressor, lookahead true-peak limiter.
- ✅ **Neural speech gate** (M13): Silero v5 ONNX (heuristic fallback) on an async worker, minimum voice level, close delay, onset protection, 20–4000 ms lookahead. The model is downloaded by setup or on request from the panel (hash-verified), never bundled.
- ✅ **Push-to-talk hook** (M13): multi-client SSE stream `GET /api/hooks/vad/stream` with a fail-safe release, plus `/api/hooks/vad/status` and a test endpoint.
- ✅ **AI Denoise** (M16): DPDFNet on the processor, FastEnhancer on any graphics card or an NPU, Inworld on NVIDIA cards in its own process. Models are downloaded by setup or on request (hash-verified), never bundled.
- ⚪ Push-to-talk scanner for labeled recordings (13-005, planned for the last prototype stage).
- ✅ **Graphic EQ with live spectrum** (M14/M15): 3–32 bands, six curve types, band removal, voice presets with pitch configuration, and real-time pre/post spectrum overlay.
- ⚪ Dual-mic ANC (M17), multi-instance nodes, script node and MCP server (M18–M20), preset libraries and packaging (M21).

### Workstation GUI (`frontend/webapp/`, served by `main.py`)
- 🟡 **New look and the name Simply Voice** (M-GUI): Graph view, Stats, Settings and Compare as tabs, and node settings in sub-tabs. The right-click menu is provisional.
- 🟡 **Hardware report** (prototype, Windows): **Your PC** in the settings, a warning in AI Denoise when a model is heavy for the computer, and the estimated delay in each node's settings. Read these figures as estimates.
- ✅ Vue 3 + Vite + TypeScript + Stylus node-graph canvas: drag-and-drop nodes, adaptive pin docking, Bezier patch cables, Basic/Advanced popups for every node.
- ✅ Click-to-audition: input, output, single-node solo and shift-click multi-node chains with 5 ms crossfades.
- ✅ Dual-track A/B recorder (raw vs. processed), compared side by side on the **Compare** tab.
- ✅ Live meters (peak/RMS, gain reduction, gate state, speech probability) streamed from `/api/telemetry/stream`, with `/api/telemetry/snapshot` polling as fallback.
- ✅ Settings persistence (atomic `settings.json`, schema migration, export/import) and an isolated `--test-env` mode. Filters that are not implemented yet are locked in every mode.

### Documentation deck (`frontend/docs-deck/` → `docs/plans/`)
- ✅ Six-page Vue deck: phases, milestones, per-milestone **Plan tab**, all classes of the application in one interactive UML graph whose methods open AST-derived flowcharts, and a module data-flow canvas. Its data comes from `tools/docs_extractor/`; setup and start build it, and it is not in git.

---

## 🏗️ Architecture At A Glance

```
 [Hardware Mic]                         [Speaker loopback (WASAPI, Windows)]
        │ PortAudio / WASAPI                          │ AEC reference
        ▼                                             ▼
 [Audio In Callback] ─(lock-free SPSC)─► [DSP Worker: AudioPipelineService over the DAG]
                                           input → gate → aec → hpf → speech_gate
                                           → denoise → eq → limiter → comp → output   (user-rewirable)
        ┌───────────────────────────────────────┼──────────────────────────────┐
        ▼ telemetry snapshots                    ▼ SPSC + drift-corrected ASRC   ▼ PCM stream
 [HTTP control server + Vue webapp]     [Virtual input, e.g. CABLE Input]  [Browser monitor]
   REST: /api/nodes, /api/global,         └─► Discord / OBS / games
   /api/devices, /api/output-routing, …
```

Library layering (enforced by `tests/architecture/`): `dsp_core` ← `dsp_math` ← `dsp_output_controls` ← `dsp_nodes`; `dsp_graph` and `dsp_cli` on top; `common` and `win32` hold general helpers and Windows calls; host code (`api`, `audio`, `config`, `diagnostics`, `hardware`, `visualizer`, `app`, `main.py`) imports no node classes. API, app, settings and hardware code still import constants, keys and presets from node packages until the split into layers (`KD-079`). Details: [`ARCHITECTURE.md`](./ARCHITECTURE.md).

---

## 📚 Project Documentation

| File | Content |
| :--- | :--- |
| [`docs/USER_STORIES.md`](./docs/USER_STORIES.md) | Who the app is for: six people, their needs and when we have succeeded |
| [`POC_DEVELOPMENT_PLAN.md`](./POC_DEVELOPMENT_PLAN.md) | Roadmap: 5 phases / 22 milestones, task checklists, hardware verification checklist, session pointer |
| [`ARCHITECTURE.md`](./ARCHITECTURE.md) | Threads, ring buffers, DAG services, audition matrix, output routing, source tree and library rules |
| [`DSP_SPECIFICATION.md`](./DSP_SPECIFICATION.md) | Algorithms, equations and parameters of every node |
| [`GUI_SPECIFICATION.md`](./GUI_SPECIFICATION.md) | Workstation UI, node canvas, popups, REST routes used by the webapp |
| [`docs/dsp_research/README.md`](./docs/dsp_research/README.md) | Research grounding (DOIs/URLs) required before any DSP stage is planned |
| [`docs/plans/`](./docs/plans/) | Plan documents per milestone/task (as-built and in-review); deck data in `docs/deck_data/plans/` |
| [`MANUAL_TESTING_PLAN.md`](./MANUAL_TESTING_PLAN.md) | Hardware test cases and the `--test-env` guide |
| [`KNOWN_DEFECTS.md`](./KNOWN_DEFECTS.md) | Defect register (`KD-` defects, `PD-` potential ones) and deferred improvements |
| [`BACKLOG.md`](./BACKLOG.md) | Finished work whose manual hardware tests were deferred; report bugs in it as GitHub issues |
| [`CHANGELOG.md`](./CHANGELOG.md) | Change history |
| [`CONTRIBUTING.md`](./CONTRIBUTING.md) | Setup, quality gates, test-writing rules, commit signing |
| [`AGENTS.md`](./AGENTS.md) | Binding rules for AI coding agents (architecture, naming, plan gate) |

---

## 🚀 Quickstart (Python POC)

### Prerequisites
- Python 3.12–3.14, 64-bit; 3.12 or 3.13 on an Intel Mac and before macOS 14; on Windows always the x64 one, also on an ARM computer (CI-gated on Windows; Python 3.15 runs without Silero because onnxruntime has no wheel yet, see `KD-012`).
- Windows 10/11 for the full feature set (WASAPI loopback for AEC). Linux works without AEC loopback.
- Node.js 22.18 or later: it builds the web interface on your computer. Setup can install it for you, and Docker does not need it.
- Linux: the PortAudio library (the sound library) and, on Debian and Ubuntu, the `python3-venv` package. Setup says when one is missing.
- Optional: a virtual audio cable (e.g. VB-Audio Virtual Cable) to send the processed voice to other apps.

### Install and run (one command)
```powershell
git clone https://github.com/Ignemia/Audio-pipeline-software.git
cd Audio-pipeline-software
.\run.ps1 --test-env          # Linux/macOS: ./run.sh --test-env
```
On the first start, `run.ps1` / `run.sh` calls `setup.ps1` / `setup.sh` for you. When Python, Node.js or one of the Linux packages above is missing, setup asks how you want to go on:

| Way | Windows | Linux and macOS |
| :--- | :--- | :--- |
| **Install it for me** | `.\setup.ps1 --install` uses `winget`. It may ask you to accept licence terms: answer in the same window and keep it open. | `sudo ./setup.sh --install` uses the package manager of your system (apt, dnf, pacman, zypper or apk). Only the package manager runs as root. On a Mac use Homebrew without sudo: `./setup.sh --install`. |
| **Show me what to install** | `.\setup.ps1 --manual` | `./setup.sh --manual` |
| **Run it in Docker** | `.\setup.ps1 --docker` explains the limits; the installation is the better way. | `./setup.sh --docker` on Linux lets you choose your microphone and virtual cable (see [Docker](#docker)). |

Without a terminal, for example in CI, setup never asks. If your Linux distribution has only a Python or Node.js that does not fit, setup says so and names the download page. It never adds another package source.

Then setup takes these steps:
1. It finds Python 3.12–3.14 and Node.js 22.18 or later.
2. It creates `.venv`, or rebuilds it if `.venv` uses an unsupported Python such as 3.11.
3. It installs the packages of `requirements.lock`: exact versions, each download checked against its checksum.
4. It downloads and hash-checks the models that are missing, about 31 MB: the Silero speech detector and the AI Denoise models (DPDFNet-2 and -8, FastEnhancer-S and -M), each with its licence text.
5. It confirms that onnxruntime can load the speech model. On Windows it first installs the Visual C++ runtime that onnxruntime needs if it is missing, using winget. Windows may ask for admin rights.
6. It builds the web interface (`frontend/webapp/dist/`) and the documentation deck (`docs/plans/index.html`), each only when its sources changed. The first time it also downloads the npm packages.

Without the speech model the speech gate falls back to a loudness heuristic, which lets keyboard clicks and finger snaps through. If only an AI Denoise model cannot be downloaded, setup warns and finishes; run it again or download the model in the app. A first run downloads about 115 MB in all. Setup is safe to repeat: verified models are kept. A `.venv` that is a link to another folder is never deleted or rebuilt. The Inworld and Intel NPU extras are not installed by setup (see the table below). Run `.\setup.ps1 --dev` to also install the test and lint tools and switch on the commit hook (later setup runs, also those of `run.ps1 restart`, then keep these tools up to date), or `.\setup.ps1 --rebuild` to recreate `.venv`.

If Windows PowerShell blocks scripts, allow them once with `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, or run `powershell -ExecutionPolicy Bypass -File .\run.ps1 --test-env`.

### Running
The server runs in the background. Its console output goes to the git-ignored `.run/` folder.

| Command | Effect |
| :--- | :--- |
| `.\run.ps1 --test-env` | Starts the usual test setup: `main.py -w 8765 -hl --test-env` (isolated settings and recordings). Open http://127.0.0.1:8765/ |
| `.\run.ps1` | Starts with all nodes: `main.py -w 8765 -hl` |
| `.\run.ps1 restart` | Use after `git pull`. Stops the server, re-runs setup if the requirements changed or a model is missing, builds the web interface if its sources changed, then starts again with the previous flags. |
| `.\stop.ps1` (= `.\run.ps1 stop`) | Stops the background server: it saves its settings, log and recording first. A server that does not end within 10 seconds is ended by force. Also stops one started by hand from this folder as `python main.py` (on Windows only when it runs from the `.venv` of this folder, and by force without saving, so better press Ctrl+C there; name its port when it is not 8765: `.\run.ps1 stop --port N`). |
| `.\run.ps1 install-inworld` / `remove-inworld` | Optional, high-end NVIDIA only: installs the Inworld noise remover (several GB) into `.venv-inworld`, or deletes it. |
| `.\run.ps1 install-npu` / `remove-npu` | Optional, not tried yet: lets noise removal use an Intel NPU (Core Ultra 200 or newer, Windows 11 24H2), or goes back to the normal packages. Stop the server first. |
| `.\run.ps1 status` / `logs [--follow]` | `status` shows the URL, the flags and the speech-gate backend, which should be `silero_onnx (model_loaded: true)`. |

Every start checks whether the web interface still fits its sources, which takes well under a second, and builds it again if not (a few seconds). If that fails, for example because Node.js is missing, the app starts with the earlier build and says so. The documentation deck is refreshed in the background after the app is up.

Options: `--port N`, `--setup` (always run setup first), and any `main.py` flag such as `--dev`, `--telemetry`, `--no-persist`, `--config-dir <dir>` or `--debug-dir <dir>`. A mistyped command or setup option is refused with the list of valid ones. Use the same commands with `./run.sh` on Linux/macOS, except the four install and remove commands: on a Mac with an Apple chip, `.venv/bin/python tools/inworld_runtime/__init__.py install` (or `remove`) handles Inworld, and the NPU works on Windows only. On Windows the `.sh` scripts stop and point to the PowerShell ones. Both `stop` commands first ask the server to end by itself, so that it saves its settings, log and recording. Only a server that is ended by force can lose the last 10 s of its runtime log: one that does not end in time or, on Windows, one started by hand in a terminal.

### Where your settings are kept
| System | Folder |
| :--- | :--- |
| Windows | `%LOCALAPPDATA%\SimplyVoice` |
| Linux and macOS | `~/.SimplyVoice` |

It holds `settings.json` (with your equalizer presets), its backup, the copies kept before upgrades and copies of a file that was damaged or that another running copy of the app had changed (the app tells you the name); `--test-env` uses the `test_env` folder inside it. `--config-dir <dir>` and `SIMPLY_VOICE_CONFIG_DIR` choose another folder. On the first start with an empty folder, the settings of an earlier version are copied from the old place (Linux: `$XDG_CONFIG_HOME` or `~/.config`, macOS: `~/Library/Application Support`, folder `SimplyVoice` or `ResonantAudio`; Windows: `%LOCALAPPDATA%\ResonantAudio`). The old folder is left as it is.

To start the server by hand instead:
```powershell
.venv\Scripts\python.exe main.py -w 8765 -hl --test-env   # flags: python main.py --help
```

#### Debug flags (development only)
| Flag | Effect |
| :--- | :--- |
| *(none)* | `RuntimeLog` keeps only DEBUG, ERROR and CRITICAL entries (with call stacks), written every 10 s and at exit to `debug_probes/logs/`; a clean run writes nothing. |
| `--dev` | Keeps every log severity (timestamps carry the UTC offset) and enables `/api/debug/status`, `/api/debug/log/tail` and `/api/debug/mark`. The log records devices, API actions, output-sink underruns, DSP deadline misses, gate and speech-gate edges, GC pauses, CPU load and node faults (see CONTRIBUTING). |
| `--telemetry` | **EXPERIMENTAL - SAFETY NOT GUARANTEED - USE AT YOUR OWN RISK.** Adds a 10 Hz telemetry trace and agent-requested bit-exact audio captures (`POST /api/debug/samples`) in `debug_probes/`. It adds work to the audio path while a capture is armed and stores recordings of your voice and room **unencrypted** on disk. Use it only on a development machine, never during a live broadcast or call. |
| `--debug-dir <dir>` | Moves the output (also `SIMPLY_VOICE_DEBUG_DIR`); default `./debug_probes/` (git- and docker-ignored). |

See [`CONTRIBUTING.md`](./CONTRIBUTING.md) (*Logging and debugging with probes*) and [`docs/plans/m04_003_debug_probes_plan.md`](./docs/plans/m04_003_debug_probes_plan.md).
There is no desktop window yet: the GUI is the browser workstation served by the HTTP server. `-hl` (`--headless`, `--no-gui`) is still accepted for existing start scripts and has no effect.

### Offline node runner (no audio device, no GUI)
Every implemented node runs on a recording from its package `__init__.py`:
```powershell
python src/dsp_nodes/aec/__init__.py -i take.wav -o take_aec.wav -p aec_settings.json -r speaker_loopback.wav
python src/dsp_nodes/gate/__init__.py -i take.wav -o take_gate.wav -p gate_settings.json --report gate_report.json
```
Flags: `-i/--input`, `-o/--output`, `-p/--params`, `-r/--reference`, `--block` (default 128), `--bit-depth` (16, 24, 32f), `--report`, `--overwrite` (needed when the output or report file already exists), `--verbose`. Exit codes: `0` OK, `2` usage, `3` settings, `4` audio I/O, `5` processing.

### Docker
On **Linux**, `./setup.sh --docker` guides you: choose your main microphone, a microphone for noise cancelling (skip it: the ANC filters do not work yet) and the virtual cable that other programs record from. It saves the choice, builds the image and starts the app. It needs Docker Engine and a desktop with PulseAudio or PipeWire. Afterwards:

| Command | Effect |
| :--- | :--- |
| `docker compose up -d app` | Starts the app; open http://127.0.0.1:8765/ |
| `docker compose stop app` | Stops it |
| `./setup.sh --docker` | Choose other devices |

The devices are in the git-ignored `docker-compose.override.yml`, which `docker compose` reads by itself. The container talks to the sound server of your desktop instead of using `/dev/snd`: a device in `/dev/snd` belongs to one program at a time, and a virtual cable exists only in the sound server. In the app the devices are called `microphone`, `anc_microphone` and `virtual_cable`.

On **Windows** the container reaches only the default microphone and speakers, through WSLg, and echo cancelling has no speaker sound to work with. On a **Mac** it has no sound at all. Install the app there instead.

```bash
docker compose up --build app                       # headless app on :8765 (no host audio)
docker compose run --rm tests                       # full pytest suite
docker compose run --rm sca                         # Ruff + Pyrefly reports in reports/
docker compose -f docker-compose.yml -f docker-compose.wslg.yml up --build app-test-env
                                                    # WSL2: audio through the WSLg PulseAudio server (:8766)
```
Settings, recordings and downloaded models stay in Docker volumes, so a new image keeps them. The image builds the web interface itself, so the host needs no Node.js. Only this computer can open the page: the app has no login, so anyone who reaches it can listen to the microphone and load recordings. The error log goes to `./debug_probes`: on a Linux host without `./setup.sh --docker` run `mkdir -p debug_probes && sudo chown 1000 debug_probes` before the first start, or the app cannot write there.

The documentation deck has an image of its own, which needs neither Python nor Node.js on your computer:

```bash
docker compose up docs-deck                         # builds the deck from this folder and shows it on http://127.0.0.1:8770/
```
The address is printed when it is ready, and only this computer can open it. For another port set `SIMPLY_VOICE_DECK_PORT`. The same command builds the deck again after a change (a few seconds); `docker compose watch docs-deck` does that by itself after every saved file, then reload the page. `Ctrl+C` stops it, `docker compose --profile docs rm -sf docs-deck` removes its container and leaves the app running.

---

## ✅ Quality Gates

Every change must pass with 0 errors and 0 warnings:
```powershell
ruff check .
pyrefly check .
pytest tests/architecture/ -q     # one class per file, naming, return types, layering, line limits
pytest -q                         # unit, golden vectors, smoke, integration, API
python tools/docs_extractor/__init__.py --verify   # the deck can be generated, its tracked data is current
npm --prefix frontend run check:standards; npm --prefix frontend run typecheck; npm --prefix frontend test
python tools/frontend_builder/__init__.py          # builds the web interface and the docs deck if needed
```
CI: `.github/workflows/tests.yml` (lint with docs drift and architecture tests; Windows Python 3.12–3.14 required, Windows 3.15 and Ubuntu informational; frontend in its own Windows job; `tests/validation` in its own job after a merge into `testing`).

---

## 🗺️ Roadmap

| Track | Scope | Status |
| :--- | :--- | :--- |
| **POC Phase 1** | Scaffolding, HTTP server, settings store, telemetry endpoint (M01–M04) | ✅ Implemented |
| **POC Phase 2** | Devices, ring buffers, monitor, telemetry, DAG, audition, A/B recorder (M05–M08) | ✅ Implemented |
| **POC Phase 3** | Core vocal DSP nodes (M09–M13) | ✅ Implemented |
| **POC Phase 4** | Graphic EQ + RTA, AI denoise, dual-mic ANC, new GUI (M14–M17, M-GUI) | 🟡 EQ with live spectrum (M14/M15), AI denoise (M16) and the new GUI (M-GUI) implemented |
| **POC Phase 5** | Multi-instance nodes, script node, MCP server, presets, packaging (M18–M21) | 🟡 21-001A and 21-002A landed |

---

## 📄 License
The Python version is experimental and completely free and open source under [AGPL-3.0-or-later](./LICENSE). The planned separate Rust version will be a closed-source application, bought once per major version and without DRM. Details, and why: [LICENSING.md](./LICENSING.md). Third-party parts: [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md).
