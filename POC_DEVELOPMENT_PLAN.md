# ResonantAudio Proof of Concept (POC) — 21-Milestone Granular Development Plan

> **Note**: *ResonantAudio* is a temporary, AI-generated placeholder name used for prototyping—an original name will be chosen during the Rust migration. Because this codebase is mostly vibecoded with Google Gemini, this plan and the interactive UML/plan-review gates exist so the developer can review architecture and UML before implementation, keeping the project structured rather than letting it become spaghetti slop.

This document is the single source of truth for tracking implementation progress across sessions.
Work is structured into **5 Phases (21 incremental vertical-slice Milestones)**, starting by building an **HTTP Server Controlled API** in Python serving the Vue 3 + Vite + TypeScript + Stylus workstation frontend (`frontend/webapp/dist/`, migrated from the archived `design/mockup_legacy/`), turning it into a live GUI backed by a functional real-time Python audio and DSP implementation.

Hierarchy:
1. **Phases (`Phase 1` – `Phase 5`) & Milestones (`Milestone 01` – `Milestone 21`)**: Incremental, testable product stages.
2. **Tasks / User Stories (`Task M-00X`)**: Completable functional units within a milestone.
3. **Deliverables (`- [ ] ...`)**: Concrete engineering items.
4. **Execution Subtasks (`-- [ ] ...`)**: `Plan`, `Plan review`, `Implement`, `Implementation code review`, `Write unit tests`, and multi-layered `Testing` (`Integration`, `Smoke`, `Black box`, `Manual`).

---

## 📍 Current Session Pointer

- **Active Phase**: `Phase 3 (Core Real-Time Vocal DSP Nodes — Task 9-000, M09, M11, M11.1–11.2, S0–S4 & Tasks 12-000–12-002 Implemented)`
- **Active Milestone**: `M10 Task 10-001 High-Pass Filter Implemented 2026-12-07 (manual Test Case 18 pending) | M12 Tasks 12-000–12-002 Implemented & Verified; Task 12-002B Part 3a + Mockup UI Sync + Part B (dsp_health UI) + Part 3b (KD-005 geometry fade) + Golden Vectors / CLI-Chain / M12 API / V4 Smoke Tests Landed & Live-Verified 2026-12-04 | M21 PARTIAL — Task 21-001A Manual Settings Export / Import landed (7fdac30) & Live-Verified 2026-12-04 (522 / 522 Passing) → Next: Plan Review: M04 Telemetry SSE Deck, M13 VAD Hook, M10 High-Pass Filter`
- **Active Task**: `Task 21-001A Complete (audio-only JSON settings export + tolerant partial settings import with a per-field report; 4 new src/config modules, 2 new routes, 3 GUI buttons + report dialog; 52 new tests) | Task 12-002B In Progress (Catalog Unlock, Schema V4, Single-Writer Executor, Mockup UI Sync, Part B dsp_health UI, Golden Vectors / CLI-Chain / M12 API / V4 Smoke Tests, Part 3b all Landed; comp + limiter Live-Verified 2026-12-04) | Task 13-000 Neural Speech Gate Research + Plan Deck Done 2026-12-05 (D1-D7 approved; awaiting user Plan Review of docs/plans/m13_neural_speech_gate_plan.md, then Implement 13-001), Task 4-001 Plan Review (docs/plans/m04_telemetry_stream_plan.html)`
- **Parallel Refactor Track (DSP Library Set) — COMPLETE (S0–S4 implemented; S5/S6 Rust stages intentionally out of scope)**: [`docs/plans/dsp_library_set_plan.html`](./docs/plans/dsp_library_set_plan.html) — plan approved; `S0` (golden vectors, `tests/golden/`), `S1` (`src/dsp_math/constants.py` `DspConstants`), `S1.1` (nodes moved to `src/dsp_nodes/<node>/` packages) and `S1.2` (`src/dsp_cli/` runner; every node package runs via `py <node>/__init__.py -i in.wav -o out.wav -p settings.json`) done, and `S2` (`src/dsp_math/` library: LevelMeter, OnePoleSmoother, FftEngine, WindowFactory, BiquadDesigner, SubWindowMinimum; primitives/resampler moved) done, and `S3` (`src/dsp_core/` contracts, `ICalibratable`/`ILoopbackConsumer`, `NodeRegistry` + `DefaultNodeCatalog`, `GraphEdgeParser`, `tests/architecture/` dependency guard; plan: [`docs/plans/s3_dsp_core_plan.html`](./docs/plans/s3_dsp_core_plan.html)) done, and `S4` (`src/dsp_output_controls/`, `src/dsp_graph/`, AEC and gate one-class-per-file module trees, single epsilon policy, `ScratchBuffer`, clone helper; plan: [`docs/plans/s4_library_split_plan.html`](./docs/plans/s4_library_split_plan.html)) done, `522 / 522` passing (the S4 close was recorded at `470`; `+52` came from Task 21-001A settings export/import on 2026-12-04) with the S0 golden baseline byte-identical (`golden_vectors.npz` is append-only: the original `48` arrays are unchanged and `36` dynamics arrays were appended on 2026-12-04) (unit + per-module smoke + integration smokes, `tests/smoke`, `tests/integration`; GitHub Actions `.github/workflows/tests.yml` runs them on every push). Rust migration is documentation only (see `RUST_MIGRATION_GUIDE.md` section 6; no Rust code is to be written).
- **Next Subtask**: `Task 21-001B Shareable Named Preset Libraries (src/config/presets.py — Plan; builds on the 21-001A transfer layer) · Task 12-002B Part 3b (KD-005 SafetyLimiter fade-out/reset/fade-in on lookahead/holdMs/reactionMode geometry change — Implement → Testing) · Task 4-001 Plan Review (docs/plans/m04_telemetry_stream_plan.html) · Task 13-001 Plan Review (docs/plans/m13_neural_speech_gate_plan.md) · Task 10-001 code review + Manual Test Case 18 (HPF sweep on hardware) · Pending Hardware Manual Items: Test Case 14 (Noise Gate) + KD-001/KD-002 live speaker re-test, M03 on-disk settings.json persistence across restarts, M05 real device-dropdown enumeration, M11.2 0 dB / +10 dB speaker verification`
- **Last Completed Subtask**: `Task 21-001A Manual Settings Export / Import — Landed on main (7fdac30) & Live-Verified by the User on --test-env 2026-12-04 (522 / 522 Total Passing; exported the real settings, imported a hand-edited partial file, report correct) · preceded by Task 12-002B Mockup UI Sync + Part B (dsp_health UI) (commit 8433e63) and Task 12-002B Test Deliverables — comp/limiter golden vectors, CLI-chain parity, M12 API contract tests, V4 chain smoke test (commit 62800a3)`
- **Manual Verification Guide**: [`MANUAL_TESTING_PLAN.md`](./MANUAL_TESTING_PLAN.md) (Test Cases 1–13, Test Case 16 (M12 `comp`/`limiter` live `--test-env` UI pass, 2026-12-04) and Test Case 17 (21-001A settings export/import roundtrip, 2026-12-04) verified; Test Case 14 + KD-001/KD-002 speaker re-test pending the user; `522 / 522` automated tests pass)
- **Known Defects Register**: [`KNOWN_DEFECTS.md`](./KNOWN_DEFECTS.md) (`KD-001` & `KD-002`: `In Progress` — pending user live speaker verification; `KD-003`: resolved via M11.2 Step 4; `KD-004`: `Resolved` (12-002B Part 3a); `KD-005`: `Resolved` (12-002B Part 3b landed, commit `6b12047`); `KD-006`: `Fix Implemented` (Task 6-004, live check pending))
- **Reviewer Briefing**: [`docs/reviews/m09_io_and_aec_review_notes.md`](./docs/reviews/m09_io_and_aec_review_notes.md) (M09 intent, architecture, and stabilization rationale)

> **Session Resume Rule**: **Milestone 09 (Tasks 9-001 – 9-003)** — shared zero-alloc primitives (`src/dsp_math/` including `AudioHopFramer`), `MicInputNode` & `VirtualOutputNode` (`src/dsp_nodes/{mic_input,virtual_output}/node.py` with atomic in-place `sync_from()`, `ParameterSmoother`, `outputCap`, Clip/Cap telemetry), pure-`ctypes` 7.1-aware WASAPI Loopback + consumer-trimmed SPSC single-pop `IReferenceAwareNode` transport (`src/audio/loopback.py` with thread-safe `update_sample_rate()` & `AudioEngineService` loopback re-arming), Dual-Filter PBFDAF Speaker AEC + constant-delay smoothed Wiener Shared-STFT Room Dereverb (`src/dsp_nodes/aec/node.py`), continuous 48 kHz `AudioWorklet` browser monitor (`MonitorRingProcessor`), and optional `+ Add Filter` `#node-aec` UI with Echo Test Burst + immediate segmented toggle previews — is **complete, code-reviewed, and verified (`127 / 127` automated tests + live hardware Test Cases 12–13 passing, `KD-001` logged)**. Next step is the Task 12-002B `Part 3b` (`KD-005` geometry fade) — landed; the `12-002B` mockup UI sync, `Part B` (`dsp_health` display), `Part 3b` (`KD-005` geometry fade) and the additive golden-vector / CLI-chain / M12 API / V4 smoke tests landed on `main` (`8433e63`, `62800a3`) and were live-verified by the user on `--test-env` on 2026-12-04 (`470 / 470` passing at that commit) — in [`docs/plans/m12_compressor_and_limiter_plan.html#m12-integration-ui/overview`](./docs/plans/m12_compressor_and_limiter_plan.html#m12-integration-ui/overview). **Task 21-001A** (manual settings export / tolerant import, `7fdac30`) then landed the same day and was live-verified by the user on `--test-env` (real export, hand-edited partial import, correct report — `MANUAL_TESTING_PLAN.md` Test Case 17), taking the suite to **`522 / 522`**; the deck is [`docs/plans/settings_export_import_plan.html`](./docs/plans/settings_export_import_plan.html) and `M21` is now **Partial (21-001A done)**. Next up remains Phase 3: the pending hardware manual items (`KD-001`/`KD-002` speaker re-test, Test Case 14, `M03` persistence, `M05` device dropdowns) and Plan Review for M04 / M10 / M13.

---

## 🔒 Mandatory Subtask Execution & HTML Slide-Deck Inspection Protocol

Every deliverable follows a strict **SOLID OOP Microservices** design and an explicit **slide-based HTML presentation approval gate** hosted in [`docs/plans/`](./docs/plans/index.html):

1. **Strict SOLID OOP & Microservices Rules**:
   - **Everything is a Class**: No standalone procedural functions. All logic, services, HTTP handlers, validators, constants, strings, and formulas reside inside classes or `Enum` types.
   - **Every Method Has an Output**: No `-> None` methods (except `__init__`). Every method must return an explicit typed value (at minimum `-> bool` indicating success/failure, or a typed `ServiceResult` object).
   - **Zero Unencapsulated Literals**: Every enumeration, string literal, magic number, HTTP status code, route path, and mathematical formula must be explicitly named and encapsulated inside a class or `Enum`.
2. **What Happens in Each Subtask**:
   - **`Plan` (2-Axis Floating-Island HTML Plan)**: The Agent builds or updates an interactive, offline-ready HTML plan in `docs/plans/` (using `docs/plans/shared/deck.css` and `deck.js`) with a vertically centered collapsible **Left Task Island**, an icon-only **Top Lens Island**, spacious readable pages, and stable View IDs covering:
     - **Interactive UML Class Graphs**: Draggable/zoomable/clickable class graphs (`uml-spec` JSON) with SRP, attributes, full typed method signatures (explicit non-`None` return types), live relationship filtering, and Rust 1:1 parity.
     - **Algorithms & Pseudocode**: Step flows, mathematical formulas, and syntax-highlighted line-numbered pseudocode.
     - **Data, Enums & Constants**: Every `Enum` member, JSON schema, route path, and magic number (value, unit, rationale).
     - **Decisions & Technologies**: Architectural rationale, DIP boundaries, and Python → Rust stack choices.
     - **Verification Plan**: Unit, integration, smoke, black-box, and manual test targets.
   - **`Plan review` (MANDATORY SLIDE-BY-SLIDE USER GATE)**: The Agent links the presentation and pauses. The user steps through the slides, logs any slide-specific feedback (using Slide IDs or the built-in Slide Review Notes exporter), and may approve, modify interfaces, split classes, separate methods, change constants/strings/pseudocode, or ask questions. **No implementation code is written until `Plan review` is signed off by the user.**
   - **`Implement`**: The Agent writes the approved classes following strict SOLID OOP.
   - **`Implementation code review`**: Review the implemented code against the approved HTML plan views, SOLID rules, and return-value rules, and note any class/method/constant adjustments made during coding.
   - **`Write unit tests`**: Write unit tests covering all methods, return values, and edge cases.
   - **`Testing` & Mandatory Plan File Sync**: Execute `Integration testing`, `Smoke tests`, `Black box testing`, and `Manual testing`, then **immediately synchronize all affected plan files** before marking the task `[x]` complete:
     1. Update `docs/plans/phase<N>_*.html`: set `data-status="done"`, update `.status-pill` badges to `Implemented`, reconcile the Interactive UML JSON (`uml-spec`), constants, pseudocode, and actual passing test counts with the as-built code.
     2. Update `docs/plans/overarching_plan.html` milestone status pills and progress KPIs.
     3. Update `docs/plans/index.html` hero KPIs and phase card badges.

---

## 🗺️ 5-Phase / 21-Milestone Overview

Interactive HTML Presentations (Stepwise Slide Decks):
- **Presentation Hub**: [`docs/plans/index.html`](./docs/plans/index.html)
- **Overarching 5-Phase / 21-Milestone Roadmap Deck**: [`docs/plans/overarching_plan.html`](./docs/plans/overarching_plan.html)
- **Phase 1 Implemented Architecture (Milestones 01–02 As-Built)**: [`docs/plans/phase1_implemented.html`](./docs/plans/phase1_implemented.html)
- **Phase 2 Implemented Architecture (Milestones 05–08 — As-Built)**: [`docs/plans/phase2_plan.html`](./docs/plans/phase2_plan.html)
- **Milestone 03 Implemented Architecture (Local User Settings Storage — As-Built)**: [`docs/plans/settings_storage_plan.html`](./docs/plans/settings_storage_plan.html)
- **Phase 3 Blueprint (Milestones 09–13 — In Plan Review)**: [`docs/plans/phase3_plan.html`](./docs/plans/phase3_plan.html)
- **M09 Deep Plan: I/O Conditioning & Acoustic Echo Cancellation (`Tasks 9-001 – 9-003` — Implemented — As-Built)**: [`docs/plans/m09_io_and_aec_plan.html`](./docs/plans/m09_io_and_aec_plan.html)
- **M10 Deep Plan: Butterworth & Variable-Q High-Pass Filter (`Task 10-001` — Implemented, Plan v2.2 As-Built)**: [`docs/plans/m10_high_pass_filter_plan.md`](./docs/plans/m10_high_pass_filter_plan.md) · deck Plan tab `docs/plans/index.html#/milestone?m=m10&tab=plan`
- **M11 Deep Plan: 5-State Noise Gate (`Task 11-001` — Implemented)**: [`docs/plans/m11_noise_gate_plan.html`](./docs/plans/m11_noise_gate_plan.html)
- **M11.1 Hardening Plan: Idle Room Gate, `KD-001` & `KD-002` (`Tasks 11-002A – 11-002D` — Implemented — As-Built)**: [`docs/plans/m11_1_idle_room_fix_plan.html`](./docs/plans/m11_1_idle_room_fix_plan.html)
- **M11.2 Fix Plan: Loopback Sync, Delay Re-Unlock, Howl/RES & Lifecycle (`Steps 1–4` — Implemented)**: [`docs/plans/m11_2_loopback_aec_fix_plan.html`](./docs/plans/m11_2_loopback_aec_fix_plan.html)
- **M12 Deep Plan: Compressor, Vocal Leveler & Lookahead True-Peak Limiter (`Tasks 12-000–12-002` + `12-002B` Mockup UI Sync / Part B / Test Deliverables Implemented; `12-002B` Part 3b `KD-005` Landed)**: [`docs/plans/m12_compressor_and_limiter_plan.html`](./docs/plans/m12_compressor_and_limiter_plan.html)

Detailed Markdown Specifications & Living Records:
- UI, Node Graph Canvas, Sockets, and Cable Routing: [`GUI_SPECIFICATION.md`](./GUI_SPECIFICATION.md)
- Audio DSP Algorithms, Equations, and Leveling Math: [`DSP_SPECIFICATION.md`](./DSP_SPECIFICATION.md)
- Academic & Specialist DSP Research Library (Mandatory Filter Grounding): [`docs/dsp_research/README.md`](./docs/dsp_research/README.md)
- Microservice Contracts, HTTP API & Concurrency Architecture: [`ARCHITECTURE.md`](./ARCHITECTURE.md)
- Manual Test Harness & Hardware Verification Steps: [`MANUAL_TESTING_PLAN.md`](./MANUAL_TESTING_PLAN.md)
- Known Defects & Deferred Room for Improvement: [`KNOWN_DEFECTS.md`](./KNOWN_DEFECTS.md)
- M09 Tabula-Rasa Review Briefing: [`docs/reviews/m09_io_and_aec_review_notes.md`](./docs/reviews/m09_io_and_aec_review_notes.md)

| Phase | # | Milestone | Focus | Status |
| :--- | :- | :--- | :--- | :--- |
| **Phase 1: Foundation, HTTP Control Server & Live Mockup Bridge** | **01** | Project Scaffolding, Dev Toolchain & Base Contracts | Directories (`src/api`, `src/dsp_core`, `src/dsp_math`, `src/dsp_nodes`, `src/dsp_graph`, etc.), `pytest`/`ruff`/`mypy`, `AudioNode` & `ServiceResult` | 🟢 Completed |
| **Phase 1** | **02** | Embedded HTTP API Server & Static Mockup Host | OOP HTTP server hosting `design/mockup/` + REST state & control endpoints | 🟢 Completed |
| **Phase 1** | **03** | Local User Settings Storage, State Store & Mockup Sync *(Moved to Now)* | OS-local atomic `settings.json`, `PipelineStateStoreService`, runtime hydration & browser sync | 🟢 Completed (Automated Verified) |
| **Phase 1** | **04** | Real-Time Telemetry & Spectrum Streaming Endpoint | SSE / fast-poll `/api/telemetry/stream` feeding live Python metrics to browser canvas | 🟡 Partial (`/api/telemetry/snapshot` live) |
| **Phase 2: Hardware Audio I/O, Ring Buffers & DAG Routing Engine** | **05** | Hardware Audio Device Enumeration Service | WASAPI scan, rate probing, `GET /api/devices` powering browser mic selectors | 🟢 Completed |
| **Phase 2** | **06** | Lock-Free SPSC Ring Buffers, Resampler & In-Browser Monitor | Pre-allocated ring buffers, format adapter, live Mic $\rightarrow$ Browser Page Web Audio Monitor | 🟡 6-004 Implemented (monitor output routing, `KD-006`; live check pending) |
| **Phase 2** | **07** | Live Telemetry Collector & Browser Meter Integration | Nanosecond per-node timing, Peak/RMS dBFS meters, latency readout in mockup UI | 🟢 Completed |
| **Phase 2** | **08** | Topological DAG, Solo Audition & Dual-Track A/B Recorder | Kahn's topological sort, 4-mode $5\text{ ms}$ crossfade auditioning, Dual-Track Raw vs. Filter recorder & side-by-side `review.html` | 🟢 Completed |
| **Phase 3: Core Real-Time Vocal DSP Nodes** | **09** | Mic Input, Virtual Output & Optional Speaker AEC + Dereverb | Shared Primitives (`AudioHopFramer`), Smoothed Trim/Gain, $5\text{ Hz}$ DC Blocker, `outputCap`, 7.1-aware `ctypes` WASAPI Loopback Dual-Filter PBFDAF AEC & Room Dereverb | 🟢 Completed (`KD-001` Logged) |
| **Phase 3** | **10** | High-Pass Filter Node | $6 / 12 / 18 / 24\text{ dB/oct}$ Butterworth & Variable-$Q$ RBJ High-Pass Filter (`hpf`) + fixed `(2, 6)` `float64` SOS, 32-sample coefficient ramp & 20 ms slope crossfade | 🟢 Implemented 2026-12-07 (manual hardware sweep pending) |
| **Phase 3** | **11** | Noise Gate Node *(Prioritized Next)* | Basic & Advanced 5-state hysteresis/hold gate wired to `gate` popup & live meter *(synergizes with `KD-001`)* | 🟢 Implemented (148 / 148 Automated; Manual TC 14 Ready) |
| **Phase 3** | **12** | Dynamic Range Compressor & Peak Limiter Nodes | "Boost Whispers & Limit Yells" leveler, soft-knee compressor, lookahead brickwall limiter & stateful A/B wiring | 🟡 12-000–002 + 12-002B Implemented (Part 3b `KD-005` landed) |
| **Phase 3** | **13** | Neural Speech Gate & Multi-Client API Hook Node | Neural (Silero v5 → own causal CNN) speaking / not-speaking gate node (`speech_gate`) with lookahead, click-free fades, `OBSERVE` mode and multi-client SSE (`/api/hooks/vad/stream`) for external Push-to-Talk triggers | 🟡 Plan Review (v2) |
| **Phase 4: Graphic EQ + Live RTA & AI / Acoustic Noise Reduction** | **14** | Multi-Band Graphic EQ Node | 7/10/15 & Custom-band Biquad Peaking EQ + Bezier/B-Spline/Polyline/Catmull-Rom curves | ⚪ Pending |
| **Phase 4** | **15** | Real-Time Vocal Spectrum (RTA) Engine | 2048-FFT Hann-windowed Pre/Post-EQ vocal spectrum streamed to mockup EQ overlay | ⚪ Pending |
| **Phase 4** | **16** | Noise Profiler, RNNoise & DeepFilterNet AI Denoiser | $480$-sample FIFO, room noise profiler, RNNoise, DeepFilterNet & Hardware Tier policies | ⚪ Pending |
| **Phase 4** | **17** | Dual-Mic Acoustic Noise Cancellation (ANC Input & Filter) | Aux reference mic capture (`anc_input`) + 2-In/1-Out NLMS adaptive subtraction (`anc_filter`) | ⚪ Pending |
| **Phase 5: Extensibility, MCP Agent Control & Packaging** | **18** | Multi-Instance Custom Node Spawning & Reordering | Backend factory for `+` Add Node menu, custom node wizard, cloning, and wire topology | ⚪ Pending |
| **Phase 5** | **19** | Programmable Python Script Node Sandbox | Safe `UserScriptContext` DSP sandbox with declarative parameters in mockup modal | ⚪ Pending |
| **Phase 5** | **20** | Embedded MCP Server Connector for AI Agent Control | Live Model Context Protocol server exposing graph, node params, and vocal telemetry | ⚪ Pending |
| **Phase 5** | **21** | Shareable Preset Libraries, Virtual Cable Provisioning, Packaging & Rust Blueprint | Shareable JSON preset import/export, VB-Cable silent installer, standalone launcher + app-mode window, finalized Rust guide | 🟡 **Partial** — Task 21-001A manual settings export/import landed & live-verified 2026-12-04 (21-001B–21-004 pending) |

---

# PHASE 1: Foundation, HTTP Control Server & Live Mockup Bridge

## MILESTONE 01: Project Scaffolding, Dev Toolchain & Base Contracts

### Task 1-001: Repository Directory Structure & Package Initialization
- [x] Create folder hierarchy (`src/api`, `src/audio`, `src/dsp`, `src/visualizer`, `src/hardware`, `src/scripting`, `src/mcp`, `src/config`, `installer`, `tests`) and `__init__.py` files
  - [x] Plan
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (Package discovery & import verification tests)
  - [x] Testing
    - [x] Smoke tests (Verify all packages import without error)
- [x] Create `pyproject.toml` configuring `pytest`, `ruff`, `black`, and `mypy`
  - [x] Plan
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (Initial test runner & type-check sanity test)
  - [x] Testing
    - [x] Smoke tests
    - [x] Manual testing

### Task 1-002: Base `AudioNode` & `ServiceResult` Contracts (`src/dsp_core/`)
- [x] Define `ServiceResult` status container and `AudioNode` abstract base class (`node_id`, `name`, `enabled`, `config_mode`, `process()`, `set_parameter()`, `get_parameters()`, `get_telemetry()`, `reset()`)
  - [x] Plan
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (Verify subclass enforcement, parameter storage, mode switching, and bypass behavior)
  - [x] Testing
    - [x] Smoke tests
    - [x] Black box testing

---

## MILESTONE 02: Embedded HTTP API Server & Static Mockup Host

### Task 2-001: OOP HTTP Server & Static Asset Service (`src/api/server.py`, `main.py`)
- [x] Implement `HttpControlServerService` (with `NOT_INITIATED` default status) and request router serving `design/mockup/index.html`, `mockup.js`, and `style.css` at `http://127.0.0.1:<port>` with clean lifecycle start/stop methods, plus CLI flags (`-w`/`-h`/`--http`, `-hh`/`--http-host`, `-hl`/`--headless`/`--no-gui`) in `main.py`
  - [x] Plan
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (Server startup, static file delivery, MIME types, CLI arguments, clean shutdown)
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Manual testing (Launch `python main.py -w 8765 -hl`, open browser to `http://127.0.0.1:8765`, verify mockup renders identically)

### Task 2-002: REST JSON Control Endpoints (`src/api/routes.py`, `src/api/controllers.py`)
- [x] Implement structured JSON API controllers for `GET /api/health`, `GET /api/state`, `PUT /api/global`, `POST /api/monitor`, `GET /api/devices`, `PUT /api/nodes/<node_id>`, `POST /api/graph/edges`, `POST /api/audition`, `GET /api/telemetry/snapshot`, and `/api/recordings/*`
  - [x] Plan (Specification presented and documented below)
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (Valid payloads, malformed JSON rejection, unknown node ID 404 handling, CORS headers)
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing

> **Session Handover Plan Details (Task 2-002)**:
> - `src/api/routes.py`:
>   - `HttpMethod(Enum)`: `GET`, `POST`, `PUT`, `DELETE`, `OPTIONS`.
>   - `ApiRoute`: Immutable route mapping HTTP method, regex pattern, param names (`<node_id>`), handler name.
>   - `ApiRouter`: Route registry & dispatcher mapping incoming paths to controllers, returning `(status_code, json_dict)`.
> - `src/api/controllers.py`:
>   - `HealthController`: `get_health() -> ServiceResult[dict]`.
>   - `StateController`: `get_state() -> ServiceResult[dict]`, `update_global(payload) -> ServiceResult[dict]`.
>   - `NodeController`: `get_node(node_id) -> ServiceResult[dict]`, `update_node(node_id, payload) -> ServiceResult[dict]`.
>   - `GraphController`: `update_edges(payload) -> ServiceResult[dict]`, `set_audition(payload) -> ServiceResult[dict]`.
>   - `PresetController`: `apply_preset(payload) -> ServiceResult[dict]`.
> - Integration with `ResonantHttpRequestHandler`: Any path matching `/api/*` is dispatched through `ApiRouter` with CORS and JSON serialization.

---

## MILESTONE 03: Local User Settings Storage, State Store & Mockup-to-Server Synchronization *(Moved to Now)*

### Task 3-001: Versioned Settings Schema, Defaults & Migration (`src/config/schema.py`)
- [x] Implement `UserSettingsDocument`, `GlobalSettingsModel`, `NodeSettingsModel`, `NodePosition2D`, `UiWindowSettings`, `DefaultSettingsFactory` (mirroring `design/mockup/mockup.js` defaults), and `SettingsSchemaMigrator`
  - [x] Plan ([`docs/plans/settings_storage_plan.html#s01-schema/overview`](./docs/plans/settings_storage_plan.html))
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (Roundtrip serialization, bounds clamping, schema migration v0→v1, future version guard)
  - [x] Testing
    - [x] Smoke tests
    - [x] Black box testing

### Task 3-002: Local Atomic JSON Repository & Crash Recovery (`src/config/storage.py`)
- [x] Implement `SettingsPathResolver` (`--config-dir` > `RESONANT_AUDIO_CONFIG_DIR` > OS Local AppData), `ISettingsRepository`, `LocalJsonSettingsRepository` (atomic `.tmp` + `fsync` + `.bak` rotation + `.corrupt.*` quarantine), and `InMemorySettingsRepository`
  - [x] Plan ([`docs/plans/settings_storage_plan.html#s02-storage/overview`](./docs/plans/settings_storage_plan.html))
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (First-boot defaults, atomic `.bak` rotation, corrupt primary recovery, path resolver priority, concurrent writes)
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing

### Task 3-003: Thread-Safe `PipelineStateStoreService` & `SettingsRuntimeHydrator` (`src/config/state_store.py`)
- [x] Implement `PipelineStateStoreService` (Global vs. Local Basic/Advanced mode propagation, 250 ms debounced layout saves, immediate flush on shutdown) and `SettingsRuntimeHydrator` (4-tier mic matching by Name + Host API, DAG/node restoration, safe `monitor_enabled=False` boot)
  - [x] Plan ([`docs/plans/settings_storage_plan.html#s03-store/overview`](./docs/plans/settings_storage_plan.html))
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (Mode propagation rules, debounce coalescing, shutdown flush, 4-tier mic matching & unplugged fallback)
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing

### Task 3-004: REST Settings API, CLI Flags & Browser Hydration (`src/api/routes.py`, `src/api/controllers.py`, `main.py`, `design/mockup/mockup.js`, `design/mockup/index.html`)
- [x] Implement `SettingsController` (`/api/settings`, `/api/settings/save`, `/api/settings/reset`, `/api/layout`), optional `state_store` hooks in `EngineControlController`/`GraphController`, `--config-dir`/`--no-persist` CLI flags in `main.py`, and hydration-first `Phase2WorkstationBridge.init()` in `mockup.js`
  - [x] Plan ([`docs/plans/settings_storage_plan.html#s04-api-ui/overview`](./docs/plans/settings_storage_plan.html))
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (End-to-end HTTP restart persistence, reset to defaults, malformed payload 400 handling)
  - [ ] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [ ] Manual testing (Modify global/node settings, drag nodes, refresh browser and restart `main.py`, verify full persistence)

---

## MILESTONE 04: Real-Time Telemetry & Spectrum Streaming Endpoint

### Task 4-001: Telemetry Stream Publisher & SSE / Fast-Poll Endpoint (`src/api/telemetry_stream.py`)
- [ ] Implement `TelemetryStreamService` exposing `GET /api/telemetry/stream` (Server-Sent Events) and `GET /api/telemetry/snapshot` delivering real-time Input/Output Peak & RMS dBFS, per-node execution latency (ns), Gate status, Compressor gain reduction, and 2048-FFT RTA bins
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Packet serialization, drop-oldest non-blocking queue behavior, client disconnect cleanup)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing

### Task 4-002: Browser Mockup Live Telemetry Consumer (`design/mockup/mockup.js`)
- [ ] Connect `mockup.js` visualizer loops (EQ RTA spectrum bars, Compressor bouncing ball & gain reduction meter, Gate envelope bar, and node badges) to consume live telemetry packets from the Python server instead of synthetic `Math.random()` values when connected
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Telemetry payload parsing and fallback behavior)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Manual testing (Verify live server-driven telemetry updates smoothly in the browser mockup at 30–60 FPS)

---

# PHASE 2: Hardware Audio I/O, Ring Buffers & DAG Routing Engine

## MILESTONE 05: Hardware Audio Device Enumeration Service

### Task 5-001: Hardware Audio Device Discovery & `/api/devices` Endpoint (`src/audio/devices.py`)
- [x] Enumerate PortAudio / WASAPI input and output devices, probe supported sample rates ($48\text{ kHz}$, $44.1\text{ kHz}$, $16\text{ kHz}$) and bit depths, and expose `GET /api/devices` to dynamically populate the browser's microphone endpoint dropdowns (`#cfg-mic` and ANC Mic Input selector). *(Bundled VB-Cable auto-detection & installer deferred to Phase 5 — Milestone 20.)*
  - [x] Plan ([`docs/plans/phase2_plan.html#m05-devices/overview`](./docs/plans/phase2_plan.html))
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (Mock device list filtering, default device selection, `/api/devices` JSON schema)
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [ ] Manual testing (Open Global Settings in mockup and verify real system microphones appear in the dropdowns)

---

## MILESTONE 06: Lock-Free SPSC Ring Buffers, Resampler & In-Browser Monitor Playback

### Task 6-001: Lock-Free SPSC Ring Buffer (`src/audio/ring_buffer.py`)
- [x] Implement pre-allocated `float32` circular ring buffer with non-blocking `write()` and `read_into()` and overrun/underrun counters
  - [x] Plan
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (Wrap-around, full buffer overrun, empty buffer zero-fill underrun, multithreaded stress test)
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing

### Task 6-002: Streaming Resampler & Format Adapter (`src/dsp_math/streaming_resampler.py`)
- [x] Convert hardware `int16`/`int24` buffers to `float32` and resample $16\text{ kHz} / 44.1\text{ kHz} \leftrightarrow 48\text{ kHz}$ with stateful filter continuity across chunk boundaries
  - [x] Plan
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (Sine wave continuity across chunks, zero `NaN`/`Inf` check)
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing

### Task 6-003: Real-Time Audio Engine & In-Browser Web Audio Monitor Stream (`src/audio/engine.py`, `src/api/audio_stream.py`, `design/mockup/mockup.js`)
- [x] Implement `AudioEngineService` streaming Mic Input $\rightarrow$ Input Ring Buffer $\rightarrow$ DSP Worker $\rightarrow$ **`BrowserAudioStreamService` (`GET /api/audio/monitor/stream`, f32le PCM)** played inside the browser page via Web Audio API (`BrowserAudioMonitorPlayer` $\rightarrow$ active OS output device when Monitoring is enabled; auto-suppressed when recording), and bind `PUT /api/global` (Mic device, Monitoring toggle, Buffer Size `64`/`128`/`256`) to cleanly reconfigure the live audio stream
  - [x] Plan ([`docs/plans/phase2_plan.html#m06-engine/overview`](./docs/plans/phase2_plan.html))
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (Mock stream start/stop/restart lifecycle, rollback on error, `f32le` PCM chunk framing & recording-mute interlock)
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [ ] Manual testing (Select mic, click Enable Monitoring in browser, verify live audio plays through your OS output device; switch `64`/`128`/`256` cleanly)


### Task 6-004: Monitor Output Device Selection (`frontend/webapp/src/audio/MonitorOutputDeviceCatalog.ts`, `MonitorRingWorklet.ts`, `wsMonitorOutput.ts`) — fixes `KD-006`
- [x] Route the live browser monitor to the device chosen in **Settings → Monitor Output Target**: list real `audiooutput` devices (`enumerateDevices()`, one-click "Show device names" permission), apply `AudioContext.setSinkId()` on every context creation and on OK, persist the device label (`phones` / `monitor_device_name`), fall back to the OS default with a notice when the device is missing or the browser lacks `setSinkId` (Firefox, Safari)
  - [x] Plan ([`docs/plans/m06_monitor_output_device_plan.md`](./docs/plans/m06_monitor_output_device_plan.md), deck `#/milestone?m=m06&tab=plan`)
  - [x] Plan review (approved 2026-12-08, decisions D1–D5)
  - [x] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (webapp has no JS test runner; covered by `check:standards` / `typecheck` / `build` and manual `Test Case 19`)
  - [ ] Testing
    - [ ] Manual testing (`MANUAL_TESTING_PLAN.md` Test Case 19, MT-6004-01..06: INZONE H9 / Scarlett 2i2 routing, live switch, reload, unplug fallback, Firefox, resume after Rec A/B)

---

## MILESTONE 07: Live Telemetry Collector & Browser Meter Integration

### Task 7-001: Per-Node Nanosecond Telemetry Collector (`src/visualizer/telemetry.py`)
- [x] Measure per-node execution time (`time.perf_counter_ns()`), total pipeline time, buffer deadline headroom, and Input/Output Peak & RMS dBFS levels, publishing via a non-blocking SPSC telemetry queue to `GET /api/telemetry/snapshot`
  - [x] Plan
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (Timing accuracy, dBFS ballistic decay math, drop-oldest queue behavior)
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [ ] Manual testing (Speak into mic and watch live dBFS levels and DSP latency telemetry update in the browser mockup)

---

## MILESTONE 08: Topological DAG Controller, Click-to-Audition & Dual-Track A/B Filter Review Recorder

### Task 8-001: Directed Acyclic Graph (DAG) Controller (`src/dsp_graph/`)
- [x] Implement `AudioGraphService` managing nodes and directed edges synced from the mockup canvas (`graphEdges`), cycle detection, and Kahn's algorithm topological sort
  - [x] Plan ([`docs/plans/phase2_plan.html#m08-dag/overview`](./docs/plans/phase2_plan.html))
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (Linear chain sort, rewired node order, cycle rejection, disconnected branch handling)
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [ ] Manual testing (Disconnect and rewire nodes on the browser canvas and verify the Python execution order updates immediately)

### Task 8-002: Interactive Audition & Solo Routing Engine (`src/dsp_graph/audio_pipeline_service.py`)
- [x] Route monitor audio dynamically based on mockup node selection (played via browser Web Audio monitor stream, with Master buffer remaining intact), applying a $5\text{ ms}$ cosine crossfade on transitions:
  - Click `Input` node $\rightarrow$ Raw Mic Monitor
  - Click `Output` node $\rightarrow$ Complete Graph Output
  - Click single effect node $\rightarrow$ Raw Input + ONLY that selected node applied
  - Shift-click multiple nodes $\rightarrow$ Raw Input + selected nodes applied in topological graph order
  - [x] Plan ([`docs/plans/phase2_plan.html#m08-dag/overview`](./docs/plans/phase2_plan.html))
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (Verify all 4 selection states execute the exact expected node list and apply click-free $5\text{ ms}$ crossfades)
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [ ] Manual testing (Click and Shift-click nodes in the browser mockup while speaking and verify instant, click-free solo auditioning)

### Task 8-003: Dual-Track A/B Recorder & Side-by-Side Filter Review Page (`src/audio/recorder.py`, `design/mockup/review.html`, `design/mockup/review.js`)
- [x] Implement `DualTrackRecorderService` (with lock-free dual SPSC rings and non-RT WAV writer) that automatically suppresses live browser monitoring when recording and captures sample-aligned **Raw Microphone Input** (`<id>_raw.wav`) + **Selected Monitor / Filter Output** (`<id>_processed.wav`) + parameter/audition manifest (`<id>_meta.json`), exposed via REST (`POST /api/recordings/start|stop`, `GET /api/recordings`, `GET /api/recordings/<id>/audio/<track>`, `DELETE /api/recordings/<id>`) and presented side by side on `design/mockup/review.html` with synchronized waveforms, instant A/B gain-ramped playback toggle, and Peak/RMS deltas
  - [x] Plan ([`docs/plans/phase2_plan.html#m08-recorder/overview`](./docs/plans/phase2_plan.html))
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (Exact sample-count alignment, dB delta accuracy, monitor-mute interlock during recording, path traversal rejection on recording IDs)
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [ ] Manual testing (Select an individual filter, click Record to capture Raw + Filtered without live monitor playback, open `review.html`, inspect side-by-side waveforms & A/B toggle)

---

# PHASE 3: Core Real-Time Vocal DSP Nodes

## Phase 3 Foundation: Implemented-Only Testing Environment, A/B Recording & Live UI

### Task 9-000: Implemented-Only Testing Environment, Stateful Audition Isolation & Live A/B Testing UI (`src/config/environment.py`, `src/dsp_core/`, `src/dsp_graph/audio_pipeline_service.py`, `main.py`, `src/api/controllers.py`, `design/mockup/`)
- [ ] Build the isolated `implemented_only` testing environment (`--test-env` / `--implemented-only`), protect stateful filters during Solo Audition & Dual-Track A/B Recording via `AuditionShadowPool`, add inline modal `⏺ Rec Solo A/B`, strict param validation + non-persisting `"preview": true` live slider dragging + Cancel rollback, and live Gate/Comp/Limiter popup telemetry *(Dual-Track A/B Recording & `/review.html` already built in M08 `Task 8-003`)*
  - [x] Plan ([`docs/plans/phase3_plan.html#p3-testing-ui/overview`](./docs/plans/phase3_plan.html))
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (Testing environment node/edge/preset locking, `test_env/` path isolation, `AuditionShadowPool` state isolation, live preview non-persistence, validation 400 rollback)
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [ ] Manual testing (Launch `--test-env`, verify locked nodes, solo-audition `input`/`output`, record Raw vs. Solo A/B inside node popup, and inspect `/review.html`)

---

## MILESTONE 09: Mic Input, Virtual Output & Optional Speaker AEC / Dereverb

### Task 9-001: Shared DSP Primitives, Mic Input Conditioning & Virtual Output Nodes (`src/dsp_math/`, `src/dsp_nodes/{mic_input,virtual_output}/node.py`, `main.py`)
- [x] Implement `DspUnitConverter`, `DspValueValidator`, `ParameterSmoother`, `CircularDelayLine`, `DcBlockerFilter`, `StftFrameProcessor`, `BiquadSosCascade`, `AudioHopFramer`, `MicInputNode` (`trim`, `dcBlock`, `phaseInvert`, `gainSmoothMs`), and `VirtualOutputNode` (`gain`, `outputCap`, `gainSmoothMs`, clip/cap telemetry) swapped into `DefaultPipelineCatalog.build_graph()`
  - [x] Plan ([`docs/plans/m09_io_and_aec_plan.html#m09-primitives/overview`](./docs/plans/m09_io_and_aec_plan.html#m09-primitives/overview))
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (`tests/test_dsp/test_primitives.py`, `tests/test_dsp/test_io_nodes.py`: STFT COLA unity, smoother zipper-free ramp, `AudioHopFramer` arbitrary-block framing, DC removal, trim/gain, polarity invert, `outputCap`, clip telemetry, in-place `sync_from` state preservation)
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [x] Manual testing (Manual Test Case 12: Mic Input & Virtual Output conditioning, `outputCap`, Clip/Cap LED — live verified)

### Task 9-002: Pure-Python `ctypes` WASAPI Loopback, `IReferenceAwareNode` & Dual-Filter PBFDAF Speaker AEC + Shared-STFT Room Dereverb (`src/audio/loopback.py`, `src/dsp_core/`, `src/dsp_graph/audio_pipeline_service.py`, `src/audio/engine.py`, `src/dsp_nodes/aec/node.py`)
- [x] Implement pure-`ctypes` Windows Core Audio loopback enumerator & stream capture (with ITU 6ch/8ch surround mono downmix), consumer-side drift-regulated `LoopbackReferenceService` (non-blocking silent zero fallback), single-pop reference injection across Master & Shadow clones, GCC-PHAT `BulkDelayEstimator`, 256 ms Geigel + Stage-2 coherence `DoubleTalkDetector`, Dual-Filter Shadow/Foreground MDF `PbfdafEchoCanceller` ($32\text{–}256\text{ ms}$) with per-frame orthogonal non-amplifying guard, `SpectralPostFilterService` (3-bin + temporal smoothed Wiener RES & voice-safe Room Dereverb), and `EchoCancellationNode` (`aec`)
  - [x] Plan ([`docs/plans/m09_io_and_aec_plan.html#m09-wasapi-loopback/overview`](./docs/plans/m09_io_and_aec_plan.html#m09-wasapi-loopback/overview))
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (`tests/test_audio/test_loopback.py`, `tests/test_dsp/test_aec.py`: silent non-blocking read, multi-channel/7.1 mixdown, consumer-side drift slip, synthetic RIR ERLE ≥ 20 dB, DTD + louder-speaker & self-loopback protection, arbitrary `44.1 kHz` 139/140 & 64 block continuity, dereverb attenuation, divergence guard)
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [x] Manual testing (Manual Test Case 13 part 1: WASAPI loopback live packet capture & delay lock — works decently; see `KD-001` in [`KNOWN_DEFECTS.md`](./KNOWN_DEFECTS.md) for ambient feedback above `-8 dB` input trim)

### Task 9-003: Optional AEC Node UI, Basic/Advanced Popups, Live Diagnostics, Echo Test Burst & Toggle Live Preview (`design/mockup/`, `src/api/controllers.py`, `src/api/server.py`, `src/config/schema.py`, `src/config/state_store.py`)
- [x] Register optional `aec` node in `+ Add Filter` (unlocked in `--test-env`, auto-splice/unbridge wiring), wire Basic "Cancel Speakers Feedback Loop" (including atomic `0%` override parity) + full Advanced parameter grid + live ERLE/Delay/Loopback/DTD telemetry + `AecEchoTestBurstPlayer` + I/O dBFS meters + immediate `"preview": true` on all segmented toggles + continuous 48 kHz `MonitorRingProcessor` `AudioWorklet` browser monitor + `GET /api/devices` `playback_outputs` & `POST /api/audio/loopback`
  - [x] Plan ([`docs/plans/m09_io_and_aec_plan.html#m09-ui-api/overview`](./docs/plans/m09_io_and_aec_plan.html#m09-ui-api/overview))
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (`tests/test_api/test_m09_io_and_aec_api.py`: `playback_outputs`, `POST /api/audio/loopback`, `--test-env` optional `aec` unlock, settings hydration, Basic 0% override parity, UI element & `AudioWorklet` contract verification)
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [x] Manual testing (Manual Test Case 13 part 2: Add Echo Cancellation, verify live speaker cancellation & `/review.html` — verified decently on hardware; `KD-001` logged in [`KNOWN_DEFECTS.md`](./KNOWN_DEFECTS.md))

---

## MILESTONE 10: High-Pass Filter Node *(Implemented 2026-12-07; manual hardware sweep pending)*

### Task 10-001: High-Pass Filter DSP Engine & Workstation Popup Binding (`src/dsp_math/high_pass_sos_designer/`, `src/dsp_nodes/highpass/`)
- [x] Implement one-class-per-directory `HighPassSosDesigner`, `SmoothedHighPassCascade`, `HighPassSlopeCrossfader`, `ParametricCrossfader` (`src/dsp_math/`) and `HighPassFilterNode` (`src/dsp_nodes/highpass/`: `cutoff` $20\text{–}300\text{ Hz}$, `slope` $6 / 12 / 18 / 24\text{ dB/oct}$ exact $-3.01\text{ dB}$ Butterworth factorization, mode-aware dominant-stage `qFactor` $0.5\text{–}2.0$, `float64` SOS with in-place `(2, 6)` coefficient updates, $\le 32$-sample coefficient ramp while parameters move ($\tau = 10\text{ ms}$, log-cutoff), and $20\text{ ms}$ equal-gain slope-switch crossfade with pending-slope latch), wired to `DefaultNodeCatalog`, `HPF_FIELDS`, `PUT /api/nodes/hpf`, and HPF presets (`close`, `far`, `heavy_desk`)
  - [x] Research Dossier ([`docs/dsp_research/high_pass_filter.md`](./docs/dsp_research/high_pass_filter.md))
  - [x] Plan ([`docs/plans/m10_high_pass_filter_plan.md`](./docs/plans/m10_high_pass_filter_plan.md))
  - [x] Plan review *(v2.1 audit-corrected; O1–O5 resolved under user delegation; approved by the user 2026-12-07)*
  - [x] Implement *(2026-12-07; cascade engine and slope transition relocated to `src/dsp_math/` as reusable DSP; hpf joins the `--test-env` chain after `gate`)*
  - [ ] Implementation code review
  - [x] Write unit tests ($-3.01\text{ dB}$ accuracy at cutoff $f_c$ across all 4 slopes, sub-bass attenuation per slope order, `20 Hz / Q=2.0` stability, sweep & slope-switch click-free bounds, zero `NaN`/`Inf`)
  - [ ] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [ ] Manual testing ([`MANUAL_TESTING_PLAN.md`](./MANUAL_TESTING_PLAN.md) Test Case 18: open High-Pass popup in browser, sweep Cutoff Hz, Q, and Slope while solo-auditioning)

---

## MILESTONE 11: Noise Gate Node *(Prioritized Next After M09 Review)*

### Task 11-001: Basic & Advanced Hysteresis Noise Gate DSP Engine & Default `in → gate → aec → … → out` Optional Topology (`src/dsp_nodes/gate/node.py`, `main.py`, `src/config/schema.py`, `src/config/state_store.py`, `src/audio/engine.py`, `src/dsp_nodes/aec/node.py`, `design/mockup/`)
- [ ] Implement `NoiseGateNode` supporting Basic Mode (`thresh`, `floor`, `6.0 dB` auto-hysteresis, `RMS`) and Advanced 5-State Machine (`CLOSED`, `ATTACK`, `OPEN`, `HOLD`, `RELEASE` with `closeThresh` hysteresis, `attack`, `hold`, `release`, and `detectMode` RMS/Peak), place both optional `gate` and `aec` on the default canvas in `input -> gate -> aec -> [other nodes] -> output` order (with generalized remove-bridge / rank-ordered re-add splice, schema `v1 -> v2` migration, lazy loopback arming, and `PbfdafEchoCanceller` upstream-gate weight preservation), wired to `PUT /api/nodes/gate` and streaming live gate state & dual-threshold input envelope to the browser popup bar *(breaks idle ambient floor feedback noted in [`KNOWN_DEFECTS.md`](./KNOWN_DEFECTS.md) `KD-001`)*
  - [x] Plan ([`docs/plans/m11_noise_gate_plan.html`](./docs/plans/m11_noise_gate_plan.html) & [`docs/plans/phase3_plan.html#m11-gate/overview`](./docs/plans/phase3_plan.html#m11-gate/overview))
  - [x] Plan review *(Approved & implemented)*
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (Silence muting, speech opening, anti-chatter hysteresis verification, exact hold sample duration, attack/release ballistics)
  - [ ] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [ ] Manual testing (Manual Test Case 14: Open Noise Gate popup in browser, observe live input envelope vs. threshold markers, and test gate opening/closing while speaking)

### Task 11-002: M11.1 Idle-Room Anti-Latch, `KD-001`/`KD-002` Hardening & Canonical `aec -> gate` Order (`src/dsp_nodes/gate/node.py`, `src/dsp_nodes/aec/node.py`, `src/config/schema.py`, `src/api/`, `design/mockup/`)
- [x] Research & implement `GateSidechainFilter` (4th-ord `250 Hz` HPF + 2nd-ord `4.5 kHz` LPF), `15 ms` RMS, `AmbientNoiseFloorTracker` (`12 × 200 ms` stationarity-gated Min-Stats anti-latch + non-blocking 1.5 s P95 room calibration via `POST /api/nodes/gate/calibrate`), Valin (2007) continuous per-bin step + WebRTC AEC3 subtractive RES + Cohen & Berdugo (2002) MCRA dereverb + DTD-gated howl notch suppressor + active-tail GCC-PHAT lock hysteresis (`BulkDelayEstimator`), Schema V3 (`input -> aec -> gate -> ... -> output`), Monitor Ring tightening (`256`-spl HTTP / `768–3072`-spl Worklet), Solo-Audition AEC Guard, and Honest AEC/Gate UI
  - [x] Research Dossiers ([`docs/dsp_research/noise_gate.md`](./docs/dsp_research/noise_gate.md), [`docs/dsp_research/acoustic_echo_cancellation.md`](./docs/dsp_research/acoustic_echo_cancellation.md))
  - [x] Plan ([`docs/plans/m11_1_idle_room_fix_plan.html`](./docs/plans/m11_1_idle_room_fix_plan.html))
  - [x] Plan review *(Approved & implemented)*
  - [x] Implement (`Tasks 11-002A`, `11-002B`, `11-002C`, `11-002D`)
  - [x] Implementation code review & SOLID AST audit (`0` procedural defs, `0 -> None` methods)
  - [x] Write unit & API tests (`tests/test_dsp/test_gate.py`, `tests/test_dsp/test_aec.py`, `tests/test_config/test_schema.py`, `tests/test_api/test_m11_gate_api.py`, `tests/test_api/test_m09_io_and_aec_api.py`)
  - [ ] Testing
    - [x] Integration testing (`163 / 163` pytest passing, `node --check mockup.js` exit `0`)
    - [x] Smoke tests
    - [x] Black box testing
    - [ ] Manual testing (Live open-speaker hardware verification of `KD-001`, `KD-002`, 1.5 s room calibration, and idle-room recording)

---

## MILESTONE 12: Dynamic Range Compressor & Peak Limiter Nodes

### Task 12-000: Shared M12 `dsp_math` Primitives & `SafetyLimiter` (`src/dsp_math/`, `src/dsp_output_controls/safety_limiter.py`)
- [x] Extend `DspUnitConverter` (`db_to_linear_into`), add `SlidingWindowMin` (van Herk-Gil-Werman `minimum_filter1d` block fast path + Lemire $O(1)$ monotonic scalar deque), `CascadedBoxSmoother` (drift-free `int64` `1 << 32` + vectorized `cumsum` $K=3$ box FIR), `TruePeakOversampler` (unmodified normative ITU-R BS.1770-4/5 Table 3 48-tap 4-phase polyphase FIR + aligned `|x[n-6]|` impulse guard, `6`-sample alignment), `KWeightingLoudnessMeter` (BS.1770-4 / Brecht De Man arbitrary-rate bilinear 2-stage K-weighting + `400 ms` `int64` momentary LUFS) in `src/dsp_math/`, and implement the reserved `SafetyLimiter(ILevelStage)` (Signalsmith 4-stage zero-overshoot brickwall core with slow-charging dual-stage PDR and zero hard clipping) in `src/dsp_output_controls/safety_limiter.py`
  - [x] Research Dossier ([`docs/dsp_research/compressor_and_limiter.md`](./docs/dsp_research/compressor_and_limiter.md), [`docs/dsp_research/dynamics_primitives.md`](./docs/dsp_research/dynamics_primitives.md))
  - [x] Plan ([`docs/plans/m12_compressor_and_limiter_plan.html#m12-math-controls/overview`](./docs/plans/m12_compressor_and_limiter_plan.html#m12-math-controls/overview))
  - [x] Plan review *(Approved 2026-12-03)*
  - [x] Implement
  - [x] Implementation code review *(1 class/file, zero standalone `def`, zero `-> None`, AST verified)*
  - [x] Write unit tests (`tests/test_dsp_math/`, `tests/test_dsp_output_controls/test_safety_limiter.py`: `SlidingWindowMin` brute-force parity, `CascadedBoxSmoother` `1M`-sample zero-drift & unity impulse sum, `12 kHz` $45^\circ$ `f_s/4` ISP catch & single-impulse guard, BS.1770 / Brecht De Man K-weighting `997 Hz` multi-rate calibration, `SafetyLimiter` zero-overshoot & block-split invariance)
  - [x] Testing
    - [x] Integration testing *(317 / 317 full suite passing with `NO_PROXY=127.0.0.1,localhost`)*
    - [x] Smoke tests *(16 / 16 smoke tests passing)*
    - [x] Black box testing *(independent 4x BS.1770 output probe + Ruff + architecture guard)*

### Task 12-001: Dynamic Range Compressor & Uniform Vocal Leveler (`src/dsp_nodes/compressor/`)
- [x] Implement one-class-per-file `src/dsp_nodes/compressor/` package (`CompressorNode`, `SoftKneeGainComputer`, `CompressorBallisticsSmoother`, `CompressorSidechainFilter`, `CompressorLevelDetector`, `CompressorMacroMapper`, `EffectiveCompressorProfile`, `CompressorConstants`, `CompressorPresetCatalog`, allow-listed `keys.py`/`modes.py`, and guarded CLI `__init__.py`) featuring `100 Hz` 2nd-order Butterworth SC-HPF, `10 ms` causal `lfilter` RMS / Peak downward detector, `28 ms` slow-RMS noise-safe three-zone Upward Compression (`-60..-50 dBFS` raised-cosine silence taper & `80/10 ms` safety ballistics in Basic Mode; `0 dB` in Advanced Mode), $C^1$ quadratic soft knee, dual-stage parallel-RC PDR, decoupled Basic macros, `6` calibrated presets (`balanced` default), and Momentary LUFS telemetry
  - [x] Research Dossier ([`docs/dsp_research/compressor_and_limiter.md`](./docs/dsp_research/compressor_and_limiter.md), numerical validation addendum [`docs/dsp_research/compressor_node_validation.md`](./docs/dsp_research/compressor_node_validation.md))
  - [x] Plan ([`docs/plans/m12_compressor_and_limiter_plan.html#m12-compressor/overview`](./docs/plans/m12_compressor_and_limiter_plan.html#m12-compressor/overview) & [`docs/plans/phase3_plan.html#m12-compressor/overview`](./docs/plans/phase3_plan.html#m12-compressor/overview))
  - [x] Plan review *(Approved 2026-12-03)*
  - [x] Implement
  - [x] Implementation code review *(1 class/file except allow-listed `keys.py`/`modes.py`, zero standalone `def`, zero `-> None`, AST verified)*
  - [x] Write unit tests (`tests/test_dsp/test_compressor.py`: $C^1$ soft-knee slope continuity & `W=0`/`R=1` guards, §7.6 monotonicity across `-70..+6 dBFS` fixing whisper inversion, zero-crossing THD suppression on `150 Hz` tones, `40 Hz` SC-HPF rejection, charge-form slow PDR vs. `3 ms` click decay, lookahead alignment, CLI execution, `NaN`/`Inf` safety)
  - [x] Testing
    - [x] Integration testing *(325 / 325 full suite passing with `NO_PROXY=127.0.0.1,localhost`)*
    - [x] Smoke tests *(17 / 17 smoke tests passing)*
    - [x] Black box testing *(offline `NodeCliRunner` WAV round-trip + Ruff + architecture guard)*
    - [x] Manual testing — Live `--test-env` Graph & Popup Pass *(Verified live by the user 2026-12-04 on `main` (`.\.venv\Scripts\python.exe main.py -w 8765 -hl --test-env`): `comp` unlocks and runs in the live V4 graph (`input -> aec -> gate -> comp -> limiter -> output`) — the unlock itself is also verified automatically by `implemented_nodes` / `locked_nodes` / `/api/graph` and `tests/test_api/test_m12_comp_and_limiter_api.py` — and inside the Compressor popup the Boost Whispers & Limit Yells macros, the target-volume pills, all `6` presets, the `detectMode` / `rmsWindowMs` / `sidechainHpfHz` / `autoRelease` controls and the live LUFS / gain-reduction readouts behaved correctly while solo-auditioning)*
    - [ ] Manual testing residual — `comp` Raw vs. Filtered A/B capture on `/review.html` *(Not re-run in the 2026-12-04 session; the dual-track recorder and A/B page themselves are already verified on hardware for `input`/`output`/`aec` by Test Cases 10–13, so only the `comp`-in-chain capture is outstanding)*

### Task 12-002: Lookahead Brickwall True-Peak Limiter (`src/dsp_nodes/limiter/`)
- [x] Implement one-class-per-file `src/dsp_nodes/limiter/` package (`PeakLimiterNode`, `LimiterConstants`, `LimiterPresetCatalog`, allow-listed `keys.py`/`modes.py`, and guarded CLI `__init__.py`) composing `SafetyLimiter` + `HeadroomMeter` from `src/dsp_output_controls/`, supporting compliant ceilings (`-12..0 dBTP`, `-1.0 dBTP` default), `5` calibrated presets (`gamer_scream`, `opus_discord_safe`, `headphone_safe`, `broadcast_master`, `loud_max`), batch-safe preset timing, and True-Peak/Headroom telemetry
  - [x] Research Dossier ([`docs/dsp_research/compressor_and_limiter.md`](./docs/dsp_research/compressor_and_limiter.md), online verification & preset benchmarks [`docs/dsp_research/limiter_node_validation.md`](./docs/dsp_research/limiter_node_validation.md))
  - [x] Plan ([`docs/plans/m12_compressor_and_limiter_plan.html#m12-limiter/overview`](./docs/plans/m12_compressor_and_limiter_plan.html#m12-limiter/overview) & [`docs/plans/phase3_plan.html#m12-limiter/overview`](./docs/plans/phase3_plan.html#m12-limiter/overview))
  - [x] Plan review *(Approved 2026-12-03)*
  - [x] Implement
  - [x] Implementation code review *(1 class/file except allow-listed `keys.py`/`modes.py`, zero standalone `def`, zero `-> None`, Ruff + Pyrefly 0 errors/0 warnings, AST verified)*
  - [x] Write unit tests (`tests/test_dsp/test_limiter.py`: independent 4× BS.1770 probe verifying $+12\text{ dBFS}$ bursts & `12 kHz` $45^\circ$-phase ISPs never exceed ceiling with zero hard clipping, transparent `-12 dBFS` passband, fast vs. smooth + PDR recovery, preset batch parity, CLI execution)
  - [x] Testing
    - [x] Integration testing *(330 / 330 full suite passing with `NO_PROXY=127.0.0.1,localhost`)*
    - [x] Smoke tests *(18 / 18 smoke tests passing)*
    - [x] Black box testing *(offline `NodeCliRunner` WAV round-trip + Ruff + Pyrefly + architecture guard)*
    - [x] Manual testing — Live `--test-env` Graph & Popup Pass *(Verified live by the user 2026-12-04 on `main` (`.\.venv\Scripts\python.exe main.py -w 8765 -hl --test-env`): `limiter` unlocks and runs in the live V4 graph — the unlock itself is also verified automatically by `implemented_nodes` / `locked_nodes` / `/api/graph` and `tests/test_api/test_m12_comp_and_limiter_api.py` — and inside the Limiter popup the ceiling chips (`-3.0` / `-1.5` / `-1.0` / `-0.3`), the `-12..0 dBTP` ceiling slider, the release / lookahead / `holdMs` sliders, all `5` reaction-mode presets incl. `opus_discord_safe`, the `autoRelease` toggle and the live True-Peak / headroom readouts behaved correctly while solo-auditioning; the `dsp_health` top-bar pill and node badges were exercised in the same session)*
    - [ ] Manual testing residual — `limiter` Raw vs. Limited A/B capture on `/review.html`, the `Scream Blocked` badge-vs-ceiling observation, and the `KD-005` timing-geometry re-test *(None of the three was performed on 2026-12-04: the A/B page itself is verified on hardware for `input`/`output`/`aec` by Test Cases 10–13, the `Scream Blocked` badge was not separately reported against live peaks, and changing `lookahead` / `holdMs` / `reactionMode` while audio flows stays unsafe until `KD-005` Part 3b lands — `SafetyLimiter._reconfigure_windows()` still re-cuts the windows with no fade-out/reset/fade-in)*

### Task 12-002B: Catalog Unlock, Schema V4 Migration, Mockup UI Sync & Golden/Integration Tests (`src/dsp_nodes/default_node_catalog.py`, `src/config/schema.py`, `design/mockup/`, `tests/`)
- [ ] Mark `NodeIds.COMP` and `NodeIds.LIMITER` as `IMPLEMENTED` in `DefaultNodeCatalog`, add safe Schema V3 $\to$ V4 migration (upgrading untouched `V3_TEST_ENV_NODES` to `V4_TEST_ENV_NODES` `input -> aec -> gate -> comp -> limiter -> output` and refreshing untouched legacy `comp`/`limiter` factory defaults), update `design/mockup/` presets/macros/chips/telemetry (`applyCompSimpleMacros()`, 6 comp presets, 5 limiter presets, 6 overarching presets, LUFS & True-Peak UI), update `LayoutRules`, and append golden vector / smoke / CLI-chain / API tests *(Part 3a landed 2026-12-03: catalog unlock, Schema V3 $\to$ V4 migration + tests, `LayoutRules` allow-list/`COMP_NAMES`/`LIMITER_NAMES`, mockup `SETTINGS_SCHEMA_FALLBACK_VERSION = 4` stamp, single-writer `INodeCommandExecutor` + DSP worker exception guard, `KD-004` `Resolved`, whole-milestone review findings #1–#10 fixed. Mockup UI Sync + Part B (`dsp_health` display) landed 2026-12-04 (`8433e63`); the golden-vector / CLI-chain / dedicated M12 API / V4 smoke additions landed 2026-12-04 (`62800a3`) and were live-verified the same day (`470 / 470`). All deliverables landed including **Part 3b** `KD-005` `SafetyLimiter` geometry-change fade-out/reset/fade-in (commit `6b12047`))*
  - [x] Research Dossier ([`docs/dsp_research/compressor_and_limiter.md`](./docs/dsp_research/compressor_and_limiter.md))
  - [x] Plan ([`docs/plans/m12_compressor_and_limiter_plan.html#m12-integration-ui/overview`](./docs/plans/m12_compressor_and_limiter_plan.html#m12-integration-ui/overview))
  - [x] Plan review *(Approved 2026-12-03)*
  - [ ] Implement *(Part 3a done 2026-12-03: `DefaultNodeCatalog` rows for `NodeIds.COMP` / `NodeIds.LIMITER` carry `cls.IMPLEMENTED` = `NodeImplementationStatus.IMPLEMENTED` with `CompressorNode` / `PeakLimiterNode` factories; `SettingsSchemaConstants.CURRENT_SCHEMA_VERSION = 4` with `SettingsSchemaMigrator._upgrade_v3_to_v4` (`V4_TEST_ENV_NODES` / `V4_TEST_ENV_EDGES` `input -> aec -> gate -> comp -> limiter -> output`, untouched-legacy refresh via `_upgrade_v3_node_params` + `V3_LEGACY_COMP_PARAMS` / `V3_LEGACY_LIMITER_PARAMS`, idempotent, V3 backup kept); mockup `SETTINGS_SCHEMA_FALLBACK_VERSION = 4` + dynamic `schema_version` stamp; single-writer `INodeCommandExecutor` (`src/audio/command_executor.py`, `worker_command_executor.py`, `inline_command_executor.py`, `pending_command.py`) and per-block DSP worker exception guard. Mockup UI Sync + Part B done 2026-12-04 (`8433e63`, `design/mockup/index.html` / `mockup.js` / `style.css`): `CompressorPresetUiCatalog.PRESETS` (`6` presets, `balanced` default) and `LimiterPresetUiCatalog.PRESETS` (`5` presets incl. the previously missing `opus_discord_safe`) are now the single source for `nodePresets.comp` / `nodePresets.limiter`, mirroring the backend catalogs 1:1; `CompressorMacroUiMapper.resolveBasic()` ports the backend quadratic macro math; `LimiterUiConstants.MIN/MAX_CEILING_DB = -12.0 / 0.0` bound both ceiling sliders; `LimiterPresetUiCatalog.CEILING_CHIPS` are the distinct backend preset ceilings (`-3.0` / `-1.5` / `-1.0` / `-0.3`); the popups gained the missing controls — limiter `holdMs` + `autoRelease`, comp `detectMode` / `rmsWindowMs` / `sidechainHpfHz` / `autoRelease`; `NodeTelemetryReadoutPresenter` renders comp `momentary_lufs` and limiter `output_true_peak_dbtp` / `headroom_db` live readouts; `DspHealthPresenter` ships the top-bar health pill plus per-node `AUTO-BYPASS` / `FAULT` / `RECOVERED` badges from `GET /api/state` `dsp_health` + `dsp_errors`. Remaining: **Part 3b** — `SafetyLimiter._reconfigure_windows()` (`src/dsp_output_controls/safety_limiter.py`) still re-cuts the min-window / box-smoother state with no fade-out/reset/fade-in, so `KD-005` stays `Open`)*
  - [ ] Implementation code review *(Part 3a reviewed 2026-12-03 — whole-milestone review findings #1–#10 each resolved in their own commit and recorded in [`KNOWN_DEFECTS.md`](./KNOWN_DEFECTS.md) under `KD-004` `Resolved`. The 2026-12-04 mockup UI sync / Part B front-end (`8433e63`) and the 2026-12-04 test additions (`62800a3`) pass the mechanical gates on `main` — `node --check design/mockup/mockup.js` exit `0`, `470 / 470` pytest including `tests/architecture/` and `tests/test_api/test_gui_contract.py` — but have not yet had their own line-by-line review pass, and **Part 3b is implemented (`KD-005` Resolved)**, so the task-level review gate is closed)*
  - [x] Write unit & API tests (`tests/test_config/test_schema.py` V4 migration, `tests/test_api/test_m12_comp_and_limiter_api.py`, `tests/architecture/`, `tests/smoke/`, `tests/integration/`, additive `tests/golden/`) *(All planned homes landed. Part 3a (2026-12-03): `tests/test_config/test_schema_v4_migration.py` (`21` collected tests — topology upgrade/permute/preserve, tuned-param survival & backfill, strict value typing, garbage-section robustness, DOM-style ids, idempotency, legacy-version chain, factory-default parity with the calibrated node presets, and the V3-on-disk $\to$ V4 rewrite with V3 backup), `tests/test_api/test_schema_v4_api.py` (schema-stamp contract: current stamp never re-migrated, V3 stamp upgrades), `tests/test_api/test_gui_contract.py` (GUI stamp tracks `CURRENT_SCHEMA_VERSION`, no hardcoded `schema_version` literal), `tests/test_config/test_schema.py` V4 updates, `tests/architecture/test_module_layout.py` (`COMP_NAMES` / `LIMITER_NAMES` + compressor/limiter `keys.py`/`modes.py` allow-list), and the Part 3a executor suites `tests/test_audio/test_command_executors.py`, `tests/test_audio/test_engine_command_path.py`, `tests/test_api/test_live_node_updates_api.py`, `tests/test_api/test_live_graph_commands_api.py`, `tests/test_api/test_global_update_consistency.py`, `tests/test_api/test_settings_hydration_failure_api.py`, `tests/test_api/test_dsp_health_api.py`. Test deliverables (2026-12-04, `62800a3`): additive `tests/golden/` — `GoldenVectorSuite.dynamics_cases()` records the `4` dynamics cases `node_comp_basic`, `node_comp_advanced`, `node_limiter_fast`, `node_limiter_smooth`, growing `golden_vectors.npz` from `48` to `84` arrays while all `48` pre-existing arrays stay byte-identical (verified by key-wise comparison against `62800a3^`), plus `TestDynamicsGoldenCases` (archive completeness, deterministic regeneration, limiter cases hold their ceiling on full-scale bursts, compressor cases freeze mode-dependent gain and latency); CLI-chain parity — `IntegrationConstants.NODE_FLAGS` now walks the full V4 chain `input -> aec -> gate -> comp -> limiter -> output` and `TestCliChainEquivalence.test_cli_chain_equals_in_process_chain` compares the CLI chain to the in-process chain, with `TestDynamicsCliMatchesGolden` running the comp/limiter CLI entry points as subprocesses against the golden arrays and `TestEntryPoints.test_entry_point_subprocess_all_nodes` covering every node package; `tests/test_api/test_m12_comp_and_limiter_api.py` (`6` black-box tests — V4 graph unlock with factory defaults, comp advanced batch + invalid-payload rollback, partial-batch sibling-key isolation, limiter ceiling/lookahead bounds enforcement, reaction-mode preset & full state echo, rejected batches never resetting live state or persisting); `tests/smoke/test_module_smoke.py` gained `test_implemented_only_v4_chain_runs_real_audio` (`19` smoke tests total) and `tests/integration/test_pipeline_integration.py` (`4`) now runs `CompressorNode` + `PeakLimiterNode` in the implemented-only chain)*
  - [ ] Testing
    - [x] Integration testing *(Re-verified 2026-12-04 on `main` @ `74cb96b`: `470 / 470` full-suite pytest passing (`pytest -q`, `470 collected`, `107 s`), covering the V4 chain, the `comp`/`limiter` unlock, the single-writer executor, the additive golden vectors and the CLI-chain equivalence)*
    - [x] Smoke tests *(`19 / 19` in `tests/smoke/test_module_smoke.py`; `62800a3` added `test_implemented_only_v4_chain_runs_real_audio`, which builds the `--test-env` graph, asserts `ordered_ids == input -> aec -> gate -> comp -> limiter -> output`, asserts every node `is_implemented()`, and checks the real vocal clip stays finite and bounded through the full chain)*
    - [x] Black box testing *(Over-the-wire and out-of-process only: `tests/test_api/test_m12_comp_and_limiter_api.py` (`6` HTTP contract tests against a live server), `tests/test_dsp_cli/test_node_cli.py::TestEntryPoints::test_entry_point_subprocess_all_nodes` plus `TestDynamicsCliMatchesGolden` (`comp`/`limiter` `__init__.py` CLI subprocesses compared to the golden arrays), and `tests/architecture/` (`4` dependency-guard + `3` module-layout tests) — all green in the `470 / 470` run)*
    - [x] Manual testing — Live `--test-env` UI pass *(Verified live by the user 2026-12-04 on `main` (`.\.venv\Scripts\python.exe main.py -w 8765 -hl --test-env`): `comp` and `limiter` unlock cleanly in the live graph, presets (6 comp / 5 limiter), ceiling chips and sliders, the new `holdMs` / `autoRelease` / `detectMode` / `rmsWindowMs` / `sidechainHpfHz` controls, the LUFS / true-peak / headroom live readouts, the limiter reaction-mode toggle and the `dsp_health` top-bar pill with node badges all behaved correctly ("working all perfectly")*
    - [ ] Manual testing residual — `comp`/`limiter` Raw-vs-Filtered A/B capture on `/review.html` and the `KD-005` geometry-change-under-audio re-test *(Neither was performed on 2026-12-04. The unlock is additionally verified automatically (`implemented_nodes` returns `["input","aec","gate","comp","limiter","output"]`, neither `comp` nor `limiter` is in `locked_nodes`, `/api/graph` `ordered_ids` matches); the `/review.html` dual-track flow itself is verified on hardware for `input`/`output`/`aec` by Test Cases 10–13, and timing-geometry changes while audio flows remain unsafe until Part 3b lands)*

---

## MILESTONE 13: Neural Speech Gate & Multi-Client API Hook Node

### Task 13-000: Neural Speech Gate Research & Plan (scope change 2026-12-05: M13 becomes a neural speaking / not-speaking main gate)
- [x] Research Dossier ([`docs/dsp_research/neural_vad_gate.md`](./docs/dsp_research/neural_vad_gate.md)) + raw log ([`docs/dsp_research/logs/m13_neural_vad_research_log.md`](./docs/dsp_research/logs/m13_neural_vad_research_log.md))
- [x] Decisions D1-D7 approved by the user 2026-12-05 (Silero v5 first, onnxruntime, fail-open, EARS research-only, 60 ms lookahead, heuristic fallback, separate training venv)
- [x] Plan v1 deck (now [`docs/plans/_legacy/m13_neural_speech_gate_plan.html`](./docs/plans/_legacy/m13_neural_speech_gate_plan.html)); corrections C1-C9, proposals D8-D10
- [x] Primary-source re-validation + refactored-codebase plan v2 (2026-12-06): [`docs/plans/m13_neural_speech_gate_plan.md`](./docs/plans/m13_neural_speech_gate_plan.md), review [`docs/reviews/m13_plan_validation_review.md`](./docs/reviews/m13_plan_validation_review.md) (research corrections C-R1..C-R6, design gaps G1-G11, D9 revised, D11 new, open questions Q1-Q5)
- [x] User answered Q1-Q5 / D8-D11 (2026-12-06) → plan v2.1 (review §7): SpscRingBuffer → dsp_math, Silero not redistributed (user fetch), training code type-checked + samples to LFS later, latency ≤ 250 ms (default lookahead 150 ms), singing toggle, default location after `aec` + `gate`, D10 approved, push broadcast hook
- [ ] Plan review: resolve O1 (default chain vs optional) and O2 (built-in virtual PTT key), then explicit approval → only then Implement

### Task 13-001: `SpeechGateNode` Track A + heuristic fallback (`src/dsp_core/{i_voice_activity_source,i_async_worker_node,voice_activity_event}/`, `src/dsp_math/{mono_hop_framer,latest_value_slot}/`, `src/dsp_nodes/speech_gate/`)
- [ ] Plan v2 §2.1: `SileroVadRunner` + lazy `OnnxSessionHost` + `ModelAssetLocator` + `VadRunnerFactory`, `HeuristicVadRunner`, `VadInferenceWorker` (owns `StreamingResampler` + `MonoHopFramer`), SPSC sample ring (Q1), `LatestValueSlot`, `SpeechProbabilitySmoother`, `SpeechGateStateMachine`, `GateFadeEnvelope`, `SpeechGateEventRing`, `SpeechGateNode` (`NodeIds.SPEECH_GATE`, optional catalog entry, `DefaultSettingsFactory` `node-speech-gate`, `SettingsValueDomainConstants.SPEECH_GATE_FIELDS`, guarded CLI), pipeline/engine async-worker lifecycle, shadow-pool worker stop, Vue panel, golden vectors, smoke test
  - [x] Research Dossier · [x] Plan (v2 §2.1) · [ ] Plan review · [ ] Implement · [ ] Implementation code review · [ ] Write unit tests · [ ] Testing (integration, smoke, black box, manual with real mic, T-LAT-1 Silero onset latency) · [ ] Sync plan files

### Task 13-002: `ResonantVAD-CNN` Training Pipeline & Benchmark (`tools/vad_training/`, `requirements-training.txt`, `assets/models/`)
- [ ] Plan v2 §2.2: causal separable-conv PyTorch net (≤ 100 K params), licence-aware `DatasetManifest` (FSD50K CC0/CC-BY only, no Human-voice classes; MUSAN vocals = N), `TeacherLabeler` (Silero), `VadAugmenter`, `OnnxExporter`, `VadBenchmark` per SNR and per vocal style vs Silero / WebRTC; `MelFilterbank`, `StreamingCmvn`, `ResonantCnnRunner` (moved from 13-001)
  - [x] Research Dossier · [x] Plan (v2 §2.2) · [ ] Plan review · [ ] Implement · [ ] Implementation code review · [ ] Write unit tests · [ ] Testing · [ ] Sync plan files
  - Pre-download checks: Common Voice terms (Mozilla Data Collective); singing policy (Q5); pyrefly exclusion (Q3)

### Task 13-003: VAD SSE / Push-to-Talk Hook (`src/api/{vad_hook_broadcaster_service,vad_hook_client_cursor,vad_hook_controller}/`, `src/api/resonant_http_request_handler/`, `src/api/api_route_constants/`)
- [ ] Plan v2 §2.3: pull-model SSE (D11) on top of `IVoiceActivitySource`; `GET /api/hooks/vad/stream`, `GET /api/hooks/vad/status`, `POST /api/hooks/vad/test`; fail-safe `active: false`
  - [x] Research Dossier · [x] Plan (v2 §2.3) · [ ] Plan review · [ ] Implement · [ ] Implementation code review · [ ] Write unit tests · [ ] Testing · [ ] Sync plan files

### Task 13-004: Speaker recognition network (NN-2, future, not scheduled), 7-style vocal enrollment (whisper, normal, yell, high normal, high yell, low normal, low yell), vocal profiles and conditional muting — see dossier §9

### Task 13-001-legacy: (superseded heuristic design, kept as fallback-runner + 13-003 hook reference) Voice Activity Detection & Multi-Client API Hook Node (`src/dsp_core/voice_activity_source.py`, `src/dsp_nodes/vad_hook/`, `src/api/vad_hook_stream.py`, `src/api/controllers.py`, `src/api/server.py`, `design/mockup/`)
- [ ] Implement optional unity pass-through `VoiceActivityHookNode` (`vad_hook`, `IVoiceActivitySource`) combining speech-band (`300–3400 Hz`) adaptive SNR, speech-band energy ratio (SBR), 512-FFT spectral flatness (SFM), zero-crossing rate (ZCR), and a 4-state PTT-safe FSM (`SILENT → ONSET_DEBOUNCE → ACTIVE → HANGOVER` with `onsetMs` click rejection, `minHoldMs`, and `hangoverMs`), wired via `VadHookBroadcasterService` to multi-client SSE (`GET /api/hooks/vad/stream` with `TCP_NODELAY`, periodic `vad_heartbeat`, and fail-safe `active: false` on bypass/stop), `GET /api/hooks/vad/status`, and `POST /api/hooks/vad/test` for external Push-to-Talk button-press triggering
  - [x] Research Dossier ([`docs/dsp_research/voice_activity_hook.md`](./docs/dsp_research/voice_activity_hook.md))
  - [x] Plan ([`docs/plans/_legacy/phase3_plan.html#m13-vad-hook/overview`](./docs/plans/_legacy/phase3_plan.html#m13-vad-hook/overview))
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Bit-exact audio pass-through, 12 ms keyboard click rejection, speech onset/hangover timing, broadband noise SFM rejection, multi-client SSE fan-out, slow-client drop-oldest isolation, fail-safe `active: false` on bypass/stop, shadow-clone broadcast suppression)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing
    - [ ] Manual testing (Add Voice Activity Hook node in browser, connect `curl -N http://127.0.0.1:8765/api/hooks/vad/stream` or external PTT script, verify speech triggers `active: true` / `active: false` cleanly without keyboard-click false positives)

---

# PHASE 4: Graphic EQ + Live RTA Spectrum & AI / Acoustic Noise Reduction

## MILESTONE 14: Multi-Band Graphic EQ Node

### Task 14-001: Multi-Band Biquad Peaking EQ & Curve Interpolation Engine (`src/dsp_nodes/eq/node.py`)
- [ ] Implement cascaded Direct Form II Transposed Biquad Peaking EQ bank supporting 7-band, 10-band, 15-band, and Custom band counts ($3\text{–}32$ bands), custom band center `frequencies`, `gains` ($-18\text{ dB}$ to $+18\text{ dB}$), `outGain`, curve interpolation evaluators (`bezier`, `bspline`, `polyline`, `catmull`), and analytical frequency response $|H_{\text{total}}(f)|$, wired to `PUT /api/nodes/eq`
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Flat $0\text{ dB}$ identity test, band boost/cut accuracy, custom frequency spacing stability, analytical curve vs. empirical FFT impulse response match)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing
    - [ ] Manual testing (Drag EQ band nodes vertically and horizontally in the browser popup, switch 7/10/15/Custom bands, and verify live tonal shaping)

---

## MILESTONE 15: Real-Time Vocal Spectrum (RTA) Engine

### Task 15-001: 2048-FFT Real-Time Spectrum Analyzer & EQ Canvas Overlay (`src/visualizer/rta.py`)
- [ ] Implement 2048-sample sliding window Hann-windowed `rfft` engine computing Pre-EQ and Post-EQ vocal spectra in dBFS with exponential decay ballistics ($60\text{ dB/s}$), streaming logarithmic frequency bins via `TelemetryStreamService` directly into the browser mockup's interactive EQ RTA canvas
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests ($1\text{ kHz}$ sine peak bin accuracy, decay rate verification, Post-EQ boost/cut reflection in RTA bins)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing
    - [ ] Manual testing (Speak into mic with Graphic EQ popup open and verify real-time vocal harmonics animate smoothly behind the EQ curve)

---

## MILESTONE 16: Noise Profiler, RNNoise & DeepFilterNet AI Denoiser

### Task 16-001: Fixed-Frame FIFO Chunking Adapter & Room Noise Profiler (`src/dsp_math/denoise_fifo.py`, `src/dsp_nodes/denoise/noise_profiler.py`)
- [ ] Implement pre-allocated circular FIFO translating arbitrary engine buffer sizes ($64\text{–}1024$) into fixed $480$-sample ($10\text{ ms}$) frames, plus speech/silence VAD and ambient room noise sampler triggered by `POST /api/denoise/sample-noise` from the mockup's "Record Room Noise Sample" wizard
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Exact sample reconstruction across all buffer size presets, speech vs. fan noise VAD, noise floor RMS and spectral profile calculation)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing

### Task 16-002: RNNoise, DeepFilterNet & Hardware Tier Policy Service (`src/dsp_nodes/denoise/rnnoise_engine.py`, `src/dsp_nodes/denoise/deepfilter_engine.py`, `src/dsp_nodes/denoise/node.py`, `src/hardware/profiler.py`)
- [ ] Integrate hot-swappable `RNNoise` (low-CPU gaming) and `DeepFilterNet` ($48\text{ kHz}$ full-band studio) engines with configurable attenuation `limit` ($\text{dB}$), `vadThresh`, and `HardwareProfilerService` (`budget`, `mid`, `high` tier recommendations synced with the mockup's top ribbon simulator)
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (SNR improvement on noisy speech test vector, hot-swap between `Off`/`RNNoise`/`DeepFilterNet` without audio glitches or `NaN` output, hardware tier policy mapping)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing
    - [ ] Manual testing (Switch between RNNoise and DeepFilterNet in the browser popup and test hardware tier buttons in the top ribbon)

---

## MILESTONE 17: Dual-Mic Acoustic Noise Cancellation (ANC Input & ANC Filter)

### Task 17-001: Auxiliary Reference Mic Capture & NLMS Adaptive Subtraction (`src/dsp_nodes/anc_input/node.py`, `src/dsp_nodes/anc_filter/node.py`)
- [ ] Implement `AncMicInputNode` (secondary ambient microphone stream, `trim` dB, fractional/sample `delayComp` $0.0\text{–}20.0\text{ ms}$ distance compensation, `phaseInvert`) and 2-Input/1-Output `AncFilterNode` (NLMS adaptive phase cancellation, `strength`, `depthDb`, `phaseAlign`, `leakProtect` double-talk voice bleed guard, `filterBand`, `filterOrder`, `muStep`) wired to `PUT /api/nodes/anc_input` and `PUT /api/nodes/anc_filter`
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Correlated noise cancellation depth in dB, double-talk voice preservation when speech is present, delay line accuracy, dependency guard when `anc_input` is removed)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing
    - [ ] Manual testing (Add `ANC Mic Input` and `ANC Filter` via the `+` menu in the browser mockup, configure delay/strength, and verify live cancellation telemetry)

---

# PHASE 5: Extensibility, MCP Agent Control & Packaging

## MILESTONE 18: Multi-Instance Custom Node Spawning & Pipeline Reordering

### Task 18-001: Dynamic Node Factory & Custom Node Wizard Backend (`src/dsp_nodes/default_node_catalog.py` (registry-based; no separate factory))
- [ ] Implement `NodeFactoryService` supporting `POST /api/nodes/spawn` and `DELETE /api/nodes/<node_id>` to back the mockup's `+` Add Node drop-up menu and **"✨ Create Custom Node..."** wizard (cloning base DSP archetypes or multi-instance nodes with isolated filter states, custom names, badges, and default parameters)
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Unique `node_id` generation, isolated state buffers per spawned instance, clean removal and automatic wire healing in `AudioGraph`)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing
    - [ ] Manual testing (Create a custom node via the browser wizard, wire it into the chain, and verify independent parameter control and DSP processing)

---

## MILESTONE 19: Programmable Python Script Node Sandbox

### Task 19-001: User Script Context API & Fault-Isolated Custom DSP Node (`src/scripting/api.py`, `src/dsp_nodes/custom_node/node.py`)
- [ ] Define `UserScriptContext` giving custom user Python scripts safe access to audio buffer processing (`process(samples, sample_rate)`), built-in DSP primitives (Biquad filters, envelope followers, delay lines, FFT), and declarative UI parameter registration (`add_slider`, `add_toggle`, `add_dropdown`) rendered dynamically in the browser node popup via `POST /api/scripts/reload`
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Execute sample user scripts: saturator, de-esser, formant filter; verify exception catching, `NaN`/`Inf` scrubbing, and automatic passthrough fallback on error)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing
    - [ ] Manual testing (Load/edit a custom Python script in the browser modal, hot-reload it live while speaking, and adjust its auto-generated sliders)

---

## MILESTONE 20: Embedded MCP Server Connector for AI Agent Control

### Task 20-001: Model Context Protocol (MCP) Server Service (`src/mcp/server.py`)
- [ ] Implement an embedded MCP server exposing ResonantAudio's live state and controls as MCP Tools & Resources (`get_graph_topology`, `spawn_node`, `remove_node`, `connect_nodes`, `get_node_parameters`, `set_node_parameter`, `get_live_telemetry`, `create_custom_script_node`), synchronized with both the `AudioGraph` and the browser mockup GUI
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Thread-safe command dispatch from MCP handler to `PipelineStateStoreService` and `AudioGraph`, live UI state reflection)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Black box testing
    - [ ] Manual testing (Invoke MCP tools from an agent client and watch the browser mockup nodes, wires, and sliders update live)

---

## MILESTONE 21: Preset Persistence, Virtual Cable Provisioning, Standalone App Packaging & Rust Blueprint

### Task 21-001A: Manual Settings Export / Import — Tolerant *(pulled forward from Task 21-001; lands the file-transfer half of M21 early)*

- [x] Serialize the audio setup as a shareable JSON document and load a partial, hand-edited file back into the live pipeline with a per-field report — `GET /api/settings/export` + `POST /api/settings/import` + three buttons in the ⚙ **Local Settings Storage** row *(deliverable landed on `main` as `7fdac30` — `feat: add settings export/import with tolerant partial loading (Task 21-001A)` — live-verified by the user on `--test-env` 2026-12-04; plan deck [`docs/plans/settings_export_import_plan.html`](./docs/plans/settings_export_import_plan.html) Views `S21A-EXP-*` / `S21A-IMP-*`)*
  - [x] Plan *(2-axis floating-island deck with interactive UML, data/enums, algorithms, decisions and verification lenses for both chunks; authored 2026-12-04 in `e9aac16`)*
  - [x] Plan review *(user decisions recorded 2026-12-04: audio-only export — `ui` / `graph.audition` / `saved_at_iso` never leave the machine; merge onto the **current** document, never onto factory defaults; clamp continuous numerics, reject discrete ones; apply-then-persist; export answers through the standard JSON envelope with the filename carried as data)*
  - [x] Implement *(2026-12-04, `7fdac30` on `main`)*
    - `src/config/export_service.py` — `SettingsExportSections`, `SettingsExportConstants`, `SettingsExportService` (stateless audio-only projection of `UserSettingsDocument.to_dict()`, stamped with `document_kind` / `schema_version` / `app_version` / `exported_at_iso` / `sections`, plus the `resonantaudio-settings-v4-YYYYMMDD.json` filename and `Content-Disposition` value)
    - `src/config/import_report.py` — `ImportAction`, `ImportReportJsonKeys`, `ImportReportConstants`, `ReportValueFormatter`, `SettingsImportEntry`, `SettingsImportReport` (bounded to 200 entries, counts kept past truncation)
    - `src/config/import_domains.py` — `ImportFieldKind`, `ImportDomainMessages`, `ImportFieldDomain`, `SettingsValueDomainConstants`, `SettingsValueDomainResolver` (bounds **named from** the owning node constants; stub nodes get type-only domains derived from `DefaultSettingsFactory.DEFAULT_NODE_PARAMS`)
    - `src/config/import_service.py` — `SettingsImportConstants`, `ImportReportPaths`, `ImportClassification`, `TolerantSettingsLoader`, `SettingsImportService` (migrate → merge → clamp/reject → report → apply → persist)
    - `src/api/routes.py` + `src/api/controllers.py` — `ROUTE_SETTINGS_EXPORT` / `ROUTE_SETTINGS_IMPORT`, `ApiResponseKeys` transfer keys, `SettingsController.export_settings` / `import_settings` / `apply_imported_document`
    - `design/mockup/` — `SettingsTransferConstants`, `SettingsImportReportPresenter`, `Phase2WorkstationBridge.exportSettings` / `openUserSettingsImport` / `importFile` / `showImportReport`, the `#btn-export-settings` / `#btn-import-settings` / `#settings-import-input` / `#import-report-modal` markup and the `.import-*` styles
  - [x] Implementation code review *(as-built divergences from the deck recorded in the deck itself: stateless exporter returning a `dict` instead of a `SettingsExportEnvelope` + JSON string; `import_loader.py` split into `import_report.py` / `import_domains.py` / `import_service.py`; unknown keys and unknown node ids **rejected** rather than skipped; edges pre-validated with the loader's own reachability walk; apply-then-persist expressed as an injected `persist_and_apply` callback owned by `SettingsController`)*
  - [x] Write unit tests *(2026-12-04 — **52 new tests**: `tests/test_config/test_import_loader.py` 27 (merge matrix, domain resolver, drift guard over all **84** `DEFAULT_NODE_PARAMS` keys, 404-token leak guard), `tests/test_api/test_settings_transfer_api.py` 14 (live-HTTP export/import roundtrip, wire guards, verb/path guards, live-rejection isolation), `tests/test_config/test_export_service.py` 11)*
  - [x] Testing *(re-verified 2026-12-04 in this worktree: `pytest -q` → **522 passed** in 104 s, `470 → 522`; golden vectors untouched, `tests/architecture/` and `tests/test_api/test_gui_contract.py` green, ruff + Pyrefly 0/0)*
    - [x] Integration testing *(export → import → export identity asserted over a live server; a stripped file provably keeps the missing sections/nodes at their current values)*
    - [x] Smoke tests *(route-registration level: `test_both_new_routes_are_registered_once` asserts each template appears exactly once and `ApiRouter.get_route_count()` agrees; the `19` `pytest -m smoke` per-library suites were unaffected — no DSP code changed)*
    - [x] Black box testing *(live HTTP harness: 200 + report, 400 only for a future `schema_version`, 405 on the wrong verb, 404 on an unknown sub-path, 500 + report with the store revision unchanged when the worker refuses)*
    - [x] Manual testing *(user live-verified on `--test-env` 2026-12-04: exported the real settings, imported a hand-edited partial file, the report was correct and only the intended values changed — recorded as Test Case 17 in [`MANUAL_TESTING_PLAN.md`](./MANUAL_TESTING_PLAN.md))*

### Task 21-001: Shareable Named Preset Libraries (`src/config/presets.py`)
- [ ] Serialize and deserialize shareable named workstation preset packs (`presets/*.json` with node instances, custom nodes, links, 2D canvas positions, parameters, and script paths) via `GET /api/presets` and `POST /api/presets/save` *(Note: automatic local user settings persistence `settings.json` was pulled forward into Milestone 03, and the manual file-transfer half of this task — audio-only settings export plus tolerant partial import — was pulled forward and landed as **Task 21-001A** on 2026-12-04. What remains here is the shareable **named preset library** (`presets/*.json`, `GET /api/presets`, `POST /api/presets/save`) on top of that transfer layer.)*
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

### Task 21-002A: Stream the Main Output Into an Existing Virtual Input (`src/audio/hardware_output_stream_service/`, `src/audio/virtual_cable_detector/`) *(split from 21-002, 2026-12-08: no installer)*
- [ ] Auto-detect installed VB-Audio cables / Voicemeeter inputs, let the user flag any other device as a virtual input (**＋ Add a new virtual input…**, persisted in `global.user_virtual_outputs`), and stream the master output into the selected one through a drift-corrected, allocation-free server-side output stream; virtual inputs hidden from the AEC reference list; default destination None; browser monitor, cable output and Rec A/B run at the same time
  - [x] Plan ([`docs/plans/m21_virtual_input_output_plan.md`](./docs/plans/m21_virtual_input_output_plan.md), deck `#/milestone?m=m21&tab=plan`)
  - [x] Plan review (approved 2026-12-08, v1.2 incl. server-side monitor to a hardware device)
  - [x] Implement (2026-12-08; as-built notes and deviations in plan §11)
  - [x] Implementation code review (verification 2026-12-09, v1.3: seven defects fixed, plan §12; `KD-007` logged)
  - [x] Write unit tests (detector patterns, output stream lifecycle / drift / underrun / no-alloc, low-rate blocks, stall guards, routing sync, engine master push, output routing API, smoke)
  - [ ] Testing
    - [x] Integration testing (`tests/test_audio/test_engine_master_output.py`, `tests/test_api/test_output_routing_api.py`)
    - [x] Smoke tests (`tests/smoke/test_smoke_master_output.py`)
    - [ ] Manual testing (Test Case 20: Discord / OBS receive the voice from `CABLE Output` or Voicemeeter)

### Task 21-002B: Bundled Virtual Cable Silent Installer (`installer/setup_virtual_cable.py`) *(deferred, 2026-12-08)*
- [ ] Report driver status in the Global Settings badge and wire `POST /api/devices/install-virtual-cable` to launch `VBCABLE_Setup_x64.exe -i -h` with UAC elevation and refresh devices on completion (detection and routing ship in 21-002A)
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Mocked UAC elevator invocation, driver detection, exit code `0` vs `3010` handling)
  - [ ] Testing
    - [ ] Integration testing
    - [ ] Smoke tests
    - [ ] Manual testing

### Task 21-005: Stereo Output & Directional (Spatial) Input / Output *(added 2026-12-08 at user request)*
- [ ] Offer a true stereo master path (stereo node processing and stereo `VirtualOutput` / virtual-input stream instead of mono duplicated to L/R) and investigate directional input (multi-mic / beamformed capture) and directional output (panning / binaural placement)
  - [ ] Research (`docs/dsp_research/` dossier: stereo DSP cost, beamforming, binaural/HRTF rendering)
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests
  - [ ] Testing
    - [ ] Manual testing

### Task 21-003: Standalone Windows Bundle & App-Mode Launcher (`installer/build_package.py`)
- [ ] Package the Python HTTP server, DSP engine, ONNX models, `design/mockup/` GUI assets, and bundled Virtual Cable installer via PyInstaller, launching the mockup automatically in a borderless desktop app-mode window (`pywebview` / Edge `--app=http://127.0.0.1:<port>`)
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Port allocation, asset path resolution under frozen `_MEIPASS` bundle, clean server shutdown on window close)
  - [ ] Testing
    - [ ] Smoke tests
    - [ ] Black box testing
    - [ ] Manual testing (End-to-end test with Discord and OBS Studio)

### Task 21-004: Finalize `RUST_MIGRATION_GUIDE.md` Blueprint
- [ ] Document empirical POC latency findings, HTTP/IPC state synchronization lessons, multi-instance graph patterns, scripting ABI design, and MCP server architecture for the production Rust port
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests (Documentation cross-link and schema consistency check)
  - [ ] Testing
    - [ ] Smoke tests
    - [ ] Manual testing
