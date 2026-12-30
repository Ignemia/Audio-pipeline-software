# Simply Voice — Manual Testing Plan

This document provides step-by-step manual testing verification procedures covering **Phase 1 (M01–M04)**, **Phase 2 (M05–M08)**, **Phase 3 (M09–M13)** and the later milestones **M14–M16** and **M-GUI** (Test Cases 27–32), setup paths (33) and the review fixes (34) (a consolidated pending-items list is in `POC_DEVELOPMENT_PLAN.md`, *Phase 1–3 Hardware Verification Checklist*):
1. Virtual environment and the full automated pytest suite (unit, golden vectors, smoke, integration, architecture, concurrency, CLI, and black-box API).
2. CLI launcher flags (`--http`, `-w`, `-h`, `--http-host`, `-hh`, `--headless`, `--no-gui`, `-hl`).
3. Embedded HTTP server serving the live Vue workstation GUI (`frontend/webapp/dist/`); the former `/review.html` address forwards to the **Compare** tab.
4. Real WASAPI microphone discovery, live in-browser Web Audio monitoring, and 8-step buffer slider switching (`64`–`8192` samples, with per-microphone automatic matching and manual override).
5. Dynamic DAG rewiring, cycle rejection, 4-mode Click-to-Audition (incl. Shift-Click multi-node).
6. Dual-Track A/B Recording (live monitoring keeps playing) and side-by-side waveform review in the Compare tab.
7. Manual settings **export / import** — an audio-only JSON document out of the workbench and a hand-edited partial file back in, with a per-field report (Task 21-001A, M21 scope pulled forward; Test Case 17).

---

## 📋 Test Matrix & Prerequisites

### Prerequisites
- The app is set up as in [`README.md`](./README.md), *Prerequisites* and *Install and run* (Python 3.12–3.14, 64-bit, and Node.js 22.18 or later, which builds the page these tests open)
- For Test Cases 1 and 6: `.\setup.ps1 --dev`, run once. It installs pytest, which the normal setup leaves out
- PowerShell; the commands are written for it. If it blocks scripts, README says how to allow them
- No other copy of the app is running: `.\stop.ps1` stops the one that `.\run.ps1` started
- Any modern web browser (Edge, Chrome, Firefox)
- Terminal location: the folder of the repository
- `GET /api/...` in a step means: open that address behind `http://127.0.0.1:8765` in the browser

### Finding your way in the app
- Four tabs below the title bar: **Graph view**, **Stats**, **Settings** and **Compare**. The status bar at the bottom shows the output level, the filter time, the total delay, **All OK** and what you are monitoring.
- **Graph view**: click a node card to open its settings. The headphones button at the top left of a card adds or removes that node from the monitor. The round buttons are **+** (add a node, bottom left), **Monitor** (headphones) and **Record** (circle, bottom right).
- **Remove a node**: right-click its card and choose **Remove**. Mic Input and Virtual Output cannot be removed.
- **Node settings**: **Basic** and **Advanced** are tabs at the top. Many nodes have a second row of tabs (for example *Input* and *Signal*). Where the window has no room, the live meters are the tab **Live**.
- **Settings**: changes are saved with **OK**, which returns to the graph. In a window smaller than 1100 x 800 the page has the tabs **Setup**, **Devices**, **Buffer**, **Storage** and **Your PC**. In a larger window **Your PC** is a button beside the detail level.
- **Test environment** (`--test-env` only): a bar above the window with window sizes and preset and mode labels.

---

## 🧪 Test Case 1: Automated Test Suite Sanity Check

**Objective**: Verify all automated unit, golden-vector, smoke, integration, architecture, concurrency, CLI, and black-box API tests pass cleanly with zero warnings.

### Steps:
```powershell
.\.venv\Scripts\pytest.exe
```

### Expected Results:
- Output shows no failed test (skipped tests are those that need a graphics card or a model that is not installed; without the Silero model `test_gate_labeled_corpus.py` fails).
- All Phase 1 & Phase 2 suites pass:
  - `tests/test_api/test_server.py`, `tests/test_api/test_phase2_api.py`
  - `tests/test_audio/test_devices.py`, `tests/test_dsp_math/test_spsc_ring_buffer.py`, `test_recorder.py`, `test_engine.py`
  - `tests/test_dsp_core/`, `tests/test_dsp_math/`, `tests/test_dsp_output_controls/`, `tests/test_dsp_graph/`, `tests/test_dsp/`
  - `tests/smoke/`, `tests/integration/`, `tests/architecture/`, `tests/golden/` (via `tests/test_golden/`)
  - `tests/test_visualizer/test_telemetry.py`
  - `tests/test_packages.py`, `tests/test_toolchain.py`

---

## 🧪 Test Case 2: CLI Launcher Help & Flag Inspection

**Objective**: Verify CLI arguments and short-form aliases parse cleanly and display help documentation.

### Steps:
```powershell
.\.venv\Scripts\python.exe main.py --help
```

### Expected Results:
- Exits with return code `0`.
- Displays help text listing:
  - `-w [HTTP], -h [HTTP], --http [HTTP]`
  - `-hh HTTP_HOST, --http-host HTTP_HOST`
  - `-hl, --headless, --no-gui`

---

## 🧪 Test Case 3: Live HTTP Server Launch & Browser Verification

**Objective**: Launch the server and verify that the workstation loads and works in the browser (`-hl` is accepted and has no effect).

### Steps:
1. Open PowerShell and run:
   ```powershell
   .\.venv\Scripts\python.exe main.py -w 8765 -hl
   ```
2. Observe terminal console output:
   ```
   [Simply Voice] The page is ready at http://127.0.0.1:8765 (files from ...\frontend\webapp\dist)
   ```
3. Open a browser and navigate to:
   ```
   http://127.0.0.1:8765
   ```

### Expected Results:
- The full Simply Voice dark DAW workbench renders smoothly:
  - The tabs **Graph view**, **Stats**, **Settings** and **Compare**, with a status bar at the bottom.
  - Only with `--test-env`: a bar above the window with window sizes (`720 × 480`, `1200 × 800`, `1600 × 900`). This start command shows no such bar.
  - Interactive connected audio nodes (`Mic Input` $\rightarrow$ `Noise Gate` $\rightarrow$ `Echo Cancelling` $\rightarrow$ `High-Pass Filter` $\rightarrow$ `Speech Gate (VAD)` $\rightarrow$ `AI Denoise` $\rightarrow$ `Graphic EQ` $\rightarrow$ `Peak Limiter` $\rightarrow$ `Compressor` $\rightarrow$ `Virtual Output`).
  - Smooth Bezier cables connecting the geometric sockets ($\square$ Square Inputs, $\bigcirc$ Circle Outputs).
4. Click on any node (e.g. `Graphic EQ` or `Compressor`):
   - The centered settings dialog opens over the blurred graph, with **Basic** / **Advanced** tabs, parameter sliders and presets.
   - Click `OK` or `Cancel` to close cleanly.
5. In PowerShell, press `Ctrl+C`:
   - Console logs `[Simply Voice] The page is closed`.
   - Process exits cleanly with exit code `0`.

---

## 🧪 Test Case 4: Custom Port & Host Interface Binding

**Objective**: Verify the server binds correctly to custom ports and host specifications.

### Steps:
1. Start on custom port `9090`:
   ```powershell
   .\.venv\Scripts\python.exe main.py -w 9090 -hh 127.0.0.1 -hl
   ```
2. In a second PowerShell window, fetch the homepage via PowerShell:
   ```powershell
   (Invoke-WebRequest -UseBasicParsing -Uri "http://127.0.0.1:9090/").StatusCode
   ```
3. Test static assets (their names change with every build, so read them from the start page):
   ```powershell
   $page = (Invoke-WebRequest -UseBasicParsing -Uri "http://127.0.0.1:9090/").Content
   $script = [regex]::Match($page, 'src="(/assets/[^"]+\.js)"').Groups[1].Value
   $style = [regex]::Match($page, 'href="(/assets/[^"]+\.css)"').Groups[1].Value
   (Invoke-WebRequest -UseBasicParsing -Uri "http://127.0.0.1:9090$script").Headers["Content-Type"]
   (Invoke-WebRequest -UseBasicParsing -Uri "http://127.0.0.1:9090$style").Headers["Content-Type"]
   ```

### Expected Results:
- Status code returns `200`.
- Content-Type for the script is `application/javascript; charset=utf-8`.
- Content-Type for the style sheet is `text/css; charset=utf-8`.

---

## 🧪 Test Case 5: Path Traversal Security Verification

**Objective**: Verify the server blocks directory traversal attempts and returns HTTP 404.

### Steps:
In PowerShell, send a request that tries to escape `frontend/webapp/dist/`. Use `curl.exe --path-as-is`: `Invoke-WebRequest` shortens `/../../pyproject.toml` to `/pyproject.toml` before it sends it, so the guard would never see it.
```powershell
curl.exe --path-as-is -s -o NUL -w "%{http_code}" "http://127.0.0.1:9090/../../pyproject.toml"
```

### Expected Results:
- Server refuses to escape the root directory and responds with HTTP status `404 Not Found`.

---

## 🧪 Test Case 6: DSP Base Contract & Telemetry Check

**Objective**: Verify the `AudioNode` template processing method and nanosecond telemetry behavior.

### Steps:
Run the DSP contract test suite:
```powershell
.\.venv\Scripts\pytest.exe tests/test_dsp_core/test_base.py -v
```

### Expected Results:
- All DSP contract tests pass.
- Bypassed nodes return unmodified audio buffers with zero timing latency.
- Enabled nodes record positive processing latency in nanoseconds.

---

## 🧪 Test Case 7: Phase 2 Real Microphone Discovery & Buffer Switching

**Objective**: Confirm real Windows WASAPI microphones populate the **Settings** tab and buffer size switching reconfigures the engine cleanly.

### Steps:
1. Start the backend:
   ```powershell
   .\.venv\Scripts\python.exe main.py -w 8765 -hl
   ```
2. Open `http://127.0.0.1:8765/` in Chrome/Edge/Firefox.
3. Observe the status bar changes from `Connecting…` to the live **Output** level, **Filter time** (in `µs` or `ms`) and **Total delay** (in `ms`). While no sound runs (for example with no microphone), `Output` and `Filter time` show a dash (`—`) and **Total delay** shows the sum of the estimates as `about N ms` (a dash only without a complete path to the virtual output or without estimates).
4. Open the **Settings** tab.
5. Inspect **Microphone** — verify your real system microphones appear by name with probed sample rates, without a sound system before the name.
6. On the **Settings** tab, select your microphone and confirm the **Buffer Size** slider (`64`, `128`, `256`, `512`, `1024`, `2048`, `4096`, `8192` samples) auto-matches the microphone's native period with per-value **Choose when / Avoid when** descriptions; optionally drag the slider or click a tick to override it manually, then click **OK**.

### Expected Results:
- Selecting a different microphone snaps the slider to that mic's recommended buffer size and displays the *Auto-matched to microphone* note until overridden.
- Toast confirms `Settings saved`, and the slider keeps the chosen size.
- On the **Graph view**, the `Mic Input` card shows your chosen microphone name.

---

## 🧪 Test Case 8: Live In-Browser Audio Monitoring (`GET /api/audio/monitor/stream`)

**Objective**: Verify live microphone audio streams directly into the browser page and plays through your active OS output device.

### Steps:
1. *(Use headphones to avoid acoustic speaker feedback.)*
2. Click the round headphones button (**Monitor**) at the bottom right of the graph view.
3. Speak into your selected microphone.
4. Click any node (e.g., `Mic Input`, `Graphic EQ`; close the dialog with **Cancel**) or **Shift-Click** multiple filter nodes to switch audition targets mid-speech; click the `Monitoring: ...` pill in the status bar to return to Master Output.
5. Click the headphones button again; a message says `You no longer hear yourself`.

### Expected Results:
- The headphones button is filled while monitoring is on, and the **Output** value in the status bar follows your voice.
- Your voice plays live through the browser's active OS output device with click-free `5 ms` crossfades when changing audition selection.

---

## 🧪 Test Case 9: Dynamic DAG Rewiring & Cycle Guard

**Objective**: Verify canvas cable edits immediately recompile Kahn's DAG on the Python backend and feedback cycles are rejected.

### Steps:
1. Click a cable between two nodes to disconnect it, or rewire nodes in a new order.
2. Attempt to wire a downstream node's output circle back into an upstream node's input square (creating a feedback loop).

### Expected Results:
- Valid rewiring compiles immediately.
- Feedback cycle triggers an error toast (`The wiring was not changed. The wires would make a loop`) and automatically reverts the offending cable on the canvas.

---

## 🧪 Test Case 10: Dual-Track A/B Recording & Side-by-Side Filter Review (Compare tab)

**Objective**: Confirm recording keeps live monitoring playing, captures time-aligned Raw Mic + Selected Monitor WAV tracks, and opens cleanly in the Compare tab.

### Steps:
1. Select an individual filter (or Master Output). Optional: open `Mic Input` or `Graphic EQ` and tweak gain/trim or bypass state so A and B differ audibly, then click **OK**.
2. Click the round record button at the bottom right of the graph view.
3. Observe that live monitoring **keeps playing** while recording (since Task 21-002A the monitor is no longer muted during a recording; older notes saying `MUTED (REC)` are obsolete).
4. Speak a 3–5 second test phrase into your microphone.
5. Click the record button again. The label above it shows the recording time.
6. Click the **Open in Compare ↗** link in the toast (or open the **Compare** tab: `http://127.0.0.1:8765/#compare`).
7. In Compare:
   - Inspect **Track A — Raw Microphone Input** (left cyan waveform) next to **Track B**, named after what you monitored (right emerald waveform).
   - Click **Play** (or press `Space`), switch **Loop** on (`L`), and press **`T`** (or `A` / `B`) to toggle seamlessly between Raw and Filtered mid-playback.
   - Click anywhere on either waveform to seek both playheads in lockstep.
   - Verify the Loudest Moment and Average Loudness differences, the Sample Rate and the "Settings Used for This Recording" panel.
   - Optionally click `×` on a take card in the left list to test clean deletion.
   - In a window smaller than 960 x 580, or lower than 790 px (for example 1280 x 720), the right side has the tabs **Sound** and **Details**.

### Expected Results:
- Both waveforms align identically sample-for-sample with zero playhead drift: a clap stands at the same place in both, and switching A/B while it plays does not jump back or ahead. Takes recorded before 2026-12-29 keep their offset (the delay of the filters).
- Pressing `A` / `B` / `T` switches smoothly without audible pops.
- Saved files live under `recordings/` (git-ignored) and disappear cleanly when deleted.

---

## 🧪 Test Case 11: Implemented-Only Testing Environment (`--test-env`), Live Preview & Inline Popup Solo A/B

**Objective**: Verify `--test-env` restricts usage strictly to implemented nodes, supports live slider previews without extra disk writes, rolls back on **Cancel**, and records Raw vs. Solo Filter directly inside `#ra-node-modal`.

### Steps:
1. Launch Simply Voice with `.\.venv\Scripts\python.exe main.py -w 8765 -hl --test-env`.
2. Open `http://127.0.0.1:8765/` and inspect the test environment bar and canvas.
3. Click the round **+** button (bottom left) and try clicking any node that is still locked (they are in the **Not available** group) (as of 2026-12-09 `Noise Gate`, `High-Pass Filter` and `Speech Gate` are implemented and unlocked, `AI Denoise` since 2026-12-22, `Graphic EQ` since M14; `ANC` stays locked).
4. Open **`Mic Input`** (`input`), verify the **5 Hz DC Offset Blocker** and **Polarity (180° Phase Invert)** controls appear on the **Signal** tab in **Advanced** only, drag the gain slider (tab **Input** in Advanced), then click **Cancel**.
5. Re-open **`Virtual Output`** (`output`) or **`Mic Input`** (`input`), enable monitoring or adjust Gain, click **Rec Solo A/B** *inside the popup header*, speak for 3 seconds, click the same button (now **Stop** with the time) inside the popup, then click **Compare ↗** (opens the **Compare** tab).

### Expected Results:
- The bar above the window shows **Implemented-Only Test Env**; unimplemented cards show **`LOCKED`**, and in the add node menu they are listed under **Not available** with a **Locked** button.
- Only currently implemented nodes (all nodes except `ANC Mic Input` and `ANC Filter`) can be wired, opened, or auditioned, and takes are saved cleanly under `recordings/test_env/` with a **Test Env** badge in the **Compare** tab.
- Dragging a slider updates live DSP immediately (`preview: true`) without dirtying `settings.json`, while clicking **Cancel** restores the previous DSP state cleanly.
- Inline **Rec Solo A/B** stays in Solo Audition throughout recording without closing the node modal.

---

## 🧪 Test Case 12: Mic Input & Virtual Output Conditioning, `outputCap`, Smoothing & Live Meters (M09)

**Objective**: Verify M09 real-time `MicInputNode` (`dcBlock`, `phaseInvert`, smoothed `±24 dB` trim), `VirtualOutputNode` (`outputCap` ceiling, hard `[-1.0, +1.0]` safety guard), live Peak/RMS/Clip/Cap LED meters, and immediate live preview on segmented toggles.

### Steps:
1. Launch Simply Voice with `.\.venv\Scripts\python.exe main.py -w 8765 -hl --test-env`.
2. Turn on **Monitor** (round headphones button) (using headphones).
3. Click **`Mic Input`** (`input`), verify the **Live Meter Card** (above the tabs, or on the **Live** tab) displays Peak dBFS, RMS dBFS, `SAFE` LED, and live **DC Offset Est**.
4. Drag **Microphone gain** cleanly from `-12 dB` to `+12 dB` and verify smooth click-free volume change; then switch to **Advanced** mode inside the modal and on the **Signal** tab toggle **5 Hz DC Offset Blocker** (`On` ↔ `Off`) and **Polarity (180° Phase Invert)** (`Normal` ↔ `Invert`), and on the tab **Input** test **Gain Smoothing Time (`gainSmoothMs`)** (`0.0–30.0 ms`).
5. Click **`Virtual Output`** (`output`; in Advanced mode open its **Levels** tab) and drag **Output Master Gain** up while lowering **Output Volume Cap (Ceiling)** (e.g. `-12.0 dBFS` or `-18.0 dBFS`), then speak loudly.
6. Click **Cancel** without saving to confirm settings revert cleanly, or click **OK** and refresh the page to verify persistence.

### Expected Results:
- Live Peak/RMS dBFS meters track your microphone smoothly (the app sends 30 readings a second); DC Estimate settles near `0` when `dcBlock` is active.
- Segmented toggles (`dcBlock`, `phaseInvert`, `gainSmoothMs` mode switching) take effect immediately in live monitor audio without waiting for **OK**.
- Lowering `outputCap` caps output cleanly at the target ceiling and flips the LED badge from **`SAFE`** to **`CAP ENGAGED`** (or **`CLIPPING (N)`** if pushed hard into `[-1.0, +1.0]`).

---

## 🧪 Test Case 13: Optional Echo Cancelling (`+ Add Filter`), Speaker Loopback Test Burst & Room Dereverb (M09)

**Objective**: Verify the optional **`Echo Cancelling`** node (`aec`) is in the default chain, can be removed and added again, is unlocked in `--test-env`, captures real Windows speaker playback via pure-`ctypes` WASAPI loopback, displays live ERLE/Delay/DTD telemetry, suppresses speaker acoustic feedback & room echo, and supports A/B comparison in the **Compare** tab.

### Steps:
1. Launch Simply Voice with `.\.venv\Scripts\python.exe main.py -w 8765 -hl --test-env`. The default chain already contains **Echo Cancelling**: right-click its card and choose **Remove**, so that the next two steps add it again.
2. Click the round **+** button (bottom left) and confirm **`Echo Cancelling`** is unlocked (`+ Add`), while unimplemented nodes (e.g. `ANC Filter`) are listed under **Not available** as `Locked`.
3. Click **`+ Add`** on **Echo Cancelling**: confirm the `#ra-node-aec` card appears and auto-splices back between the Noise Gate and the High-Pass Filter (`Mic Input → Noise Gate → Echo Cancelling → High-Pass Filter → …`), and notice its top-left **Headphones** toggle button (`#ra-mon-btn-aec`).
4. Open **`Echo Cancelling`** (auto-soloing the chain up to `aec`). The live card is above the tabs, or on the **Live** tab.
5. In **Basic** mode (tabs **Echo** and **Reverb**):
   - Confirm **Echo Cancelling** is **ON** and select your active Windows speakers in **Speakers to listen to** (or leave on `Windows Default Playback Speakers (Auto)`).
   - Turn on your desktop speakers (not headphones) or click **Play Speaker Echo Test Burst** inside the **Live Speaker Loopback & Echo Telemetry** card (or play music/speech out of speakers while recording).
   - Observe **Loopback Level (dBFS)**, **LOOP ACTIVE** LED, **Auto Delay (`xx.x ms · LOCKED`)**, **ERLE (`dB`)**, and **Double-Talk Detector** (`VOICE PROTECTED (DOUBLE-TALK)` while speaking over the speaker burst).
   - Toggle **Room Echo / Dereverb** **ON** and sweep **Dereverb Strength** while speaking farther from the mic in an untreated room.
6. Switch to **Advanced** mode and verify every tunable parameter is modifiable (tab **Echo**: `tailMs`, `delayMode` Auto/Manual, `manualDelayMs`; tab **Suppression**: `stepSize`, `dtdSensitivity`, `resDepthDb`, `gainFloorDb`, `divergenceGuard`; tab **Reverb**: `roomRt60Ms`, `earlyReflectMs`).
7. Click **Rec Solo A/B** inside the popup while playing the **Speaker Echo Test Burst** + speaking, stop recording, and open **`Compare ↗`** (the Compare tab).

### Expected Results:
- WASAPI loopback starts automatically without crashing or blocking the mic stream even when speakers are completely silent.
- Playing the built-in **Speaker Echo Test Burst** or external speaker audio light ups **`LOOP ACTIVE`**, locks **Auto Delay (ms)**, and raises **ERLE (dB)** while suppressing speaker bleed in Track B (processed) vs. Track A (`Raw Microphone Input`) in the **Compare** tab.
- Removing `Echo Cancelling` (right-click → **Remove**) cleanly bridges `Noise Gate → High-Pass Filter` again.

### Observed Hardware Verification Notes (`2026-11-29`) & Resolved Defect (`KD-001`)
- **Live Result**: `Mic Input → Echo Cancelling` was verified on real Windows hardware and works decently across normal operating trim (`<= -8 dB`), continuous `AudioWorklet` monitoring (`MonitorRingProcessor`), and `44.1 kHz` / `96 kHz` audio endpoints.
- **`KD-001` (resolved 2026-12-12)**: In this test, **`Mic Input` gain (`trim`) above `-8.0 dB`** during live `input → aec` monitoring over open speakers let ambient room noise build up an audible feedback tail, even without other audio playing. This is fixed; Test Case 14 step 7 checks it. The live check at `0 dB` and `+10 dB` is still open in [`BACKLOG.md`](./BACKLOG.md). Details: [`KNOWN_DEFECTS.md`](./KNOWN_DEFECTS.md).
- **Browser Cache Tip**: After pulling frontend updates (the next start builds the web interface again), perform a hard refresh (`Ctrl+Shift+R`) so the latest inline `MonitorRingProcessor` `AudioWorklet` loads cleanly.

---

## 🧪 Test Case 14: Milestone 11 — 5-State Noise Gate & Default Chain (`input → gate → aec → …`)

**Objective**: Verify `NoiseGateNode` (`src/dsp_nodes/gate/noise_gate_node/noise_gate_node.py`) in live hardware operation, its default placement in the current default chain ([`DSP_SPECIFICATION.md`](./DSP_SPECIFICATION.md) section 3, user decision 20261208-003), dual-threshold popup meter, Basic vs. Advanced hysteresis, optional remove/re-add splicing, and `KD-001` idle ambient feedback suppression.

### Steps:
1. Launch Simply Voice with `.\.venv\Scripts\python.exe main.py -w 8765 -hl --test-env` (hard-refresh browser with `Ctrl+Shift+R` if already open).
2. Confirm the canvas boots with the **9 nodes** of the `--test-env` default chain ([`DSP_SPECIFICATION.md`](./DSP_SPECIFICATION.md) section 3; without the flag there are 10, with **AI Denoise**), starting **`Mic Input → Noise Gate → Echo Cancelling`** and ending **`Virtual Output`**.
3. Turn on **Monitor** (round headphones button) and click **`Noise Gate`** (`#ra-node-gate`) to open its modal (auto-soloing `input → gate`).
4. **Basic Mode & Dual-Threshold Live Meter**:
   - In **Advanced**, stay silent and verify `#ra-gate-live-state-badge` reads **`CLOSED`**, `#ra-stat-gate-badge` on the canvas card reads **`CLOSED`**, and `#ra-gate-live-gr` reads **`GR: 40.0 dB`** (the default floor of `-40 dB`).
   - Drag **Noise Sensitivity (`thresh`)** in Basic mode and confirm both the solid **Open Threshold** marker (`#ra-gate-live-thresh-marker`) and dashed **Close Threshold** marker (`#ra-gate-live-close-marker`) move together with a `6.0 dB` gap.
   - In **Advanced**, speak normally and pause: observe `#ra-gate-live-bar` cross the Open marker (`OPEN`, `0.0 dB` GR), hold briefly after speech ends (`HOLD`), and fade smoothly back to `CLOSED` without chattering.
   - Switch **Level when closed** (`Natural Broadcast -18 dB`, `Clean Room -40 dB`, `Hard Mute -80 dB`) and verify immediate live preview; click **Cancel** to verify rollback or **OK** to persist.
5. **Advanced Mode Hysteresis, Ballistics & Detect Mode**:
   - Switch to **Advanced** mode inside the modal and independently adjust **Close Threshold (`closeThresh`)** and **Level when closed (`-96..0 dB`)** on the **Levels** tab, **Attack (`0.5–50 ms`)**, **Hold (`0–500 ms`)** and **Release (`10–1000 ms`)** on the **Timing** tab, and **Level Detector Mode (`RMS` ↔ `Peak`)** on the **Detection** tab.
   - Set **Floor** to `-96 dB` and verify bit-exact digital silence when closed.
6. **Optional Remove & Rank-Ordered Re-Add**:
   - Right-click **`Noise Gate`** → **Remove**: confirm the chain auto-bridges to `Mic Input → Echo Cancelling → High-Pass Filter → …`.
   - Click the round **+** button → **`+ Add`** on **Noise Gate**: confirm it re-splices cleanly back to `Mic Input → Noise Gate → Echo Cancelling → …`.
   - Repeat **Remove** and `+ Add` on **`Echo Cancelling`** to confirm `Mic Input → Noise Gate → High-Pass Filter` bridging and restoration.
7. **`KD-001` Idle Ambient Feedback Check**:
   - Click **`Virtual Output`** (`output`) to monitor the full default chain (`input → gate → aec → …`) over open speakers and gradually raise `Mic Input` trim above `-8.0 dB` while silent.
   - Verify idle room noise stays `40 dB` down (`GR: 40.0 dB`; `80 dB` with **Hard Mute**) when `Noise Gate` is `CLOSED` without self-oscillating, and that speaking + speaker echo playback still cancels cleanly without AEC weight washout.

### Expected Results:
- Default `--test-env` boots cleanly with the 9-node chain `input → gate → aec → … → output`.
- Live popup meter and `#ra-stat-gate-badge` track `CLOSED / ATTACK / OPEN / HOLD / RELEASE` smoothly with zero audio clicks or UI stalls.
- Removing and re-adding either `gate` or `aec` preserves unbroken wiring in canonical order.
- Idle ambient feedback (`KD-001`) is broken while `Noise Gate` is closed; record live hardware outcome in [`KNOWN_DEFECTS.md`](./KNOWN_DEFECTS.md).

---

## 🧪 Test Case 15: Offline Node Runner on a Recording (no audio device)

**Objective**: Verify every node runs directly from its package `__init__.py` on a WAV file and that echo cancelling uses a reference recording.

### Steps:
1. Open a new PowerShell window in the folder of the repository. Make a test folder outside it with two recordings. The second one stands for the speaker sound (use your own WAV files if you like, mono or stereo):
```powershell
$repo = (Get-Location).Path
$python = "$repo\.venv\Scripts\python.exe"
New-Item -ItemType Directory -Force "$env:TEMP\sv-node-test" | Out-Null
Set-Location "$env:TEMP\sv-node-test"
Copy-Item "$repo\tests\samples\speaker_1_clean_48k.wav" in.wav
Copy-Item "$repo\tests\samples\speaker_2_clean_48k.wav" loopback.wav
```
2. Run each node from that folder (proves that a node finds its own code from anywhere):
```powershell
& $python "$repo\src\dsp_nodes\gate\__init__.py" -i in.wav -o out_gate.wav --report gate.json
& $python "$repo\src\dsp_nodes\aec\__init__.py" -i in.wav -o out_aec.wav -r loopback.wav
& $python "$repo\src\dsp_nodes\mic_input\__init__.py" -i in.wav -o out_mic.wav
& $python "$repo\src\dsp_nodes\virtual_output\__init__.py" -i in.wav -o out_vout.wav --bit-depth 24
```
3. Run the same command with an unknown parameter in a settings file (`-p bad.json` containing `{"notAParam": 1}`) and with the output file already present.
4. Run the AEC without `-r`.

### Expected Results:
- Each command prints one summary line (node, frames, channels, rate, input/output peak and RMS) and exits `0`; output length equals input length.
- `--report` writes JSON with levels, final telemetry, settings and warnings.
- Unknown parameter exits `3` and lists the valid parameter names; an existing output or report file without `--overwrite` exits `2`.
- AEC without `-r` prints a warning that audio passes through unprocessed and exits `0`.
- Settings may be a flat parameter object, a per-node object (`enabled`, `mode`, `params`), or the full application `settings.json` (the entry for that node is used).

---

## 🧪 Test Case 16: Milestone 12 — Live `comp` / `limiter` Unlock, Preset Parity, New Controls & `dsp_health` UI

**Objective**: Verify the Task 12-002B mockup sync on real running hardware: `CompressorNode` (`comp`) and `PeakLimiterNode` (`limiter`) unlock and run in the live `--test-env` graph (the default chain, [`DSP_SPECIFICATION.md`](./DSP_SPECIFICATION.md) section 3), the browser presets are taken over by both nodes, the previously missing popup controls (`holdMs` / `autoRelease` on the limiter, `detectMode` / `rmsWindowMs` / `sidechainHpfHz` / `autoRelease` on the compressor) drive the real DSP, the live LUFS / dBTP / headroom readouts track `GET /api/state` telemetry, and the `dsp_health` pill reflects engine health.

### Steps:
1. Launch Simply Voice with `.\.venv\Scripts\python.exe main.py -w 8765 -hl --test-env` and hard-refresh the browser with `Ctrl+Shift+R` so the rebuilt webapp (`frontend/webapp/dist`) loads.
2. Confirm the canvas boots with **9 active nodes / 8 edges** in exact order: **`Mic Input → Noise Gate → Echo Cancelling → High-Pass Filter → Speech Gate (VAD) → Graphic EQ → Peak Limiter → Compressor → Virtual Output`** (the limiter comes before the compressor; **AI Denoise** is not wired with `--test-env`).
3. **Compressor Basic popup parity**: click **`Compressor`** (`#ra-node-comp`) and verify the **Preset** list offers all **`6`** presets (`Balanced Streamer`, `Uniform Vocal`, `Boost Whispers`, `Limit Yells`, `Pro Broadcast Radio`, `Gentle Natural Voice`; the values of `balanced` are the default), then sweep **Boost Whispers (Quiet Speech)** and **Limit Yells (Ear Saver)**, and click the **Target Output Volume** buttons (`Soft (-6 dB)` / `Discord / Stream (0 dB)` / `YouTube Loud (+3 dB)` / `Max Broadcast (+6 dB)`) while speaking. Basic mode uses the ported quadratic `CompressorMacroUiMapper.resolveBasic()`, so the audible change must stay smooth and monotonic, the **Target Vocal Level** pill must track its slider, and **Whisper Lift** / **Scream Tamed** must follow your voice (`-- dB` while nothing is measured).
4. **Compressor Advanced controls**: switch to **Advanced** and, on the **Detection** tab, toggle **Level Detector Mode** (`RMS Envelope (Vocal Smooth)` ↔ `Peak Detector (Transient Fast)`), drag **RMS Integration Window (`rmsWindowMs`)** and **Sidechain High-Pass (`sidechainHpfHz`)**, and on the **Timing** tab flip **Adaptive Release (PDR)** (`On (Adaptive)` ↔ `Off (Fixed)`). Click **Cancel** on the last change to confirm the rollback.
5. **Limiter popup parity**: click the **`Peak Limiter`** card (`#ra-node-limiter`) and verify all **`5`** presets including **`Opus / Discord Safe (-1.5 dBTP · Encoder Headroom)`**, that the ceiling chips under **Maximum Scream Ceiling** read **`Headphones (-3.0 dBFS)` / `Opus / Discord (-1.5 dBFS)` / `Gamer / Broadcast (-1.0 dBFS)` / `Loud Max (-0.3 dBFS)`**, and that both ceiling sliders (Basic, and **Levels** tab in Advanced) span **`-12..0 dBFS`**.
6. **Limiter timing controls**: switch **How Fast the Volume Comes Back** (`Fast (Gaming / Screams)` ↔ `Smooth (Radio / Podcast)`), then in **Advanced**, on the **Timing** tab, drag **Release Time**, **Look-ahead** and the newly surfaced **Peak Hold Time (`holdMs`)**, and flip **Adaptive Release (PDR)**. Changing `lookahead` / `holdMs` / reaction mode while audio flows is safe since `KD-005` was fixed (Part 3b, `6b12047`); its live re-test is Test Case 26 part D.
7. **Live telemetry readouts**: with monitoring on, speak normally and then go silent, watching in **Advanced** mode **Live Compressor Telemetry** (**Momentary Loudness (M)** in LUFS, **Gain Reduction**, **Detector Input**, **Filter Output**, **Threshold / Ratio**) and **Live Limiter Telemetry** (**Input True Peak** / **Output True Peak** in dBTP, **Headroom to 0 dBFS**, **Gain Reduction**); push the input gain up and confirm output true-peak stays at the ceiling while headroom shrinks.
8. **`dsp_health` UI**: confirm `#ra-dsp-health-pill` in the status bar renders (green **`All OK`** state) while the engine runs, and that the `SWITCHED OFF` / `PROBLEM` / `RECOVERED` badge markup on the node cards stays hidden while no node is degraded. There is **no** live fault-injection endpoint, so the degraded transitions themselves are verified only automatically (`tests/test_api/test_dsp_health_api.py` faulting `comp` and recovering it on the next parameter update, plus `tests/test_dsp_core/test_node_fault_containment.py` and `tests/test_audio/test_engine_fault_containment.py`).

### Expected Results:
- `comp` and `limiter` are absent from `locked_nodes` and present in `implemented_nodes`; the compiled graph order matches the chain of step 2.
- Every preset applies values identical to the backend catalog defaults (no drift between chips and the DSP), and macros/sliders update live audio through the single-writer command executor without clicks, stalls, or `settings.json` dirty-writes on preview.
- LUFS, true-peak, and headroom readouts refresh live from telemetry and never render `NaN`/`undefined` on silence (`--` placeholder until the first telemetry frame).
- The `dsp_health` pill follows `GET /api/state` `dsp_health` / `dsp_errors` exactly.

### Observed Verification Notes (`2026-12-04`)
- **Live Result**: **Verified by the user on the running server** (`.\.venv\Scripts\python.exe main.py -w 8765 -hl --test-env`) — `comp` / `limiter` unlocked and ran in the live graph, presets, sliders and ceiling chips matched the backend catalogs, the new `holdMs` / `autoRelease` / `detectMode` / `rmsWindowMs` / `sidechainHpfHz` controls responded, the LUFS and true-peak/headroom readouts updated live, the limiter reaction toggle switched modes, and the `dsp_health` pill displayed correctly. Reported outcome: *"working all perfectly"*.
- **Automated Companion**: `470 / 470` pytest passing on `main` at the same commit, including the `6` black-box `tests/test_api/test_m12_comp_and_limiter_api.py` contract tests, the `84`-array golden archive (`tests/golden/golden_vectors.npz`), the full-V4-chain CLI parity test, and the `--test-env` V4 chain smoke test.
- **Pending (2026-12-09)**: restart persistence (also Task 3-004) and a true `file://` open remain on the hardware checklist.
- **Not Yet Covered by This Pass**: the `comp` / `limiter` **Raw vs. Filtered A/B capture on `/review.html`** (Test Case 10 flow repeated with the M12 nodes in the chain), the `Scream Blocked` badge (`#ra-scream-blocked-badge`) flipping against live peaks, and the **`KD-005`** timing-geometry-under-flowing-audio re-test. All three moved to **Test Case 26** (deferred to `BACKLOG.md`, M12 finished 2026-12-13).

---

## 🧪 Test Case 17: Task 21-001A — Settings Export / Import Roundtrip on Live Hardware (M21, pulled forward)

**Objective**: Verify the manual settings transfer works against a running engine: `↓ Export Settings` downloads an **audio-only** JSON document named by the server, a hand-edited partial file imports **tolerantly** (only the fields the file mentions change; everything else keeps its current value), the import report states the disposition of every examined field, and a file written by a newer schema version is refused **whole** with nothing applied or persisted.

### Steps:
1. Launch the server and the workbench: `.\.venv\Scripts\python.exe main.py -w 8765 -hl --test-env`, open `http://localhost:8765`, hard-refresh with `Ctrl+Shift+R`, and tune a couple of values you can see — e.g. **Noise Gate** → `Threshold` in the `#ra-node-gate` popup, and **Settings** tab → **Buffer Size** → **OK** — so the stored document is visibly non-default.
2. **Export**: open the **Settings** tab → confirm the **Local Settings Storage** card (in a small window: the **Storage** tab) shows three buttons (`↓ Export Settings`, `↑ Import Settings`, `↺ Reset Defaults`) and that they are **enabled** (online). Click **↓ Export Settings** and note the success toast `↓ Exported simplyvoice-settings-v<schema>-YYYYMMDD.json`.
3. **Verify the file is audio-only**: open the downloaded file. It must contain `document_kind: "simplyvoice-settings"`, the current `schema_version` (`CURRENT_SCHEMA_VERSION` in `src/dsp_core/settings_version_constants/`; it is also in the file name), `app_version`, `exported_at_iso`, `sections: ["global","nodes","edges","positions"]`, and the four sections `global` / `nodes` / `graph` (`active_nodes` + `edges`) / `layout` (`node_positions`). It must contain **no `ui` key at all** and **no `graph.audition` key** — window geometry and which node you are monitoring are never exported.
4. **Hand-edit to the minimal file**: replace the whole file content with only a gate threshold change, e.g.
   ```json
   { "nodes": { "gate": { "params": { "thresh": -46.5 } } } }
   ```
   (no `schema_version`, no other section). Save it.
5. **Import**: click **↑ Import Settings**, pick the file. Read the **Settings Import Report** dialog: `Applied / Adjusted / Rejected / Skipped` chips, the notes list, and the rows grouped by node (a **Noise Gate** group with one row for the threshold → `applied`; the path `nodes.gate.params.thresh` is the tooltip of the setting's name). Confirm the toast reads `↑ Imported 1 applied · 0 adjusted · 0 rejected · 0 skipped`.
6. **Verify only the gate changed**: open the **Settings** tab and the `Noise Gate` popup → `Threshold` is the file's value; reopen the other node popups and look at the **Settings** tab → **every other value is unchanged** from step 1 (this is the merge-onto-current guarantee, not a reset to defaults). Confirm the **live** audio behaves at the new threshold and that `GET /api/settings` (or `curl.exe -s http://127.0.0.1:8765/api/settings`) reports the same merged document, i.e. it was persisted too.
7. **Out-of-range and unknown fields**: edit the file to
   ```json
   { "nodes": { "gate": { "params": { "thresh": -121.5, "bass": 3 } },
                "eq":   { "params": { "gain": 2 } } } }
   ```
   and import again. Expect (paths from the name tooltips) `nodes.gate.params.thresh` → **adjusted** to `-80.0` with the bound quoted in the reason, `nodes.gate.params.bass` → **rejected** (unrecognised key), `nodes.eq.params.gain` → **rejected** (unrecognised key), and the gate's *other* parameters untouched.
8. **Out-of-scope content is skipped, not applied**: import a copy of the raw `settings.json` (or re-add `"ui": { "window_width": 3000 }` and `"graph": { "audition": { "selected_ids": ["gate"] } }` to the file). Expect **skipped** rows for `ui` and `graph.audition` — and verify the browser window is *not* resized and your monitor/audition selection did **not** change.
9. **Future schema refusal**: set `"schema_version": 99` in a file and import it. Expect an error toast (`The settings were not imported. The file comes from a newer version of Simply Voice.`), HTTP `400`, the report showing a single `rejected` `schema_version` row, and — critically — **nothing else changed**: re-read `GET /api/settings` and confirm the document and the store revision (`revision` / `save_count`) are exactly what they were before the attempt.
10. **Offline state**: close the server and open the **Settings** tab. Both new buttons are **disabled** with the tooltip `The app is not running. Start it to export or import settings.`; clicking does nothing, no exception, no fake download.

### Expected Results:
- The export is a shareable, **audio-only** document; a re-import of an unedited export reports `clamped: 0` and `rejected: 0` and leaves the document identical apart from `exported_at_iso`.
- A partial file changes **exactly** the fields it names; absent sections and absent keys keep their current values (merge onto the live document, never onto factory defaults).
- Continuous numeric values clamp into the interval the owning node publishes and are reported `clamped` with `from`/`to`; discrete domains (block size, modes, enums, booleans) are reported `rejected` rather than snapped, because rounding `96` up to `128` would silently change latency.
- Unknown keys, unknown node ids and wrong types are **rejected** per field and never abort the file; one typo costs one field, not the import.
- The only whole-file refusal is a `schema_version` newer than the running build, and it changes nothing — not the live nodes, not the store, not the disk file.
- The report dialog's chip counts always equal the number of rows it can show, and closing it leaves the GUI consistent because the re-render uses the same hydration path as **Settings** → **OK**.

### Observed Verification Notes (`2026-12-04`)
- **Live Result**: **Verified by the user on the running server** (`.\.venv\Scripts\python.exe main.py -w 8765 -hl --test-env`) — the real settings were exported, a hand-edited **partial** file was imported, and the report was correct: only the intended value changed, the rest of the tuned chain was left alone, and the merged document persisted and reloaded. Reported outcome: the feature works as designed.
- **Automated Companion**: `522 / 522` pytest passing on `main` at the same commit, including the `14` live-HTTP `tests/test_api/test_settings_transfer_api.py` tests (export→import→export identity, verb/path guards, wire guards, live-rejection isolation), the `27` `tests/test_config/test_import_loader.py` merge-matrix/domain tests (with the `84`-key `DEFAULT_NODE_PARAMS` drift guard and the `not found`-token leak guard) and the `11` `tests/test_config/test_export_service.py` document/filename tests.
- **Not Yet Covered by This Pass**: the **restart** leg (step 6's "persisted and reloaded" claim) was confirmed through `GET /api/settings` rather than a full process restart, and the offline `file://` disabled-button state (step 10) was verified against an unreachable backend rather than a true `file://` open. Curated **named preset libraries** (`/api/presets`) do not exist yet — that is the remaining half of M21-001.


## 🧪 Test Case 18: Milestone 10 — High-Pass Filter (`hpf`) Sweep, Slope & Q on Live Hardware

**Objective**: Verify that `HighPassFilterNode` (`hpf`) is unlocked in `--test-env`, sits between `Echo Cancelling` and `Speech Gate`, removes low rumble without thinning the voice, and that cutoff sweeps, Q changes and slope changes stay click-free while solo-auditioning.

### Steps:
**A. Controls and sound**
1. Launch Simply Voice with `.\.venv\Scripts\python.exe main.py -w 8765 -hl --test-env` and hard-refresh the browser (`Ctrl+Shift+R`). Use headphones.
2. Confirm the canvas boots with **9 active nodes** in this order: **`Mic Input → Noise Gate → Echo Cancelling → High-Pass Filter → Speech Gate (VAD) → Graphic EQ → Peak Limiter → Compressor → Virtual Output`**, and that `High-Pass Filter` shows no lock badge. A chain saved earlier in `settings.json` is kept as it was; if `hpf` is missing from it: add the node with the round **+** button → **High-Pass Filter**, or start from a fresh config, and continue.
3. **Presets**: open the `High-Pass Filter` popup. The preset bar lists **`Mic Closer to Face · Rumble & Pop Cleanup (85 Hz, 18 dB/oct)`**, **`Mic Further from Face · Natural Body, Singing-Safe (65 Hz, 12 dB/oct)`** and **`Heavy Desk Vibrations / AC Rumble (110 Hz, 24 dB/oct)`**. Apply each one and confirm Cutoff and Slope update to the listed values.
4. **Rumble test**: with monitoring on (headphones button) and the node solo-auditioned, knock lightly on the desk or play a low hum (a phone tone generator at 40 Hz works). Toggle the node's bypass: the thump/hum must drop clearly when the filter is active, and normal speech must sound the same apart from slightly less boom.
5. **Cutoff sweep** (**Advanced** mode): while speaking continuously, drag **Cutoff** slowly from 20 Hz to 300 Hz and back, then flick it fast end to end. Listen for clicks, zipper noise or pops. A gradual thinning of the voice above roughly 150 Hz is expected; clicks are not.
6. **Slope changes**: while speaking, step **Slope** through `6 → 12 → 18 → 24 dB/oct` and back, then click quickly between two slopes several times. Each change must be a smooth ~20 ms blend with no click.
7. **Advanced Q**: switch to **Advanced**, set Slope `24 dB/oct`, Cutoff about 100 Hz, and drag **Q** from `0.5` to `2.0`. A gentle resonant bump near the cutoff is expected at high Q; there must be no ringing tail, no instability and no click while dragging. Switch back to **Basic**: the response returns to plain Butterworth (Q locked to 0.707) while the stored Q is kept for Advanced.
8. **Telemetry**: check that the node card / telemetry shows cutoff, slope and effective Q and that `is_slope_transitioning` only flashes during a slope change.

**B. Code review re-checks (2026-12-19). `KD-020`, `KD-021` and `KD-022` are fixed**
9. **Bypass (`KD-021`, `KD-023`)**: for each of `High-Pass Filter`, `Noise Gate`, `Compressor`, `Peak Limiter`, `Echo Cancelling`, `Speech Gate`, `Mic Input` and `Output` (with a gain other than 0 dB), with headphones and monitoring on. Also unwire one of them from the chain and wire it back in while the tone plays, and solo it off and on: no old sound may come back (`KD-024`):
   - **Thump**: play a steady 40 Hz tone near the mic (or hum low), switch the node off, stop the sound, wait 2 seconds, switch it on. Repeat 5 times.
   - **Click**: keep the tone playing and switch the node off and on 5 times, then click quickly several times.
   - **Speech**: keep talking and switch the node off and on 5 times.
10. **Slope set while stopped (`KD-020`)**, with a USB microphone: set Slope to `18 dB/oct` and let audio run for a few seconds. Unplug the microphone, wait for the toast "Microphone stream stopped", set Slope to `24 dB/oct`, then `6 dB/oct`, and plug the microphone back in. Play the 40 Hz tone and note its loudness. Now set Slope to `12 dB/oct` and back to `6 dB/oct` while audio runs and compare.
11. **Preset after high Q (`KD-022`)**: in **Advanced**, set Q to `2.0`, then pick the **Rumble & Pop Cleanup** preset.

**C. Settings and recording**
12. Set Cutoff `120 Hz`, Slope `24 dB/oct`, Q `1.5` in Advanced, click **OK**, restart the app and open the popup again.
13. Open the High-Pass popup (this auditions only this node), click **Rec Solo A/B**, speak and knock on the desk for 10 seconds, stop, click **Compare ↗** and compare both tracks in the **Compare** tab.

### Expected Results:
- `hpf` is in `implemented_nodes`, absent from `locked_nodes`, and the compiled order matches `input → gate → aec → hpf → speech_gate → eq → limiter → comp → output`.
- Presets apply exactly the cutoff and slope that their names show; the default is 85 Hz / 18 dB/oct.
- Rumble below the cutoff is audibly reduced; speech above ~150 Hz is unchanged at the 65 / 85 Hz presets.
- No audible clicks during cutoff sweeps, Q drags or slope changes (automated bounds: ≤ −45 dBFS HF click energy for sweeps, ≤ −50 dBFS for slope changes).
- Advanced Q never makes the filter unstable; Basic Mode always sounds like the Q = 0.707 response.
- **Step 9**: no thump, pop or click for any of the eight nodes. The sound changes smoothly, and the card shows the new state at once. Words are not cut; a very short dip in level (a few milliseconds) is possible with the Noise Gate, Compressor or Limiter because of their look-ahead.
- **Step 10**: the tone is equally loud before and after the slope is re-selected.
- **Step 11**: the Q readout returns to `0.707` and the voice has no bass bump near 85 Hz.
- **Step 12**: cutoff, slope, Q and Advanced mode are restored.
- **Step 13**: desk knocks are clearly weaker on Track B; speech is nearly unchanged.

### Observed Verification Notes
- **Automated Companion (2026-12-07)**: the 40 M10 tests in `docs/deck_data/plans/m10.json` pass, including `tests/test_dsp/test_highpass_transients.py` (phase-swept click bounds), `tests/test_api/test_m10_hpf_api.py` (`--test-env` chain, PUT / preview / 400 rollback), `tests/smoke/test_smoke_highpass.py` and the appended `node_hpf_*` golden vectors.
- **Code review (2026-12-19)**: [`docs/reviews/m10_code_review_2026-12-19.md`](./docs/reviews/m10_code_review_2026-12-19.md) added 28 test cases. All pass.
- **Bypass fix (2026-12-19, Task 10-002)**: automated checks for step 9 are T-BYP-01 to 22, for step 10 T-REV-03 and T-INT-05.
- **Live Result**: pending (to be run by the user on hardware).

---

## 🧪 Test Case 19 (PASSED — verified live by the user 2026-12-12): Task 6-004 — Monitor Output Device Selection (`KD-006`)

**Objective**: Verify that **Settings → Where You Hear Yourself** routes the live browser monitor to the chosen device, keeps it across restarts, and falls back cleanly.

### Steps:
1. Connect the Sony INZONE H9 and the Focusrite Scarlett 2i2. Launch `.\.venv\Scripts\python.exe main.py -w 8765 -hl` and open the webapp in **Chrome or Edge** (hard-refresh, `Ctrl+Shift+R`).
2. **MT-6004-01 Device list**: open the **Settings** tab (small window: **Devices**). If the note "The browser hides device names…" appears, click **Show device names** and allow microphone access. The dropdown must list `This page (the speakers Windows is using)` first, then your real outputs (INZONE H9, Scarlett 2i2, speakers) by their Windows names.
3. **MT-6004-02 Live switch**: switch monitoring on with the headphones button (plays on the OS default). Open Settings, choose the INZONE H9, press **OK**. The audio must move to the headset without toggling Monitor. Choose the Scarlett, OK: audio moves to the Scarlett headphone out. Choose the OS default option, OK: audio returns to the Windows default device.
4. **MT-6004-03 Persistence**: choose the INZONE, OK. Press the headphones button twice (off, then on): the start toast reads `… → <INZONE name>` and audio is on the headset. Reload the page and start Monitor again: still on the headset.
5. **MT-6004-04 Unplug fallback**: with Monitor on the INZONE, unplug its USB dongle. Audio continues on the OS default and one toast says the device was not found. Plug it back in: audio returns to the INZONE without touching Settings. Settings shows the INZONE selected again (while unplugged it shows `(not connected)`).
6. **MT-6004-05 Unsupported browser**: open the webapp in Firefox. The dropdown is disabled with the note "Choosing another device needs Chrome or Edge…", and Monitor plays on the OS default.
7. **MT-6004-06 Monitor during recording**: in Chrome with Monitor on the INZONE, click the round record button, record a few seconds, stop. Monitor keeps playing on the INZONE.

### Expected Results:
- The monitor always plays on the selected device when it is present, and on the OS default otherwise, with at most one notice per missing device.
- The saved value in `settings.json` (`global.monitor_device_name`) is the device's display name, and empty for the default output.
- No microphone permission prompt appears unless **Show device names** is clicked.

### Observed Verification Notes
- **Automated Companion (2026-12-08)**: `check:standards`, `typecheck` and `build` pass.
- **Live Result**: passed, verified live by the user on 2026-12-12.

---

## 🧪 Test Case 20: Task 21-002A — Stream the Main Output Into a Virtual Input

**Objective**: Verify that the master output reaches another app through an existing virtual cable, that devices can be added as virtual inputs, that the monitor can play straight from the server, and that monitor, cable and Rec A/B run together.

### Steps
1. Start `.\.venv\Scripts\python.exe main.py -w 8765 -hl --test-env` and open the workstation. Open the **Virtual Output** node (in Advanced mode: its **Routing** tab).
2. **Stream Into Virtual Input** shows `None` by default. The list contains only virtual-mic feeds (for example `CABLE Input`, `VoiceMeeter Input`, `SteelSeries Sonar - Microphone`, `Speakers (Steam Streaming Microphone)`), not Sonar Chat/Gaming/Media or Steam Streaming Speakers.
3. Select the cable. The status turns `Streaming · buffer ≈40 ms · drift … · dropouts 0`. In Discord, OBS or Zoom (or Windows Sound → Recording → the cable's virtual microphone → Listen), select the matching virtual microphone and speak: the processed voice arrives.
4. Speak for 5 minutes. `dropouts` stays at 0 or near 0 and the drift settles to a small constant.
5. Click **＋ Add a new virtual input…**. The large yellow notice is shown. Click a recording device: the red explanation and confirm button appear. Cancel. Click a playback device: it is flagged, selected, and shown as a chip with ✕. Click ✕: it disappears and the destination returns to None if it was selected.
6. **Settings → Where You Hear Yourself → Directly from the app**: pick your headphones, press **OK**, and then the headphones button. `ON (APP)` appears above the button and you hear yourself on the headphones. Close the browser tab: the monitor keeps playing.
7. With the browser monitor on and the cable streaming, press the record button. The monitor keeps playing, the cable keeps streaming, and the take saves normally.
8. While streaming, disable the cable device in Windows (Sound → Playback → Disable). Within about 2 s the status turns red (`The device stopped the stream…`). A few seconds later at most, a message says that others do not hear you and what to do, and the status bar shows **Notice**; a click on it names the virtual input. Re-enable the device and wait without pressing anything: streaming resumes on its own within about 30 s (automatic reconnect; **↻ Reconnect**, shown while the stream is stopped, does it at once). A message says that the virtual input runs again, and **Notice** goes away. Disable it again and restart the server: the status shows `Device not found` with the hint to press **↻ Refresh devices** and no **↻ Reconnect** button. Re-enable it and press **↻ Refresh devices**: streaming resumes without a restart.
9. AEC → reference device list: virtual inputs are not offered.
10. Low-rate microphone: select a 16 kHz input (for example a Bluetooth headset's Hands-Free mic) and stream into the cable for 2 minutes. `dropouts` stays at 0 and the buffer at about 40 ms.
11. Save any global setting (for example toggle a node and press OK in Settings), then reload the page: the destination is unchanged and still streaming. Press **Reset Defaults** on the **Settings** tab twice: the destination returns to None and streaming stops.

### Observed Verification Notes
- **Automated Companion (2026-12-08)**: Ruff, Pyrefly and pytest are clean. A live probe streamed into `Speakers (Steam Streaming Microphone)` at 19.2 ms fill with 0 under- or overruns.
- **Verification (2026-12-09)**: The live loopback into `Speakers (Steam Streaming Microphone)`, recorded from its capture side for four runs (100 s in total), settled at a 20 ± 1 ms fill within 10 s with no hard skips and a median 50–51 dB SNR over 50 ms windows. There were two underruns from stalls of the test's own producer thread, each recovered with one re-prime. Seven defects were fixed (plan §12).
- **Live Result**: pending (to be run by the user on hardware).

---

## 🧪 Test Case 21 (BACKLOG.md "Finish testing the speech gate and its hook (M13)"): Speech Gate `speech_gate` (Tasks 13-001, 13-001b, 13-001c, 13-001d) with a Real Microphone

**Objective**: Verify the neural speech gate in live use: speech opens it without clipping the first syllable, keyboard/finger transients do not, distant voice is rejected by the level gate, and a missing model degrades to the heuristic runner.

### Steps
1. Start `.\.venv\Scripts\python.exe main.py -w 8765 -hl --test-env`; confirm `Speech Gate` is on the canvas after the `High-Pass Filter`. Open its popup (Basic mode; tabs **Detection** and **Timing**).
2. With the Silero model present (`assets/models/silero_vad.onnx`), speak a sentence: the card strip turns green and the first syllable is audible (look-ahead default 120 ms, slider on the **Timing** tab; check 60, 120 and 200 ms).
3. Type loudly, snap fingers, click a mouse: the gate stays closed (Minimum Speech Time `onsetMs` default 40 ms; raise it if a transient opens the gate).
4. Speak from far away or quietly: with **Minimum Voice Level** (**Detection** tab) at −50 dBFS the gate stays closed; lower the value and confirm it then opens (Live Input Level meter).
5. **T-LAT-1**: record a take with **Rec Solo A/B** in the popup and open it with **Compare ↗** (**Compare** tab); confirm the first onset is not cut (target: 0-5 ms cut) at look-ahead 120 ms.
6. Rename `assets/models/silero_vad.onnx` and restart: the panel shows the heuristic runner / fault banner and audio keeps flowing ("Let my mic through"); `GET /api/health` shows `vad.model_present: false` and `vad.nodes[].model_loaded: false`.
7. Press **Download Silero Model** in the panel (on the **Model** tab while the model is missing; Task 13-001d) and, while the row shows `Downloading…` with the size, **Cancel Download**: the row shows `Not installed` again and no model file stays. The file is small; a download that is complete already is still used, then rename the file again.
8. Press **Download Silero Model** and, while it runs, send `curl.exe -sS -i -X POST http://127.0.0.1:8765/api/models/silero/download` from a terminal: HTTP 409, no second download (a second tab shows **Cancel Download**, which would end the download). Then the row shows `Installed (2.1 MB)`, the card backend switches from `heuristic` to `silero_onnx` **without restarting** audio and `assets/models/LICENSE-silero-vad` exists.
9. `curl.exe -sS http://127.0.0.1:8765/api/health` contains the additive `vad` block (`nodes`, `any_fault`, `model_present`); existing keys are unchanged.

### Expected Results
- No audible clipping of speech onsets, no clicks at gate edges, downstream nodes see silence when closed (GATE mode).
- With the fastest look-ahead options the look-aheads of the speech gate, compressor and limiter add up to 80 ms or less. The **Total delay** in the status bar is larger: AI Denoise, the other filters, the waiting sound and the devices come on top.

### Observed Verification Notes
- **Automated Companion (2026-12-09)**: speech-gate unit, integration and API tests pass (698 passed / 11 skipped suite).
- **Live Result**: pending (to be run by the user on hardware).

---

## 🧪 Test Case 22 (BACKLOG.md "Finish testing telemetry and logging" — M04 finished 2026-12-12, Task 4-001/4-002): Live Telemetry Stream in the Browser

**Objective**: Verify the SSE telemetry stream feeds the meters at ~30 Hz and falls back to polling. *Implemented 2026-12-10 (`docs/plans/m04_telemetry_stream_plan.md` v3.0, automated tests green, `curl` smoke verified); the browser behaviour below is not yet verified on your machine.*

### Steps
1. Restart `main.py` and hard-reload the page (Ctrl+F5). Open the workstation; in DevTools → Network confirm one `GET /api/telemetry/stream` (type `eventsource`) and no 160 ms `/api/telemetry/snapshot` polling.
2. Speak: meters move smoothly (30 times a second); background the tab and return: meters resume without a burst.
3. Stop the stream server-side (or block the request): the client falls back to polling within ~3 errors and retries the stream every 10 s.
4. Open 8 tabs, then a 9th: the 9th receives HTTP 503 for the stream and still works through polling.
5. `curl.exe -sS -o NUL -w "%{http_code}" -H "Host: evil.example" http://127.0.0.1:8765/api/telemetry/stream` prints `403`; the normal stream response carries no `Access-Control-Allow-Origin` header.
6. Stop `main.py` (Ctrl+C) with the page open: the server exits within ~1 s, the page falls back to the offline badge.

---

## 🧪 Test Case 23 (BACKLOG.md "Finish testing the speech gate hook (M13)", Task 13-003): VAD Push Hook for External Push-to-Talk

**Objective**: Verify multi-client SSE edges, release alignment and fail-safe release. *Implemented 2026-12-17 (`docs/plans/m13_003_vad_hook_plan.md` v2.0 as-built, automated tests green incl. fan-out latency < 100 ms, slow-client isolation, forced release on shutdown); the live behaviour with your speech and a real push-to-talk client is not yet verified.*

### Steps
1. `curl.exe -N http://127.0.0.1:8765/api/hooks/vad/stream` in two terminals: each prints `event: snapshot` first, then (a `: ping` comment every second when idle). Speak: both receive identical `event: vad` frames (same `id`/`seq`), `active:true` at decision time (free look-ahead) and `active:false` after look-ahead + release.
2. `Invoke-RestMethod -Method Post -ContentType application/json -Body '{"active":true,"hold_ms":500}' -Uri http://127.0.0.1:8765/api/hooks/vad/test`: both clients receive `active:true` (reason `test`) and 500 ms later `active:false`. `hold_ms` outside 0-5000 or a non-boolean `active` returns HTTP 400.
3. Bypass the speech gate while speaking, and in a second run remove it from the chain while speaking, and a client is connected: an `active:false` frame arrives (reason `bypass`); a push-to-talk key never sticks. Stop `main.py` while `active:true` was last: the client still receives `active:false` before the stream closes.
4. `GET /api/hooks/vad/status` lists the node with `active, probability, state, backend, model_loaded, vad_fault, clients`; the speech gate panel shows the same client count.
5. `curl.exe -sS -o NUL -w "%{http_code}" -H "Host: evil.example" http://127.0.0.1:8765/api/hooks/vad/status` prints `403`; the stream response has no `Access-Control-Allow-Origin` header; a 9th concurrent stream client gets HTTP 503.

---

## 🧪 Test Case 24 (BACKLOG.md "Finish testing telemetry and logging" — M04 finished 2026-12-12, Task 4-003): Static Runtime Log & Debug Probes on Live Hardware

**Objective**: Verify the static `RuntimeLog` (RAM buffer, 10 s sync, final push at exit; severity filter with and without `--dev`), DSP-library entries reaching it, and the `--telemetry` trace and on-request captures in the untracked `debug_probes/` directory. *Implemented 2026-12-10 (`docs/plans/m04_003_debug_probes_plan.md` v1.2, automated tests green, live smoke on a scratch instance: capture of `raw`/`input`/`output` with real microphone audio); the full procedure below is not yet verified by you.*

> ⚠️ `--telemetry` is **EXPERIMENTAL - SAFETY NOT GUARANTEED - USE AT YOUR OWN RISK**: it adds work to the audio path, uses up to ~460 MB RAM per capture (5 minutes with 8 taps) and writes recordings of your voice and room unencrypted to disk. Run this test only on a development machine.

### Steps
1. Start `.\.venv\Scripts\python.exe main.py -w 8765 -hl --test-env --dev --telemetry`. The console shows the telemetry risk banner and one line per active probe with its path; `GET /api/debug/status` lists the flags, the log path, `telemetry_warning` and the allowed hosts.
2. In the workstation change a gate threshold, rewire one edge and solo a node. Within ~10 s `debug_probes/logs/run-*.log` contains `INFO` lines for `NODE`, `GRAPH` and `AUDITION` in the standard layout (`time.ms LEVEL [thread] CATEGORY location - message | fields`), in time order; telemetry snapshot polling does not appear. `GET /api/debug/log/tail/20` shows them immediately (forces a sync).
3. Unplug and replug the input device (or switch it in the UI): `ENGINE` / `DEVICE` entries appear after the next sync.
4. In a second PowerShell window set a mark, speak for 5 s, then ask for a capture:
   ```powershell
   Invoke-RestMethod -Method Post -ContentType application/json -Body '{"note":"repro start"}' -Uri http://127.0.0.1:8765/api/debug/mark
   Invoke-RestMethod -Method Post -ContentType application/json -Body '{"taps":["raw","gate","output"],"seconds":5,"label":"tc24"}' -Uri http://127.0.0.1:8765/api/debug/samples
   ```
   The second answer contains the id of the capture. `GET /api/debug/samples/<id>` turns `DONE`; `debug_probes/samples/<id>/` holds `raw.wav`, `gate.wav`, `output.wav` (float32, play correctly) and `manifest.json` with settings, telemetry, the log window including the mark, and the risk notice.
5. During the capture, audio has no new dropouts (ring overrun/underrun counters unchanged in `/api/telemetry/snapshot`).
6. `debug_probes/telemetry/run-*.jsonl` grows at about 10 lines per second.
6b. Quality of the evidence: in the log find `engine baseline`, `audio devices` (your input device, host API, master and monitor output, buffer, sample rate) and one `output sink master` / `monitor` line; every timestamp ends with the UTC offset (e.g. `+0100`) and matches the trace's UTC `t` after conversion. Switch the input device in the UI: an `audio devices changed` entry shows old and new. Open and close the gate by speaking: `gate opened` / `gate closed` and `speech gate opened` / `speech gate closed` INFO entries appear with the envelope, threshold and speech probability, each stamped with the time it happened (not all with the same drain time). Run a GC-heavy action or a busy browser tab: `garbage collector paused all Python threads` (2 ms or more) and `process CPU high` warnings appear, and each trace line has a `load` block. Under heavy load (e.g. a browser video) any `DSP deadline missed` entry lists the worst block and headroom; `max_dsp_us` and `deadline_miss_count` are in the trace and `GET /api/telemetry/snapshot`. Request a capture, then check the manifest's `log_excerpt` includes your earlier parameter changes (30 s pre-roll) and the log has a `capture DONE: <id>` entry.
6a. *(Optional, developer only)* make a node fail: temporarily add `raise RuntimeError("manual fault")` at the top of a node's `m_process_core`, restart, and use the workstation: within ~10 s the log holds a `DSP` `ERROR` entry with the node id and the full traceback, a breaker-trip entry after 8 failed blocks, and a 'suppressed N similar events' line instead of a flood. Remove the line afterwards. The same path is covered by `tests/test_diagnostics/test_dsp_event_drain.py`.
7. Press Ctrl+C: the last entries (including the shutdown) are in the log file (final push).
8. Restart without flags and use the app normally: no new log file appears unless an error or debug entry is written; `/api/debug/status` returns 404; `git status` shows `debug_probes/` ignored.

---

## 🧪 Test Case 25 (BACKLOG.md — `KD-017` finished 2026-12-12): Microphone Unplug and Replug Recovery

**Setup**: start the app as usual (`.\run.ps1 --test-env`) with a USB microphone selected, open the workstation and start monitoring so you can hear the mic.

1. Unplug the microphone. Within about 6 s an error toast says "Microphone stream stopped. Reconnecting…", and `GET /api/health` shows `engine_status: "INPUT_LOST"`.
2. Wait 30 s with the mic unplugged: the app stays responsive, the output devices keep working, and no error dialog or traceback appears.
3. Plug the microphone back in, into a different USB port if possible (Windows may give it a new device index). Within about 30 s (the retry interval grows to 30 s while the mic is away) a toast says "Microphone reconnected", `engine_status` is `RUNNING` again, and the meters and monitor show your voice without restarting the app.
4. Repeat steps 1 and 3 twice in a row: each cycle recovers.
5. With `--dev`, the runtime log shows `Microphone stopped delivering audio` and `Microphone reconnected` `DEVICE` entries with the device name and new index.
6. **Refresh button (`KD-011`, `KD-007`)**: with audio running, open the **Virtual Output** popup (in Advanced mode: **Routing** tab) and press **↻ Refresh devices**. Audio pauses for a moment and comes back on the same microphone by itself (no error toast, `engine_status` returns to `RUNNING`). Connect a virtual cable or a USB device first and it shows up in the list afterwards.


---

## 🧪 Test Case 26 (BACKLOG.md — M12 finished 2026-12-13): Compressor & Limiter A/B Captures, `Scream Blocked` Badge and `KD-005` Live Re-test

**Objective**: The hands-on leftovers of Test Case 16: hear and measure `comp` and `limiter` on real audio, see the Basic-mode `Scream Blocked` badge react to real peaks, and confirm that changing limiter timing while audio flows never lets a peak through the ceiling (`KD-005`, fixed in code).

**Setup**: start the app with `.\run.ps1 --test-env` and open `http://127.0.0.1:8765`. Use **headphones** for the monitor (part D is loud). The chain is `input -> gate -> aec -> … -> limiter -> comp -> output`.

### Steps:
**A. Compressor A/B (Raw vs. Compressed)**
1. Open **Compressor**, pick the preset **Uniform Vocal**, click **OK**.
2. Click the **Compressor** card again. While its popup is open it is the auditioned node (Track B records the audio right after it).
3. Click **Rec Solo A/B** in the popup header, then say one sentence in a **whisper**, one at **normal** volume and one **loudly** (about 10 s in total). Click the button again (**Stop**).
4. Click **Compare ↗** (**Compare** tab) and play the take; switch between A and B with `T`.

**B. Limiter A/B (Raw vs. Limited)**
5. Open the **Peak Limiter**, pick **Gamer Scream Shield** (ceiling **-1.0 dBFS**), click **OK**.
6. Open **Mic Input** and raise **Microphone gain** to **+12 dB** so loud speech goes over full scale. Click **OK**.
7. Open the **Peak Limiter** again, click **Rec Solo A/B**, shout or clap near the mic a few times, then click **Stop** and **Compare ↗**.

**C. `Scream Blocked` badge** (keep Microphone gain at +12 dB)
8. Open the **Peak Limiter** in **Basic** mode and watch the badge in the **Scream Guard** card (above the tabs, or on the **Live** tab) while you speak quietly, then shout.
9. Click the **Headphones (-3.0 dBFS)** ceiling chip and shout again.

**D. `KD-005` live re-test** (keep Microphone gain at +12 dB, keep making loud sound: talk loudly, clap, or play loud music near the mic)
10. Switch the Limiter popup to **Advanced**. While the sound keeps going, open the **Timing** tab, drag **Look-ahead** from 0.5 to 5.0 ms and back several times, drag **Peak Hold Time** from 0 to 5 ms and back, then switch to Basic and click **Fast** / **Smooth** back and forth about 10 times.
11. Watch the **Output True Peak** pill in **Live Limiter Telemetry** and **All OK** in the status bar the whole time.
12. Optional: repeat step 10 while a **Rec Solo A/B** take of the limiter is recording, then check Track B in the **Compare** tab.
13. Set **Mic Input → Microphone gain** back to your normal value and click **OK**.

### Expected Results:
- **A**: on Track B the loud sentence is clearly quieter than on Track A and the whisper is a little louder, so the three sentences sound more even. **Loudest Moment** is negative. No pumping or clicks.
- **B**: Track B's **Peak dBFS** is at or below **-1.0** (at most about -0.9 because of rounding) while Track A is much higher. Zoomed in, the Track B waveform has no flat, squared-off tops (no hard clipping), and it sounds like a level cap, not distortion.
- **C**: quiet speech shows **● Below the ceiling**. Each shout lights **🛡️ Scream Blocked (-X dB)** with the gain reduction in dB and returns to Below the ceiling afterwards. With the -3.0 chip the badge lights more easily and the ceiling marker moves left. The live card LED shows **LIMITING** during shouts.
- **D**: **Output True Peak** never reads above the ceiling (-1.0 or -3.0 dBTP). Each timing change can cause a very short dip (about 5 ms fade out and in), but no tick, crack or burst. The status bar stays **All OK** and audio never stops. In the optional recording, Track B's Peak stays at or below the ceiling.

### Observed Verification Notes
- **Live Result**: pending (deferred to `BACKLOG.md`, "Finish testing compressor and limiter (M12)").

---

## Test Case 27 (M16): AI Denoise panel, model download and Inworld runtime

**Part A (panel, download, Inworld install)**
Setup already downloads the DPDFNet and FastEnhancer models. For the steps that need a missing model or the **Download** button, first move one model file out of `assets/models/` (without running setup or `run.ps1` afterwards, which would fetch it again).
0. First start with older settings: a message says that your settings were updated and names the kept file. Your devices, chain and other nodes are unchanged, and the first-start question does not appear.
1. Start with `.venv\Scripts\python.exe main.py -w 8765 -hl`, add or open **AI Denoise**. Without a model the status says noise removal is not active yet. **Run noise removal on** (tab **Processing**) lists your processor and each graphics card by name.
2. Switch Basic / Advanced, pick each strength button and engine, press **OK**, reload the page: the choices are still there.
3. Press **Download** on a model (tab **Models**): it shows **Installed** afterwards.
   **Noise removal goes before my game** appears only when noise removal runs on the card your games use. It is ticked for Inworld and FastEnhancer-M, not for FastEnhancer-S. The **Settings** tab keeps **Warn me when a game starts…** (switch it, press **OK**) after a reload.
4. Optional, NVIDIA only: `.\run.ps1 install-inworld`, then reopen the panel (Advanced): Inworld shows as installed. `.\run.ps1 remove-inworld` removes it.

**Part B (noise removal)**
1. Add **AI Denoise** with the round **+** button (it lands directly after the speech gate) and download a model. Within a few seconds the panel says **Running DPDFNet-8** (or the model you chose) without a restart.
2. Speak with a fan or keyboard running and listen on headphones. Compare **Natural** and **Maximum**, switch the node off and on: no clicks, and your voice keeps its level.
3. Note **Processing time** and **Late audio** in the panel (Advanced mode, live card above the tabs or on the **Live** tab) and **Estimated filter delay** at the bottom of the panel. Late audio should stay near 0%.
4. Pick another engine and press **OK**. The app restarts by itself, the page says **The app restarted**, and the new model runs. Pick another engine and press **Cancel**: nothing restarts.
5. Repeat step 2 with Inworld if it is installed.

**Part C (a real game)**
1. Run FastEnhancer-M or Inworld on the card that drives your main screen and start a game. The warning appears once in the top right corner. The game keeps the focus. **Dismiss** counts down from 30 and the window closes at 0. Alt+Tab out and back: it does not come again.
2. Try **Ctrl+Shift+F9** (dismiss). Restart the game and try **Ctrl+Shift+F10**: the app comes back with FastEnhancer-S.
3. Switch back to the larger model, start the game and try **Ctrl+Shift+F11**: no more warnings, and **Warn me when a game starts…** on the **Settings** tab is off, also in a page that was open all along.
4. In a demanding scene, note the game's frame rate and the **Late** value with **Noise removal goes before my game** on and off. If neither changes, the option gets removed.

### Observed Verification Notes
- **Live Result**: pending (deferred to `BACKLOG.md`).

## Test Case 28 (M16): six people, six scenarios

Written for the plan [`docs/plans/m16_people_first_denoise_plan.md`](./docs/plans/m16_people_first_denoise_plan.md); the automated tests pass; these scenarios are still open. The profile names in the app differ slightly; the table gives the plan's names. The people are described in [`docs/USER_STORIES.md`](./docs/USER_STORIES.md). Use a similar computer if you do not have the exact one, and write down which. In every scenario, record a short clip with the app off and one with it on.

| # | Set up | Do | Passes when |
|---|---|---|---|
| 28.1 League player | Four-core PC or laptop, cheap microphone, television on in the next room. Profile **Light gaming** | Play one League match in a Discord call: talk for ten minutes, stay silent for ten | Average frame rate drops by at most 2%; the graphics card does no work for the app; processor use falls to almost nothing while silent; friends understand everything |
| 28.2 Cinematic streamer | Quiet room, good microphone, story game at maximum graphics, OBS in 4K. Profile **Studio streaming** | Read a calm text, whisper a line, laugh; stream for 30 minutes | OBS drops no extra frames; in a blind comparison of five clip pairs, listeners do not name the processed one more often than by chance; voice and picture match |
| 28.3 Discord streamer | USB microphone, mechanical keyboard, competitive game, 1440p Discord stream. Profile **Game streaming** | Play three rounds with the app off, three with it on | Average and lowest 1% frame rates within 2%; no keyboard between sentences; words spoken while typing stay complete |
| 28.4 Headset gamer | Ryzen 5 7600X and RX 7600 or similar, headset microphone, fan running. Profile **Noisy headset** | Whisper ten sentences, speak normally, shout five times; repeat with Discord's Krisp and our app off | The listener writes down at least nine of ten whispered sentences correctly, and no fewer than with Krisp; shouting is not painful or distorted; the fan is gone |
| 28.5 Meeting engineer | Meeting-room microphone one metre away, loudspeakers on, Inventor or another CAD program. Profile **Meetings** | Read 20 part numbers and dimensions while turning a 3D model; let the other side talk at the same time | The listener writes down at least 19 of 20 correctly; the other side hears no echo of itself; turning the model feels as smooth as without the app |
| 28.6 Therapist | Mac if available, else any PC; webcam microphone, then Bluetooth earbuds. Profile **Calls and care** | Hold a 50-minute video call with pauses and soft speech | No drop-outs, no cut-off beginnings or endings; soft speech stays complete; the app suggests another microphone for the earbuds; no recording is saved |

**Sleep while silent (all scenarios).** With the speech gate before AI Denoise:
1. Say "Stop." and be silent. The word ends naturally, then the panel says **Resting while you are silent**.
2. After ten seconds say "Pack it up." The first sound is complete and not noisier than the rest. If it is noisier, write that down: the plan has a second method ready.
3. Move AI Denoise in front of the speech gate, or set the gate to observe. The panel never says it is resting.

**Where noise removal runs (repeat the matching scenario on each device the PC has).**

| Device | Scenario | Passes when |
|---|---|---|
| Second graphics card | 28.2 with Inworld or FastEnhancer-M on it | the main card's load is the same as without the app; no game warning appears |
| Gaming card, light model | 28.3 with FastEnhancer-S | graphics load for noise removal at most 5%; note the frame rate next to the processor result |
| Built-in graphics while a game runs | 28.4 with FastEnhancer-M | the game's frame rate stays within 2%; Late stays below 0.1% |
| Professional card, Intel built-in graphics, Intel NPU | 28.5 with FastEnhancer-M on each | Late stays below 0.1%; turning the 3D model feels the same; keyboard noise is gone |
| Mac graphics | 28.6 with Inworld | Late stays below 0.1% for 50 minutes; the Mac stays quiet |
| Device removed | choose the second card or NPU, take it away or disable it, start the app | the processor takes over and the panel says so |

### Observed Verification Notes
- **Live Result**: not run yet (see `BACKLOG.md`).

---

## 🧪 Test Case 29 (BACKLOG.md "Finish testing the visual equalizer (M14)", Task 14-001): Visual Equalizer by Ear and Hand

1. Start the app, connect headphones and open the **Graphic EQ** popup while speaking. All points start at 0 dB.
2. Drag single points up and down. The sound follows during the drag, without clicks.
3. Drag the first point to the bottom (tag **HP**), the last (**LP**) and a middle one (**CUT**). Those bands
   become inaudible and are shaded.
4. Switch **Bands** between 7, 10, 15 and a typed number from 3 to 32. The curve shape stays.
5. In Advanced mode try all six curve types; with tangent handles, drag a handle. Unlock **Lock frequency** and move a
   point sideways. Focus and leave a frequency box: its value does not change.
6. Move **Output gain**, pick each preset, then Cancel: the earlier sound returns. Press **OK**, restart, reopen: the
   settings are kept.

### Observed Verification Notes
- **Live Result**: pending.

---

## 🧪 Test Case 30 (BACKLOG.md "Finish testing the live spectrum (M15)", Task 15-001): Live Spectrum Behind the Curve

1. Start the app and open the **Graphic EQ** popup while speaking. A cyan area moves with your voice behind the
   curve; a thin gray line shows the level before the equalizer.
2. Stop speaking. Both sink smoothly to the bottom. Judge the speed: not nervous, not sluggish.
3. Raise a point by 12 dB where your voice is strong. The cyan area rises above the gray line there.
4. Press **View A/B**: the gray line disappears. Press **Spectrum**: the whole picture disappears and the
   equalizer keeps working.
5. Close and reopen the popup, then reload the page. Both buttons keep their last state.
6. Make the window as small as it goes. The popup header stays on one line.
7. Listen for a minute with the popup open. The sound has no clicks or dropouts.

### Observed Verification Notes
- **Live Result**: pending.

---

## 🧪 Test Case 31 (BACKLOG.md "Listen to the equalizer voice presets", Task 14-002): Voice Presets

1. Open the **Graphic EQ** popup, speak and choose each preset. Each sounds like its name, without clicks.
2. Radio Host, Voice Clarity, ASMR, For Extreme Voices: switch **Pitch configuration**. Repeat with a low and a high voice.
3. Move a point: the list shows Custom. Move Output gain: the preset stays.
4. Save the curve as a preset, rename it, restart the app: it is still there. Delete it: the sound stays.
5. Hide a preset. In Advanced mode, Show again brings it back. Flat cannot be hidden.
6. **Settings** tab, **Reset Defaults**, then **Really reset?**: your own presets are still in the list.

### Observed Verification Notes
- **Live Result**: pending.

---

## 🧪 Test Case 32 (BACKLOG.md "Try the new look by hand (M-GUI)"): New GUI and the Name Simply Voice

Use your normal settings (no `--config-dir`, no `--test-env`). Before the first start, note a few values you set yourself in the old version: microphone, buffer size, one or two node settings, your own equalizer presets.

**Part A, first start with your real settings** (Task GUI-001)
1. Start the app and open the page. The name **Simply Voice** is in the title bar.
2. Compare the noted values on the **Settings** tab and in the node dialogs. **Local Settings Storage** shows a path in `%LOCALAPPDATA%\SimplyVoice` (Linux and macOS: `~/.SimplyVoice`), and the old folder is still there, unchanged.

**Part B, three window sizes** (Task GUI-002)

3. Open each tab (**Graph view**, **Stats**, **Settings**, **Compare**) at 720 x 480 (**Small window** in the title bar), 1200 x 800 (**Normal size**) and 1600 x 900 (**Large window**). Nothing is cut off and the text is readable. In the small window, **Settings** shows five tabs (four while the app sends no hardware report: **Your PC** is missing then) and **Compare** has **Sound** and **Details**.
4. On **Stats**, speak: the numbers move. Switch a node off: its numbers become a dash.
5. On **Settings**, change a value, look at another tab and come back: the change waits. **Cancel** discards it, **OK** keeps it.

6. With a microphone and a virtual cable running, **Total delay** in the status bar shows a number. A longer **Look-ahead** in the Speech Gate raises it by the same amount within 5 seconds. At a first start (no saved settings), once a setup is chosen in **What do you mostly do?** and applied, the window says to choose a virtual input under **Virtual Output** (`#ra-profile-no-stream`) while none is streaming; with one streaming, `#ra-profile-delay` shows the same number. Resting the mouse on a name in **Stats** explains it.

**Part C, nodes and the right-click menu** (Task GUI-003)

7. Open every node in **Basic** and in **Advanced** and look at every tab, at 720 x 480 and 1200 x 800. No dialog needs scrolling, and every control works.
8. Right-click a card: **Open settings**, **Turn off** / **Turn on**, **Add to monitor** / **Remove from monitor**, **Disconnect** and **Remove** do what they say (Mic Input and Virtual Output have no **Remove**).
9. Right-click the empty graph: **Add filter**, **Auto-Arrange** and **Reset Wires** (it asks first) work. Add a removed node again with the round **+** button.

**Part D, compare a real take** (Task GUI-004)

10. Switch monitoring on, record a few seconds with the round record button and open **Compare**.
11. Press **Play**: the monitor pauses while the take plays. `A`, `B`, `T`, `Space` and `L` work. Open the **Graph view**: playback stops and the monitor comes back.
12. Open `http://127.0.0.1:8765/review.html`: it lands on the **Compare** tab.

### Observed Verification Notes
- **Live Result**: pending (deferred to `BACKLOG.md`).

---

## 🧪 Test Case 33 (BACKLOG.md "Try the setup paths on real computers", Task 21-006): Setup Paths and Built Pages

Use a computer, or a fresh virtual machine, on which Python 3.12–3.14 and Node.js are **not** installed. Clone the repository into a new folder for each part.

**Part A, Windows with winget**

1. Open PowerShell in the folder and run `.\run.ps1 --test-env`. Setup lists Python and Node.js as missing and asks how to go on.
2. Type `m`: it lists both with the needed version and the download page, and nothing is installed. Start again and type `i`.
3. winget asks about its terms in the same window. Accept them; confirm the Windows question for Node.js.
4. Without a new terminal, setup finds both, finishes, and the app starts. Open http://127.0.0.1:8765/.

**Part B, Linux** (each of Debian or Ubuntu, Fedora, Arch, openSUSE that you have)

5. Run `./setup.sh` in a terminal and type `i`: it names `sudo ./setup.sh --install` and the manual list, and stops.
6. Run `sudo ./setup.sh --install`: one overview of the packages, no further question. If Node.js of the distribution is too old, setup says so and names nodejs.org.
7. `ls -ld .venv .run frontend/node_modules frontend/webapp/dist assets/models`: everything belongs to you, not to root.

**Part C, Mac**

8. Without Homebrew, `./setup.sh --install` names https://brew.sh/. With it, Python and Node.js are installed without sudo. `sudo ./setup.sh --install` is refused.

**Part D, Docker on a Linux desktop**

9. Make a virtual cable: `pactl load-module module-null-sink sink_name=voice_cable sink_properties=device.description=VoiceCable`.
10. Run `./setup.sh --docker`. Choose your microphone, press Enter for the ANC microphone, choose VoiceCable. The app starts.
11. Open the page and speak: the input meter moves. **Settings** shows `microphone` as input and `virtual_cable` as output.
12. Record from "Monitor of VoiceCable" in another program: you hear the processed voice, without dropouts for five minutes. With dropouts, note the buffer size on **Settings** and try 512 and 1024. The microphone still works in other programs at the same time.
13. `docker compose stop app`, then `docker compose up -d app`: the choice is kept. Log out and in again, start again: sound works.

**Part E, the page after an update** (any computer)

14. Change a text in `frontend/webapp/src` and run `.\run.ps1 restart` (`./run.sh restart`): the page shows it after a reload. A second restart does not build again.
15. Break a file there and restart: a warning with the reason, and the app runs with the earlier page. Take the change back.
16. During the first minute after a start with changed Python code, listen to the monitor: the build of the documentation deck in the background causes no dropouts.

### Observed Verification Notes
- **Live Result**: pending (deferred to `BACKLOG.md`).

---

## 🧪 Test Case 34 (BACKLOG.md "Hear and see the review fixes in the running app"): After the Review Fixes

Nobody has heard or seen these in the running app yet; the automated tests cover them with stand-ins. Start with `.\.venv\Scripts\python.exe main.py -w 8765 -hl --dev`, use your headset and keep the volume low at first.

1. **Monitor with a chosen device**: on **Settings** pick your headset under **Where You Hear Yourself**, press **OK** and switch **Monitor** on. You hear yourself on that device only, also after a reload of the page.
2. **A take in Compare**: record about ten seconds, open it on **Compare**, play it, switch A and B. Both sound whole, the play line runs smoothly, and another take can be deleted while it plays.
3. **Gate with a fan starting**: in the Noise Gate (Advanced) set **Level Detector Mode** to Peak with **Auto Floor Guard** on, stay quiet and switch a fan on. After a few seconds the gate closes again, and your speech still opens it.
4. **First Solo**: shortly after the start, solo one node at a time, also the Speech Gate and AI Denoise. No click, no hole in the master output (listen in OBS or a recorder on the virtual cable).
5. **Later Solo**: solo the same nodes again, change between them, leave Solo, change the buffer size while soloed. No click, no old sound from before.
6. **Headset off and on**: unplug the headset, wait for "Microphone stream stopped", plug it in again. The microphone and the monitor come back.
7. **Buffer size change**: with the monitor on and a virtual input streaming, save another **Buffer Size (Latency)** and switch back. Sound returns both times and the dropout number stays still afterwards.
8. **Setup change**: on **Settings** choose a setup under **Set Up Everything at Once**, press **OK**, then another and the first again; do the same with a speech gate preset. The same choice gives the same values and the same sound. Change a filter: **Settings** then shows **Custom**.
9. **Damaged settings notice**: stop the app, copy `settings.json` somewhere else, delete a closing brace in the original and start again. A message names the copy of the damaged file and says which settings are used. Put your file back afterwards.
10. **Sound beside a game**: Task Manager (Details) shows the app's `python.exe` at priority **High**. Start a game that fills the processor, keep the web page open on **Stats**, and record `CABLE Output` in another program while you talk for a few minutes. No bursts of clicks in the recording, and the game runs as smoothly as without the app.

### Observed Verification Notes
- **Live Result**: pending (deferred to `BACKLOG.md`).
