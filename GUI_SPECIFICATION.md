# ResonantAudio GUI Specification & Interaction Guide

This document defines the comprehensive user interface architecture, visual grammar, interactive design choices, and user experience paradigms for **ResonantAudio**, establishing the reference specification for the **HTTP API-backed Web Mockup GUI** (`design/mockup/`) in the Python Proof of Concept and the production Rust implementation (`egui` / `egui_node_graph`).

---

## 1. Design Philosophy & Visual Language

ResonantAudio adheres to a modern, dark, distraction-free Digital Audio Workstation (DAW) visual language inspired by Ableton Live, FL Studio Patcher, Blender Geometry Nodes, and DaVinci Resolve:

- **Dark DAW Canvas**: Deep charcoal background (`#0c1017`) accented with a subtle dotted grid (`rgba(255, 255, 255, 0.05)`) providing precise spatial anchoring.
- **Glassmorphic Paneling**: Frosted glass cards (`rgba(17, 24, 39, 0.85)` with `backdrop-filter: blur(12px)`) featuring subtle perimeter borders (`rgba(255, 255, 255, 0.08)`).
- **Vibrant Audio Accents**:
  - Master Audio Stream: Electric Indigo (`#5e72e4`) and Cyber Cyan (`#38bdf8`).
  - Active Ambient Reference (ANC): Studio Amber (`#f59e0b`).
  - Safe / Active Status: Emerald Green (`#10b981`).
  - Dynamic Reduction / Warning / Disconnect: Crimson Red (`#ef4444`).
- **Responsive Dynamic Scaling**: The layout natively scales from a compact minimum of $720 \times 480$ through standard $1280 \times 720$ up to $1600 \times 900+$ without clipping or control deformation.

---

## 2. Visual Node Graph Canvas & Node Card Anatomy

The processing pipeline is rendered as an interactive 2D node editor on an infinite, scrollable, zoomable canvas:

```
┌─────────────────────────────────────────────────────────────┐
│  ● Noise Gate                             [ ACTIVE ]    ✕  │  ◄ Header: Type, Status Pill, Close
├─────────────────────────────────────────────────────────────┤
│  Threshold:                                -42.0 dB         │  ◄ Primary Readout / Slider
│  Release:                                    120 ms         │  ◄ Secondary Parameter
│  Gain Reduction:                           [████░░░]        │  ◄ Real-Time Activity Bar
└─────────────────────────────────────────────────────────────┘
  [■ Input Pin (Square)]                 [● Output Pin (Circle)]
```

### 2.1 Free 2D Node Drag-and-Drop
- Every node card can be freely dragged across the 2D plane with immediate real-time cable repositioning.
- Card coordinates are persisted in `nodePositions[nodeId]` and saved with workstation presets.
- Cards maintain safe boundaries preventing placement beyond the visible canvas margins.

### 2.2 Interactive Cable Rewiring
- **Drag-to-Connect**: Click and drag from an output pin; a live dashed wire follows the pointer. Hovering over a valid input socket highlights it in green (`#4ade80`). Releasing mouse connects the nodes.
- **Click-to-Connect**: Click an output pin to enter connect mode; click any target input pin to finalize connection.
- **Click-to-Disconnect**: Every cable features an expanded 20px transparent hitbox. Hovering turns the cable into warning crimson (`#ef4444`) with an interactive `✕ Click wire to disconnect` tooltip; clicking instantly tears down the link.
- **Topological DAG Safety**: Feedback loops and recursive connections are blocked dynamically, maintaining strict Directed Acyclic Graph (DAG) integrity.

---

## 3. Geometric Pin Sockets & Adaptive Multi-Edge Docking

### 3.1 Geometric Shape Grammar
To make signal flow universally identifiable at a glance without reading text labels:
- **Input Sockets = Square ($\square$)**: $10\text{px} \times 10\text{px}$ square with subtle $2\text{px}$ beveled corners (`.pin-in`, `.pin-shape-square`). Symbolizes a receiving terminal / sink.
- **Output Sockets = Circle ($\bigcirc$)**: $12\text{px} \times 12\text{px}$ circular jack (`.pin-out`, `.pin-shape-circle`). Symbolizes an emitting source / transmitter.

### 3.2 Adaptive Multi-Edge Pin Docking
Pins do not stay statically locked to the left and right edges. They dynamically adapt to the physical 2D layout of connected cards:

```mermaid
flowchart TD
    A["Calculate Delta X, Delta Y between Node Centers"] --> B{"|Delta Y| >= 90px & |Delta Y| >= |Delta X| * 0.38?"}
    B -->|"Yes (Vertical Dominates)"| C["Source Pin -> Closer Vertical Edge (TOP/BOTTOM)<br/>Dest Pin -> Closer Vertical Edge (TOP/BOTTOM)<br/>Cable -> Vertical S-Curve"]
    B -->|"No (Horizontal Dominates)"| D{"Delta X >= 0?"}
    D -->|"Forward"| E["Source Pin -> RIGHT Edge (Circle)<br/>Dest Pin -> LEFT Edge (Square)"]
    D -->|"Reverse (Swap)"| F["Source Pin -> LEFT Edge (Circle)<br/>Dest Pin -> RIGHT Edge (Square)"]
```

1. **Large Vertical Displacement ($|\Delta y| \ge 90\text{px}$ and $|\Delta y| \ge |\Delta x| \times 0.38$)**:
   - Source pin docks to the **closer vertical edge** (e.g. `BOTTOM` when target is below, `TOP` when target is above).
   - Destination pin docks to the **closer vertical edge** (e.g. `TOP` when source is above, `BOTTOM` when source is below).
   - Eliminates ugly diagonal slashes across cards; wires flow cleanly from top to bottom (e.g. High-Pass $\to$ Compressor, AI Denoise $\to$ High-Pass).
2. **Normal Horizontal Flow ($\Delta x \ge 0$)**:
   - Source pin docks on `RIGHT` ($\bigcirc$ circle).
   - Destination pin docks on `LEFT` ($\square$ square).
3. **Reverse Horizontal Swapping ($\Delta x < 0$, $|\Delta y| < 90\text{px}$)**:
   - Pins cleanly swap sides: Output ($\bigcirc$) moves to `LEFT`, Input ($\square$) moves to `RIGHT`.

### 3.3 Co-Edge Pin Separation & Anti-Collision Engine
When multiple pins dock to the **same edge** of a node card (for example, Graphic EQ receiving input from the right and outputting to the right, or ANC Filter housing multiple inputs):
- Pins are deterministically sorted: Input sockets receive top/left slots, output sockets receive bottom/right slots.
- **Slot Distribution Formula**:
  - $1\text{ Pin}$: Centered at $50\%$.
  - $2\text{ Pins}$: Slot 1 at $28\%$, Slot 2 at $72\%$.
    - On an $85\text{px}$ vertical edge: yields a **$37.4\text{px}$ clear vertical separation**.
    - On a $210\text{px}$ horizontal edge: yields a **$92.4\text{px}$ clear horizontal separation**.
  - $3\text{ Pins}$ (e.g. ANC dual-in + out): Slots at $22\%$, $50\%$, $78\%$.
- Prevents sockets from ever stacking on top of one another.

### 3.4 Smooth $C^\infty$ Cable Routing & Physics
- Cables are drawn as single, infinitely differentiable ($C^\infty$) cubic Bezier curves (`M x1 y1 C cp1x cp1y, cp2x cp2y, x2 y2`).
- Exit and entry tangents strictly match the edge normal vectors (`RIGHT`: $+X$, `LEFT`: $-X$, `BOTTOM`: $+Y$, `TOP`: $-Y$).
- **Clamped Forward Tension**: For adjacent nodes ($\Delta x < 40\text{px}$), tension scales down proportionally ($T \le \Delta x \times 0.45$). This guarantees **zero pretzel knots or self-overlapping loops** between closely spaced nodes (e.g. Compressor $\to$ Graphic EQ).
- **Inter-Row Channel Routing**: Multi-row wraps drop through the empty space between rows rather than slicing diagonally through other node cards.
- **Color Coding**:
  - Main Vocal Stream: Solid Electric Indigo (`#5e72e4`) with cyan glow.
  - ANC Ambient Reference: Warm Studio Amber (`#f59e0b`) with animated dashed pattern (`6 3`).

---

## 4. Graphic EQ & Interactive Real-Time Spectrum (RTA)

The Graphic EQ node features a deep, studio-grade visual editing surface:

```
┌─────────────────────────────────────────────────────────────┐
│  Graphic EQ [ 10-BAND ▼ ]  Interpolation: [ Cubic Bezier ▼ ] │
├─────────────────────────────────────────────────────────────┤
│  +18 dB │               ╭──╮                                │
│         │        ╭──────╯  ╰───────╮                        │  ◄ Filter Curve
│    0 dB ├────────●─────────────────●───────────────●────────┤
│         │   [█]     [█]       [█]     [█]     [█]    [█]    │  ◄ Interactive RTA Bars
│  -18 dB │   31Hz   125Hz     500Hz    2kHz    8kHz   16kHz  │
├─────────────────────────────────────────────────────────────┤
│  [🔒 Lock H] [🔒 Lock V]    Custom Bands: [ 10 ]  (Text)     │
└─────────────────────────────────────────────────────────────┘
```

### 4.1 Flexible Band Configurations
- **Predefined Presets**: Quick-select buttons for **7 Bands**, **10 Bands** (ISO standard 1-octave), and **15 Bands** (2/3-octave).
- **Custom Band Count**: A clean numeric text input field without cluttering up/down spinner arrows. Users type any integer from $3$ to $32$; bands are initially generated via an ideal logarithmic distribution.
- **Custom Frequency Spacing (Advanced Mode)**: Users can customize the exact frequency of every individual band either numerically or by dragging nodes horizontally.

### 4.2 Interactive 2D Band Manipulation & Axis Locks
- **Gain Dragging (Vertical)**: Dragging a band node up or down adjusts peaking gain between $-18.0\text{ dB}$ and $+18.0\text{ dB}$ in $0.1\text{ dB}$ increments.
- **Frequency Dragging (Horizontal)**: In Advanced mode, dragging horizontally repositions the band's center frequency across the logarithmic spectrum.
- **Neighbor Collision Boundaries**: A band node cannot be dragged past its adjacent left or right neighbor, preventing phase-inversion artifacts and frequency overlap.
- **Horizontal & Vertical Lock Toggles**: Independent lock switches (`[🔒 Lock H]`, `[🔒 Lock V]`). Once a user precisely positions a band's frequency, turning on Horizontal Lock guarantees they cannot accidentally nudge the frequency while tuning gain.

### 4.3 Selectable Curve Interpolation Algorithms
In Advanced mode, users choose how the composite frequency response curve is interpolated between band nodes:
1. **Cubic Bezier**: Smooth, organic analog filter curve with natural gentle rounding.
2. **B-Spline**: High-order curve continuity with minimal overshoot, ideal for wide broadcast vocal curves.
3. **Polyline**: Direct linear piecewise interpolation for raw, unrounded filter inspection.
4. **Catmull-Rom**: Precise spline passing exactly through every control point without slope drift.

### 4.4 Live Filter-Interactive RTA Background Spectrum
- **Subtle Visual Palette**: The background spectrum analyzer uses a subdued, semi-transparent gradient (`rgba(56, 189, 248, 0.18)` to `rgba(94, 114, 228, 0.28)`) ensuring the EQ faders and curve remain the focal point.
- **Live Filter Interaction**: The RTA bars render audio **post-EQ filtering**, allowing users to visually see their vocal energy rise and fall in direct response to their EQ boosts and cuts in real time.

---

## 5. Compressor & Limiter Uniform Vocal Leveling

To eliminate volume jumps between soft whispers and loud gaming screams, the dynamics section is structured around **Uniform Vocal Leveling**:

```
┌─────────────────────────────────────────────────────────────┐
│  Vocal Leveler (Compressor + Limiter)        [ UNIFORM ]    │
├─────────────────────────────────────────────────────────────┤
│  Target Output Loudness:  -14.0 LUFS   [──────────●───────] │
│                                                             │
│  Boost Whispers (Upward):   +6.0 dB    [───────●──────────] │
│  Limit Yells (Downward):    -2.0 dBFS  [─────────────●────] │
│                                                             │
│  Live Gain Reduction:  -4.5 dB  [████████░░░░░░░░]          │
│  Live Makeup Boost:    +3.2 dB  [██████░░░░░░░░░░]          │
└─────────────────────────────────────────────────────────────┘
```

### 5.1 Simple View: "Boost Whispers & Limit Yells"
- **"Boost Whispers" (Upward Expansion & Low-Level Makeup)**: Automatically brings quiet speech, murmurs, and distance drop-off up to audible conversational levels without raising the noise floor.
- **"Limit Yells" (Fast Soft-Knee Clamping & Brickwall Ceiling)**: Catches high-energy screams, laugh bursts, and desk thumps with sub-millisecond attack, clamping them transparently before clipping occurs.
- **Target Output Volume Control**: Single master loudness fader maintaining uniform output loudness into Discord and OBS regardless of vocal intensity.
- **Curated Presets (as-built)**: six compressor presets — `🎙️ Uniform Vocal · Boost Whispers & Cap Yells`, `🌙 Boost Whispers · Late Night & Quiet Speech`, `🛡️ Limit Yells · Rage Screams & Laugh Tamer`, `⚖️ Balanced Streamer · Natural Speaking Dynamics`, `📻 Pro Broadcast Radio · Tight FM Presence`, `🍃 Gentle Natural Voice · Minimal Leveling` — and four limiter presets — `🎮 Gamer Scream Shield (-1.0 dBFS)`, `🎧 Headphone / IEM Ear Guard (-2.5 dBFS)`, `📻 Uniform Broadcast Master (-0.5 dBFS)`, `⚡ Maximum Digital Loudness (0.0 dBFS)`.
- **Preset source of truth**: the dropdown is filled from the client-side `nodePresets` map in `mockup.js` and the chosen id is persisted per node as `active_preset`; no REST route exposes the backend `CompressorPresetCatalog` / `LimiterPresetCatalog` yet. The two catalogs currently diverge — the canvas lists `4` of the backend's `5` limiter presets (`opus_discord_safe` is missing) and its limiter ceilings (`-2.5` headphone, `-0.5` broadcast, `0.0` loud-max) differ from the research-calibrated backend values (`-3.0`, `-1.0`, `-0.3 dBTP`), as do several compressor preset values (e.g. `balanced`: GUI `attack 14 ms` / `makeup +4.0 dB` / `whisperBoost +5.0 dB` / `yellTame 50 %` vs. backend `12 ms` / `+2.5 dB` / `+4.5 dB` / `45 %`).

> **As-Built Note (M12 Task 12-002B)**: the combined "Vocal Leveler" card and its `-14.0 LUFS` target fader above are still the conceptual sketch. The canvas ships **two separate node cards** (`#node-comp`, `#node-limiter`), `targetVol` is a **dB offset** (`-12 … +6 dB`) around the compressor's `-18 dBFS` nominal speech anchor rather than an absolute LUFS target, and the compressor's `momentary_lufs` telemetry is emitted by the backend but **not yet rendered** by the mockup.

### 5.2 Compressor Popup (`#node-comp`, `case 'comp'` in `mockup.js`)
- **Basic Mode — "Dynamic Vocal Normalizer" card** (animated by `startCompAnimation()`): a three-zone lane (`Whispers` / `Target Window` / `Yells / Screams`) whose live bar tracks `node_metrics.comp.custom_metrics.output_dbfs` (falling back to the pipeline `output_rms_dbfs`), a `#norm-status-pill` reading `● Compressing` when `gain_reduction_db < -0.3 dB` and `● Live Signal` otherwise, and three telemetry pills — **Whisper Lift** ← `whisper_boost_db`, **Scream Tamed** ← `gain_reduction_db`, **Target Vocal Level** ← `targetVol`.
- **Basic Mode macros**: `🌙 Boost Whispers` (`whisperBoost`, `0–12 dB` in `0.5` steps; label tags `Gentle` < `4` ≤ `Moderate` < `8` ≤ `Heavy`), `🛡️ Limit Yells & Screams` (`yellTame`, `10–100 %` in `5` steps; `Balanced` < `45` ≤ `Heavy` < `75` ≤ `Iron Clamp`), and `🔊 Target Output Volume` (`targetVol`, `-12 … +6 dB` in `0.5` steps with `Soft (-6)` / `Discord-Stream (0)` / `YouTube Loud (+3)` / `Max Broadcast (+6)` chips).
- **GUI-side macro echo**: each macro drag also recomputes `thresh` / `ratio` / `attack` / `makeup` locally via `applyCompSimpleMacros()` and clears the preset dropdown selection. In Basic Mode the backend re-derives those four values from the macros every block (`CompressorMacroMapper.resolve_basic`), so the echoed numbers are informational until the node is switched to Advanced Mode.
- **Advanced Mode grid**: `Threshold` (`-60 … 0 dB`), `Ratio` (`1 … 20:1`), `Soft Knee Width` (`0 … 20 dB`), `Attack Time` (`1 … 100 ms`), `Release Time` (`20 … 1000 ms`), `Makeup Gain` (`0 … 24 dB`), `Lookahead Buffer` (`0 … 5 ms`). `detectMode`, `rmsWindowMs`, `sidechainHpfHz` and `autoRelease` are backend/preset parameters with **no GUI control yet**.

### 5.3 Limiter Popup (`#node-limiter`, `case 'limiter'` in `mockup.js`)
- **Basic Mode — "Brickwall Peak & Scream Guard" card** (animated by `startLimiterAnimation()`): a live peak bar over a `-6 … 0 dBFS` lane with a `#scream-ceiling-marker` positioned from the current `ceiling` value, plus `#scream-blocked-badge` which flips from `● Ceiling Protected` to `🛡️ Scream Blocked (-X.X dB)` when `node_metrics.limiter.custom_metrics.is_limiting` is set or the live `output_peak_dbfs` comes within `0.1 dB` of the ceiling. Telemetry pills: **Scream Ceiling** (`#telem-lim-ceil`), **Lookahead** (`x.x ms (Zero Clip)`), **Ear Protection**.
- **Basic Mode controls**: `🛑 Maximum Scream Ceiling` slider (`-6 … 0 dBFS`, `0.1` step) with four chips — `Headphones (-2.5)`, `Discord (-1.0)`, `Broadcast (-0.5)`, `Max (0.0)` — and the `⚡ Yell Clamp Reaction & Recovery` segmented toggle (`⚡ Fast (Gaming / Screams)` = `35 ms` release, `🎙️ Smooth (Radio / Podcast)` = `75 ms`).
- **Advanced Mode grid**: `Ceiling` (`-12 … 0 dBFS`), `Release Time` (`10 … 500 ms`, `5` step), `Lookahead Buffer` (`0.5 … 3 ms` slider, although the backend accepts `0.5 … 5.0 ms`), and the `True-Peak 4× ISP Guard` segmented toggle (`True-Peak On` / `Off`, wired through `applyPopupToggle('truePeak', …, 'adv')`). `holdMs` and `autoRelease` are backend/preset parameters with **no GUI control yet**.
- **Reaction mode is a preset**: switching `fast` ↔ `smooth` re-applies that mode's `release` / `lookahead` / `holdMs` triple on the backend, and a full-state save that merely echoes the current timing values no longer blocks the switch (`PeakLimiterNode._is_timing_echo`).

### 5.4 Offline Preview Fallback
When `window.phase2Bridge` is absent or offline, both dynamics cards fall back to a deterministic `requestAnimationFrame` demo curve (synthetic whisper-lift / yell-clamp and scream-spike shapes) so the mockup still reads as a live UI when opened as a plain HTML file.

### 5.5 Pending: DSP Health Display (M12 Task 12-002B **Part B**)
`GET /api/state` already returns `dsp_errors = {count, last_error}` and `dsp_health = {degraded, consecutive_errors, bypassed_nodes, failing_nodes, faulted_nodes}` (a node's circuit breaker auto-bypasses it after `8` consecutive failed blocks, and the limiter fails safe to a hard clamp instead of passing peaks through). **The mockup does not render either key yet** — there is no degraded-audio banner, no auto-bypassed-node badge on the canvas cards, and no error surface; that work is Part B. Today a hydration failure (`PUT /api/settings`, `POST /api/settings/reset` answering HTTP `500` with `hydration.nodes_applied = false` plus `warnings`) is surfaced only as the generic `Settings sync error: …` / `Reset error: …` toast, and `hydration.warnings` is not displayed.


---

## 6. Hardware Tier Environment Simulator & Adaptive AI Denoise Hints

Located in the top preview ribbon, the **Hardware Tier Selector** allows users and developers to test and optimize performance profiles:

| Tier Preset | Simulated Specs | Recommended AI Engine | Rationale & UI Hint |
| :--- | :--- | :--- | :--- |
| **`⚡ Budget PC`** | 2–4 Cores, Integrated GPU, Low TDP | **RNNoise** ($<0.5\%$ CPU) | Skews hints toward maximum FPS and zero input lag. Warns against heavy neural models. |
| **`⚖️ Mid-Tier PC`** | 6 Cores, Mid-Range Discrete GPU | **RNNoise** or **DeepFilterNet** | Balanced recommendation based on whether gaming or broadcasting is primary. |
| **`🚀 High-Tier Rig`** | 8+ Cores, RTX GPU, Dedicated AI cores | **DeepFilterNet** (48kHz Full-Band) | Skews hints toward studio audio fidelity and $40+\text{ dB}$ suppression. |

---

## 7. Active Noise Cancellation (ANC) Dual-Mic Architecture

The workstation supports dual-microphone acoustic cancellation for high-noise environments:

```
 [Main Vocal Mic] ────────► [Input 1 (pin-in-main)] ──┐
                                                      ▼
                                              ┌───────────────┐
                                              │  ANC Filter   │ ──► [Clean Vocal Out]
                                              └───────────────┘
 [ANC Ambient Room Mic] ──► [Input 2 (pin-in-anc)] ───┘
```

- **`ANC Mic Input` (Aux Source)**: Captures room noise (fans, mechanical keyboards, street noise) directed away from the speaker.
- **`ANC Filter` (2-Input, 1-Output DSP Node)**:
  - Input 1 (`pin-in-main`): Main vocal audio stream.
  - Input 2 (`pin-in-anc`): Room noise reference stream.
  - Output (`pin-out`): Real-time acoustic phase subtraction clean vocal stream.
- **Dependency Guard**: `ANC Filter` cannot be added to the canvas unless `ANC Mic Input` is active.
- **Visual Cable Identity**: The ANC reference cable is rendered in glowing Studio Amber (`#f59e0b`) with animated dashed line styling.

---

## 8. Dynamic Node Catalog & Canvas Toolbar

A circular floating `+` button in the bottom-left canvas corner opens a glassmorphic drop-up catalog:
- **Audio Processing Nodes**: Categorized list of all available filters with active badges and one-click add/remove toggles.
- **Canvas & Graph Tools**:
  - **`📐 Auto-Arrange`**: Automatically aligns nodes into clean, logical signal tiers with standardized spacing.
  - **`🔄 Reset Wires`**: Restores optimal default DAG patch cables with zero spaghetti crossing.

---

## 9. Live Audition Monitoring, Optional Speaker AEC (`#node-aec`) & `--test-env` Controls

Implemented across M08–M09 to turn the interactive mockup into a live hardware debugging and auditioning cockpit:

- **Per-Node Headphones Monitor Selection (`#mon-btn-*`) & Modal Soloing**:
  - Every node card header carries a clickable headphones toggle (`#mon-btn-input`, `#mon-btn-aec`, `#mon-btn-output`, etc.) that selects or deselects that node inside the ordered general monitor chain (`selectedMonitorIds`) as if unselected filters were skipped.
  - Opening any node modal automatically solos that node downstream of `Mic Input` (`input -> ... -> node`) and offers an inline **`⏺ Rec Solo A/B`** + **`📊 Review ↗`** workflow (`/review.html`) without closing the modal.
- **Continuous 48 kHz `AudioWorklet` Monitor (`BrowserAudioMonitorPlayer`)**:
  - Live browser monitoring uses a 48 kHz `AudioContext` backed by an inline Blob `AudioWorklet` (`MonitorRingProcessor`, 16,384-sample circular buffer with prime/drift thresholds and fractional-phase linear interpolation for 96 kHz OS devices, plus `AudioBufferSourceNode` fallback).
- **Immediate Live Parameter Preview & Segmented Toggle Sync**:
  - Slider drags emit non-persisting `"preview": true` updates via `PUT /api/nodes/<id>`, while segmented toggle buttons call `applyPopupToggle()` for instant acoustic feedback; clicking **Cancel** restores the prior backend snapshot cleanly.
- **Optional Echo Cancellation Card (`#node-aec` & `#mon-btn-aec`)**:
  - Starts hidden in `+ Add Filter` (keeping default baseline canvases uncluttered as `Mic Input -> Virtual Cable`) and unlocks even under `--test-env`. Adding it auto-splices `src -> aec -> dst`; removing it cleanly re-bridges `src -> dst`.
  - **Basic Mode**: Primary *"Cancel Speakers Feedback Loop"* toggle, Speaker Loopback Reference Device picker (`GET /api/devices` `playback_outputs`), *"AEC Cancellation Strength"* (`0–100%`), and toggleable *"Room Echo / Dereverb"* (`dereverbStrength`).
  - **Advanced Mode**: Full parameter grid (`tailMs`, `delayMode` Auto/Manual, `manualDelayMs`, `stepSize`, `dtdSensitivity`, `resDepthDb`, `gainFloorDb`, `divergenceGuard`, `roomRt60Ms`, `earlyReflectMs`).
  - **Diagnostics, Feedback Safety & Built-In Test Burst**: Live telemetry card (Loopback dBFS + `LOOP ACTIVE` LED, Auto Delay + `LOCKED`, `ERLE dB`, `Double-Talk` protection pill, Room Dereverb dB), amber browser-monitor self-loopback warning banner (`.aec-loop-warning`), and **`AecEchoTestBurstPlayer`** button (`2.5 s` alignment chirp + modulated speech-band speaker burst that temporarily pauses browser headphone monitoring to avoid howl).

---

## 10. GUI to Backend Contract

The web mockup (`design/mockup/`) is a live GUI served by the embedded HTTP server and talks to the backend only through the REST/SSE paths below. The DSP library refactor (`src/dsp_core`, `src/dsp_math`, `src/dsp_output_controls`, `src/dsp_nodes`, `src/dsp_graph`) did **not** change any path, payload key or node id, so no GUI code change was required.

| GUI feature | Endpoint(s) |
| :--- | :--- |
| Health, full state, global settings, layout | `/api/health`, `/api/state`, `/api/global`, `/api/layout` |
| Devices and monitor/loopback control | `/api/devices`, `/api/monitor`, `/api/audio/loopback`, `/api/audio/monitor/stream` |
| Node parameters and mode | `/api/nodes/<node_id>` |
| Noise gate room calibration (any node implementing `ICalibratable`) | `/api/nodes/gate/calibrate` |
| Cabling and audition | `/api/graph/edges`, `/api/audition` |
| Meters and telemetry | `/api/telemetry/snapshot` |
| Dual-track A/B recording and review page | `/api/recordings`, `/api/recordings/start`, `/api/recordings/stop`, `/api/recordings/<id>` |
| Persistence | `/api/settings`, `/api/settings/reset` |

Node ids used on the canvas (`input`, `aec`, `gate`, `denoise`, `hpf`, `comp`, `eq`, `limiter`, `output`, `anc_input`, `anc_filter`) come from `NodeIds` in `src/dsp_core`; DOM ids such as `node-anc-input` are normalised by `NodeIdNormalizer` (`src/api/graph_edge_parser.py`). Node availability, order and the implemented/stub flag come from the backend node registry.

**Health & fault-containment keys (served, not yet rendered)**: `GET /api/state` also carries `dsp_errors = {count, last_error}` and `dsp_health = {degraded, consecutive_errors, bypassed_nodes, failing_nodes, faulted_nodes}`. `Phase2WorkstationBridge.loadInitialState()` consumes only `engine_config`, `environment`, `settings`, `settings_status`, `audition` and `is_recording` from that payload and ignores both health keys — see §5.5 (**Part B pending**).

**Write path, latency & failure semantics**: no mutating call is applied on the HTTP thread. `PUT /api/nodes/<id>` (including non-persisting `"preview": true` slider drags), `POST /api/graph/edges`, `POST /api/audition`, `POST /api/nodes/gate/calibrate` and the node/global propagation of `PUT /api/global` are queued to the DSP worker through `INodeCommandExecutor` and applied between audio blocks, so a response returns only after the live pipeline accepted the change (submitter bound `0.25 s` by default, `2.0 s` per step while settings hydrate). A stopped engine runs the same commands inline, so GUI behaviour is identical before `Start`. A rejected parameter batch rolls the node back by value and answers HTTP `400`; an executor timeout answers HTTP `500`. `PUT /api/settings` and `POST /api/settings/reset` persist the document *first* and then hydrate, so an HTTP `500` there means "document saved, runtime not applied" (`hydration.nodes_applied = false` plus `hydration.warnings`) and the client should retry rather than discard its state.

**Implemented-only environment (Settings Schema V4)**: `environment.implemented_only`, `environment.implemented_nodes` and `environment.locked_nodes` from `GET /api/state` drive the canvas locks (`applyEnvironmentState()` / `isNodeLocked()`). Under `--test-env` / `--implemented-only` the default chain is now `input -> aec -> gate -> comp -> limiter -> output` — `comp` and `limiter` joined it in **Schema V4** when M12 landed, so the dynamics popups of §5.2–§5.3 are reachable in the test environment; older V3 documents are migrated onto that chain only when their saved graph still matches the untouched V3 test-env topology.

**Guard**: `tests/test_api/test_gui_contract.py` scans `mockup.js`, `review.js` and the HTML files for `/api/...` paths and fails if any is not served by the backend routes. After editing `mockup.js`, also run `node --check design/mockup/mockup.js`.

---

## 11. Mapping from Web Mockup GUI + Python HTTP API to Production Rust (`egui`)

| Mockup Element | Python POC (Web Mockup + HTTP API) | Rust Production (`egui` / `egui_node_graph`) |
| :--- | :--- | :--- |
| **Canvas** | `design/mockup/index.html` + `mockup.js` 2D DOM/SVG node canvas | `egui_node_graph::NodeGraphViewer` |
| **Node Cards** | `.audio-node` cards (including optional `#node-aec` + `#mon-btn-*`) synced via `PUT /api/nodes/<id>` | `egui_node_graph::NodeSpec` & custom frame painter |
| **Pin Sockets** | `.pin-in` (Square) / `.pin-out` (Circle) synced via `POST /api/graph/edges` | `egui_node_graph::InputParam` / `OutputParam` with custom shape renderers (`Rect` vs `Circle`) |
| **Wires & Cables** | `#wires-svg` cubic Bezier `<path>` with dynamic tangents | `egui::Painter::cubic_bezier()` with dynamic tangents |
| **EQ & RTA Plot** | HTML5 `<canvas>` (`#eq-interactive-canvas`) fed by `GET /api/telemetry/stream` | `egui_plot::Plot` with real-time vertex buffers |
| **Live Monitor Playback** | `BrowserAudioMonitorPlayer` (`48 kHz` `MonitorRingProcessor` `AudioWorklet`) | Native `cpal` monitor output stream fed from `AuditionShadowPool` SPSC ring |
| **Sliders & Knobs** | HTML range inputs & interactive canvas drag handles | `egui::Slider` with custom DAW styling |
| **Glassmorphism** | CSS `backdrop-filter: blur(12px)` & dark DAW palette | `egui::Color32::from_rgba_premultiplied()` with background blur passes |
