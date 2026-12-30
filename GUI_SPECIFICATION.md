# Simply Voice GUI Specification & Interaction Guide

This document defines the comprehensive user interface architecture, visual grammar, interactive design choices, and user experience paradigms for **Simply Voice**, establishing the reference specification for the **HTTP API-backed Vue 3 workstation GUI** (`frontend/webapp/`) in the Python Proof of Concept.

---

## 1. Design Philosophy & Visual Language

Simply Voice adheres to a modern, dark, distraction-free Digital Audio Workstation (DAW) visual language inspired by Ableton Live, FL Studio Patcher, Blender Geometry Nodes, and DaVinci Resolve:

- **Colours**: a dark violet background with pastel accents. Every colour, font and corner radius is a variable in `frontend/webapp/src/styles/tokens.styl`; other style files use only these. Text on a pastel fill is dark (`--text-on-tile`).
- **Text sizes**: texts have one of six sizes, `--size-tiny` (9 px) to `--size-title` (16 px); the headline and the large figures on Stats have three of their own. Text to read or type is at least `--size-base` (11 px); smaller are only symbols and, in a small window, the longest badge and value of a node card. A style file never writes a size in pixels.
- **Font**: Roboto Mono everywhere, also on buttons and in lists. It ships with the app, so it works offline. In a small window the letters stand closer together, because each is equally wide. The game warning window is drawn by Windows and uses Segoe UI.
- **Shapes**: single-line controls are pills (`--radius-pill`), setting cards and dialogs have large round corners.
- **Dialogs**: title and a small close button on top, then Basic and Advanced as two tabs over the full width, the settings, and Cancel and OK at the bottom. A setting card shows its name on top and its value at the bottom right.
- **Responsive Dynamic Scaling**: The layout natively scales from a compact minimum of $720 \times 480$ through standard $1280 \times 720$ up to $1600 \times 900+$ without clipping or control deformation.

### Main views

Four tabs below the title bar: **Graph view**, **Stats**, **Settings** and **Compare**. The address keeps the open one (`#graph`, `#stats`, `#settings`, `#compare`), so reload and the back button work.

- **Status bar** (every view): peak level of the monitored sound (`Output`), how long the filters need for one block of audio (`Filter time`), how much later the voice arrives than it was spoken (`Total delay`, see below), DSP health, and what the monitor plays. Clicking the last one returns to Master Output; clicking **Total delay** opens the list of the delays, clicking the DSP health what the app reports.
- **Graph view**: round buttons add a node (bottom left), monitor and record (bottom right). A label appears above a button (in a small window beside it) only when it has something to say, for example the recording time. Stopping a recording shows `✓ Saved <what was monitored> (<seconds>s)` with a link to Compare; a take that is not complete adds why (`notice`: 5 minutes reached, microphone lost, changed or refreshed, sample rate changed, disk too slow or not writable). A recording cannot go on across a break of the microphone: the app ends and saves it there, and the page shows the same message by itself. A recording that reached 5 minutes, or that the disk takes no more sound of, ends by itself in the same way. When the disk stalls as a recording ends, the page says that it is saved later (`recorder_status` is `FINALIZING`) and offers it once it is; until then a new recording is refused. Compare shows the reason above the settings of the recording.
- **Total delay** is `voice_delay_ms` of `GET /api/state`, made by `VoiceDelayReporter` as the sum of one row per node (`NodeDelayEstimate`: the node's own delay, waiting for a block, computing; the devices count in the first and last row; the rows themselves are `node_delays` of the same answer): the microphone stream's own delay (at least one block), the time the filters the sound runs through hold the voice back (a card that is not wired in or was switched off after a fault does not count; the Speech Gate keeps its look-ahead even then), the computing time, and, while a virtual input is streaming, the sound waiting for it plus the delay of that device. The drivers report the device delays, so the real one can differ a little. No complete path to the virtual output shows a dash; while no sound runs, the page shows the sum of the estimates with "about", or a dash without them. The first-start question gives the same number for OBS. The page reads it every 5 s, so the number follows a change after up to 5 seconds; it shows a dash while the app does not answer or cannot calculate it.
- **Where the delay comes from** (`RaNodeDelayList.vue`): opened by a click on **Total delay**, closed by ✕ or Escape. It lists `node_delays` of `GET /api/state`, the longest first, and the total. Every filter dialog shows its own number at the bottom left as **Estimated filter delay** (`RaNodeDelayLine.vue`), in Advanced also its parts: own, waiting and computing. While no sound runs the numbers are estimates with "about", in the status bar too. Without `node_delays` the status bar entry is no button and the line is missing.
- **Stats**: six tiles made from the live telemetry in `workstation/statsView.ts`. Every name with a dotted line explains itself when the mouse rests on it. A value nobody measured is a dash: the node is off or removed, no stream runs, the server is offline or no telemetry has arrived for two seconds. **Dropouts** in the Stream tile is the number at **Stream Into Virtual Input**, and **Lost at microphone** counts sound lost before the filters got it (`microphone_losses` of `GET /api/state`), also while no stream runs. Below 670 px of height the tiles have the tight spacing of the small window, so that all rows stay inside their tile.
- **Settings**: one page. Changes wait for **OK**; opening another view keeps the fields you changed (the others show the values in use), **Cancel** and Escape discard them. A level of detail that was not changed leaves every node on its own Basic or Advanced; a changed one goes to all of them. Escape never discards a node dialog that waits behind another view. Below 1100 x 800 the sections become tabs, so nothing scrolls. **Your PC** (section 6) is the last tab there; in a larger window a button beside the detail level shows it in place of the sections.
- **Compare** (`RaComparePage.vue`): the saved takes on the left; play, A/B switch, both waveforms, measurements and the settings of the recording on the right. `#compare?id=<recording>` opens one take. `review.html?id=…`, the former page, forwards there. Below 1200 px width the measurements take three columns and the track heads show only the letter and the download sign.
  - Space, A, B, T and L work only while Compare is open and no dialog is over it, also after the volume slider was used; not in a field of text or a list. Space presses a button that was reached with Tab, and a held key acts once. Leaving it stops the playback and frees the sound device.
  - A recording whose sound cannot be loaded says so in place of its waveform, and one that was not deleted gives the reason above the list.
  - With the focus on a waveform the arrow keys move by one second, Home and End to the ends.
  - The live monitor in the browser pauses while a take plays, then continues. A monitor played by the server keeps playing.
  - **Compare ↗** in a node dialog opens Compare. The dialog waits with its unsaved changes until you return to the graph. An import, Reset Defaults, or a ready-made setup replaces the values of all nodes, so it closes the dialog without saving; what is heard is then what the replaced settings say, and after an import your own selection from before the dialog. A new detail level or microphone saved in Settings is taken into the dialog.
  - In a small window or below 790 px of height the right side has the tabs **Sound** and **Details**. Only the list of takes scrolls.
- **Test environment bar**: above the window and only with `--test-env`. It holds the window sizes and the preset, mode and environment labels.

---

## 2. Visual Node Graph Canvas & Node Card Anatomy

The processing pipeline is rendered as an interactive 2D node editor on a canvas that fills the graph area and is at least 1146 x 600 px, so a smaller area scrolls it. It does not zoom, and the cards stay inside it:

```
┌─────────────────────────────────────────────────────────────┐
│ (🎧) Noise Gate                                   [ CLOSED ]│  ◄ Header in the category colour: monitor button, name, badge
├─────────────────────────────────────────────────────────────┤
│  Threshold:                                       -40.3 dB  │  ◄ Up to three values
│  Release:                                            90 ms  │
│  ▬▬▬▬▬▬▬▬▬▬▬▬▬                                              │  ◄ Live bar (Mic Input, Virtual Output, Speech Gate)
└─────────────────────────────────────────────────────────────┘
  [■ Input Pin (Square)]                 [● Output Pin (Circle)]
```

Cards are 240 × 150 px. In a window below 960 × 580 px they are drawn at 150 × 92 px and closer together (`workstation/windowLayout.ts`), so the default graph fits 720 × 480 without scrolling. The saved places do not change.

A filled monitor button means the node is heard in the monitor. `LOCKED` or a fault replaces the badge. Every node that is switched off reads `OFF`. The two gates read `ON` or (Speech Gate) `DETECT ONLY`, as in their dialogs, until live values say more. A name is never cut off: beside a long badge it takes two lines, and a long value of a card with a free row does the same. Negative numbers on the cards, Stats, the status bar and the take numbers in Compare are written with the minus sign U+2212 (`workstation/minusSign.ts`).

**Bypass (Task 10-002)**: the card shows the new state at once. The sound of every working node follows with a 20 ms fade; switching on can first wait for the node's delay to fill, rounded up to whole audio blocks (at most 20 ms for the nodes of the default chain, except AI Denoise, which waits for its own delay). Only the placeholder nodes switch immediately.

**Live bar**: Mic Input and Virtual Output show the peak level (`peak_dbfs`, -80 to 0 dBFS, the same as in their dialogs) as a 4 px bar that changes from green to yellow to red. Speech Gate shows a full bar: green when open or bypassed, red when closed, none without telemetry. Built in `nodeCardStats.ts` (`CardView.meter`) and `RaNodeCard.vue`.

### 2.1 Free 2D Node Drag-and-Drop
- Every node card can be freely dragged across the 2D plane with immediate real-time cable repositioning.
- Card coordinates are persisted in `nodePositions[nodeId]` and saved with workstation presets.
- A dragged card stays whole on the canvas: 10 px inside its top and left edge, and not past the right and the lower one.
- Default places are a grid of 4 columns (57, 340, 623, 906) and 3 rows (40, 234, 428), filled in signal order: the first row left to right, the second right to left. Older layouts are moved apart once (settings schema 9).

### 2.2 Interactive Cable Rewiring
- **Drag-to-Connect**: Click and drag from an output pin; a live dashed wire follows the pointer. Hovering over a valid input socket highlights it in green. Releasing mouse connects the nodes.
- **Click-to-Connect**: Click an output pin to enter connect mode; click any target input pin to finalize connection.
- **Click-to-Disconnect**: Every cable features an expanded 20px transparent hitbox. Hovering turns the cable into the warning red and shows the tooltip `Click wire to disconnect`; clicking instantly tears down the link. Pins have tooltips too: `Drag or click to connect`, `Click to disconnect` on a wired input, and their own texts on the ANC pins.
- **Topological DAG Safety**: Feedback loops and recursive connections are blocked dynamically, maintaining strict Directed Acyclic Graph (DAG) integrity.

### 2.3 Right-Click Menu (provisional)

| Right click on | Actions |
|---|---|
| A node | Open settings, Turn off / Turn on, Add to monitor / Remove from monitor, Connect to…, Disconnect, Remove |
| Empty canvas | Add filter, Auto-Arrange, Reset Wires |

- Mic Input and Virtual Output cannot be removed. Locked nodes have no menu. **Disconnect** is missing when a node has no wires.
- **Connect to…** lists the inputs of the other nodes, so that a wire needs no dragging. The menu key and Shift+F10 open the menu of the card that has the focus.
- **Turn off** / **Turn on** is saved like the switch in the dialog and ends the use of a ready-made setup: **Settings** then shows **Custom**. So does every other changed value of a node; new wires and a new detail level do not.
- The menu closes on Escape, Tab, a click elsewhere, scrolling and a change of view. The arrow keys move through it.
- It replaces the × button on the cards. `constants/contextMenu.ts` decides the entries, `workstation/contextMenu.ts` runs them, `RaGraphContextMenu.vue` closes the menu when the graph moves or leaves, and `RaContextMenu.vue` only draws it, so the final design can replace it alone.

### 2.4 Node Settings Dialog and Its Tabs

In every dialog and in the help box Tab goes around inside, and closing it gives the focus back to what opened it (`workstation/dialogFocus.ts`).
In **Basic** the live cards of the inputs and outputs, the gates and the echo canceller say in one sentence what happens (`workstation/liveSentences.ts`), for example `Your voice passes.`; their measurements, the push-to-talk hook address and the stream's buffer and drift show in **Advanced** only.

`RaNodeModal.vue` shows the title, the **Basic** and **Advanced** tabs, the preset, the node's panel, and **Cancel** and **OK**. Every tab row of the app (`RaTabRow.vue`) moves with the arrow keys.
Many panels group their cards in a second row of tabs (`RaSubTabs.vue`; the tabs are listed in `constants/nodeSubTabs.ts`):

| Node | Basic | Advanced |
|---|---|---|
| Mic Input | no tabs (the Signal cards are Advanced only) | Input, Signal |
| Noise Gate | no tabs | Levels, Timing, Detection |
| Echo Cancelling | Echo, Reverb | Echo, Suppression, Reverb |
| Speech Gate | Detection, Timing | Detection, Timing, Output |
| AI Denoise | Processing, Models (Performance while the GPU priority box is shown) | Processing, Models, Performance |
| Compressor | no tabs | Levels, Timing, Detection |
| Peak Limiter | no tabs | Levels, Timing |
| Virtual Output | no tabs | Routing, Levels |
| ANC Mic Input | Source, Alignment | Device, Signal |
| ANC Filter | Cancellation, Alignment | Algorithm, Tuning |

High-Pass and Graphic EQ have no second row.

- Live values are above the tabs. In a window below 960 px wide or 740 px high a node dialog has tight spacing and the live
  values are the last tab, **Live**; the same where the pages would not fit. A node without tabs then gets **Settings** and
  **Live**. No dialog scrolls at 1200 × 800 or 720 × 480. In the tight layout hidden equalizer presets are a list in the preset
  row, a refused preset change is a message there, the reason a preset list did not load is the tooltip of the list,
  and the command for the NPU download is on the **Models** tab of AI Denoise.
- Every setting in a node dialog has a help mark with its own text (`constants/clarifications/`).
- The speech detector's model card is at the top of Detection. In a small window, or while the model is not installed,
  it is the tab **Model**.
- The cards of a closed tab stay in the page, so their live values and element ids keep working. The left and right arrow keys
  switch tabs. A node keeps its open tab until the page is reloaded.

---

## 3. Geometric Pin Sockets & Adaptive Multi-Edge Docking

### 3.1 Geometric Shape Grammar
To make signal flow universally identifiable at a glance without reading text labels:
- **Input Sockets = Square ($\square$)**: $12\text{px} \times 12\text{px}$ square with subtle $2\text{px}$ beveled corners (`.ra-pin--in`, `components/RaNodeCard.vue`). Symbolizes a receiving terminal / sink.
- **Output Sockets = Circle ($\bigcirc$)**: $14\text{px} \times 14\text{px}$ circular jack (`.ra-pin--out`). Symbolizes an emitting source / transmitter.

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
   - Eliminates ugly diagonal slashes across cards; wires flow cleanly from top to bottom (e.g. High-Pass $\to$ Compressor, Speech Gate $\to$ AI Denoise).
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
    - On the $150\text{px}$ high side edge of a card: the two centres are **$66\text{px}$** apart.
    - On the $240\text{px}$ wide top or bottom edge: the two centres are **$105.6\text{px}$** apart.
  - $3\text{ Pins}$ (e.g. ANC dual-in + out): Slots at $22\%$, $50\%$, $78\%$.
- Prevents sockets from ever stacking on top of one another.

### 3.4 Smooth $C^\infty$ Cable Routing & Physics
- Cables are drawn as single, infinitely differentiable ($C^\infty$) cubic Bezier curves (`M x1 y1 C cp1x cp1y, cp2x cp2y, x2 y2`).
- Exit and entry tangents strictly match the edge normal vectors (`RIGHT`: $+X$, `LEFT`: $-X$, `BOTTOM`: $+Y$, `TOP`: $-Y$).
- **Clamped Forward Tension**: For adjacent nodes ($\Delta x < 40\text{px}$), tension scales down proportionally ($T \le \Delta x \times 0.45$). This guarantees **zero pretzel knots or self-overlapping loops** between closely spaced nodes (e.g. Compressor $\to$ Graphic EQ).
- **Inter-Row Channel Routing**: Multi-row wraps drop through the empty space between rows rather than slicing diagonally through other node cards.
- **Color Coding**:
  - Main Vocal Stream: solid line in `--wire-color`.
  - ANC Ambient Reference: `--status-amber` with animated dashed pattern (`6 3`).

---

## 4. Visual Equalizer

Popup of node `eq`; layout as in the mockup. The signal behaviour is in `DSP_SPECIFICATION.md` section 8.

- **Bands:** quick buttons 7 / 10 / 15 and a text field for 3-32 (no spinner arrows).
- **Points:** vertical drag sets gain (-18 to +18 dB, 0.1 dB steps); in Advanced mode horizontal drag sets the
  frequency, never past a neighbour. **Lock frequency** and **Lock gain** freeze an axis and are lit while they do. One fader per point.
- **Curve type (Advanced):** monotone spline (default), Catmull-Rom, B-spline, polyline, circular arcs, tangent
  handles. In the last, each point shows two opposite gray handles that set its slope. A handle ends before the
  neighbouring point and inside the plot; a press takes the closest point or handle.
- **Faders:** the same slider as everywhere else in the app, upright, red when the band is removed.
- **Presets:** a preset is a complete curve of 15 bands; output gain and the locks stay. **Pitch configuration**
  (Low / General / High, or Very deep / Very high) fits some of them to the user's own voice. Any manual change of
  the curve selects "Custom", which can be saved under a name, renamed and deleted. Every preset except Flat can be
  hidden; Advanced mode lists the hidden ones. Reset Defaults keeps own and hidden presets. Rules EP-R1 to EP-R7 and the curves:
  [`m14_002_voice_presets_plan.md`](./docs/plans/m14_002_voice_presets_plan.md).
- **Output gain:** -18 to +18 dB.

| Id | Requirement |
|---|---|
| EQ-U1 | Range ±18 dB. A point at -18 is tagged HP (first), LP (last) or CUT (any other). No tag at +18 |
| EQ-U2 | Band frequencies as in `DSP_SPECIFICATION.md` 8.1 |
| EQ-U3 | While dragging, updates are sent at most every 40 ms and the final position is always sent |
| EQ-U4 | The drawn line and the thinner actual-response line both come from the backend; removed regions are shaded; handles appear only for tangent handles; the spectrum is never simulated |

While the equalizer popup is open, the voice moves behind the curve. Nothing is simulated, and with the popup closed nothing is computed. The popup header has two small buttons. **Spectrum** (on by default) shows or hides the spectrum. **View A/B** (on by default) shows the voice before the equalizer as a thin gray line and after it as a cyan area; off, only the cyan area stays. Both choices are remembered in the browser.

When the curve or the spectrum is missing, one short line inside the plot says why: "Curve needs the running app", "Curve could not be loaded", "Spectrum not available", "No live audio here" (no audio reaches the equalizer: live audio is off, or the equalizer is not in the chain) or "Waiting for voice" (audio arrives, but nothing to show). The last two appear after 2 s without a picture. A missing curve comes first.

| Id | Requirement |
|---|---|
| RTA-U1 | Same dB per pixel as the curve: -51 to -8 dBFS bottom to top, behind grid labels, lines and points; values outside are cut only when drawn. The level after the equalizer is drawn without the output gain, so a point below 0 dB always shows as a drop |
| RTA-U2 | "Spectrum" button in the header; off closes the stream |
| RTA-U3 | "View A/B" button in the header; disabled while Spectrum is off |
| RTA-U4 | Dragging a point stays smooth: own canvas layer, at most 30 pictures a second |

Known limit: every visible page with the popup open holds two live connections, and a browser allows six per address. More than two such pages at once can make the other controls wait.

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
- **Curated Presets (as-built)**: six compressor presets, in backend catalog order — `Balanced Streamer · Natural Speaking Dynamics`, `Uniform Vocal · Boost Whispers & Cap Yells`, `Boost Whispers · Late Night & Quiet Speech`, `Limit Yells · Rage Screams & Laugh Tamer`, `Pro Broadcast Radio · Tight FM Presence`, `Gentle Natural Voice · Minimal Leveling` — and five limiter presets, in the order of `LimiterPresetUiCatalog` — `Gamer Scream Shield (-1.0 dBTP · Fast 35 ms)`, `Opus / Discord Safe (-1.5 dBTP · Encoder Headroom)`, `Headphone / IEM Ear Guard (-3.0 dBTP · Ultra-Safe)`, `Uniform Broadcast Master (-1.0 dBTP · Smooth 75 ms)`, `Maximum Digital Loudness (-0.3 dBTP · True Peak)`.
- **Preset source of truth**: the dropdown is filled from the client-side `NODE_PRESETS` map (`frontend/webapp/src/constants/nodePresets.ts`) and the chosen id is persisted per node as `active_preset`; no REST route serves presets of these nodes — `applyNodePreset()` merges the values into the popup state and previews them through `PUT /api/nodes/<id>`, so applying a preset is a client-side operation. The gate, echo canceller, limiter, input and output presets exist only here (`tests/test_dsp/test_node_preset_parity.py` applies each of them to its node); `NODE_PRESETS.comp` is a **1:1, order-preserving mirror** of the backend `CompressorPresetCatalog`. Compressor and limiter presets are declared as the dedicated `CompressorPresetUiCatalog` and `LimiterPresetUiCatalog` classes: `6` compressor presets × `14` keys (`thresh`, `ratio`, `knee`, `attack`, `release`, `lookahead`, `makeup`, `whisperBoost`, `yellTame`, `targetVol`, `detectMode`, `rmsWindowMs`, `sidechainHpfHz`, `autoRelease`) and `5` limiter presets × `7` keys (`ceiling`, `lookahead`, `holdMs`, `release`, `reactionMode`, `truePeak`, `autoRelease`). The former GUI-only values are gone: `opus_discord_safe` is present, and the limiter ceilings are the research-calibrated `-1.0 / -1.5 / -3.0 / -1.0 / -0.3 dBTP` with releases `35 / 40 / 50 / 75 / 40 ms`, look-aheads `1.5 / 1.5 / 2.0 / 3.0 / 1.0 ms` and holds `0.5 / 0.75 / 1.0 / 1.0 / 0.5 ms`.
- **Default-state source of truth**: `nodeStates.comp` and `nodeStates.limiter` are built from the mirrored `CompressorUiConstants` / `LimiterUiConstants` and carry every `DefaultSettingsFactory.DEFAULT_NODE_PARAMS` key with the identical value (plus the GUI-only `mode` and `bypassed` keys): `thresh -20.0`, `ratio 3.5`, `knee 6.0`, `attack 12.0`, `release 100.0`, `lookahead 0.0`, `makeup 2.5`, `whisperBoost 4.5`, `yellTame 45.0`, `targetVol 0.0`, `detectMode RMS`, `rmsWindowMs 10.0`, `sidechainHpfHz 100.0`, `autoRelease true`; `ceiling -1.0`, `release 35.0`, `lookahead 1.5`, `holdMs 0.5`, `reactionMode fast`, `truePeak true`, `autoRelease true`. So a cold canvas now starts from the same numbers the backend reports; `buildCardView()` (`workstation/nodeCardStats.ts`) draws the card rows from these states.
- **Card rows of the dynamics nodes**: the canvas cards read no telemetry for these rows. `#ra-stat-comp-thresh` / `#ra-stat-comp-makeup` / `#ra-stat-comp-badge` render `thresh` / `makeup` / `ratio:1` as the node runs them: the stored values in Advanced, and in Basic the ones `CompressorMacroUiMapper.running()` works out of the macros (§5.2), because the node ignores the stored values there. `#ra-stat-lim-ceil` / `#ra-stat-lim-badge` / `#ra-stat-lim-rel` render the stored `ceiling` (twice, the badge without its `FS` suffix) / `release`. In the Basic compressor card the **Scream Tamed** pill is initially rendered as `-(yellTame × 0.12) dB` and the **Target Vocal Level** pill as the raw `targetVol` offset; both are GUI heuristics that telemetry overwrites once `/api/telemetry/snapshot` supplies real `gain_reduction_db` / `whisper_boost_db`.

> **As-Built Note (M12 Task 12-002B)**: the combined "Vocal Leveler" card and its `-14.0 LUFS` target fader above are still the conceptual sketch. The canvas ships **two separate node cards** (`#ra-node-comp`, `#ra-node-limiter`), and `targetVol` is a **dB offset** (`-12 … +12 dB`) around the compressor's `-18 dBFS` nominal speech anchor rather than an absolute LUFS target. The compressor's `momentary_lufs` telemetry **is now rendered** — as a `Loudness Now` pill in the Basic grid and as a pill in the Advanced live-telemetry card (§5.2).

### 5.2 Compressor Popup (`#ra-node-comp`, `frontend/webapp/src/components/panels/RaPanelComp.vue`)
- **Basic Mode — "Even Out My Volume" card** (`RaCompNormalizerCard.vue`): a three-zone lane (`Whispers` / `Target Window` / `Yells / Screams`) whose live bar tracks `node_metrics.comp.custom_metrics.output_dbfs` (falling back to the pipeline `output_rms_dbfs`), a `#ra-norm-status-pill` reading `● No reading` while the compressor reports nothing, `● Compressing` when `gain_reduction_db < -0.3 dB` / `● Live Signal` otherwise, and four telemetry pills — **Whisper Lift** ← `whisper_boost_db`, **Scream Tamed** ← `gain_reduction_db`, both `-- dB` without a measurement, **Target Vocal Level** ← `targetVol`, **Loudness Now** (`#ra-telem-comp-lufs`) ← `momentary_lufs`. The LUFS pill renders `Silence` at or below the GUI display gate `CompressorUiConstants.LUFS_SILENCE_GATE = -70.0` and `-- LUFS` before the first snapshot (the backend `KWeightingLoudnessMeter` itself floors at `DspBaseConstants.SILENCE_DBFS = -120.0`).
- **Basic Mode macros**: `Boost Whispers` (`whisperBoost`, `0–12 dB` in `0.5` steps; label tags `Off` at `0`, `Gentle` < `4` ≤ `Moderate` < `8` ≤ `Heavy`), `Limit Yells (Ear Saver)` (`yellTame`, `0–100 %` in `5` steps; `Balanced` < `45` ≤ `Heavy` < `75` ≤ `Iron Clamp`, with the readout echoing the resolved ratio as `x.x:1`; the marks under both sliders use the same words, and like the marks of the gates each stands at the place of its value), and `Target Output Volume` (`targetVol`, `-12 … +12 dB` in `0.5` steps with `Soft (-6 dB)` / `Discord / Stream (0 dB)` / `YouTube Loud (+3 dB)` / `Max Broadcast (+6 dB)` chips).
- **GUI-side macro echo**: each macro drag recomputes `thresh` / `ratio` / `attack` / `makeup` through `applyCompSimpleMacros()` → `CompressorMacroUiMapper.resolveBasic()`, an exact port of the backend `CompressorMacroMapper.s_ResolveBasic()` driven by the mirrored `CompressorConstants.BASIC_*` values: `thresh = -16 - 0.06 · yellTame`, `ratio = 2 + 2·ytₙ + 4·ytₙ²` (quadratic, `ytₙ = yellTame/100`), `attack = 22 - 18·ytₙ`, and `makeup = clamp(0.75·GR_nom + 1.5 + targetVol, -12, 18)` where `GR_nom` is the `SoftKneeCurve.s_ReductionDb()` port (`CompressorMacroUiMapper.nominalGrDb()`) evaluated at the `-18 dBFS` nominal speech anchor. `whisperBoost` drives only the upward engine and never the downward threshold, matching the backend; all four echoes are rounded to one decimal. A macro that a saved state lacks has its default value (`settingsOf()`). In Basic Mode the backend re-derives those four values from the macros every block, so the echoed numbers stay informational until the node is switched to Advanced Mode; each drag clears the preset dropdown selection (`clearPresetSelection()`).
- **Advanced Mode grid**: `Threshold` (`-60 … 0 dB`, `0.1` step), `Ratio` (`1 … 20:1`, `0.1`), `Soft Knee Width` (`0 … 20 dB`, `0.5`), `Attack Time` (`0.5 … 100 ms`, `0.5`), `Release Time` (`10 … 1000 ms`, `5`), `Makeup Gain` (`-12 … 24 dB`, `0.5`), `Look-ahead` (`0 … 5 ms`, `0.5`), plus the four previously unexposed backend parameters: `Level Detector Mode` (`detectMode`, segmented `RMS Envelope (Vocal Smooth)` / `Peak Detector (Transient Fast)`), `RMS Integration Window` (`rmsWindowMs`, `2 … 30 ms`, `0.5`), `Sidechain High-Pass` (`sidechainHpfHz`, `0 … 250 Hz`, `5`) and `Adaptive Release (PDR)` (`autoRelease`, segmented `On (Adaptive)` / `Off (Fixed)` via `applyPopupToggle`). Every range mirrors `CompressorConstants.MIN_*` / `MAX_*`.
- **Advanced Mode live telemetry card** (`RaCompLiveCard.vue`, `.ra-live-card--dsp`): `Momentary Loudness (M)`, `Gain Reduction`, `Detector Input` ← `input_dbfs`, `Filter Output` ← `output_dbfs` and `Threshold / Ratio` ← `effective_thresh_db · effective_ratio`, behind a state LED cycling `COMPRESSING` / `WHISPER LIFT` / `TRACKING` from `is_compressing` / `is_boosting_whispers` (`STANDBY` before any reading). It reads `liveTelemetry` (`workstation/telemetryAge.ts`), fed by the telemetry stream with the `160 ms` `GET /api/telemetry/snapshot` poll as fallback (§10), with `-- dB` / `-- dBFS` / `-- LUFS` / `--` placeholders while no reading exists.

### 5.3 Limiter Popup (`#ra-node-limiter`, `frontend/webapp/src/components/panels/RaPanelLimiter.vue`)
- **Basic Mode — "Scream Guard" card** (`RaLimiterGuardCard.vue`): a live peak bar and the `#ra-scream-ceiling-marker` sharing **one** `-24 … 0 dBFS` lane scale (`LimiterUiConstants.METER_MIN_DB` / `METER_MAX_DB`, mapped by `LimiterUiConstants.dbToMeterPct()` and clamped to `2 – 99 %`), so the bar tip is directly comparable with the ceiling tag. The live peak prefers the node's own `output_true_peak_dbtp` and falls back to the pipeline `output_peak_dbfs`; the bar is clipped to the ceiling position. `#ra-scream-blocked-badge` reads `Limiter is off` with the node bypassed, `No reading` without telemetry (neutral in both cases), and flips from a green `● Below the ceiling` to a red `🛡️ Scream Blocked (−X.X dB)` (`🛡️ At the ceiling` while the reduction shows as `0.0`) when `node_metrics.limiter.custom_metrics.is_limiting` is set or the live peak comes within `0.1 dB` of the ceiling, showing `|gain_reduction_db|` when telemetry carries it and `peak - ceiling` otherwise. Telemetry pills: **Scream Ceiling** (`#ra-telem-lim-ceil`), **Look-ahead** (`x.x ms`).
- **Basic Mode controls**: `Maximum Scream Ceiling` slider on the backend range `-12 … 0 dBFS` (`0.1` step, `LimiterUiConstants.MIN_CEILING_DB` / `MAX_CEILING_DB` from `SafetyLimiterConstants.MIN_CEILING_DB`) with four chips built from the distinct preset ceilings, deepest first — `Headphones (-3.0 dBFS)`, `Opus / Discord (-1.5 dBFS)`, `Gamer / Broadcast (-1.0 dBFS)`, `Loud Max (-0.3 dBFS)` (`LimiterPresetUiCatalog.CEILING_CHIPS`) — and the `How Fast the Volume Comes Back` segmented toggle (`Fast (Gaming / Screams)` = `Instant (35 ms)`, `Smooth (Radio / Podcast)` = `Smooth (75 ms)`; the number shown is the release time the node uses, so a preset with another release shows that one), each annotated with its recovery behaviour.
- **Live limiter telemetry card** (`RaLimiterLiveCard.vue`, Advanced only): input / output true peak in dBTP, `Headroom to 0 dBFS` in dB, gain reduction in dB and a `LIMITING` / `TRANSPARENT` LED, driven by the same live telemetry as the compressor card; absent metrics render `-- dBTP` / `-- dB`.
- **Advanced Mode grid**: `Ceiling` (`-12 … 0 dBFS`, `0.1`), `Release Time` (`10 … 500 ms`, `5`), `Look-ahead` (`0.5 … 5 ms`, `0.1` — the full backend span, no longer truncated at `3 ms`), `Peak Hold Time` (`holdMs`, `0 … 5 ms`, `0.05`), the `True-Peak 4× ISP Guard` segmented toggle (`True-Peak On` / `Off`) and `Adaptive Release (PDR)` (`autoRelease`, `On (Adaptive)` / `Off (Fixed)`), the last two wired through `applyPopupToggle(…, 'adv')`. `holdMs` and `autoRelease` are no longer preset-only.
- **Reaction mode is a preset**: switching `fast` ↔ `smooth` applies the whole `release` / `lookahead` / `holdMs` triple from `LimiterUiConstants.reactionTiming()` (`fast` = `35 ms` / `1.5 ms` / `0.5 ms`, `smooth` = `75 ms` / `3.0 ms` / `1.0 ms`, mirroring `LimiterConstants.FAST_*` / `SMOOTH_*`) on the backend, and a full-state save that merely echoes the current timing values no longer blocks the switch (`PeakLimiterNode.__m_is_timing_echo`).

### 5.4 Without a Measurement
While the app does not answer or sends no live values, both dynamics cards are empty: `Your level` has no bar and reads `-- dB`, and the badge says `No reading`. The live telemetry cards hold their `-- LUFS` / `-- dBTP` / `-- dB` placeholders. Nothing moves that was not measured.

### 5.5 As-Built: DSP Health Display (M12 Task 12-002B **Part B**, shipped)
`GET /api/state` returns `dsp_errors = {count, last_error}` and `dsp_health = {degraded, consecutive_errors, bypassed_nodes, failing_nodes, faulted_nodes}` (a node's circuit breaker auto-bypasses it after `8` consecutive failed blocks, and the limiter fails safe to a hard clamp instead of passing peaks through). `loadInitialState()` (`workstation/statePoll.ts`) reads both keys and `pollServerState()` reads them again every `DSP_HEALTH_POLL_MS = 5000` ms. `summarizeDspHealth()` (`workstation/dspHealthSummary.ts`) reads them, `workstation/statePoll.ts` stores the result, and `healthPillView()` turns it into the status bar pill (`RaAppStatusBar.vue`) and the node badges (`RaPipelineCanvas.vue`, `RaNodeCard.vue`):
- **Status bar text** (`#ra-dsp-health-pill` with `#ra-dsp-health-label`, coloured text in the status bar, no dot): `All OK` (`.ra-app-status__health.is-ok`, green), `Errors: N` (`.is-warn`, amber, when `dsp_errors.count` > 0 but nothing is degraded; N is the total of contained node failures plus whole blocks dropped by an error no node contained) or `Filter problem (N)` (`.is-degraded`, red pulsing, counting auto-bypassed plus failing nodes), or `Notice` (`.is-warn`, when only the app has a warning, or while the chosen virtual input reports `error` or `missing`; that also replaces `Errors: N`). It is a button: a click opens **What the app reports** (`RaHealthDialog.vue`, closed by ✕ or Escape), which shows the lines of its tooltip: the names of the affected nodes, the errors in a row, the error total (`dsp_errors.count`) and `last_error`. Per-node state shows on the node badges (`RECOVERED` / `PROBLEM` / `SWITCHED OFF`). Disabled nodes and nodes outside the active chain are never listed as bypassed or failing and show no badge; faults of the audition clones of the current selection are listed as `<node id> (audition)`, which the page words as `<name on the card> (monitor)`, and do not add to `dsp_errors.count`.
- **Per-node canvas badges**: `.ra-badge--fault` on the affected `.ra-node` header reading `SWITCHED OFF` (breaker open), `PROBLEM` (failing now, breaker not yet tripped) or `RECOVERED`, with an amber (`.is-faulted`) or red-and-dimmed (`.is-fault-bypassed`) card outline and a `last_error` tooltip including the node's `total_failures`. Cards are drawn for `ALL_CANVAS_NODES`, with DOM ids from `toStoredNodeId()`.
- **Fail-safe**: with no health report the pill is hidden and no badge is shown. `noteServerGone()` drops the report when the page cannot reach the app at its start and whenever a `GET /api/state` poll fails, and a state reply without `dsp_health` has the same effect, so a missing payload can never masquerade as a health verdict. A failed start or poll also shows **The app does not answer** in the status bar, until the next good poll or live packet. It is a button (`#ra-no-answer`): its tooltip says what to do, and a click opens the same text in **What the app reports**, which needs no request. Before the first answer it says **Connecting…**.
- **Start**: `initBridge()` (`workstation/wsBridge.ts`) sets `connection.online` only after the settings of `GET /api/state` were read; until then the page shows built-in defaults and saves nothing. Each poll of `GET /api/state` also compares `settings_status.revision`: settings changed by somebody else, for example in another tab, are taken over (`workstation/foreignChange.ts`), but not while an own change waits or something is dragged or typed. An open dialog is filled again, with a message, only when its own filter changed; unsaved changes in Settings stay. A failed start is repeated every `START_RETRY_MS = 3000` ms until it works. An open dialog and the Settings page then take the app's values and keep only the user's own unsaved changes. A restart of the app whose settings cannot be read is tried again with the next poll.
- **Live values age**: everything that shows a live value reads `liveTelemetry` (`workstation/telemetryAge.ts`), which is null while the app does not answer and once the newest packet is older than `TELEMETRY_STALE_MS` (about 2 s). Levels, gate states and Stats then show dashes instead of the last packet.

A hydration failure (`PUT /api/settings`, `POST /api/settings/reset` answering HTTP `500` with `hydration.nodes_applied = false` plus `warnings`) means that the settings are saved but not all of them are heard. The toast says so with the `warnings` (`workstation/savedNotLive.ts`), and a reset also shows the saved factory values, so that the next OK does not write the old ones back.


---

## 6. Your PC & AI Denoise Panel

**Your PC** (`RaSettingsComputer.vue`; data from `GET /api/hardware`, polled every 3 s while it or the AI Denoise dialog is open): class, processor, graphics and memory, plus one line when the memory is low (`low_ram`). The class is only a rough guide and changes nothing. While the app sends no report, neither the tab nor the button is there.

**Warning line** (`RaHardwareHint.vue`): one line under the model list of AI Denoise when the chosen model is close to the limit of the chosen device (`model_tight`) or too slow for it (`model_too_slow`). With a measurement (the 95th percentile of the time per 10 ms hop) up to 7 ms is good, above 7 up to 10 ms is close to the limit and above 10 ms is too slow. Without one the app guesses from the parts, for the processor from the number of fast cores (below 4, or below 8 for DPDFNet-8), for a graphics card from its kind and memory: a tester judges such a line as a guess. It is no pop-up and blocks nothing. With **Automatic** it appears only once the running model is known. In small dialogs it takes the place of the line about the restart.

**AI Denoise popup** (`RaPanelDenoise.vue`, `RaDenoiseLiveCard.vue`, `RaDenoiseDeviceCard.vue`, `RaDenoiseModelCard.vue`; data from `GET /api/denoise/status`, polled every 2 s while open):

- Basic: one status sentence; **Run noise removal on** (Automatic, processor, each graphics card by name, NPU); **Noise removal model**, showing only what works on that device; strength buttons (Natural / Balanced / Strong / Maximum) with a 6 to 60 dB slider; model list with size, licence and **Download** button (`Downloading…` with the size while it runs). A download starts only on click.
- Automatic uses the processor on Windows. When a second graphics card or an NPU is free, a tip with **Use it** recommends it; nothing moves by itself.
- An NPU that still needs its download shows the command `run.ps1 install-npu`. NPU and Mac are marked "not tried".
- The status sentence says whether the microphone passes through or is muted, why noise removal is not active, and when the app does not answer. Where that sentence is on the **Live** tab, the **Processing** tab repeats it in amber while no noise is removed (PC too slow, no model, a problem), in place of the line about the loaded model.
- The canvas card shows Engine, Status (Running, Resting, Starting, Paused: PC too slow, Not active, Problem, Off) and Strength.
- While the speech gate is closed the status says **Resting while you are silent**. Without a speech gate before it, a hint explains what that would save.
- Advanced adds: "When the PC can't keep up" (let the mic through / mute), extra stability buffer, processing time and late audio. Basic and Advanced show the Inworld row (installed, why it is unavailable, the install command) when Inworld can run on the chosen device.
- **Noise removal goes before my game** (tick box on the Performance tab, Basic and Advanced, only when noise removal runs on the card the game uses): on by default for Inworld and FastEnhancer-M, off for FastEnhancer-S. It explains why it is on or off and what each state means for the voice and the game.
- The Settings tab has **Warn me when a game starts…** (`game_warning`, on by default).
- Below the model select a line says that one model stays loaded and that another choice restarts the app once it is saved; it turns amber while such a choice is open. When a needed restart is refused or fails, the line says why instead. The page reloads its settings after the restart ("The app restarted").
- If Windows refuses the GPU priority the panel says "Windows did not allow this, so your game goes first."

**Game-start warning** (`GameWarningWindow`, a separate always-on-top window in the top right corner of the main screen; nothing is drawn inside the game): appears once per game while Inworld or FastEnhancer-M runs on the card the game uses. The processor, a second card and an NPU never cause it.

| Button | Hotkey | Effect |
| :--- | :--- | :--- |
| Dismiss (30s) | Ctrl+Shift+F9 | closes the window; the number counts down and the window closes itself at 0 |
| Switch to a smaller model (purple) | Ctrl+Shift+F10 | saves FastEnhancer-S and restarts the app; the microphone pauses for a few seconds |
| Don't show me this warning again (red) | Ctrl+Shift+F11 | turns `game_warning` off |

**Switch to a smaller model** is left out when the app cannot restart itself, and a button names its hotkey only when Windows granted it.

The first two share a line, the red button fills the line below. `GameWarningPainter` draws the window (440 x 240 at 96 dpi, scaled to the screen) in the colours of `tokens.styl`. It never takes the keyboard focus and closes by itself when the game ends. It may not be visible over exclusive full screen; the hotkeys still work.

### First-start question (`RaProfilePicker.vue`)

A new installation asks **What do you mostly do?** once. The answer sets up everything with existing filters and settings; sound devices, noise removal model and device stay. **Keep my settings** closes it for good. People who already have saved settings are not asked. All eight choices are in sight at once, also at 720 × 480.

The same eight setups are the list **Set Up Everything at Once** on the Settings tab (`RaSettingsPresets.vue`), with **Custom** as the last entry. It shows the setup in use, or **Custom** when the question is unanswered, was skipped, or a node was changed since. A chosen setup waits for **OK**, is sent after the other settings of the page, and puts its nodes into Basic. Choosing **Custom** changes no node. The app holds the list and the answer (`GET /api/profiles`, `usage_profile`); the page has no copy.

| Choice | Chain between microphone and output |
| :--- | :--- |
| Gaming on a modest PC | high-pass, speech gate, denoise, compressor |
| Streaming with a good microphone | high-pass, speech gate (120 ms look-ahead), denoise (Natural), limiter |
| Gaming with friends or a small stream | high-pass, speech gate, denoise, compressor, limiter |
| A headset in a loud place | high-pass, speech gate (whisper preset), denoise, compressor that lifts whispers and holds back shouting, limiter |
| Meetings with loudspeakers | echo cancelling with dereverb, high-pass, speech gate, denoise (Strong), compressor, limiter |
| Calls where every word counts | echo cancelling (left out with earbuds), high-pass, speech gate, denoise, light compressor, limiter |
| Microphone further away, quiet room | the whole default chain (120 ms look-ahead), microphone level +5 dB, a compressor that lifts quiet speech, equalizer preset `radio` for the pitch in use |
| Microphone further away, noisy place | the whole default chain (120 ms look-ahead), microphone level +4.5 dB, denoise at 40 dB, noise gate that closes further, equalizer preset `clarity` for the pitch in use |

The other five use 60 ms of speech gate look-ahead to keep calls quick. Afterwards the window says that others hear the filters only through a virtual input chosen under **Virtual Output**; once one is streaming, it shows the total delay to enter in OBS instead.

**Low-quality microphone hint:** a microphone that runs at 24 kHz or less, such as Bluetooth earbuds in a call, shows a hint in the microphone popup and in this window. Here the hint names the microphone and says that another one can be chosen in Settings.

---

## 7. Active Noise Cancellation (ANC) Dual-Mic Architecture

> **Planned, not implemented** (M17): the nodes `anc_input` and `anc_filter` are placeholders that pass the sound through. This section describes the design.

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
- **Locked until M17**: neither node is implemented yet, so neither can be added, wired or monitored.
- **Visual Cable Identity**: The ANC reference cable is rendered in `--status-amber` with animated dashed line styling.

---

## 8. Dynamic Node Catalog & Canvas Toolbar

A circular floating `+` button in the bottom-left canvas corner opens the add node menu (`constants/addNodeMenu.ts`):
- **Audio Filters**: Categorized list of all available filters; a click on a row adds the filter. A filter with a ✓ is on the canvas, and only its **Remove** button takes it away.
- **Not available**: filters that cannot be added now, with the reason. Filters that are not available yet (ANC Mic Input, ANC Filter) show **Locked** here, with or without `--test-env`.
- **Canvas & Graph Tools**:
  - **`📐 Auto-Arrange`**: Automatically aligns nodes into clean, logical signal tiers with standardized spacing.
  - **`🔄 Reset Wires`**: Wires the nodes on the canvas in the usual order. It replaces your own wiring, so it asks first, also in the right-click menu.
- **Cut voice**: while no wire leads from the microphone to the output (`computeMasterWiredNodeIds()` is empty, the app sends silence), a red line at the bottom of the graph says `Your voice does not reach the output: a wire is missing.` with the button `Reset Wires`, which asks first here too (`RaVoicePathNotice.vue`). A screen reader speaks it when it appears.

### 8.1 As-Built: Speech Gate (VAD) Node (M13 Task 13-001)

- **Catalog entry**: `🗣️ Speech Gate (VAD)` in *Filters for Your Voice*, directly after `Noise Gate`. Since 2026-12-08 it is **in the default chain** (user-requested base flow, stated in [`DSP_SPECIFICATION.md`](./DSP_SPECIFICATION.md) section 3; default places in section 2.1); when removed, `+ Add` splices it back after `hpf` (canonical order `… gate → aec → hpf → speech_gate → denoise → eq → limiter → comp → output`). Card `#ra-node-speech-gate`, default position `(906, 234)`, badge `ON` / `DETECT ONLY` / `OFF`, switched live by telemetry to `OPEN` / `CLOSED` / `PROBLEM` (`SPEECH` / `SILENT` while it only observes); rows show the detector (Silero / Heuristic) and look-ahead.
- **Popup (`RaPanelSpeechGate.vue`)**: Basic: live card, `Speech Sensitivity` 0–100, `Minimum Voice Level` (`minLevelDb`, −80 = Off … −10 dBFS, default −50) `Minimum Speech Time` (`onsetMs`, log-scaled 20 ms – 3 s, default 40 ms) and `Close Delay` (`hangoverMs`, 100–1500 ms; plan 13-001b, 2026-12-08). The card's Detector row shows the detector actually running (`vad_backend` telemetry), so a Silero → heuristic fallback is visible (mirrors the backend macro `on = 0.80 − 0.60·s/100`, `off = max(0.01, on − 0.15)`), `Mute Non-Speech` / `Detect Only (Pass Audio)` and `Look-ahead` as a log-scaled slider `20 ms – 4 s` applied on release (default `120 ms`, plan 13-001c). Advanced: detector backend, open/close probability (close capped at open − 0.05), the same look-ahead slider (20 ms – 4 s), hangover, minimum hold, onset debounce, fade in/out, smoothing, level when closed, "If detection fails" and push-to-talk release alignment. Editing a preset-owned value sets `preset: 'custom'`.
- **Presets**: `Conversation`, `Noisy Desk`, `Whisper Sensitive`, `Fast Push-to-Talk`, a 1:1 mirror of `SpeechGatePresetCatalog`. `Whisper Sensitive` also sets `minLevelDb` back to `-50 dBFS`, because a raised level condition keeps whispers out (`KD-018`).
- **Sending changes (all node popups)**: updates of one node go out in the order they were made. A refused option jumps back to the last accepted value without touching the others. OK waits for open replies; Cancel sends the state from when the popup was opened (`KD-048`, `KD-051`).
- **Node card detector row**: shows the running detector; when the chosen detector's model is not loaded it reads `<detector> (fallback)` in amber (`KD-016`).
- **Live card (`RaSpeechGateLiveCard.vue`)**: speech-probability bar with open/close markers, a second **Live Input Level** bar (−80…0 dBFS, `input_level_dbfs`) with the minimum-level marker, the stays-open marker 6 dB below it and a `LOUD ENOUGH` / `TOO QUIET` / `OFF` pill (`level_gate_open`), FSM state pill (`CLOSED` / `ONSET` / `OPEN` / `HOLD` / `WARM-UP` / `FAULT`), backend, decision latency, inference time, and banners for a detector fault, a chosen model that is not loaded and onset-clip risk; a missing model is named under the bars (`No model installed`). The **Download Silero Model** button is on the model card below.
- **Model & hook card (`RaSpeechGateModelCard.vue` with `RaSpeechGateHookCard.vue` as its footer, Tasks 13-001d / 13-003, 2026-12-17)**: at the top of Detection, or in its own tab (section 2.4), in both modes. Detector Model (Silero) row: `Installed (2.1 MB)`, `Not installed`, `Damaged`, `Downloading… (2.1 MB)` or `Cancelling…` from `GET /api/models/silero` (polled every second only while a download runs). When the model is not installed an info text names the detector that runs now (from the telemetry) and states that the MIT-licensed model (with the download size the app reports) is fetched from its official repository only on button press and SHA-256 verified; the button **Download Silero Model** (`#ra-btn-sgate-model-download`, `Retry Download` after a failure) starts `POST /api/models/silero/download`; while it runs the same button reads **Cancel Download** and sends `POST /api/models/silero/cancel` (`Cancelling…` until the app has given it up; the buttons of the noise removal models do the same). Both model cards tell a screen reader the result, installed or failed with the reason, but not the progress (`workstation/downloadNews.ts`); when the button goes away while it has the keyboard focus, the text `Installed` takes the focus; an error text (`#ra-sgate-model-error`) shows the failure. After success the detector loads without a restart; when it cannot be used (for example `onnxruntime` is missing) the card says "Downloaded, but not in use yet" with the reason. The footer shows **Push-to-talk hook clients: N** (`#ra-sgate-hook-clients`, polled from `GET /api/hooks/vad/status` every 3 s). Advanced mode offers the backends Silero and Heuristic.

---

## 9. Live Audition Monitoring, Optional Speaker AEC (`#ra-node-aec`) & `--test-env` Controls

Implemented across M08–M09 to turn the interactive mockup into a live hardware debugging and auditioning cockpit:

- **Per-Node Headphones Monitor Selection (`#mon-btn-*`) & Modal Soloing**:
  - Every node card header carries a clickable headphones toggle (`#ra-mon-btn-input`, `#ra-mon-btn-aec`, `#ra-mon-btn-output`, etc.) that selects or deselects that node inside the ordered general monitor chain (`listening.generalMonitorIds`, `workstation/wsAudition.ts`) as if unselected filters were skipped.
  - Opening any node modal automatically solos that node downstream of `Mic Input` (`input -> ... -> node`) and offers an inline **`Rec Solo A/B`** + **`Compare ↗`** workflow (the Compare tab) without closing the modal. This choice is sent with `"preview": true`: the app plays it but does not save it, so the user's own monitored nodes are back after a restart, and a page that loads without a dialog goes back to them.
- **Continuous 48 kHz `AudioWorklet` Monitor (`BrowserAudioMonitorPlayer`)**:
  - Live browser monitoring uses a 48 kHz `AudioContext` backed by an inline Blob `AudioWorklet` (`MonitorRingProcessor`, 65,536-sample circular buffer with prime/drift thresholds scaled dynamically to the active engine `buffer_size` and fractional-phase linear interpolation for 96 kHz OS devices, plus `AudioBufferSourceNode` fallback).
  - The **Buffer Size (Latency)** control (`#ra-cfg-buffer`) in the Settings tab (`#ra-page-settings`) is an 8-step discrete slider spanning power-of-two presets `64, 128, 256, 512, 1024, 2048, 4096, 8192` samples (`1.33 ms`–`170.67 ms` at 48 kHz) with clickable step ticks and a per-value **Choose when / Avoid when** trade-off card (`bufferSizePresets.ts`).
  - **Ad-hoc per-microphone buffer matching**: `GET /api/devices` exposes each input's `default_input_latency_ms` and `recommended_buffer_size` (smallest `BufferSizePreset` covering the microphone's native host period, e.g. `512` samples for a `10 ms` WASAPI mic). Selecting a different microphone in Settings (`#ra-cfg-mic`) immediately snaps the slider to that mic's recommended buffer size with an inline *Auto-matched to microphone* note; switching the microphone from the **Mic Input** node popup (`RaPanelInput.vue`, `#ra-input-mic-select`) auto-applies the recommended buffer size on `PUT /api/global` and reports it via toast. In both places, the user remains free to override the buffer size manually afterward (and cancelling the Mic Input popup restores both the previous mic and buffer size).
- **Immediate Live Parameter Preview & Segmented Toggle Sync**:
  - Slider drags emit non-persisting `"preview": true` updates via `PUT /api/nodes/<id>`, while segmented toggle buttons call `applyPopupToggle()` for instant acoustic feedback; clicking **Cancel** restores the prior backend snapshot cleanly.
- **Optional Echo Cancelling Card (`#ra-node-aec` & `#ra-mon-btn-aec`)**:
  - Is in the default chain, after the Noise Gate ([`DSP_SPECIFICATION.md`](./DSP_SPECIFICATION.md) section 3), and is unlocked under `--test-env` too. Removing it cleanly re-bridges `src -> dst`; adding it again auto-splices `src -> aec -> dst`.
  - **Basic Mode**: Primary *"Echo Cancelling"* toggle, *"Speakers to listen to"* picker (`GET /api/devices` `playback_outputs`), *"Echo Cancelling Strength"* (`0–100%`), and toggleable *"Room Echo / Dereverb"* (`dereverbStrength`).
  - **Advanced Mode**: Full parameter grid (`tailMs`, `delayMode` Auto/Manual, `manualDelayMs`, `stepSize`, `dtdSensitivity`, `resDepthDb`, `gainFloorDb`, `divergenceGuard`, `roomRt60Ms`, `earlyReflectMs`).
  - **Diagnostics, Feedback Safety & Built-In Test Burst**: Live telemetry card (Loopback dBFS + `LOOP ACTIVE` LED, Auto Delay + `LOCKED`, `ERLE dB`, `Double-Talk` protection pill, Room Dereverb dB), amber browser-monitor self-loopback warning banner (`.ra-warning`), and **`AecEchoTestBurstPlayer`** button (`2.5 s` alignment chirp + modulated speech-band speaker burst that temporarily pauses browser headphone monitoring to avoid howl).

---

### 9.0 Where You Hear Yourself (`#ra-cfg-phones`, Task 6-004)

The **Where You Hear Yourself** dropdown on the Settings page (`#ra-page-settings`) chooses where the live browser monitor plays.

- **Options**: first `This page (the speakers Windows is using)` (saved as an empty name, the default), then every `audiooutput` device from `navigator.mediaDevices.enumerateDevices()` except Chromium's `default` / `communications` aliases. A saved device that is absent stays listed as `<name> (not connected)` or `<name> (names hidden)`.
- **Device names**: Chromium hides output names until the page has microphone permission (the server, not the page, captures the mic). A `.ra-hint` note with a **Show device names** button then appears; the click calls `getUserMedia({ audio: true })` once and stops the tracks at once. The prompt never appears without that click.
- **Apply**: **OK** stores the device **label**, or an empty text for the default output, in `phones` / `monitor_device_name` (settings that still hold the old text `Browser Page Output (OS Default)` read as the default) and calls `applyMonitorOutput()` (`wsMonitorOutput.ts`), which resolves the label to the browser `deviceId` and calls `BrowserAudioMonitorPlayer.setOutputDevice()` (`AudioContext.setSinkId()`), live if Monitor is on, otherwise on the next start. The label is re-applied on settings load, import, reset and every `devicechange`.
- **Fallbacks**: a missing device or a rejected `setSinkId` plays on the speakers Windows is using, with one toast. Browsers without `AudioContext.setSinkId` (Firefox, Safari) or non-secure origins disable the dropdown with a note.
- **Monitor toast**: `🎧 You now hear yourself through <device>` names the routed device, or `the speakers Windows is using`. While the microphone is lost, it says instead that you will hear yourself once the microphone is back. Switched off, it says `You no longer hear yourself`.
- **Button and sound agree**: a click while the app still owes an answer does nothing. When the app does not confirm "off", the page is silent and says so; a monitor the app plays itself stays on. A stream that ends switches the button off and says why, also during a recording, and frees the sound device. Once the app plays the monitor itself, this page plays nothing.
- **Messages for screen readers**: `RaAppToast.vue` keeps two places on the page, an error goes into the one with `role="alert"`, every other message into the one with `role="status"`. A message that is gone is hidden, so Tab does not reach its link. The status bar has one more, `#ra-status-news`, which only a screen reader sees (`workstation/statusNews.ts`): it says when the app stops answering and when it answers again, and the word of the health mark when that changes (`Status: Filter problem.`), without its count, and nothing at a start without a problem.
- **Microphone loss toast (`KD-017`)**: the 5 s `/api/state` poll watches `engine_status`. On a change to `INPUT_LOST` an error toast says `🎙️ Microphone stream stopped. Reconnecting…` (8 s; the status also covers an audio thread that was stuck during a device change, `KD-027`); when it returns to `RUNNING` a success toast says `🎙️ Microphone reconnected`.
- **Virtual input loss toast**: the same poll reads `GET /api/output-routing`. When the chosen virtual input changes from `streaming` to `error` or `missing`, an error toast says `Others do not hear you: the virtual input "<name>" does not run.` and what to do (8 s), and a success toast says when it runs again (`workstation/virtualInputWatch.ts`). There is none at the start of the page, after a change by the user or after a restart of the app. For as long as it does not run, the status bar says `Notice`, and **What the app reports** holds the same sentence and the reason.
- **Start-up problems**: the same poll and the start read `settings_status.warnings` (engine did not start, saved microphone missing, saved graph or values refused). `workstation/settingsNotice.ts` shows each new one once in an error toast (15 s, at most three and the count of the rest), together with `settings_status.notice` at the start; one that went away and comes back is shown again. A start warning is not replaced by a plain message: the newest one waits until the warning has had its time, only an error comes at once. For as long as a warning is true it can be read in the tooltip of the DSP health entry, which says `Notice` (`.is-warn`) while the filters are fine. The app takes a warning about the microphone back once the sound runs (with the saved microphone, for a warning about that one) and one about unsaved changes once they are saved (`SolvedWarningCleaner`, `PipelineStateStoreService`); the message and the entry then go with the next poll. The others, such as refused saved values, stay until a reset or the next start. While `engine_status` is `ERROR`, the status bar says `No Sound` in place of the DSP health (`.is-degraded`, with the reason and the way out in its tooltip).
- **Out of scope**: the AEC echo-test burst and the AEC loopback reference device (`refDevice`) do not follow this setting.

### 9.0a Stream Into Virtual Input & Server Monitor (Task 21-002A)

- **↻ Refresh devices (`#ra-output-dest-refresh`, `KD-011`)**: next to the output list in the Output popup. It posts `POST /api/devices/refresh`; the server closes the microphone stream for the rescan and reopens it by name, so audio pauses for a moment. The server refuses the rescan while an audio stream is still open or just opening, because it would free that stream; the list then stays as it was. The microphone, playback and routing lists are updated afterwards and a toast says `Device list refreshed`. Disabled while it runs and while the server is offline.
- **Output node → Stream Into Virtual Input** (`RaOutputDestinationPicker.vue`, `#ra-output-dest-select`): `None (do not stream into a virtual input)` is the default, followed by every virtual input from `GET /api/output-routing` (`virtual_outputs`). Devices the user added show `(added by you)`, and a saved device that is gone shows `(not connected)`. While the lists are read, and while the app does not answer, the device lists say that instead (`Looking for devices…`, `The app does not answer`); when the app answers but Windows does not let it read the devices, they say `The sound devices could not be read`, a saved device shows `(could not be checked)` and the last list stays; only a list that was read says `(not connected)` or `No virtual cable found. Install one, for example VB-Cable, then press “↻ Refresh devices”.` The status text reads `Streaming · buffer <ms> · drift <ppm> · dropouts <n>` (every loss on the way into the device: underruns, overruns, hard skips, holes in the device's own buffer, dropped and failed blocks and failed device callbacks; the **Stats** tile shows the same number), `Device not found: <name>` or the error (open failure, a recording device: *This is a recording device…*, a stream the device stopped: *The device stopped the stream…*), polled every 2 s while the panel is open. The server retries a failed open or a stopped stream on its own (every 2 s, backing off to 30 s), so the status returns to `Streaming` without user action once the device is usable again. A **↻ Reconnect** button (`#ra-output-dest-reconnect`) retries the saved destination at once, and shows only when the sink status reports `retryable: true` (a failed open or a stream the device stopped); it is hidden while streaming, for `missing` and for a recording device, where retrying cannot help. Against a server that does not send `retryable`, it shows for any `error` except the recording-device one. A recording device shows its reason only. An imported destination that does not exist on this machine shows `Device not found`; when missing, a hint says `Nothing is being sent. Connect the device, then press “↻ Refresh devices”.`, so no restart is needed. Added devices appear as chips with ✕ (un-flag).
- **＋ Add a new virtual input…** opens `RaAddVirtualInputDialog.vue` (`#ra-add-virtual-input-modal`). A large yellow notice explains that a "virtual input" is really a playback device whose audio reappears as a virtual microphone. **Playback devices** not already recognised are listed first; clicking one flags it (`user_virtual_outputs`) and selects it. **Recording devices** follow, when there are any. Clicking one shows why it cannot receive audio and offers *I know what I'm doing, add it* (D1).
- **Settings → Where You Hear Yourself** has two groups. *Through this browser page* covers the browser devices from §9.0. *Directly from the app (no browser needed)* lists `Default output device` and every non-virtual server playback device. A server choice sends `PUT /api/output-routing { monitor_output_target: 'hardware', monitor_device_name }`. The 🎧 Monitor button then only toggles `POST /api/monitor` and shows `ON (APP)`.
- **D6**: Rec A/B no longer mutes the monitor, and `MUTED (REC)` is gone. The output node card shows `Destination: <device>` / `None` with a `VIRTUAL IN` / `NOT CONNECTED` / `NO STREAM` badge.

### 9.1 Local Settings Storage Row — Export, Import & Import Report (M03 surface, Task 21-001A shipped)

The **Local Settings Storage** strip at the foot of the Settings page (`#ra-page-settings`) carries
the settings-file surface. It shows the resolved `settings.json` path in `#ra-settings-storage-path`
(`"Not connected"` offline) and three buttons in a `.ra-storage-card__actions` group (`RaSettingsStorageCard.vue`):

- **`↓ Export Settings`** (`#ra-btn-export-settings`) — calls
  `exportSettings()` (`workstation/wsSettingsTransfer.ts`), which requests `GET /api/settings/export` and
  hands `data.document` to `triggerBrowserDownload()` as a `Blob` named by the **server**
  (`data.filename`, e.g. `simplyvoice-settings-v<schema>-<date>.json`; `SettingsTransferConstants.FALLBACK_FILENAME`
  only if the response omits it). Object URLs are revoked after `DOWNLOAD_REVOCATION_MS = 1000`. Success toast:
  `TOASTS.exported` (`↓ Exported {filename}`). The downloaded file is **audio-only** — no `ui`, no
  `graph.audition`, `exported_at_iso` instead of `saved_at_iso`, and no names or ids of sound devices (microphone,
  monitor, outputs, added devices, echo reference). An import skips them too, so the devices in use stay.
- **`↑ Import Settings`** (`#ra-btn-import-settings`) — opens the hidden
  `#ra-settings-import-input` (`type="file" accept=".json,application/json"`), then
  `importSettingsFile(file)` applies the client guards that mirror the router
  (`MAX_FILE_BYTES = 1048576`, parseable JSON, non-array object root — an error toast says which guard refused it, one text for the last two), POSTs the
  parsed file to `/api/settings/import`, **always** opens the report dialog when a `data.report` came back, and on
  success re-renders through the existing `applyHydratedSettings(data.settings, data.settings_status)` path —
  the same one reset-to-defaults uses, so no second state model was introduced. What did not work beside it (a warning of the
  answer) is told in place of the success message.
- **`↺ Reset Defaults`** (`resetAllSettings()`, `workstation/settingsReset.ts`) — unchanged M03 behaviour
  (`POST /api/settings/reset`).

**Offline / unreachable backend:** while `connection.online` is false, **both** new buttons are
`disabled` and carry the `SettingsTransferConstants.OFFLINE_HINT` tooltip (Reset Defaults stays available, as
before). An offline page therefore never issues a doomed request and never fabricates a file.

**Import report dialog** (`#ra-import-report-modal`, `RaImportReportModal.vue`, in the
shared `.ra-modal` / `.ra-modal__window` scaffold — there is no second dialog framework):

- **Action chips** (`#ra-import-report-summary`): `Applied` / `Adjusted` / `Rejected` / `Skipped` with live counts,
  styled by `.ra-import__chip--<action>` (emerald / amber / crimson / cyan). Order and labels come from
  `IMPORT_ACTIONS` / `SettingsTransferConstants.ACTION_LABELS`, which mirror `ImportAction` on the backend.
- **Notes** (`#ra-import-report-notes`): file-level statements such as the schema upgrade
  (`"The file is from an older version (3) and was brought to version 4"`), the absent/unparsable `schema_version` note, and the
  truncation note when the report exceeded `ImportReportConstants.MAX_REPORT_ENTRIES`.
- **Grouped rows** (`#ra-import-report-groups`): entries roll up by the first two dotted path segments
  (`nodes.gate`, `global`, `graph.edges`, `layout.node_positions`, …) under a heading carrying the node's card title
  (or the key in words), the section label from `SECTION_LABELS` and the row count. The columns are **Setting**, **Result**,
  **In the file**, **Now used** and **Why**; a setting is named in words, with its path as the tooltip; object/array values are collapsed to a shape word
  (`ReportValueFormatter.s_DescribeShape`), never dumped, and an empty report shows
  `TOASTS.reportEmpty`.
- **Closing**: header ✕, **Done** or `Escape` (there is deliberately no backdrop-click
  dismissal, so a long report cannot vanish by accident) clear `ui.importReportOpen`, which removes `.is-open`. After a successful
  import the bridge also raises `TOASTS.imported` —
  `↑ Imported {applied} applied · {clamped} adjusted · {rejected} rejected · {skipped} skipped` — so the outcome is
  visible without reopening the dialog.
- **Refusals still report**: a `400` (future `schema_version`) or `500` (the live worker refused) response carries
  the report in `data`, so the dialog opens *and* an error toast explains it (`TOASTS.refused` vs
  `TOASTS.importFailed`). Nothing was applied or persisted in the `400` case; in the `500` case the store revision
  is untouched, which is why the GUI does not re-render from it.

Deck: [`docs/plans/settings_export_import_plan.html`](./docs/plans/_legacy/settings_export_import_plan.html)
(`S21A-EXP-*` / `S21A-IMP-*`); manual verification: `MANUAL_TESTING_PLAN.md` Test Case 17.

---

## 10. GUI to Backend Contract

The Vue 3 workstation (`frontend/webapp/`, built to `frontend/webapp/dist/`) is a live GUI served by the embedded HTTP server and talks to the backend only through the REST paths below. The Server-Sent-Events path `/api/telemetry/stream` exists since M04 (Task 4-001/4-002), the speech gate hook stream `/api/hooks/vad/stream` since Task 13-003. The DSP library refactor (`src/dsp_core`, `src/dsp_math`, `src/dsp_output_controls`, `src/dsp_nodes`, `src/dsp_graph`) did **not** change any path, payload key or node id, so no GUI code change was required.

| GUI feature | Endpoint(s) |
| :--- | :--- |
| Health, full state, global settings, layout | `/api/health`, `/api/state`, `/api/global`, `/api/layout` |
| Devices, output to the virtual input and monitor/loopback control | `/api/devices`, `/api/devices/refresh`, `/api/output-routing` (section 9.0a), `/api/monitor`, `/api/audio/loopback` (not used by the page: the server switches the capture with the echo canceller), `/api/audio/monitor/stream` |
| Node parameters and mode | `/api/nodes/<node_id>` |
| Noise gate room calibration (any node implementing `ICalibratable`) | `/api/nodes/gate/calibrate` |
| Cabling and audition | `/api/graph/edges`, `/api/audition` |
| Meters and telemetry | `/api/telemetry/stream` (Server-Sent Events, 30 Hz; packets also carry `deadline_miss_count` and `max_dsp_us`, one `EventSource` per page, closed while the tab is hidden, same-origin only) with `/api/telemetry/snapshot` (polled every 160 ms) as fallback after 3 stream errors or when the stream is refused (retry every 10 s); `/api/telemetry/stream/status` |
| Developer debug probes (only with `--dev` / `--telemetry`; not used by the GUI) | `/api/debug/status`, `/api/debug/log/tail[/<lines>]`, `/api/debug/mark`, `/api/debug/samples[/<capture_id>]` |
| Speech gate model & health (13-001d) | `/api/models/silero`, `/api/models/silero/download`, `/api/health` `vad` block |
| VAD push hook for external PTT (13-003; the panel polls only `/status` every 3 s for the client count) | `/api/hooks/vad/stream`, `/api/hooks/vad/status`, `/api/hooks/vad/test` |
| AI Denoise status: devices with their models, recommendation, model files, Inworld, NPU and node state | `/api/denoise/status` |
| Parts of this computer, tier, model fits and warnings | `/api/hardware` |
| Model status and explicit downloads | `/api/models`, `/api/models/<id>`, `/api/models/<id>/download`, `/api/models/<id>/cancel` |
| Equalizer presets | `/api/eq/presets`, `/api/eq/presets/<id>` |
| Live spectrum behind equalizer curve | `/api/spectrum/stream` (Server-Sent Events, 30 Hz; one `EventSource` while the equalizer popup is open and visible) |
| First-start question and ready-made setups | `/api/profiles`, `/api/profiles/apply` |
| Dual-track A/B recording and the Compare tab | `/api/recordings`, `/api/recordings/start`, `/api/recordings/stop`, `/api/recordings/<id>` |
| Persistence | `/api/settings`, `/api/settings/reset` |
| Settings file transfer (Task 21-001A) | `/api/settings/export`, `/api/settings/import` |

Node ids used on the canvas (`input`, `aec`, `gate`, `speech_gate`, `denoise`, `hpf`, `comp`, `eq`, `limiter`, `output`, `anc_input`, `anc_filter`) come from `NodeIds` in `src/dsp_core`; DOM ids such as `node-anc-input` are normalised by `NodeIdNormalizer` (`src/common`). Node availability, order and the implemented/stub flag come from the backend node registry.

**Time limit**: a read is given up after `15 s` and a change after `30 s` (Windows can take over ten seconds to open a wireless speaker); the page then says "The app does not answer." No poll asks again while its last question is still open.

**Room calibration** (button **Measure room noise (stay silent for 1.5 s)**; the message afterwards names the new levels and those before): `POST /api/nodes/gate/calibrate` is refused (409) while the audio is stopped, the gate is off or not wired; the page says `The room was not measured.` with the reason, also when the measurement gives no levels (silent microphone, sound that changes like speech, gate switched off or set up anew meanwhile).

**Health & fault-containment keys**: `GET /api/state` also carries `dsp_errors = {count, last_error}` and `dsp_health = {degraded, consecutive_errors, bypassed_nodes, failing_nodes, faulted_nodes}`. `loadInitialState()` (`workstation/statePoll.ts`) consumes `engine_config`, `environment`, `settings`, `settings_status`, `audition`, `is_recording`, `recording_sec` (how much the running recording holds, so that a page opened meanwhile counts on from there) **and both health keys**, and `pollServerState()` re-polls `/api/state` every `5 s` to keep them, the recording button and the total delay (`voice_delay_ms`, left out when it cannot be calculated) and the losses at the microphone (`microphone_losses`: what Windows lost plus overruns of the input ring) current — see §5.5 (**Part B shipped**). Live node telemetry for the dynamics readout cards (§5.2–§5.3) comes separately, from the telemetry stream with the `160 ms` `GET /api/telemetry/snapshot` poll as fallback (table above).

**Write path, latency & failure semantics**: no mutating call is applied on the HTTP thread. `PUT /api/nodes/<id>` (including non-persisting `"preview": true` slider drags), `POST /api/graph/edges`, `POST /api/audition` (also with an optional `"preview": true`), `POST /api/nodes/gate/calibrate` and the node/global propagation of `PUT /api/global` are queued to the DSP worker through `INodeCommandExecutor` and applied between audio blocks, so a response returns only after the live pipeline accepted the change (submitter bound `0.25 s` by default, `2.0 s` per step while settings hydrate). A stopped engine runs the same commands inline, so GUI behaviour is identical before `Start`. A rejected parameter batch rolls the node back by value and answers HTTP `400`; an executor timeout answers HTTP `500`. `PUT /api/settings` and `POST /api/settings/reset` persist the document *first* and then hydrate, so an HTTP `500` there means "document saved, runtime not applied" (`hydration.nodes_applied = false` plus `hydration.warnings`) and the client should retry rather than discard its state. `POST /api/settings/import` takes the **stricter** order (§9.1): `m_hydrate_runtime()` first, `m_store_document()` only if the worker accepted — so an HTTP `500` from an import means nothing was written to disk and the store revision is unchanged, and the response still carries the per-field report for the user to read. When a change gets no answer at all, the page says "The app does not answer. Your change was not saved." and a changed wire goes back. Changes of the wires go out one after the other in the order they were made; a refused one goes back to the wires the app took last, but never over a newer change that still waits (`workstation/savedChange.ts`). The global settings (microphone, buffer size and so on) and whole documents after a preset follow the same rule in the same line, and **OK** of a node dialog follows it for its node: what the app refuses or does not answer leaves the cards and Settings. A **Cancel** pressed while a microphone is still being switched arrives after it. For a preview (a slider drag, Cancel) it says only "The app does not answer.".

**Locked nodes**: `environment.locked_nodes` from `GET /api/state` drives the canvas locks in every mode (`applyEnvironmentState()` / `isNodeLocked()`); `environment.implemented_only` is true only in the test environment. Under `--test-env` / `--implemented-only` the default chain is the same as without it, except that AI Denoise is not wired and can be added with **+** ([`DSP_SPECIFICATION.md`](./DSP_SPECIFICATION.md) section 3; older V3 documents are migrated onto the V4 chain only when their saved graph still matches the untouched V3 test-env topology).

**Guard**: `tests/test_api/test_gui_contract.py` scans `frontend/webapp/src` TS and Vue files for `/api/...` string literals and fails if any is not served by the backend routes. After editing the webapp, run `npm run check:standards`, `npm run typecheck` and `npm run build` in `frontend/`.
