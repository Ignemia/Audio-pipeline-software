# ResonantAudio — Manual Testing Plan (Milestone 01 & Task 2-001)

This document provides step-by-step manual testing verification procedures for everything implemented up to **Milestone 02, Task 2-001**:
1. Virtual environment and automated pytest suite.
2. CLI launcher flags (`--http`, `-w`, `-h`, `--http-host`, `-hh`, `--headless`, `--no-gui`, `-hl`).
3. Embedded HTTP server serving the interactive web GUI (`design/mockup/`).
4. Path traversal security defenses.
5. Clean process termination and graceful socket shutdown.

---

## 📋 Test Matrix & Prerequisites

### Prerequisites
- Python 3.10+ (Current environment: Python 3.12 64-bit)
- PowerShell or Windows Command Prompt
- Any modern web browser (Edge, Chrome, Firefox)
- Terminal location: `F:\Projects\Audio pipeline software`

---

## 🧪 Test Case 1: Automated Test Suite Sanity Check

**Objective**: Verify all 29 automated unit and integration tests pass cleanly with zero warnings.

### Steps:
```powershell
.\.venv\Scripts\pytest.exe
```

### Expected Results:
- Output shows `29 passed in <1s`.
- All test suites pass:
  - `tests/test_api/test_server.py`
  - `tests/test_dsp/test_base.py`
  - `tests/test_packages.py`
  - `tests/test_toolchain.py`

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
