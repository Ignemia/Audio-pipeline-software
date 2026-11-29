# ResonantAudio — Manual Testing Plan (Phase 1 & Phase 2)

This document provides step-by-step manual testing verification procedures covering **Phase 1 (M01–M02)** and **Phase 2 (M05–M08)**:
1. Virtual environment and full 62-test automated pytest suite.
2. CLI launcher flags (`--http`, `-w`, `-h`, `--http-host`, `-hh`, `--headless`, `--no-gui`, `-hl`).
3. Embedded HTTP server serving the live interactive web GUI (`design/mockup/`) and `/review.html`.
4. Real WASAPI microphone discovery, live in-browser Web Audio monitoring, and buffer preset switching (`64`/`128`/`256`).
5. Dynamic DAG rewiring, cycle rejection, 4-mode Click-to-Audition (incl. Shift-Click multi-node).
6. Dual-Track A/B Recording (auto-muting live monitoring) and side-by-side waveform review on `/review.html`.

---

## 📋 Test Matrix & Prerequisites

### Prerequisites
- Python 3.10+ (Current environment: Python 3.12 64-bit)
- PowerShell or Windows Command Prompt
- Any modern web browser (Edge, Chrome, Firefox)
- Terminal location: `F:\Projects\Audio pipeline software`

---

## 🧪 Test Case 1: Automated Test Suite Sanity Check

**Objective**: Verify all 62 automated unit, integration, concurrency, and black-box API tests pass cleanly with zero warnings.

### Steps:
```powershell
.\.venv\Scripts\pytest.exe
```

### Expected Results:
- Output shows `62 passed`.
- All Phase 1 & Phase 2 suites pass:
  - `tests/test_api/test_server.py`, `tests/test_api/test_phase2_api.py`
  - `tests/test_audio/test_devices.py`, `test_ring_buffer.py`, `test_recorder.py`, `test_engine.py`
  - `tests/test_dsp/test_base.py`, `test_resampler.py`, `test_graph.py`, `test_pipeline.py`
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

**Objective**: Launch the server in headless daemon mode and verify that the interactive mockup workstation loads and functions in the browser.

### Steps:
1. Open PowerShell and run:
   ```powershell
   .\.venv\Scripts\python.exe main.py -w 8765 -hl
   ```
2. Observe terminal console output:
   ```
   [ResonantAudio] HTTP Server successfully started at http://127.0.0.1:8765 serving F:\Projects\Audio pipeline software\design\mockup
   [ResonantAudio] Running in headless daemon mode (--no-gui). Press Ctrl+C to terminate.
   ```
3. Open a browser and navigate to:
   ```
   http://127.0.0.1:8765
   ```

### Expected Results:
- The full ResonantAudio dark DAW workbench renders smoothly:
  - Desktop ribbon at the top with resolution pills (`720x480`, `1200x800`, `1600x900`).
  - Simulated PC setup pills (`Budget PC`, `Mid-Tier PC`, `High-Tier Rig`).
  - Interactive connected audio nodes (`Mic Input` $\rightarrow$ `Noise Gate` $\rightarrow$ `AI Denoise` $\rightarrow$ `High-Pass` $\rightarrow$ `Compressor` $\rightarrow$ `Graphic EQ` $\rightarrow$ `Limiter` $\rightarrow$ `Virtual Cable`).
  - Smooth Bezier cables connecting the geometric sockets ($\square$ Square Inputs, $\bigcirc$ Circle Outputs).
4. Click on any node (e.g. `Graphic EQ` or `Compressor`):
   - The centered glassmorphic settings modal opens with backdrop blur, parameter sliders, and presets.
   - Click `OK` or `Cancel` to close cleanly.
5. In PowerShell, press `Ctrl+C`:
   - Console logs `[ResonantAudio] HTTP Server successfully stopped`.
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
   (Invoke-WebRequest -Uri "http://127.0.0.1:9090/").StatusCode
   ```
3. Test static assets:
   ```powershell
   (Invoke-WebRequest -Uri "http://127.0.0.1:9090/mockup.js").Headers["Content-Type"]
   (Invoke-WebRequest -Uri "http://127.0.0.1:9090/style.css").Headers["Content-Type"]
   ```

### Expected Results:
- Status code returns `200`.
- Content-Type for `mockup.js` is `application/javascript; charset=utf-8`.
- Content-Type for `style.css` is `text/css; charset=utf-8`.

---

## 🧪 Test Case 5: Path Traversal Security Verification

**Objective**: Verify the server blocks directory traversal attempts and returns HTTP 404.

### Steps:
In PowerShell, execute requests attempting to escape `design/mockup/`:
```powershell
try {
    Invoke-WebRequest -Uri "http://127.0.0.1:9090/../../pyproject.toml"
} catch {
    $_.Exception.Response.StatusCode.value__
}
```

### Expected Results:
- Server refuses to escape the root directory and responds with HTTP status `404 Not Found`.

---

## 🧪 Test Case 6: DSP Base Contract & Telemetry Check

**Objective**: Verify the `AudioNode` template processing method and nanosecond telemetry behavior.

### Steps:
Run the DSP contract test suite:
```powershell
.\.venv\Scripts\pytest.exe tests/test_dsp/test_base.py -v
```

### Expected Results:
- All 11 DSP contract tests pass.
- Bypassed nodes return unmodified audio buffers with zero timing latency.
- Enabled nodes record positive processing latency in nanoseconds.

---

## 🧪 Test Case 7: Phase 2 Real Microphone Discovery & Buffer Switching

**Objective**: Confirm real Windows WASAPI microphones populate the Settings modal and buffer size switching reconfigures the engine cleanly.

### Steps:
1. Start the backend:
   ```powershell
   .\.venv\Scripts\python.exe main.py -w 8765 -hl
   ```
2. Open `http://127.0.0.1:8765/` in Chrome/Edge/Firefox.
3. Observe the top-bar telemetry pill changes from `Offline` to a blue/green dot showing live dBFS and DSP latency (`-120.0 dB · 0 µs`).
4. Click the bottom-right **⚙️ Settings** button.
5. Inspect **Microphone Hardware Input** — verify your real system microphones appear with `[Windows WASAPI]` tags and probed sample rates.
6. Select your microphone, switch **Buffer Size** (`64`, `128`, or `256` samples), and click **OK**.

### Expected Results:
- Toast confirms `Audio engine configured (128 samples)` (or chosen size).
- `Mic Input` node card updates with your chosen microphone name.

---

## 🧪 Test Case 8: Live In-Browser Audio Monitoring (`GET /api/audio/monitor/stream`)

**Objective**: Verify live microphone audio streams directly into the browser page and plays through your active OS output device.

### Steps:
1. *(Use headphones to avoid acoustic speaker feedback.)*
2. Click **🎧 Monitor: OFF** in the top bar.
3. Speak into your selected microphone.
4. Click any node (e.g., `Mic Input`, `Graphic EQ`) or **Shift-Click** multiple filter nodes to switch audition targets mid-speech; click the `Monitoring: ...` pill to return to Master Output.
5. Click **🎧 Monitor: ON** again to pause monitoring.

### Expected Results:
- Button glows cyan (`🎧 Monitor: ON`), telemetry pill turns green and reacts smoothly in dBFS as you speak.
- Your voice plays live through the browser's active OS output device with click-free `5 ms` crossfades when changing audition selection.

---

## 🧪 Test Case 9: Dynamic DAG Rewiring & Cycle Guard

**Objective**: Verify canvas cable edits immediately recompile Kahn's DAG on the Python backend and feedback cycles are rejected.

### Steps:
1. Click a cable between two nodes to disconnect it, or rewire nodes in a new order.
2. Attempt to wire a downstream node's output circle back into an upstream node's input square (creating a feedback loop).

### Expected Results:
- Valid rewiring compiles immediately.
- Feedback cycle triggers an error toast (`Graph rejected: Feedback cycle rejected...`) and automatically reverts the offending cable on the canvas.

---

## 🧪 Test Case 10: Dual-Track A/B Recording & Side-by-Side Filter Review (`/review.html`)

**Objective**: Confirm recording automatically mutes live browser monitoring, captures sample-aligned Raw Mic + Selected Monitor WAV tracks, and opens cleanly on the Side-by-Side A/B Review page.

### Steps:
1. Select an individual filter (or Master Output). Optional: open `Mic Input` or `Graphic EQ` and tweak gain/trim or bypass state so A and B differ audibly, then click **OK**.
2. Click **⏺ Rec A/B** in the top bar.
3. Observe that **🎧 Monitor** automatically shows `MUTED (REC)` and live monitor playback stops.
4. Speak a 3–5 second test phrase into your microphone.
5. Click **⏹ Stop 0:0X** in the top bar.
6. Click the **Open Side-by-Side A/B Review ↗** link in the toast (or click **📊 Review A/B** in the top bar to open `http://127.0.0.1:8765/review.html`).
7. On the Review page:
   - Inspect **Track A — Raw Microphone Input** (left cyan waveform) next to **Track B — Selected Monitor Output** (right emerald waveform).
   - Click **▶ Play** (or press `Space`), enable **🔁 Loop** (`L`), and press **`Tab`** (or `A` / `B`) to toggle seamlessly between Raw and Filtered mid-playback.
   - Click anywhere on either waveform to seek both playheads in lockstep.
   - Verify Peak dBFS, RMS dBFS, Peak/RMS Deltas, Aligned Frame Count, and the Captured Pipeline Snapshot panel.
   - Optionally click `×` on a take card in the left sidebar to test clean deletion.

### Expected Results:
- Both waveforms align identically sample-for-sample with zero playhead drift.
- Pressing `A` / `B` / `Tab` switches smoothly without audible pops.
- Saved files live under `recordings/` (git-ignored) and disappear cleanly when deleted.

---

## 🧪 Test Case 11: Implemented-Only Testing Environment (`--test-env`), Live Preview & Inline Popup Solo A/B

**Objective**: Verify `--test-env` restricts usage strictly to implemented nodes, supports live slider previews without extra disk writes, rolls back on **Cancel**, and records Raw vs. Solo Filter directly inside `#node-modal`.

### Steps:
1. Launch ResonantAudio with `.\.venv\Scripts\python.exe main.py -w 8765 -hl --test-env`.
2. Open `http://127.0.0.1:8765/` and inspect the top bar and canvas.
3. Click **`+` Add Node** (bottom-left) and try clicking any locked node (`Noise Gate`, `High-Pass Filter`, etc.).
4. Open **`Mic Input`** (`input`), verify the **5 Hz DC Offset Blocker** and **Polarity (180° Phase Invert)** controls appear, drag the Gain slider, then click **Cancel**.
5. Re-open **`Virtual Cable`** (`output`) or **`Mic Input`** (`input`), enable monitoring or adjust Gain, click **⏺ Rec Solo A/B** *inside the popup header*, speak for 3 seconds, click **⏹ Stop** inside the popup, then click **📊 Review ↗**.

### Expected Results:
- Top bar displays the amber **Implemented-Only Test Env** badge; unimplemented cards/drop-up items show **`LOCKED`** and display an error toast if clicked.
- Only currently implemented nodes (`input → output` at baseline; auto-unlocking as M09–M12 nodes ship) can be wired, opened, or auditioned, and takes are saved cleanly under `recordings/test_env/` with a `🧪 Test Env` badge on `/review.html`.
- Dragging a slider updates live DSP immediately (`preview: true`) without dirtying `settings.json`, while clicking **Cancel** restores the previous DSP state cleanly.
- Inline **⏺ Rec Solo A/B** stays in Solo Audition throughout recording without closing the node modal.
