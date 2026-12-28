# Simply Voice Proof of Concept (POC) — 22-Milestone Granular Development Plan

> **Note**: *Simply Voice* is the name of the application; until December 2026 it used the placeholder name *ResonantAudio*. The codebase is built via **agentic coding** (primarily Google Gemini, with occasional help from Claude and Qwen); this plan and the interactive UML/plan-review gates anchor hands-on developer oversight so the architecture stays structured and clean.

This document is the single source of truth for tracking implementation progress across sessions.
Work is structured into **5 Phases (22 incremental vertical-slice Milestones)**, starting by building an **HTTP Server Controlled API** in Python serving the Vue 3 + Vite + TypeScript + Stylus workstation frontend (`frontend/webapp/dist/`, migrated from the archived `design/mockup_legacy/`), turning it into a live GUI backed by a functional real-time Python audio and DSP implementation.

Hierarchy:
1. **Phases (`Phase 1` – `Phase 5`) & Milestones (`Milestone 01` – `Milestone 21`)**: Incremental, testable product stages.
2. **Tasks / User Stories (`Task M-00X`)**: Completable functional units within a milestone.
3. **Deliverables (`- [ ] ...`)**: Concrete engineering items.
4. **Execution Subtasks (`-- [ ] ...`)**: `Plan`, `Plan review`, `Implement`, `Implementation code review`, `Write unit tests`, and multi-layered `Testing` (`Integration`, `Smoke`, `Black box`, `Manual`).

---

## 📍 Current Session Pointer

*(Rewritten 2026-12-09 by the Phase 1–3 gap-closure review, merged into `main` and re-audited 2026-12-10. Statuses below are derived from the code and `MANUAL_TESTING_PLAN.md`.)*

- **Active Phase**: `Phase 3 (Core Real-Time Vocal DSP Nodes)` — M09, M10, M11, M12 implemented; M13 implemented (hook, model download, own-CNN toolchain; trained CNN weights pending); Phase 1 and 2 implemented (M04 finished 2026-12-12; its manual tests are in the backlog); M12 implemented and done 2026-12-13 (manual testing TC26 in the backlog).
- **Implemented, manual hardware check pending**: M10 HPF (TC18), M11 Noise Gate (TC14, KD-001/KD-002 live re-test), M13 speech gate and hook (TC21, TC23, deferred to [`BACKLOG.md`](./BACKLOG.md)), M03 restart persistence, M11.2 0 dB / +10 dB speaker checks. See the **Phase 1–3 Hardware Verification Checklist** below.
- **Implemented, done 2026-12-13, manual testing in backlog (code reviewed, automated gate green; Task 12-003 live-checked 2026-12-12; manual TC26 moved to [`BACKLOG.md`](./BACKLOG.md) "Finish testing compressor and limiter (M12)")**: M12 Tasks 12-000 to 12-003 (compressor, limiter, catalog/schema V4/UI sync, KD-004 residual hardening, plan [`docs/plans/m12_003_kd004_residual_plan.md`](./docs/plans/m12_003_kd004_residual_plan.md) v1.1).
- **Finished 2026-12-12 (implemented 2026-12-10, code reviewed, automated gate green; manual TC22/TC24 and the TC17 restart leg moved to [`BACKLOG.md`](./BACKLOG.md) "Finish testing telemetry and logging")**: M04 Tasks 4-001/4-002 (plan v3.0 + Deviations, [`docs/plans/m04_telemetry_stream_plan.md`](./docs/plans/m04_telemetry_stream_plan.md)) and Task 4-003 static runtime log, DSP-layer logging and `--dev` / `--telemetry` debug probes (plan v1.2 + Deviations, [`docs/plans/m04_003_debug_probes_plan.md`](./docs/plans/m04_003_debug_probes_plan.md)). `--telemetry` is **EXPERIMENTAL - SAFETY NOT GUARANTEED - USE AT YOUR OWN RISK**.
- **Implemented 2026-12-17 (as-built plans v2.0, code reviewed, automated gate green; manual TC21/TC23 in [`BACKLOG.md`](./BACKLOG.md))**: M13 Tasks 13-001d and 13-003; Task 13-002 infrastructure finished (runtime and toolchain); **the real training run and the acceptance benchmark T-13002-09 were skipped by the user on 2026-12-17 and live in [`BACKLOG.md`](./BACKLOG.md)** (Common Voice excluded, Git LFS deferred) ([`m13_001d_health_model_api_plan.md`](./docs/plans/m13_001d_health_model_api_plan.md), [`m13_002_causal_cnn_plan.md`](./docs/plans/m13_002_causal_cnn_plan.md), [`m13_003_vad_hook_plan.md`](./docs/plans/m13_003_vad_hook_plan.md)). Task 13-004 stays unscheduled.
- **Implemented 2026-12-26, code reviewed and merged (PR #7)**: M-GUI (new GUI and the name Simply Voice). Manual testing (TC32, [`BACKLOG.md`](./BACKLOG.md)) and the final right-click menu (Task GUI-005) are open.
- **Active Phase 5 slice**: M21 Task 21-002A (virtual-input output) implemented, verification fixes and output-routing robustness landed 2026-12-09/10 (manual TC20 pending); 21-001A landed 2026-12-04; 21-001B–21-005 pending.
- **Parallel Refactor Track (DSP Library Set)**: complete (S0–S4); Rust stages S5/S6 are intentionally documentation only (`RUST_MIGRATION_GUIDE.md` section 6). Legacy plan: [`docs/plans/_legacy/dsp_library_set_plan.html`](./docs/plans/_legacy/dsp_library_set_plan.html).
- **Test status**: `1180` passed / `4` skipped on `experimental` (2026-12-20, Windows Python 3.12; includes the nine review rounds of 2026-12-19/20); Ruff and Pyrefly clean; docs deck `--verify` in sync; golden vectors byte-identical (append-only). Every implemented Phase 1–3 plan lists only test files that exist (audit 2026-12-10).
- **Manual Verification Guide**: [`MANUAL_TESTING_PLAN.md`](./MANUAL_TESTING_PLAN.md) (Test Cases 1–13, 16, 17 verified; 14, 15, 18, 20, 21 pending; 19 verified; 22, 24, 25, 26 deferred to [`BACKLOG.md`](./BACKLOG.md); 23 planned).
- **Known Defects Register**: [`KNOWN_DEFECTS.md`](./KNOWN_DEFECTS.md) (`KD-001`/`KD-002` resolved in code, live speaker check in [`BACKLOG.md`](./BACKLOG.md); `KD-003`–`KD-005` resolved (KD-005 live re-test in TC26, [`BACKLOG.md`](./BACKLOG.md)); `KD-006` Fixed, verified live 2026-12-12; `KD-007` and `KD-011` (device refresh), `KD-014` (CORS), `KD-016` (fallback note) resolved 2026-12-20, `KD-012` (deepfilternet removed, Python limits set), `KD-008`–`KD-010`, `KD-013`, `KD-015` see register; `KD-017` mic replug recovery fixed, manual TC25 in [`BACKLOG.md`](./BACKLOG.md); `KD-018` speech gate misses whispers, In Progress: per-hop live decisions fixed 2026-12-14; `KD-019` resolved; `KD-020`/`KD-021` resolved 2026-12-19 in Task 10-002; `KD-022` and `KD-025` to `KD-059` resolved 2026-12-19, [fix plan](./docs/plans/code_review_fixes_2026-12-19_plan.md); `KD-023` and `KD-024` resolved 2026-12-20, [sweep plan](./docs/plans/open_defects_sweep_2026-12-20_plan.md); `KD-018` resolved (the detector-model part is deferred with the CNN training run in the backlog); `KD-001`/`KD-002`/`KD-015` wait for hardware, see [`BACKLOG.md`](./BACKLOG.md)).
- **Plans**: every milestone M01–M13 now has a plan document and a docs-deck **Plan tab** (`docs/deck_data/plans/<id>.json`, `docs/plans/<id>*.md`); original HTML decks are archived in [`docs/plans/_legacy/`](./docs/plans/_legacy/index.html).

> **Session Resume Rule**: start from this pointer, then `agent_memory/memories/current_state.md`. Next steps in order: (1) hardware verification checklist (deferred manual tests of finished work live in [`BACKLOG.md`](./BACKLOG.md)), (2) M13: the real ResonantVAD-CNN training run is a backlog item (`BACKLOG.md`); when picked up, run `train`, `export`, `benchmark` and ship the model only if it meets the acceptance gate.

---

## 🔒 Mandatory Subtask Execution & Plan Review Protocol

Every deliverable follows a strict **SOLID OOP Microservices** design and an explicit **plan-review approval gate** (details in `AGENTS.md`):

1. **Strict SOLID OOP & Microservices Rules**: one class per directory/file, every method returns a typed non-`None` value, no unencapsulated literals, Extended Hungarian notation, `try/except/finally` control flow (all enforced by `tests/architecture/`).
2. **What Happens in Each Subtask**:
   - **`Plan`**: write `docs/plans/<milestone-or-task>_plan.md` (classes, enums, typed signatures, constants, algorithm with research citations, bottom-up steps, TDD test contract) **and** the matching deck data `docs/deck_data/plans/<id>.json` (schema 1, listed in `plans/index.json`, checked by `PlanDataValidator` in `py tools/docs_extractor/__init__.py --verify`). It renders in the docs deck Plan tab (`docs/plans/index.html#/milestone?m=<id>&tab=plan`; several plans per milestone appear as task chips). DSP stages need a research file in `docs/dsp_research/` first.
   - **`Plan review` (MANDATORY USER GATE)**: the agent links the plan and pauses. **No implementation code is written until the user signs off.**
   - **`Implement`**: bottom-up by layer (`dsp_core` → `dsp_math` → `dsp_output_controls` → `dsp_nodes` → `dsp_graph` → `dsp_cli` → `config` → `audio` → `visualizer` → `api` → `main.py`), gate after every layer.
   - **`Implementation code review`**, **`Write unit tests`** (tests are written before implementation where the plan has a TDD contract), and multi-layered **`Testing`** (`Integration`, `Smoke`, `Black box`, `Manual`).
   - **Mandatory sync after tests pass**: regenerate AST/CFG bundles (`py tools/docs_extractor/__init__.py`), set the plan JSON status to `done` and its tests to `written`, update `DSP_SPECIFICATION.md`, `ARCHITECTURE.md`, `GUI_SPECIFICATION.md`, this file, `MANUAL_TESTING_PLAN.md` and `CHANGELOG.md`. Never mark `[x]` while the deck or tests lag the code. `--verify` fails on drift of the deck bundles, `milestones.json`/`phases.json` (generated from this file) and the `docs/plans/deck_data` copy.
3. **As-built back-fill rule**: for milestones implemented before the Plan-tab workflow existed, the plan document is generated from the code and marked *As-built* (no approval gate); original HTML decks stay unedited in `docs/plans/_legacy/`.

---

## 🗺️ 5-Phase / 22-Milestone Overview

Plans (docs deck: `docs/plans/index.html`, build via `frontend/docs-deck`; markdown sources in `docs/plans/`, deck data in `docs/deck_data/plans/`):
- **As-built plans**: [M01](./docs/plans/m01_scaffold_contracts_asbuilt.md) · [M02](./docs/plans/m02_http_server_asbuilt.md) · [M03](./docs/plans/m03_settings_store_asbuilt.md) · [M05](./docs/plans/m05_device_enumeration_asbuilt.md) · [M06 6-001..6-003](./docs/plans/m06_ring_buffer_monitor_asbuilt.md) · [M07](./docs/plans/m07_telemetry_meters_asbuilt.md) · [M08](./docs/plans/m08_dag_audition_recorder_asbuilt.md) · [M09](./docs/plans/m09_io_and_aec_asbuilt.md) · [M10](./docs/plans/m10_high_pass_filter_plan.md) · [M11](./docs/plans/m11_noise_gate_asbuilt.md) · [M11.1](./docs/plans/m11_1_idle_room_asbuilt.md) · [M11.2](./docs/plans/m11_2_loopback_aec_asbuilt.md) · [M12](./docs/plans/m12_dynamics_asbuilt.md) · [M13 13-001/b/c](./docs/plans/m13_neural_speech_gate_plan.md) · [M13 13-001c](./docs/plans/m13_001c_onset_protection_plan.md)
- **Task plans**: [M06 6-004](./docs/plans/m06_monitor_output_device_plan.md) · [M21 21-002A](./docs/plans/m21_virtual_input_output_plan.md) · [docs-deck Plan view](./docs/plans/docs_deck_plan_view_plan.md)
- **M13 as-built plans (2026-12-17)**: [13-001d](./docs/plans/m13_001d_health_model_api_plan.md) · [13-002](./docs/plans/m13_002_causal_cnn_plan.md) · [13-003](./docs/plans/m13_003_vad_hook_plan.md)
- **Legacy HTML decks (archived, unedited)**: [`docs/plans/_legacy/index.html`](./docs/plans/_legacy/index.html) (overarching roadmap, phase 1–3 decks, M04, M09, M11, M11.1, M11.2, M12, settings storage/export, refactor plans)

Detailed Markdown Specifications & Living Records:
- UI, Node Graph Canvas, Sockets, and Cable Routing: [`GUI_SPECIFICATION.md`](./GUI_SPECIFICATION.md)
- Audio DSP Algorithms, Equations, and Leveling Math: [`DSP_SPECIFICATION.md`](./DSP_SPECIFICATION.md)
- Academic & Specialist DSP Research Library (Mandatory Filter Grounding): [`docs/dsp_research/README.md`](./docs/dsp_research/README.md)
- Microservice Contracts, HTTP API & Concurrency Architecture: [`ARCHITECTURE.md`](./ARCHITECTURE.md)
- Manual Test Harness & Hardware Verification Steps: [`MANUAL_TESTING_PLAN.md`](./MANUAL_TESTING_PLAN.md)
- Known Defects & Deferred Room for Improvement: [`KNOWN_DEFECTS.md`](./KNOWN_DEFECTS.md)
- M09 Tabula-Rasa Review Briefing (historical): [`docs/reviews/m09_io_and_aec_review_notes.md`](./docs/reviews/m09_io_and_aec_review_notes.md) · M13 plan validation review (historical): [`docs/reviews/m13_plan_validation_review.md`](./docs/reviews/m13_plan_validation_review.md)

| Phase | # | Milestone | Focus | Status |
| :--- | :- | :--- | :--- | :--- |
| **Phase 1: Foundation, HTTP Control Server & Live Mockup Bridge** | **01** | Project Scaffolding, Dev Toolchain & Base Contracts | Directories (`src/api`, `src/dsp_core`, `src/dsp_math`, `src/dsp_nodes`, `src/dsp_graph`, etc.), `pytest`/`ruff`/`mypy`, `AudioNode` & `ServiceResult` | 🟢 Completed |
| **Phase 1** | **02** | Embedded HTTP API Server & Static Host (serves `frontend/webapp/dist/`) | OOP HTTP server hosting the Vue webapp build (originally `design/mockup/`) + REST state & control endpoints | 🟢 Completed |
| **Phase 1** | **03** | Local User Settings Storage, State Store & Mockup Sync *(Moved to Now)* | OS-local atomic `settings.json`, `PipelineStateStoreService`, runtime hydration & browser sync | 🟢 Completed (Automated Verified) |
| **Phase 1** | **04** | Real-Time Telemetry & Spectrum Streaming Endpoint | SSE `/api/telemetry/stream` (30 Hz) + shared multi-client SSE layer + Host/Origin guard; `/api/telemetry/snapshot` kept as fallback; Task 4-003 static runtime log + DSP-layer logging + `--dev` / `--telemetry` debug probes | 🟢 Completed 2026-12-12 (automated gate green, code reviewed; manual TC22/TC24 in backlog) |
| **Phase 2: Hardware Audio I/O, Ring Buffers & DAG Routing Engine** | **05** | Hardware Audio Device Enumeration Service | WASAPI scan, rate probing, `GET /api/devices` powering browser mic selectors | 🟢 Completed |
| **Phase 2** | **06** | Lock-Free SPSC Ring Buffers, Resampler & In-Browser Monitor | Pre-allocated ring buffers, format adapter, live Mic $\rightarrow$ Browser Web Audio Monitor | 🟢 Completed 2026-12-12 (6-004 monitor output routing `KD-006`: code reviewed with 5 findings fixed, TC19 verified live by the user) |
| **Phase 2** | **07** | Live Telemetry Collector & Browser Meter Integration | Nanosecond per-node timing, Peak/RMS dBFS meters, latency readout in mockup UI | 🟢 Completed |
| **Phase 2** | **08** | Topological DAG, Solo Audition & Dual-Track A/B Recorder | Kahn's topological sort, 4-mode $5\text{ ms}$ crossfade auditioning, Dual-Track Raw vs. Filter recorder & side-by-side `review.html` | 🟢 Completed |
| **Phase 3: Core Real-Time Vocal DSP Nodes** | **09** | Mic Input, Virtual Output & Optional Speaker AEC + Dereverb | Shared Primitives (`AudioHopFramer`), Smoothed Trim/Gain, $5\text{ Hz}$ DC Blocker, `outputCap`, 7.1-aware `ctypes` WASAPI Loopback Dual-Filter PBFDAF AEC & Room Dereverb | 🟢 Completed (`KD-001` Logged) |
| **Phase 3** | **10** | High-Pass Filter Node | $6 / 12 / 18 / 24\text{ dB/oct}$ Butterworth & Variable-$Q$ RBJ High-Pass Filter (`hpf`) + fixed `(2, 6)` `float64` SOS, 32-sample coefficient ramp & 20 ms slope crossfade | 🟢 Implemented 2026-12-07 (code reviewed; manual TC18 in backlog) |
| **Phase 3** | **11** | Noise Gate Node | Basic & Advanced 5-state hysteresis/hold gate (+ M11.1 idle-room hardening, M11.2 loopback/AEC fixes, 13-001c lookahead) wired to `gate` popup & live meter | 🟢 Implemented (code reviewed; manual TC14, KD-001/KD-002 live re-test and M11.2 0 dB / +10 dB checks in backlog) |
| **Phase 3** | **12** | Dynamic Range Compressor & Peak Limiter Nodes | "Boost Whispers & Limit Yells" leveler, soft-knee compressor, lookahead true-peak limiter, KD-005 geometry fade | 🟢 Implemented, done 2026-12-13 (12-000–12-003, automated gate green, code reviewed); manual testing TC26 in backlog |
| **Phase 3** | **13** | Neural Speech Gate & Multi-Client API Hook Node | `speech_gate` node (Silero v5 → own causal CNN), level gate, onset protection, lookahead, and multi-client SSE hook (`/api/hooks/vad/stream`) for external Push-to-Talk | 🟢 Completed 2026-12-21 for Phases 1-3 (13-001/13-001b/13-001c/13-001d/13-003 implemented; manual TC21/TC23 in backlog). Deferred to the late prototype stage by the user: 13-002 training run, 13-004 speaker recognition, 13-005 push-to-talk scanner |
| **Phase 4: Graphic EQ + Live RTA & AI / Acoustic Noise Reduction** | **14** | Multi-Band Graphic EQ Node | Visual equalizer with 3 to 32 bands, band removal, six curve types and the actual response in the popup; ten voice presets and own presets | 🟢 Implemented (code reviewed; manual TC29/TC31 in backlog) |
| **Phase 4** | **15** | Live Vocal Spectrum | Measured spectrum before and after the equalizer, streamed behind its curve | 🟢 Implemented (code reviewed; manual TC30 and the load comparison on an idle computer in backlog) |
| **Phase 4** | **16** | AI Denoise: DPDFNet, FastEnhancer & Inworld | DPDFNet on the processor, FastEnhancer and Inworld on graphics cards and NPUs, Inworld in its own process, late-frame fallback, settings & GUI | 🟢 Implemented |
| **Phase 4** | **17** | Dual-Mic Acoustic Noise Cancellation (ANC Input & Filter) | Aux reference mic capture (`anc_input`) + 2-In/1-Out NLMS adaptive subtraction (`anc_filter`) | ⚪ Pending |
| **Phase 4** | **M-GUI** | New GUI and the Name Simply Voice | New look after the Simply Voice design, tabs for Graph view, Stats, Settings and Compare, node settings in sub-tabs, rename with settings migration | 🟡 Implemented (automated gate green, code reviewed and merged; manual tests and the final right-click menu pending) |
| **Phase 5: Extensibility, MCP Agent Control & Packaging** | **18** | Multi-Instance Custom Node Spawning & Reordering | Backend factory for `+` Add Node menu, custom node wizard, cloning, and wire topology | ⚪ Pending |
| **Phase 5** | **19** | Programmable Python Script Node Sandbox | Safe `UserScriptContext` DSP sandbox with declarative parameters in mockup modal | ⚪ Pending |
| **Phase 5** | **20** | Embedded MCP Server Connector for AI Agent Control | Live Model Context Protocol server exposing graph, node params, and vocal telemetry | ⚪ Pending |
| **Phase 5** | **21** | Shareable Preset Libraries, Virtual Cable Provisioning, Packaging & Rust Blueprint | Shareable JSON preset import/export, VB-Cable silent installer, standalone launcher + app-mode window, finalized Rust guide | 🟡 **Partial** — Task 21-001A manual settings export/import landed & live-verified 2026-12-04 (21-001B–21-004 pending) |

## ✅ Phase 1–3 Hardware Verification Checklist (pending items, 2026-12-09)

Everything below is **not** covered by automated tests and has no dated verified note in `MANUAL_TESTING_PLAN.md`. Items ticked in the task lists above are backed by verified TC7–TC12/TC16/TC17 notes.

| # | Item | Milestone / Task | How | Status |
|---|---|---|---|---|
| 1 | Persistence across a real restart (settings.json) | M03 / 3-004 | MTP TC17 restart leg (step 6) | 📋 [`BACKLOG.md`](./BACKLOG.md) |
| 2 | Noise gate live check | M11 / 11-001 | MTP TC14 | 📋 [`BACKLOG.md`](./BACKLOG.md) |
| 3 | Offline node runner on a recording | CLI / S1.2 | MTP TC15 | 📋 [`BACKLOG.md`](./BACKLOG.md) |
| 4 | KD-001 / KD-002 open-speaker re-test, 1.5 s room calibration | M11.1 / 11-002D | MTP TC13 + TC14 step 7 | 📋 [`BACKLOG.md`](./BACKLOG.md) |
| 5 | Speaker gain `0 dB` and `+10 dB` verification | M11.2 / 11-003 | live speakers | 📋 [`BACKLOG.md`](./BACKLOG.md) |
| 6 | HPF sweep (cutoff, Q, slope) | M10 / 10-001 | MTP TC18 | 📋 [`BACKLOG.md`](./BACKLOG.md) |
| 7 | comp / limiter Raw-vs-Filtered A/B on the Compare tab, `Scream Blocked` badge, KD-005 geometry re-test | M12 / 12-001, 12-002, 12-002B | MTP TC26 | 📋 [`BACKLOG.md`](./BACKLOG.md) |
| 8 | Monitor output device routing (KD-006) | M06 / 6-004 | MTP TC19 | ✅ verified live by the user 2026-12-12 |
| 9 | Speech gate with real mic incl. T-LAT-1, model download, hook | M13 / 13-001, 13-001b, 13-001c, 13-001d, 13-003 | MTP TC21, TC23 | 📋 [`BACKLOG.md`](./BACKLOG.md) |
| 10 | Virtual-input output stream | M21 / 21-002A | MTP TC20 | 📋 [`BACKLOG.md`](./BACKLOG.md) |
| 11 | Live telemetry stream in the browser, fallback and resume | M04 / 4-001, 4-002 | MTP TC22 | 📋 [`BACKLOG.md`](./BACKLOG.md) |
| 12 | Debug probes on live hardware (`--dev --telemetry`) | M04 / 4-003 | MTP TC24 | 📋 [`BACKLOG.md`](./BACKLOG.md) |

---

---

# PHASE 1: Foundation, HTTP Control Server & Live Mockup Bridge

Goal: Reliable start on the own computer, saved audio settings, and controls in the desktop interface that act on the audio engine at once.

> **Names in finished tasks** are the names as of that time (for example `src/dsp`, `StateController`, `NodeController`, `PresetController`, `keys.py`, `modes.py`; `design/mockup/` is now `design/mockup_legacy/`).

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
- [x] Create `pyproject.toml` configuring `pytest`, `ruff` and `pyrefly` *(toolchain moved from black/mypy to Ruff + Pyrefly)*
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

### Task 2-001: OOP HTTP Server & Static Asset Service (`src/api/http_control_server_service/http_control_server_service.py`, `main.py`)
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

### Task 2-002: REST JSON Control Endpoints (`src/api/api_router/api_router.py`, `src/api/*_controller/`)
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
> - `src/api/api_router/api_router.py`:
>   - `HttpMethod(Enum)`: `GET`, `POST`, `PUT`, `DELETE`, `OPTIONS`.
>   - `ApiRoute`: Immutable route mapping HTTP method, regex pattern, param names (`<node_id>`), handler name.
>   - `ApiRouter`: Route registry & dispatcher mapping incoming paths to controllers, returning `(status_code, json_dict)`.
> - `src/api/*_controller/`:
>   - `HealthController`: `get_health() -> ServiceResult[dict]`.
>   - `StateController`: `get_state() -> ServiceResult[dict]`, `update_global(payload) -> ServiceResult[dict]`.
>   - `NodeController`: `get_node(node_id) -> ServiceResult[dict]`, `update_node(node_id, payload) -> ServiceResult[dict]`.
>   - `GraphController`: `update_edges(payload) -> ServiceResult[dict]`, `set_audition(payload) -> ServiceResult[dict]`.
>   - `PresetController`: `apply_preset(payload) -> ServiceResult[dict]`.
> - Integration with `SimplyVoiceHttpRequestHandler`: Any path matching `/api/*` is dispatched through `ApiRouter` with CORS and JSON serialization.

---

## MILESTONE 03: Local User Settings Storage, State Store & Mockup-to-Server Synchronization *(Moved to Now)*

### Task 3-001: Versioned Settings Schema, Defaults & Migration (`src/config/settings_schema_constants/settings_schema_constants.py`)
- [x] Implement `UserSettingsDocument`, `GlobalSettingsModel`, `NodeSettingsModel`, `NodePosition2D`, `UiWindowSettings`, `DefaultSettingsFactory` (mirroring `design/mockup/mockup.js` defaults), and `SettingsSchemaMigrator`
  - [x] Plan ([`docs/plans/_legacy/settings_storage_plan.html#s01-schema/overview`](./docs/plans/_legacy/settings_storage_plan.html))
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (Roundtrip serialization, bounds clamping, schema migration v0→v1, future version guard)
  - [x] Testing
    - [x] Smoke tests
    - [x] Black box testing

### Task 3-002: Local Atomic JSON Repository & Crash Recovery (`src/config/local_json_settings_repository/local_json_settings_repository.py`)
- [x] Implement `SettingsPathResolver` (`--config-dir` > `SIMPLY_VOICE_CONFIG_DIR` > OS Local AppData), `ISettingsRepository`, `LocalJsonSettingsRepository` (atomic `.tmp` + `fsync` + `.bak` rotation + `.corrupt.*` quarantine), and `InMemorySettingsRepository`
  - [x] Plan ([`docs/plans/_legacy/settings_storage_plan.html#s02-storage/overview`](./docs/plans/_legacy/settings_storage_plan.html))
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (First-boot defaults, atomic `.bak` rotation, corrupt primary recovery, path resolver priority, concurrent writes)
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing

### Task 3-003: Thread-Safe `PipelineStateStoreService` & `SettingsRuntimeHydrator` (`src/config/pipeline_state_store_service/pipeline_state_store_service.py`)
- [x] Implement `PipelineStateStoreService` (Global vs. Local Basic/Advanced mode propagation, 250 ms debounced layout saves, immediate flush on shutdown) and `SettingsRuntimeHydrator` (4-tier mic matching by Name + Host API, DAG/node restoration, safe `monitor_enabled=False` boot)
  - [x] Plan ([`docs/plans/_legacy/settings_storage_plan.html#s03-store/overview`](./docs/plans/_legacy/settings_storage_plan.html))
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (Mode propagation rules, debounce coalescing, shutdown flush, 4-tier mic matching & unplugged fallback)
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing

### Task 3-004: REST Settings API, CLI Flags & Browser Hydration (`src/api/api_router/api_router.py`, `src/api/*_controller/`, `main.py`, `design/mockup/mockup.js`, `design/mockup/index.html`)
- [x] Implement `SettingsController` (`/api/settings`, `/api/settings/save`, `/api/settings/reset`, `/api/layout`), optional `state_store` hooks in `EngineControlController`/`GraphController`, `--config-dir`/`--no-persist` CLI flags in `main.py`, and hydration-first `Phase2WorkstationBridge.init()` in `mockup.js`
  - [x] Plan ([`docs/plans/_legacy/settings_storage_plan.html#s04-api-ui/overview`](./docs/plans/_legacy/settings_storage_plan.html))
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

> **Execution order (approved 2026-12-10)**: 4-001 S1–S4 → 4-002 S5 → 4-003 D1–D5 → joint docs sync (S6 + D6) → code review → manual TC22 + TC24 + TC17 restart leg. Details: plan §7a of [`docs/plans/m04_telemetry_stream_plan.md`](./docs/plans/m04_telemetry_stream_plan.md).

### Task 4-001: Telemetry Stream Publisher & SSE Endpoint (`src/api/{telemetry_stream_service,sse_client_registry,sse_client_channel,sse_packet_serializer,host_origin_guard}/`; plan v3.0 [`docs/plans/m04_telemetry_stream_plan.md`](./docs/plans/m04_telemetry_stream_plan.md))
- [x] Implement `TelemetryStreamService` exposing `GET /api/telemetry/stream` (Server-Sent Events, 30 Hz, max 8 clients, same-origin only behind `HostOriginGuard`) and `GET /api/telemetry/stream/status`, delivering the unchanged `/api/telemetry/snapshot` packet (Input/Output Peak & RMS dBFS, per-node execution time, gate state, compressor gain reduction) in a versioned envelope; RTA bins stay `rta: null` until M15
  - [x] Plan *(v2 written 2026-12-09; v3.0 2026-12-10 adds `HostOriginGuard`, tests T-M04-13..16, code-audited notes)*
  - [x] Plan review *(approved 2026-12-10: O1 same-origin + Host allow-list `localhost`/`127.0.0.1`/`::1`/`--http-host`, O2 no true-peak, O3 no JS test runner)*
  - [x] Implement
  - [x] Implementation code review *(2026-12-10, /code-review medium: 8 findings, all fixed with regression tests)*
  - [x] Write unit tests (Packet serialization, drop-oldest non-blocking queue behavior, client cap, Host/Origin guard, client disconnect and shutdown cleanup)
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing

### Task 4-002: Webapp Live Telemetry Consumer (`frontend/webapp/src/workstation/{telemetryStreamClient.ts,wsBridge.ts}`; plan v3.0 above)
- [x] Switch the Vue webapp's telemetry transport from the 160 ms snapshot poll to the SSE stream (one `EventSource` per page, closed while the tab is hidden), with one shared `applyTelemetryPacket` render path; keep the poll as fallback after 3 stream errors and for `file://`, retrying the stream every 10 s *(scope corrected 2026-12-10: the original `mockup.js` / `Math.random()` wording is obsolete; the webapp already renders real polled telemetry)*
  - [x] Plan *(v2 written 2026-12-09; v3.0 2026-12-10)*
  - [x] Plan review *(approved 2026-12-10)*
  - [x] Implement
  - [x] Implementation code review *(2026-12-10, /code-review medium: 8 findings, all fixed with regression tests)*
  - [x] Write unit tests (no JS runner by decision O3; stream payload and fallback covered by Python API tests plus `check:standards` / `typecheck` / `build`)
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Manual testing *(deferred 2026-12-12 to [`BACKLOG.md`](./BACKLOG.md) "Finish testing telemetry and logging")* ([`MANUAL_TESTING_PLAN.md`](./MANUAL_TESTING_PLAN.md) Test Case 22: live server-driven telemetry updates smoothly, 30 times a second; fallback to polling and stream resume)

### Task 4-003: Developer Debug Probes — Static Runtime Log, DSP-Layer Logging & Agent-Requested Sample Capture (`src/diagnostics/`, `src/dsp_core/dsp_log/`, `src/api/debug_controller/`, `src/app/diagnostics_bootstrapper/`; plan v1.2 [`docs/plans/m04_003_debug_probes_plan.md`](./docs/plans/m04_003_debug_probes_plan.md)) *(added to Phase 1 by the user 2026-12-10)*
- [x] One static `RuntimeLog` facade (`s_Debug` / `s_Info` / `s_Warning` / `s_Error` / `s_Critical`) holding entries in RAM and writing them in the standard logging text format every 10 s (staging list during the write, batches sorted by time, final push at graceful exit) to the untracked `debug_probes/logs/` (`--debug-dir` / `SIMPLY_VOICE_DEBUG_DIR` override; 10 MB × 5). Without `--dev` only DEBUG/ERROR/CRITICAL with call stacks are kept; `--dev` keeps every severity and exposes `GET /api/debug/status`, `GET /api/debug/log/tail`, `POST /api/debug/mark`. The DSP libraries log through their own `DspLog` facade in `dsp_core`: control paths forward to `RuntimeLog` through a host-installed sink, and `m_process` may only push numeric events and caught exceptions into a preallocated real-time-safe ring that a host thread drains every 250 ms (full tracebacks, rate-limited; blocking log calls in the audio path fail the architecture tests). `--telemetry` (**EXPERIMENTAL - SAFETY NOT GUARANTEED - USE AT YOUR OWN RISK**) adds a 10 Hz telemetry trace and agent-requested bit-exact float32 captures at any node (`POST /api/debug/samples`, 1–30 s, ≤ 8 taps, 500 MB retention). *Quality fixes after the first live run (2026-12-10)*: output-sink and device facts in the log, DSP deadline-miss counter (`deadline_miss_count`, `max_dsp_us`), gate edge events, UTC-offset timestamps, 30 s capture log pre-roll and capture completion entries, speech-gate edge events, a CPU/GC load probe and collision-free log fields (see `docs/plans/m04_003_debug_probes_plan.md`).
  - [x] Plan *(v1.0 2026-12-10; v1.1 same day: static `RuntimeLog` design by the user, telemetry risk labelling; v1.2: DSP-layer logging, option B + C)*
  - [x] Plan review *(approved 2026-12-10: `./debug_probes`, caps, full payload values; logging redesign by the user)*
  - [x] Implement
  - [x] Implementation code review *(2026-12-10, /code-review medium: 8 findings, all fixed with regression tests)*
  - [x] Write unit tests (directory priority, clean run writes nothing, severity filter with/without `--dev`, standard format, 10 s sync with staging and time order, failed-write retry, capacity, final push at shutdown, exception hooks, lazy rotation, API action categories, engine probe, allocation-free bit-exact tap, capture validation/timeout, retention, trace dedupe, route gating + Host guard, telemetry risk notice, float WAV header, `DspLog` no-sink silence and filter, real-time ring order/drops/no allocation, node exception tracebacks, rate limit, event catalog, deferral on the audio thread, audio-path log-call rule, CLI sink, scratch reallocation event)
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [x] Manual testing *(deferred 2026-12-12 to [`BACKLOG.md`](./BACKLOG.md) "Finish testing telemetry and logging")* ([`MANUAL_TESTING_PLAN.md`](./MANUAL_TESTING_PLAN.md) Test Case 24: start with `--dev --telemetry`, change nodes, read the 10 s-synced log, request a capture, inspect trace/WAVs; restart without flags: only errors/debug are logged)

---

# PHASE 2: Hardware Audio I/O, Ring Buffers & DAG Routing Engine

Goal: Choice of the real microphone and headphones, very short delay when listening in the browser, safe signal wiring, and side-by-side listening to the raw and the processed voice.

## MILESTONE 05: Hardware Audio Device Enumeration Service

### Task 5-001: Hardware Audio Device Discovery & `/api/devices` Endpoint (`src/audio/device_discovery_service/device_discovery_service.py`)
- [x] Enumerate PortAudio / WASAPI input and output devices, probe supported sample rates ($48\text{ kHz}$, $44.1\text{ kHz}$, $16\text{ kHz}$) and bit depths, and expose `GET /api/devices` to dynamically populate the browser's microphone endpoint dropdowns (`#cfg-mic` and ANC Mic Input selector). *(Bundled VB-Cable auto-detection & installer deferred to Phase 5 — Task 21-002B.)*
  - [x] Plan ([`docs/plans/_legacy/phase2_plan.html#m05-devices/overview`](./docs/plans/_legacy/phase2_plan.html))
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (Mock device list filtering, default device selection, `/api/devices` JSON schema)
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Manual testing (Open Global Settings in mockup and verify real system microphones appear in the dropdowns) *(verified per `MANUAL_TESTING_PLAN.md` TC7)*
---

## MILESTONE 06: Lock-Free SPSC Ring Buffers, Resampler & In-Browser Monitor Playback

### Task 6-001: Lock-Free SPSC Ring Buffer (`src/dsp_math/spsc_ring_buffer/spsc_ring_buffer.py`)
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

### Task 6-002: Streaming Resampler & Format Adapter (`src/dsp_math/streaming_resampler/streaming_resampler.py`)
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

### Task 6-003: Real-Time Audio Engine & In-Browser Web Audio Monitor Stream (`src/audio/audio_engine_service/audio_engine_service.py`, `src/api/browser_audio_stream_service/browser_audio_stream_service.py`, `design/mockup/mockup.js`)
- [x] Implement `AudioEngineService` streaming Mic Input $\rightarrow$ Input Ring Buffer $\rightarrow$ DSP Worker $\rightarrow$ **`BrowserAudioStreamService` (`GET /api/audio/monitor/stream`, f32le PCM)** played inside the browser page via Web Audio API (`BrowserAudioMonitorPlayer` $\rightarrow$ active OS output device when Monitoring is enabled; auto-suppressed when recording), and bind `PUT /api/global` (Mic device, Monitoring toggle, Buffer Size `64`/`128`/`256`) to cleanly reconfigure the live audio stream
  - [x] Plan ([`docs/plans/_legacy/phase2_plan.html#m06-engine/overview`](./docs/plans/_legacy/phase2_plan.html))
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (Mock stream start/stop/restart lifecycle, rollback on error, `f32le` PCM chunk framing & recording-mute interlock)
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [x] Manual testing (Select mic, click Enable Monitoring in browser, verify live audio plays through your OS output device; switch `64`/`128`/`256` cleanly) *(verified per `MANUAL_TESTING_PLAN.md` TC7/TC8)*
### Task 6-004: Monitor Output Device Selection (`frontend/webapp/src/audio/MonitorOutputDeviceCatalog.ts`, `MonitorRingWorklet.ts`, `wsMonitorOutput.ts`) — fixes `KD-006`
- [x] Route the live browser monitor to the device chosen in **Settings → Monitor Output Target**: list real `audiooutput` devices (`enumerateDevices()`, one-click "Show device names" permission), apply `AudioContext.setSinkId()` on every context creation and on OK, persist the device label (`phones` / `monitor_device_name`), fall back to the OS default with a notice when the device is missing or the browser lacks `setSinkId` (Firefox, Safari)
  - [x] Plan ([`docs/plans/m06_monitor_output_device_plan.md`](./docs/plans/m06_monitor_output_device_plan.md), deck `#/milestone?m=m06&tab=plan`)
  - [x] Plan review (approved 2026-12-08, decisions D1–D5)
  - [x] Implement
  - [x] Implementation code review *(2026-12-12, /code-review high: 5 findings, all fixed; server monitor-ring flush regression tests in `tests/test_api/test_browser_audio_stream_service.py`)*
  - [x] Write unit tests (no JS test runner by user decision 2026-12-10, M04 plan O3; covered by `check:standards` / `typecheck` / `build` and manual `Test Case 19`)
  - [x] Testing
    - [x] Manual testing *(verified live by the user 2026-12-12: audio routes to the selected device)* (`MANUAL_TESTING_PLAN.md` Test Case 19, MT-6004-01..06: INZONE H9 / Scarlett 2i2 routing, live switch, reload, unplug fallback, Firefox, resume after Rec A/B)

---

## MILESTONE 07: Live Telemetry Collector & Browser Meter Integration

### Task 7-001: Per-Node Nanosecond Telemetry Collector (`src/visualizer/telemetry_collector_service/telemetry_collector_service.py`)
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
    - [x] Manual testing (Speak into mic and watch live dBFS levels and DSP latency telemetry update in the browser mockup) *(verified per `MANUAL_TESTING_PLAN.md` TC3/TC12)*
---

## MILESTONE 08: Topological DAG Controller, Click-to-Audition & Dual-Track A/B Filter Review Recorder

### Task 8-001: Directed Acyclic Graph (DAG) Controller (`src/dsp_graph/`)
- [x] Implement `AudioGraphService` managing nodes and directed edges synced from the mockup canvas (`graphEdges`), cycle detection, and Kahn's algorithm topological sort
  - [x] Plan ([`docs/plans/_legacy/phase2_plan.html#m08-dag/overview`](./docs/plans/_legacy/phase2_plan.html))
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (Linear chain sort, rewired node order, cycle rejection, disconnected branch handling)
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [x] Manual testing (Disconnect and rewire nodes on the browser canvas and verify the Python execution order updates immediately) *(verified per `MANUAL_TESTING_PLAN.md` TC9)*
### Task 8-002: Interactive Audition & Solo Routing Engine (`src/dsp_graph/audio_pipeline_service/audio_pipeline_service.py`)
- [x] Route monitor audio dynamically based on mockup node selection (played via browser Web Audio monitor stream, with Master buffer remaining intact), applying a $5\text{ ms}$ cosine crossfade on transitions:
  - Click `Input` node $\rightarrow$ Raw Mic Monitor
  - Click `Output` node $\rightarrow$ Complete Graph Output
  - Click single effect node $\rightarrow$ Raw Input + ONLY that selected node applied
  - Shift-click multiple nodes $\rightarrow$ Raw Input + selected nodes applied in topological graph order
  - [x] Plan ([`docs/plans/_legacy/phase2_plan.html#m08-dag/overview`](./docs/plans/_legacy/phase2_plan.html))
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (Verify all 4 selection states execute the exact expected node list and apply click-free $5\text{ ms}$ crossfades)
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [x] Manual testing (Click and Shift-click nodes in the browser mockup while speaking and verify instant, click-free solo auditioning) *(verified per `MANUAL_TESTING_PLAN.md` TC8)*
### Task 8-003: Dual-Track A/B Recorder & Side-by-Side Filter Review Page (`src/audio/dual_track_recorder_service/dual_track_recorder_service.py`, `design/mockup/review.html`, `design/mockup/review.js`)
- [x] Implement `DualTrackRecorderService` (with lock-free dual SPSC rings and non-RT WAV writer) that automatically suppresses live browser monitoring when recording and captures sample-aligned **Raw Microphone Input** (`<id>_raw.wav`) + **Selected Monitor / Filter Output** (`<id>_processed.wav`) + parameter/audition manifest (`<id>_meta.json`), exposed via REST (`POST /api/recordings/start|stop`, `GET /api/recordings`, `GET /api/recordings/<id>/audio/<track>`, `DELETE /api/recordings/<id>`) and presented side by side on `design/mockup/review.html` with synchronized waveforms, instant A/B gain-ramped playback toggle, and Peak/RMS deltas
  - [x] Plan ([`docs/plans/_legacy/phase2_plan.html#m08-recorder/overview`](./docs/plans/_legacy/phase2_plan.html))
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (Exact sample-count alignment, dB delta accuracy, monitor-mute interlock during recording, path traversal rejection on recording IDs)
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [x] Manual testing (Select an individual filter, click Record to capture Raw + Filtered without live monitor playback, open `review.html`, inspect side-by-side waveforms & A/B toggle) *(verified per `MANUAL_TESTING_PLAN.md` TC10)*
---

# PHASE 3: Core Real-Time Vocal DSP Nodes

Goal: Clear studio-like voice: the echo of the speakers is removed, room hum is shut out, quiet speech is raised, and clipping is prevented.

## MILESTONE 09: Mic Input, Virtual Output & Optional Speaker AEC / Dereverb

### Task 9-000: Implemented-Only Testing Environment, Stateful Audition Isolation & Live A/B Testing UI (`src/config/runtime_environment_policy/runtime_environment_policy.py`, `src/dsp_core/`, `src/dsp_graph/audio_pipeline_service/audio_pipeline_service.py`, `main.py`, `src/api/*_controller/`, `design/mockup/`)
- [x] Build the isolated `implemented_only` testing environment (`--test-env` / `--implemented-only`), protect stateful filters during Solo Audition & Dual-Track A/B Recording via `AuditionShadowPool`, add inline modal `⏺ Rec Solo A/B`, strict param validation + non-persisting `"preview": true` live slider dragging + Cancel rollback, and live Gate/Comp/Limiter popup telemetry *(Dual-Track A/B Recording & `/review.html` already built in M08 `Task 8-003`)*
  - [x] Plan ([`docs/plans/_legacy/phase3_plan.html#p3-testing-ui/overview`](./docs/plans/_legacy/phase3_plan.html))
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (Testing environment node/edge/preset locking, `test_env/` path isolation, `AuditionShadowPool` state isolation, live preview non-persistence, validation 400 rollback)
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [x] Manual testing (Launch `--test-env`, verify locked nodes, solo-audition `input`/`output`, record Raw vs. Solo A/B inside node popup, and inspect `/review.html`) *(verified per `MANUAL_TESTING_PLAN.md` TC11)*
### Task 9-001: Shared DSP Primitives, Mic Input Conditioning & Virtual Output Nodes (`src/dsp_math/`, `src/dsp_nodes/{mic_input,virtual_output}/node.py`, `main.py`)
- [x] Implement `DspUnitConverter`, `DspValueValidator`, `ParameterSmoother`, `CircularDelayLine`, `DcBlockerFilter`, `StftFrameProcessor`, `BiquadSosCascade`, `AudioHopFramer`, `MicInputNode` (`trim`, `dcBlock`, `phaseInvert`, `gainSmoothMs`), and `VirtualOutputNode` (`gain`, `outputCap`, `gainSmoothMs`, clip/cap telemetry) swapped into `DefaultPipelineCatalog.build_graph()`
  - [x] Plan ([`docs/plans/_legacy/m09_io_and_aec_plan.html#m09-primitives/overview`](./docs/plans/_legacy/m09_io_and_aec_plan.html#m09-primitives/overview))
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (`tests/test_dsp_math/test_primitives.py`, `tests/test_dsp/test_io_nodes.py`: STFT COLA unity, smoother zipper-free ramp, `AudioHopFramer` arbitrary-block framing, DC removal, trim/gain, polarity invert, `outputCap`, clip telemetry, in-place `sync_from` state preservation)
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [x] Manual testing (Manual Test Case 12: Mic Input & Virtual Output conditioning, `outputCap`, Clip/Cap LED — live verified)

### Task 9-002: Pure-Python `ctypes` WASAPI Loopback, `IReferenceAwareNode` & Dual-Filter PBFDAF Speaker AEC + Shared-STFT Room Dereverb (`src/audio/loopback_reference_service/loopback_reference_service.py`, `src/dsp_core/`, `src/dsp_graph/audio_pipeline_service/audio_pipeline_service.py`, `src/audio/audio_engine_service/audio_engine_service.py`, `src/dsp_nodes/aec/echo_cancellation_node/echo_cancellation_node.py`)
- [x] Implement pure-`ctypes` Windows Core Audio loopback enumerator & stream capture (with ITU 6ch/8ch surround mono downmix), consumer-side drift-regulated `LoopbackReferenceService` (non-blocking silent zero fallback), single-pop reference injection across Master & Shadow clones, GCC-PHAT `BulkDelayEstimator`, 256 ms Geigel + Stage-2 coherence `DoubleTalkDetector`, Dual-Filter Shadow/Foreground MDF `PbfdafEchoCanceller` ($32\text{–}256\text{ ms}$) with per-frame orthogonal non-amplifying guard, `SpectralPostFilterService` (3-bin + temporal smoothed Wiener RES & voice-safe Room Dereverb), and `EchoCancellationNode` (`aec`)
  - [x] Plan ([`docs/plans/_legacy/m09_io_and_aec_plan.html#m09-wasapi-loopback/overview`](./docs/plans/_legacy/m09_io_and_aec_plan.html#m09-wasapi-loopback/overview))
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (`tests/test_audio/test_loopback.py`, `tests/test_dsp/test_aec.py`: silent non-blocking read, multi-channel/7.1 mixdown, consumer-side drift slip, synthetic RIR ERLE ≥ 20 dB, DTD + louder-speaker & self-loopback protection, arbitrary `44.1 kHz` 139/140 & 64 block continuity, dereverb attenuation, divergence guard)
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [x] Manual testing (Manual Test Case 13 part 1: WASAPI loopback live packet capture & delay lock — works decently; see `KD-001` in [`KNOWN_DEFECTS.md`](./KNOWN_DEFECTS.md) for ambient feedback above `-8 dB` input trim)

### Task 9-003: Optional AEC Node UI, Basic/Advanced Popups, Live Diagnostics, Echo Test Burst & Toggle Live Preview (`design/mockup/`, `src/api/*_controller/`, `src/api/http_control_server_service/http_control_server_service.py`, `src/config/settings_schema_constants/settings_schema_constants.py`, `src/config/pipeline_state_store_service/pipeline_state_store_service.py`)
- [x] Register optional `aec` node in `+ Add Filter` (unlocked in `--test-env`, auto-splice/unbridge wiring), wire Basic "Cancel Speakers Feedback Loop" (including atomic `0%` override parity) + full Advanced parameter grid + live ERLE/Delay/Loopback/DTD telemetry + `AecEchoTestBurstPlayer` + I/O dBFS meters + immediate `"preview": true` on all segmented toggles + continuous 48 kHz `MonitorRingProcessor` `AudioWorklet` browser monitor + `GET /api/devices` `playback_outputs` & `POST /api/audio/loopback`
  - [x] Plan ([`docs/plans/_legacy/m09_io_and_aec_plan.html#m09-ui-api/overview`](./docs/plans/_legacy/m09_io_and_aec_plan.html#m09-ui-api/overview))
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
  - [x] Implementation code review ([`m10_code_review_2026-12-19.md`](./docs/reviews/m10_code_review_2026-12-19.md))
  - [x] Write unit tests ($-3.01\text{ dB}$ accuracy at cutoff $f_c$ across all 4 slopes, sub-bass attenuation per slope order, `20 Hz / Q=2.0` stability, sweep & slope-switch click-free bounds, zero `NaN`/`Inf`)
  - [ ] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [ ] Manual testing ([`MANUAL_TESTING_PLAN.md`](./MANUAL_TESTING_PLAN.md) Test Case 18: open High-Pass popup in browser, sweep Cutoff Hz, Q, and Slope while solo-auditioning)

### Task 10-002: Click-Free Bypass at the DSP Library Level (`src/dsp_core/i_bypass_transition/`, `src/dsp_math/bypass_crossfader/`)
- [x] Implement `IBypassTransition`, `BypassAction`, `HardBypassSwitch` and the `AudioNode` hooks (`src/dsp_core`), `BypassCrossfader` (20 ms, `src/dsp_math`), and use them in `hpf`, `gate`, `comp`, `limiter`, `aec` (`KD-021`); keep a waiting slope change on reset (`KD-020`)
  - [x] Research Dossier ([`docs/dsp_research/hpf_bypass_transients.md`](./docs/dsp_research/hpf_bypass_transients.md))
  - [x] Plan ([`docs/plans/m10_002_click_free_bypass_plan.md`](./docs/plans/m10_002_click_free_bypass_plan.md))
  - [x] Plan review *(approved by the user 2026-12-19)*
  - [x] Implement
  - [x] Implementation code review ([`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md))
  - [x] Write unit tests (T-BYP-01 to 19, T-BYP-22, T-HSX-06)
  - [ ] Testing
    - [x] Integration testing (T-BYP-20, T-BYP-21)
    - [x] Smoke tests
    - [x] Black box testing
    - [ ] Manual testing ([`MANUAL_TESTING_PLAN.md`](./MANUAL_TESTING_PLAN.md) Test Case 18 steps 9 and 10)

---

## MILESTONE 11: Noise Gate Node

### Task 11-001: Basic & Advanced Hysteresis Noise Gate DSP Engine & Default `in → gate → aec → … → out` Optional Topology (`src/dsp_nodes/gate/noise_gate_node/noise_gate_node.py`, `main.py`, `src/config/settings_schema_constants/settings_schema_constants.py`, `src/config/pipeline_state_store_service/pipeline_state_store_service.py`, `src/audio/audio_engine_service/audio_engine_service.py`, `src/dsp_nodes/aec/echo_cancellation_node/echo_cancellation_node.py`, `design/mockup/`)
- [x] Implement `NoiseGateNode` supporting Basic Mode (`thresh`, `floor`, `6.0 dB` auto-hysteresis, `RMS`) and Advanced 5-State Machine (`CLOSED`, `ATTACK`, `OPEN`, `HOLD`, `RELEASE` with `closeThresh` hysteresis, `attack`, `hold`, `release`, and `detectMode` RMS/Peak), place both optional `gate` and `aec` on the default canvas in `input -> gate -> aec -> [other nodes] -> output` order (with generalized remove-bridge / rank-ordered re-add splice, schema `v1 -> v2` migration, lazy loopback arming, and `PbfdafEchoCanceller` upstream-gate weight preservation), wired to `PUT /api/nodes/gate` and streaming live gate state & dual-threshold input envelope to the browser popup bar *(breaks idle ambient floor feedback noted in [`KNOWN_DEFECTS.md`](./KNOWN_DEFECTS.md) `KD-001`)*
  - [x] Plan ([`docs/plans/_legacy/m11_noise_gate_plan.html`](./docs/plans/_legacy/m11_noise_gate_plan.html) & [`docs/plans/_legacy/phase3_plan.html#m11-gate/overview`](./docs/plans/_legacy/phase3_plan.html#m11-gate/overview))
  - [x] Plan review *(Approved & implemented)*
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (Silence muting, speech opening, anti-chatter hysteresis verification, exact hold sample duration, attack/release ballistics)
  - [ ] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [ ] Manual testing (Manual Test Case 14: Open Noise Gate popup in browser, observe live input envelope vs. threshold markers, and test gate opening/closing while speaking)

### Task 11-002: M11.1 Idle-Room Anti-Latch, `KD-001`/`KD-002` Hardening & Canonical `aec -> gate` Order (`src/dsp_nodes/gate/noise_gate_node/noise_gate_node.py`, `src/dsp_nodes/aec/echo_cancellation_node/echo_cancellation_node.py`, `src/config/settings_schema_constants/settings_schema_constants.py`, `src/api/`, `design/mockup/`)
- [x] Research & implement `GateSidechainFilter` (4th-ord `250 Hz` HPF + 2nd-ord `4.5 kHz` LPF), `15 ms` RMS, `AmbientNoiseFloorTracker` (`12 × 200 ms` stationarity-gated Min-Stats anti-latch + non-blocking 1.5 s P95 room calibration via `POST /api/nodes/gate/calibrate`), Valin (2007) continuous per-bin step + WebRTC AEC3 subtractive RES + Cohen & Berdugo (2002) MCRA dereverb + DTD-gated howl notch suppressor + active-tail GCC-PHAT lock hysteresis (`BulkDelayEstimator`), Schema V3 (`input -> aec -> gate -> ... -> output`), Monitor Ring tightening (`256`-spl HTTP / `768–3072`-spl Worklet), Solo-Audition AEC Guard, and Honest AEC/Gate UI
  - [x] Research Dossiers ([`docs/dsp_research/noise_gate.md`](./docs/dsp_research/noise_gate.md), [`docs/dsp_research/acoustic_echo_cancellation.md`](./docs/dsp_research/acoustic_echo_cancellation.md))
  - [x] Plan ([`docs/plans/_legacy/m11_1_idle_room_fix_plan.html`](./docs/plans/_legacy/m11_1_idle_room_fix_plan.html))
  - [x] Plan review *(Approved & implemented)*
  - [x] Implement (`Tasks 11-002A`, `11-002B`, `11-002C`, `11-002D`)
  - [x] Implementation code review & SOLID AST audit (`0` procedural defs, `0 -> None` methods)
  - [x] Write unit & API tests (`tests/test_dsp/test_gate.py`, `tests/test_dsp/test_aec.py`, `tests/test_config/test_schema.py`, `tests/test_api/test_m11_gate_api.py`, `tests/test_api/test_m09_io_and_aec_api.py`)
  - [ ] Testing
    - [x] Integration testing (`163 / 163` pytest passing, `node --check mockup.js` exit `0`)
    - [x] Smoke tests
    - [x] Black box testing
    - [ ] Manual testing (Live open-speaker hardware verification of `KD-001`, `KD-002`, 1.5 s room calibration, and idle-room recording)

### Task 11-003: M11.2 Loopback Sync, Delay Re-Unlock, Howl/RES Fallback & Lifecycle Fixes (`src/dsp_math/{clock_drift_controller,packet_timing_dll,variable_rate_resampler}/`, `src/dsp_nodes/aec/`, `src/audio/loopback_reference_service/`) *(task id introduced 2026-12-09; work landed earlier as M11.2 Steps 1–4)*
- [x] Step 1 clock-drift control (DLL/PI + adaptive resampling), Step 2 adaptive delay re-unlock, Step 3 DTD-independent howl override + render-envelope RES fallback, Step 4 per-node dBFS metering, `KD-003` shadow reset and Schema V3
  - [x] Research Dossiers ([`loopback_clock_sync.md`](./docs/dsp_research/loopback_clock_sync.md), [`aec_delay_estimation.md`](./docs/dsp_research/aec_delay_estimation.md), [`aec_howl_and_res_fallback.md`](./docs/dsp_research/aec_howl_and_res_fallback.md), [`pipeline_metering_and_lifecycle.md`](./docs/dsp_research/pipeline_metering_and_lifecycle.md))
  - [x] Plan ([`docs/plans/_legacy/m11_2_loopback_aec_fix_plan.html`](./docs/plans/_legacy/m11_2_loopback_aec_fix_plan.html), as-built [`m11_2_loopback_aec_asbuilt.md`](./docs/plans/m11_2_loopback_aec_asbuilt.md))
  - [x] Plan review *(Approved & implemented)*
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests (`tests/test_dsp_math/test_clock_drift.py`, `tests/test_dsp_math/test_packet_timing_dll.py`, `tests/test_dsp_math/test_variable_rate_resampler.py`, `test_delay_lock_supervisor.py`, `test_aec_recovery_and_howl.py`, `tests/test_audio/test_periodic_clock_drift_loopback.py`)
  - [ ] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [ ] Manual testing (live open-speaker verification at `0 dB` and `+10 dB` speaker gain; `KD-001`/`KD-002` re-test)

---

## MILESTONE 12: Dynamic Range Compressor & Peak Limiter Nodes

### Task 12-000: Shared M12 `dsp_math` Primitives & `SafetyLimiter` (`src/dsp_math/`, `src/dsp_output_controls/safety_limiter/safety_limiter.py`)
- [x] Extend `DspUnitConverter` (`db_to_linear_into`), add `SlidingWindowMin` (van Herk-Gil-Werman `minimum_filter1d` block fast path + Lemire $O(1)$ monotonic scalar deque), `CascadedBoxSmoother` (drift-free `int64` `1 << 32` + vectorized `cumsum` $K=3$ box FIR), `TruePeakOversampler` (unmodified normative ITU-R BS.1770-4/5 Table 3 48-tap 4-phase polyphase FIR + aligned `|x[n-6]|` impulse guard, `6`-sample alignment), `KWeightingLoudnessMeter` (BS.1770-4 / Brecht De Man arbitrary-rate bilinear 2-stage K-weighting + `400 ms` `int64` momentary LUFS) in `src/dsp_math/`, and implement the reserved `SafetyLimiter(ILevelStage)` (Signalsmith 4-stage zero-overshoot brickwall core with slow-charging dual-stage PDR and zero hard clipping) in `src/dsp_output_controls/safety_limiter/safety_limiter.py`
  - [x] Research Dossier ([`docs/dsp_research/compressor_and_limiter.md`](./docs/dsp_research/compressor_and_limiter.md), [`docs/dsp_research/dynamics_primitives.md`](./docs/dsp_research/dynamics_primitives.md))
  - [x] Plan ([`docs/plans/_legacy/m12_compressor_and_limiter_plan.html#m12-math-controls/overview`](./docs/plans/_legacy/m12_compressor_and_limiter_plan.html#m12-math-controls/overview))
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
  - [x] Plan ([`docs/plans/_legacy/m12_compressor_and_limiter_plan.html#m12-compressor/overview`](./docs/plans/_legacy/m12_compressor_and_limiter_plan.html#m12-compressor/overview) & [`docs/plans/_legacy/phase3_plan.html#m12-compressor/overview`](./docs/plans/_legacy/phase3_plan.html#m12-compressor/overview))
  - [x] Plan review *(Approved 2026-12-03)*
  - [x] Implement
  - [x] Implementation code review *(1 class/file except allow-listed `keys.py`/`modes.py`, zero standalone `def`, zero `-> None`, AST verified)*
  - [x] Write unit tests (`tests/test_dsp/test_compressor.py`: $C^1$ soft-knee slope continuity & `W=0`/`R=1` guards, §7.6 monotonicity across `-70..+6 dBFS` fixing whisper inversion, zero-crossing THD suppression on `150 Hz` tones, `40 Hz` SC-HPF rejection, charge-form slow PDR vs. `3 ms` click decay, lookahead alignment, CLI execution, `NaN`/`Inf` safety)
  - [x] Testing
    - [x] Integration testing *(325 / 325 full suite passing with `NO_PROXY=127.0.0.1,localhost`)*
    - [x] Smoke tests *(17 / 17 smoke tests passing)*
    - [x] Black box testing *(offline `NodeCliRunner` WAV round-trip + Ruff + architecture guard)*
    - [x] Manual testing — Live `--test-env` Graph & Popup Pass *(Verified live by the user 2026-12-04 on `main` (`.\.venv\Scripts\python.exe main.py -w 8765 -hl --test-env`): `comp` unlocks and runs in the live V4 graph (`input -> aec -> gate -> comp -> limiter -> output`) — the unlock itself is also verified automatically by `implemented_nodes` / `locked_nodes` / `/api/graph` and `tests/test_api/test_m12_comp_and_limiter_api.py` — and inside the Compressor popup the Boost Whispers & Limit Yells macros, the target-volume pills, all `6` presets, the `detectMode` / `rmsWindowMs` / `sidechainHpfHz` / `autoRelease` controls and the live LUFS / gain-reduction readouts behaved correctly while solo-auditioning)*
    - [x] Manual testing residual *(deferred 2026-12-13 to [`BACKLOG.md`](./BACKLOG.md) "Finish testing compressor and limiter (M12)", Test Case 26 part A)* — `comp` Raw vs. Filtered A/B capture on `/review.html` *(Not re-run in the 2026-12-04 session; the dual-track recorder and A/B page themselves are already verified on hardware for `input`/`output`/`aec` by Test Cases 10–13, so only the `comp`-in-chain capture is outstanding)*

### Task 12-002: Lookahead Brickwall True-Peak Limiter (`src/dsp_nodes/limiter/`)
- [x] Implement one-class-per-file `src/dsp_nodes/limiter/` package (`PeakLimiterNode`, `LimiterConstants`, `LimiterPresetCatalog`, allow-listed `keys.py`/`modes.py`, and guarded CLI `__init__.py`) composing `SafetyLimiter` + `HeadroomMeter` from `src/dsp_output_controls/`, supporting compliant ceilings (`-12..0 dBTP`, `-1.0 dBTP` default), `5` calibrated presets (`gamer_scream`, `opus_discord_safe`, `headphone_safe`, `broadcast_master`, `loud_max`), batch-safe preset timing, and True-Peak/Headroom telemetry
  - [x] Research Dossier ([`docs/dsp_research/compressor_and_limiter.md`](./docs/dsp_research/compressor_and_limiter.md), online verification & preset benchmarks [`docs/dsp_research/limiter_node_validation.md`](./docs/dsp_research/limiter_node_validation.md))
  - [x] Plan ([`docs/plans/_legacy/m12_compressor_and_limiter_plan.html#m12-limiter/overview`](./docs/plans/_legacy/m12_compressor_and_limiter_plan.html#m12-limiter/overview) & [`docs/plans/_legacy/phase3_plan.html#m12-limiter/overview`](./docs/plans/_legacy/phase3_plan.html#m12-limiter/overview))
  - [x] Plan review *(Approved 2026-12-03)*
  - [x] Implement
  - [x] Implementation code review *(1 class/file except allow-listed `keys.py`/`modes.py`, zero standalone `def`, zero `-> None`, Ruff + Pyrefly 0 errors/0 warnings, AST verified)*
  - [x] Write unit tests (`tests/test_dsp/test_limiter.py`: independent 4× BS.1770 probe verifying $+12\text{ dBFS}$ bursts & `12 kHz` $45^\circ$-phase ISPs never exceed ceiling with zero hard clipping, transparent `-12 dBFS` passband, fast vs. smooth + PDR recovery, preset batch parity, CLI execution)
  - [x] Testing
    - [x] Integration testing *(330 / 330 full suite passing with `NO_PROXY=127.0.0.1,localhost`)*
    - [x] Smoke tests *(18 / 18 smoke tests passing)*
    - [x] Black box testing *(offline `NodeCliRunner` WAV round-trip + Ruff + Pyrefly + architecture guard)*
    - [x] Manual testing — Live `--test-env` Graph & Popup Pass *(Verified live by the user 2026-12-04 on `main` (`.\.venv\Scripts\python.exe main.py -w 8765 -hl --test-env`): `limiter` unlocks and runs in the live V4 graph — the unlock itself is also verified automatically by `implemented_nodes` / `locked_nodes` / `/api/graph` and `tests/test_api/test_m12_comp_and_limiter_api.py` — and inside the Limiter popup the ceiling chips (`-3.0` / `-1.5` / `-1.0` / `-0.3`), the `-12..0 dBTP` ceiling slider, the release / lookahead / `holdMs` sliders, all `5` reaction-mode presets incl. `opus_discord_safe`, the `autoRelease` toggle and the live True-Peak / headroom readouts behaved correctly while solo-auditioning; the `dsp_health` top-bar pill and node badges were exercised in the same session)*
    - [x] Manual testing residual *(deferred 2026-12-13 to [`BACKLOG.md`](./BACKLOG.md) "Finish testing compressor and limiter (M12)", Test Case 26 parts B–D)* — `limiter` Raw vs. Limited A/B capture on `/review.html`, the `Scream Blocked` badge-vs-ceiling observation, and the `KD-005` timing-geometry re-test *(None of the three was performed on 2026-12-04: the A/B page itself is verified on hardware for `input`/`output`/`aec` by Test Cases 10–13, the `Scream Blocked` badge was not separately reported against live peaks, and changing `lookahead` / `holdMs` / `reactionMode` while audio flows stays unsafe until `KD-005` Part 3b lands — `SafetyLimiter._reconfigure_windows()` still re-cuts the windows with no fade-out/reset/fade-in)*

### Task 12-002B: Catalog Unlock, Schema V4 Migration, Mockup UI Sync & Golden/Integration Tests (`src/dsp_nodes/default_node_catalog/default_node_catalog.py`, `src/config/settings_schema_constants/settings_schema_constants.py`, `design/mockup/`, `tests/`)
- [x] Mark `NodeIds.COMP` and `NodeIds.LIMITER` as `IMPLEMENTED` in `DefaultNodeCatalog`, add safe Schema V3 $\to$ V4 migration (upgrading untouched `V3_TEST_ENV_NODES` to `V4_TEST_ENV_NODES` `input -> aec -> gate -> comp -> limiter -> output` and refreshing untouched legacy `comp`/`limiter` factory defaults), update `design/mockup/` presets/macros/chips/telemetry (`applyCompSimpleMacros()`, 6 comp presets, 5 limiter presets, 6 overarching presets, LUFS & True-Peak UI), update `LayoutRules`, and append golden vector / smoke / CLI-chain / API tests *(Part 3a landed 2026-12-03: catalog unlock, Schema V3 $\to$ V4 migration + tests, `LayoutRules` allow-list/`COMP_NAMES`/`LIMITER_NAMES`, mockup `SETTINGS_SCHEMA_FALLBACK_VERSION = 4` stamp, single-writer `INodeCommandExecutor` + DSP worker exception guard, `KD-004` `Resolved`, whole-milestone review findings #1–#10 fixed. Mockup UI Sync + Part B (`dsp_health` display) landed 2026-12-04 (`8433e63`); the golden-vector / CLI-chain / dedicated M12 API / V4 smoke additions landed 2026-12-04 (`62800a3`) and were live-verified the same day (`470 / 470`). All deliverables landed including **Part 3b** `KD-005` `SafetyLimiter` geometry-change fade-out/reset/fade-in (commit `6b12047`))*
  - [x] Research Dossier ([`docs/dsp_research/compressor_and_limiter.md`](./docs/dsp_research/compressor_and_limiter.md))
  - [x] Plan ([`docs/plans/_legacy/m12_compressor_and_limiter_plan.html#m12-integration-ui/overview`](./docs/plans/_legacy/m12_compressor_and_limiter_plan.html#m12-integration-ui/overview))
  - [x] Plan review *(Approved 2026-12-03)*
  - [x] Implement *(All parts landed: Part 3b `6b12047`, `KD-005` resolved; Part 3a done 2026-12-03: `DefaultNodeCatalog` rows for `NodeIds.COMP` / `NodeIds.LIMITER` carry `cls.IMPLEMENTED` = `NodeImplementationStatus.IMPLEMENTED` with `CompressorNode` / `PeakLimiterNode` factories; `SettingsSchemaConstants.CURRENT_SCHEMA_VERSION = 4` with `SettingsSchemaMigrator._upgrade_v3_to_v4` (`V4_TEST_ENV_NODES` / `V4_TEST_ENV_EDGES` `input -> aec -> gate -> comp -> limiter -> output`, untouched-legacy refresh via `_upgrade_v3_node_params` + `V3_LEGACY_COMP_PARAMS` / `V3_LEGACY_LIMITER_PARAMS`, idempotent, V3 backup kept); mockup `SETTINGS_SCHEMA_FALLBACK_VERSION = 4` + dynamic `schema_version` stamp; single-writer `INodeCommandExecutor` (`src/audio/i_node_command_executor/i_node_command_executor.py`, `worker_command_executor.py`, `inline_command_executor.py`, `pending_command.py`) and per-block DSP worker exception guard. Mockup UI Sync + Part B done 2026-12-04 (`8433e63`, `design/mockup/index.html` / `mockup.js` / `style.css`): `CompressorPresetUiCatalog.PRESETS` (`6` presets, `balanced` default) and `LimiterPresetUiCatalog.PRESETS` (`5` presets incl. the previously missing `opus_discord_safe`) are now the single source for `nodePresets.comp` / `nodePresets.limiter`, mirroring the backend catalogs 1:1; `CompressorMacroUiMapper.resolveBasic()` ports the backend quadratic macro math; `LimiterUiConstants.MIN/MAX_CEILING_DB = -12.0 / 0.0` bound both ceiling sliders; `LimiterPresetUiCatalog.CEILING_CHIPS` are the distinct backend preset ceilings (`-3.0` / `-1.5` / `-1.0` / `-0.3`); the popups gained the missing controls — limiter `holdMs` + `autoRelease`, comp `detectMode` / `rmsWindowMs` / `sidechainHpfHz` / `autoRelease`; `NodeTelemetryReadoutPresenter` renders comp `momentary_lufs` and limiter `output_true_peak_dbtp` / `headroom_db` live readouts; `DspHealthPresenter` ships the top-bar health pill plus per-node `AUTO-BYPASS` / `FAULT` / `RECOVERED` badges from `GET /api/state` `dsp_health` + `dsp_errors`. Remaining: **Part 3b** — `SafetyLimiter._reconfigure_windows()` (`src/dsp_output_controls/safety_limiter/safety_limiter.py`) still re-cuts the min-window / box-smoother state with no fade-out/reset/fade-in, so `KD-005` stays `Open`)*
  - [x] Implementation code review *(Closed 2026-12-13: the `8433e63` mockup code was archived with `design/mockup/`, so its live Vue port was reviewed instead (`PanelComp.vue`, `PanelLimiter.vue`, `CompLiveCard.vue`, `LimiterLiveCard.vue`, `dspUiConstants.ts`, `dspHealthSummary.ts`): presets, ranges, defaults, Basic macro constants, reaction timings and telemetry/health keys match the backend 1:1 (checked mechanically). One finding fixed: the DSP health pill called `dsp_errors.count` "contained failures", but it counts blocks dropped by errors no node contained. The `62800a3` tests (now split into `test_m12_comp_and_limiter_api.py`, `test_m12_limiter_contract_api.py`, `test_dynamics_golden_cases.py`) are sound; true peak is checked by the 4× probe in `tests/test_dsp/test_limiter.py`. Earlier notes: Part 3a reviewed 2026-12-03 — whole-milestone review findings #1–#10 each resolved in their own commit and recorded in [`KNOWN_DEFECTS.md`](./KNOWN_DEFECTS.md) under `KD-004` `Resolved`. The 2026-12-04 mockup UI sync / Part B front-end (`8433e63`) and the 2026-12-04 test additions (`62800a3`) pass the mechanical gates on `main` — `node --check design/mockup/mockup.js` exit `0`, `470 / 470` pytest including `tests/architecture/` and `tests/test_api/test_gui_contract.py` — but have not yet had their own line-by-line review pass, and **Part 3b is implemented (`KD-005` Resolved)**, so the task-level review gate is closed)*
  - [x] Write unit & API tests (`tests/test_config/test_schema.py` V4 migration, `tests/test_api/test_m12_comp_and_limiter_api.py`, `tests/architecture/`, `tests/smoke/`, `tests/integration/`, additive `tests/golden/`) *(All planned homes landed. Part 3a (2026-12-03): `tests/test_config/test_schema_v4_migration.py` (`21` collected tests — topology upgrade/permute/preserve, tuned-param survival & backfill, strict value typing, garbage-section robustness, DOM-style ids, idempotency, legacy-version chain, factory-default parity with the calibrated node presets, and the V3-on-disk $\to$ V4 rewrite with V3 backup), `tests/test_api/test_schema_v4_api.py` (schema-stamp contract: current stamp never re-migrated, V3 stamp upgrades), `tests/test_api/test_gui_contract.py` (GUI stamp tracks `CURRENT_SCHEMA_VERSION`, no hardcoded `schema_version` literal), `tests/test_config/test_schema.py` V4 updates, `tests/architecture/test_module_layout.py` (`COMP_NAMES` / `LIMITER_NAMES` + compressor/limiter `keys.py`/`modes.py` allow-list), and the Part 3a executor suites `tests/test_audio/test_command_executors.py`, `tests/test_audio/test_engine_command_path.py`, `tests/test_api/test_live_node_updates_api.py`, `tests/test_api/test_live_graph_commands_api.py`, `tests/test_api/test_global_update_consistency.py`, `tests/test_api/test_settings_hydration_failure_api.py`, `tests/test_api/test_dsp_health_api.py`. Test deliverables (2026-12-04, `62800a3`): additive `tests/golden/` — `GoldenVectorSuite.dynamics_cases()` records the `4` dynamics cases `node_comp_basic`, `node_comp_advanced`, `node_limiter_fast`, `node_limiter_smooth`, growing `golden_vectors.npz` from `48` to `84` arrays while all `48` pre-existing arrays stay byte-identical (verified by key-wise comparison against `62800a3^`), plus `TestDynamicsGoldenCases` (archive completeness, deterministic regeneration, limiter cases hold their ceiling on full-scale bursts, compressor cases freeze mode-dependent gain and latency); CLI-chain parity — `IntegrationConstants.NODE_FLAGS` now walks the full V4 chain `input -> aec -> gate -> comp -> limiter -> output` and `TestCliChainEquivalence.test_cli_chain_equals_in_process_chain` compares the CLI chain to the in-process chain, with `TestDynamicsCliMatchesGolden` running the comp/limiter CLI entry points as subprocesses against the golden arrays and `TestEntryPoints.test_entry_point_subprocess_all_nodes` covering every node package; `tests/test_api/test_m12_comp_and_limiter_api.py` (`6` black-box tests — V4 graph unlock with factory defaults, comp advanced batch + invalid-payload rollback, partial-batch sibling-key isolation, limiter ceiling/lookahead bounds enforcement, reaction-mode preset & full state echo, rejected batches never resetting live state or persisting); `tests/smoke/test_module_smoke.py` gained `test_implemented_only_v4_chain_runs_real_audio` (`19` smoke tests total) and `tests/integration/test_pipeline_integration.py` (`4`) now runs `CompressorNode` + `PeakLimiterNode` in the implemented-only chain)*
  - [x] Testing
    - [x] Integration testing *(Re-verified 2026-12-04 on `main` @ `74cb96b`: `470 / 470` full-suite pytest passing (`pytest -q`, `470 collected`, `107 s`), covering the V4 chain, the `comp`/`limiter` unlock, the single-writer executor, the additive golden vectors and the CLI-chain equivalence)*
    - [x] Smoke tests *(`19 / 19` in `tests/smoke/test_module_smoke.py`; `62800a3` added `test_implemented_only_v4_chain_runs_real_audio`, which builds the `--test-env` graph, asserts `ordered_ids == input -> aec -> gate -> comp -> limiter -> output`, asserts every node `is_implemented()`, and checks the real vocal clip stays finite and bounded through the full chain)*
    - [x] Black box testing *(Over-the-wire and out-of-process only: `tests/test_api/test_m12_comp_and_limiter_api.py` (`6` HTTP contract tests against a live server), `tests/test_dsp_cli/test_node_cli.py::TestEntryPoints::test_entry_point_subprocess_all_nodes` plus `TestDynamicsCliMatchesGolden` (`comp`/`limiter` `__init__.py` CLI subprocesses compared to the golden arrays), and `tests/architecture/` (`4` dependency-guard + `3` module-layout tests) — all green in the `470 / 470` run)*
    - [x] Manual testing — Live `--test-env` UI pass *(Verified live by the user 2026-12-04 on `main` (`.\.venv\Scripts\python.exe main.py -w 8765 -hl --test-env`): `comp` and `limiter` unlock cleanly in the live graph, presets (6 comp / 5 limiter), ceiling chips and sliders, the new `holdMs` / `autoRelease` / `detectMode` / `rmsWindowMs` / `sidechainHpfHz` controls, the LUFS / true-peak / headroom live readouts, the limiter reaction-mode toggle and the `dsp_health` top-bar pill with node badges all behaved correctly ("working all perfectly")*
    - [x] Manual testing residual *(deferred 2026-12-13 to [`BACKLOG.md`](./BACKLOG.md) "Finish testing compressor and limiter (M12)", Test Case 26)* — `comp`/`limiter` Raw-vs-Filtered A/B capture on `/review.html` and the `KD-005` geometry-change-under-audio re-test *(Neither was performed on 2026-12-04. The unlock is additionally verified automatically (`implemented_nodes` returns `["input","aec","gate","comp","limiter","output"]`, neither `comp` nor `limiter` is in `locked_nodes`, `/api/graph` `ordered_ids` matches); the `/review.html` dual-track flow itself is verified on hardware for `input`/`output`/`aec` by Test Cases 10–13, and timing-geometry changes while audio flows remain unsafe (Part 3b landed 2026-12-04, `6b12047`))*

### Task 12-003: KD-004 Residual Hardening — Atomic Batches for Gate/AEC & Engine Race Audit (`src/dsp_nodes/{gate,aec,mic_input,virtual_output}/`, `src/dsp_output_controls/{gain_stage,ceiling_cap}/`) *(implemented 2026-12-12)*
- [x] Implement side-effect-free `m_validate_parameter` in `NoiseGateNode` and `EchoCancellationNode` (root cause: base `AudioNode.m_validate_parameter` accepts every key), audit `AudioEngineService.m_reconfigure`, `LoopbackReferenceService.m_update_sample_rate`, calibration and loopback arming with live race probes, fix only confirmed races via `INodeCommandExecutor` *(Done 2026-12-12: gate/AEC validate through shared `Gate_Parse_Param` / `Aec_Parse_Param`; deviation: `MicInputNode` / `VirtualOutputNode` also lacked pre-validation and now validate via new `GainStage` / `CeilingCap` validators. Probes reproduced no race, so the engine is unchanged; findings in `KNOWN_DEFECTS.md` KD-004. The `reactionMode` echo heuristic stays a documented limitation)*
  - [x] Research (no literature applies; inputs in `KNOWN_DEFECTS.md` KD-004 and the local m12 dossier §5)
  - [x] Plan ([`docs/plans/m12_003_kd004_residual_plan.md`](./docs/plans/m12_003_kd004_residual_plan.md) v1.1 + Deviations, deck `#/milestone?m=m12&tab=plan`)
  - [x] Plan review *(open questions decided 2026-12-10; implementation approved by the user 2026-12-12)*
  - [x] Implement
  - [x] Implementation code review *(self-review against the plan; setters and validators share one parser per node so they cannot drift)*
  - [x] Write unit tests (`tests/test_dsp/test_parameter_batch_atomicity_contract.py` (T-01, T-02, T-05 standing gate over every implemented node), `tests/test_api/test_live_engine_reconfigure_race_api.py` (T-03), `tests/test_audio/test_loopback_rearm_race.py` (T-04))
  - [x] Testing
    - [x] Integration testing *(full suite green, see Test status)*
    - [x] Smoke tests *(`tests/smoke/` green)*
    - [x] Black box testing *(T-03 drives `PUT /api/global`, `POST /api/audio/loopback`, `POST /api/nodes/gate/calibrate` and `GET /api/nodes/gate` over HTTP under live audio: `0` DSP errors, worker alive)*

---

## MILESTONE 13: Neural Speech Gate & Multi-Client API Hook Node

### Task 13-000: Neural Speech Gate Research & Plan (scope change 2026-12-05: M13 becomes a neural speaking / not-speaking main gate)
- [x] Research Dossier ([`docs/dsp_research/neural_vad_gate.md`](./docs/dsp_research/neural_vad_gate.md)) + raw log ([`docs/dsp_research/logs/m13_neural_vad_research_log.md`](./docs/dsp_research/logs/m13_neural_vad_research_log.md))
- [x] Decisions D1-D7 approved by the user 2026-12-05 (Silero v5 first, onnxruntime, fail-open, EARS research-only, 60 ms lookahead, heuristic fallback, separate training venv)
- [x] Plan v1 deck (now [`docs/plans/_legacy/m13_neural_speech_gate_plan.html`](./docs/plans/_legacy/m13_neural_speech_gate_plan.html)); corrections C1-C9, proposals D8-D10
- [x] Primary-source re-validation + refactored-codebase plan v2 (2026-12-06): [`docs/plans/m13_neural_speech_gate_plan.md`](./docs/plans/m13_neural_speech_gate_plan.md), review [`docs/reviews/m13_plan_validation_review.md`](./docs/reviews/m13_plan_validation_review.md) (research corrections C-R1..C-R6, design gaps G1-G11, D9 revised, D11 new, open questions Q1-Q5)
- [x] User answered Q1-Q5 / D8-D11 (2026-12-06) → plan v2.1 (review §7): SpscRingBuffer → dsp_math, Silero not redistributed (user fetch), training code type-checked + samples to LFS later, latency ≤ 250 ms (default lookahead 150 ms), singing toggle, default location after `aec` + `gate`, D10 approved, push broadcast hook
- [x] Plan review: **O1 resolved 2026-12-08** (speech_gate is in the default chain after `hpf`, entry 20261208-002); **O2 (built-in virtual PTT key) decided 2026-12-10: not built, decide after real-app testing**; 13-001 core approved 2026-12-06 (entry 025)

### Task 13-001: `SpeechGateNode` Track A + heuristic fallback (`src/dsp_core/{i_voice_activity_source,i_async_worker_node,voice_activity_event}/`, `src/dsp_math/{mono_hop_framer,latest_value_slot}/`, `src/dsp_nodes/speech_gate/`)
- [x] Plan v2 §2.1: `SileroVadRunner` + lazy `OnnxSessionHost` + `ModelAssetLocator` + `VadRunnerFactory`, `HeuristicVadRunner`, `VadInferenceWorker` (owns `StreamingResampler` + `MonoHopFramer`), SPSC sample ring (Q1), `LatestValueSlot`, `SpeechProbabilitySmoother`, `SpeechGateStateMachine`, `GateFadeEnvelope`, `SpeechGateEventRing`, `SpeechGateNode` (`NodeIds.SPEECH_GATE`, optional catalog entry, `DefaultSettingsFactory` `node-speech-gate`, `SettingsValueDomainConstants.SPEECH_GATE_FIELDS`, guarded CLI), pipeline/engine async-worker lifecycle, shadow-pool worker stop, Vue panel, golden vectors, smoke test
  - [x] Research Dossier · [x] Plan (v2 §2.1) · [x] Plan review · [x] Implement *(commits 17d8359, 6a858fb, 585e8b3)* · [x] Implementation code review *(2026-12-19: `src/dsp_nodes/speech_gate`; 4 important + 2 pre-existing findings fixed)* · [x] Write unit tests · [x] Testing *(integration/smoke/black box done; manual with real mic = TC21 incl. T-LAT-1 deferred to [`BACKLOG.md`](./BACKLOG.md); health/model API and golden vectors landed in Task 13-001d)* · [x] Sync plan files

### Task 13-001b: Minimum Voice Level, Close Delay, Input Level Meter & Minimum Speech Time (`src/dsp_nodes/speech_gate/speech_level_gate/`) *(approved 2026-12-08, entries 006/009)*
- [x] `SpeechLevelGate` (`minLevelDb` −50 dBFS, 6 dB hysteresis), Basic close delay, Live Input Level meter, Minimum Speech Time (`onsetMs`, UI 20 ms–3 s) — plan [`m13_neural_speech_gate_plan.md` §4b](./docs/plans/m13_neural_speech_gate_plan.md)
  - [x] Plan · [x] Plan review · [x] Implement · [x] Write unit tests (`tests/test_dsp/test_speech_gate_level.py`, `test_speech_level_gate.py`) · [x] Manual testing *(deferred to [`BACKLOG.md`](./BACKLOG.md), TC21)*

### Task 13-001c: Onset Protection — Gate Lookahead & Speech-Gate Lookahead Range (`src/dsp_nodes/gate/`, `src/dsp_nodes/speech_gate/`) *(approved 2026-12-08, entry 015)*
- [x] Noise gate lookahead 0–50 ms (node default 0, chain default 20), speech-gate lookahead 20–4000 ms (default 120), presets 120/120/200/60 — plan [`docs/plans/m13_001c_onset_protection_plan.md`](./docs/plans/m13_001c_onset_protection_plan.md)
  - [x] Plan · [x] Plan review · [x] Implement · [x] Write unit tests (`tests/test_dsp/test_noise_gate_lookahead.py`) · [x] Manual testing *(deferred to [`BACKLOG.md`](./BACKLOG.md), TC21)*

### Task 13-001d: Health Block, Model Status & Explicit Model Download (`src/api/{model_controller,model_download_service,vad_health_reporter}/`, `src/api/health_controller/`) *(implemented 2026-12-17)*
- [x] `vad` block in `GET /api/health`, `/api/models/silero` status + explicit single-flight download (HTTP 409 while running, detector reload without restart), panel card with the download button, heuristic-runner golden vectors — plan [`docs/plans/m13_001d_health_model_api_plan.md`](./docs/plans/m13_001d_health_model_api_plan.md) v2.0 as-built
  - [x] Plan · [x] Plan review · [x] Implement · [x] Implementation code review *(2026-12-17, medium; all findings fixed)* · [x] Write unit tests · [x] Testing *(automated; manual TC21 steps 7-9 deferred to [`BACKLOG.md`](./BACKLOG.md))* · [x] Sync plan files

### Task 13-002: `ResonantVAD-CNN` Training Pipeline & Benchmark (`tools/vad_training/`, `requirements-training.txt`, `assets/models/`) *(infrastructure finished 2026-12-17; the remaining work (training run, acceptance) is deferred to the late prototype stage, user 2026-12-19)*
- [x] Runtime: `MelFilterbank` (`src/dsp_math`), `StreamingCmvn`, `ResonantCnnRunner`, backend `resonant_cnn` with Silero/heuristic fallback, real singing head, UI backend button — plan [`docs/plans/m13_002_causal_cnn_plan.md`](./docs/plans/m13_002_causal_cnn_plan.md) v2.0 as-built
- [x] Toolchain: licence-aware `DatasetManifest`, `VadAugmenter`, `TeacherLabeler` (Silero), `VadDataset` (features identical to the runtime), 22,978-parameter `ResonantVadCnn`, `VadTrainer`, `OnnxExporter` (parity 1.2e-7), `VadBenchmark`, CLI `smoke|train|export|benchmark|attribution` (synthetic `smoke` verified in the training venv)
  - [x] Research Dossier · [x] Plan · [x] Plan review · [x] Implement · [x] Implementation code review · [x] Write unit tests · [x] Testing *(automated; 32 tool tests incl. torch ones pass in the training venv)* · [x] Sync plan files
- **Not done (skipped by the user 2026-12-17, "we just have the infrastructure ready")**: the real training run and the acceptance benchmark T-13002-09 (within 2 F1 points of Silero, better on whisper and yell). Tracked in [`BACKLOG.md`](./BACKLOG.md) "Train the ResonantVAD-CNN". Common Voice is excluded (O1), Git LFS comes with the first sample corpus (O3).

### Task 13-003: VAD SSE / Push-to-Talk Hook (`src/api/{vad_hook_broadcaster_service,vad_hook_controller,vad_hook_constants,i_sse_stream_service}/`, `src/api/simply_voice_http_request_handler/`) *(implemented 2026-12-17)*
- [x] Push-broadcast SSE (D11 rejected the pull model, entry 20261206-022) on `IVoiceActivitySource` and the shared M04 SSE layer: `GET /api/hooks/vad/stream` (snapshot, edges, 1 s keep-alive, 8 clients), `GET /api/hooks/vad/status`, `POST /api/hooks/vad/test`; fail-safe `active: false` on bypass/fault/stop/vanish/shutdown; Host/Origin guard; panel client count. `PttKeySender` not built (O2 decided). Plan [`docs/plans/m13_003_vad_hook_plan.md`](./docs/plans/m13_003_vad_hook_plan.md) v2.0 as-built
  - [x] Research Dossier · [x] Plan · [x] Plan review · [x] Implement · [x] Implementation code review · [x] Write unit tests · [x] Testing *(automated; manual TC23 deferred to [`BACKLOG.md`](./BACKLOG.md))* · [x] Sync plan files

### Task 13-004: Speaker recognition network (NN-2, **deferred to the late prototype stage** together with 13-002 training and the 13-005 scanner, user 2026-12-19; research-scoping note in `docs/plans/m13_neural_speech_gate_plan.md`), 7-style vocal enrollment (whisper, normal, yell, high normal, high yell, low normal, low yell), vocal profiles and conditional muting — see dossier §9

### Task 13-005: Push-to-Talk Scanner, Local Labeled Recordings (`src/labeling/`, `src/api/ptt_scanner_controller/`) *(deferred to the last prototype stage, user 2026-12-19)*
- [ ] Standalone app started from the main app, at most 4 h per session, hourly "still running" notice (can be hidden permanently). The user picks their push-to-talk key; every press saves audio from 10 s before to 10 s after with the press as a label, into %LOCALAPPDATA%/<appname>/labeled-recordings/<timestamp>/ (recording.mp4 + .jsonl); local only, explicit submit click. Plan [`docs/plans/m13_005_ptt_scanner_plan.md`](./docs/plans/m13_005_ptt_scanner_plan.md) v1.0
  - [x] Plan · [ ] Plan review *(when the task starts: O1-O5)* · [ ] Implement · [ ] Implementation code review · [ ] Write unit tests · [ ] Testing · [ ] Sync plan files

### Task 13-001-legacy: (superseded heuristic design, kept as fallback-runner + 13-003 hook reference) Voice Activity Detection & Multi-Client API Hook Node (`src/dsp_core/i_voice_activity_source/i_voice_activity_source.py`, `src/dsp_nodes/vad_hook/`, `src/api/vad_hook_stream.py`, `src/api/*_controller/`, `src/api/http_control_server_service/http_control_server_service.py`, `design/mockup/`)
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

Goal: Fine control of the tone with a live voice spectrum, and noise removal by a neural network or two microphones against loud keyboards and building noise.

## MILESTONE 14: Multi-Band Graphic EQ Node

### Task 14-001: Multi-Band Biquad Peaking EQ & Curve Interpolation Engine (`src/dsp_nodes/eq/`)
- [x] Implement the visual equalizer: up to 32 bands, -18 to +18 dB with band removal at the bottom, six curve types, matched bells and shelves fitted to the drawn curve, the actual response reported to the popup (`DSP_SPECIFICATION.md` section 8, plan `docs/plans/m14_visual_eq_plan.md`), wired to `PUT /api/nodes/eq`
  - [x] Plan
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review (2026-12-23, findings fixed)
  - [x] Write unit tests (Flat $0\text{ dB}$ identity test, band boost/cut accuracy, custom frequency spacing stability, analytical curve vs. empirical FFT impulse response match)
  - [ ] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [ ] Manual testing (Drag EQ band nodes vertically and horizontally in the browser popup, switch 7/10/15/Custom bands, and verify live tonal shaping)

### Task 14-002: Voice Presets for the Equalizer (`src/dsp_nodes/eq/`, `src/config/`)
- [x] Ten built-in voice presets from research, a pitch configuration for four of them, Custom, own presets and hiding (plan `docs/plans/m14_002_voice_presets_plan.md`)
  - [x] Plan
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review (2026-12-24)
  - [x] Write unit tests (every curve within 1 dB of its points, library rules, upgrade to schema 8, API, recorded voices)
  - [ ] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [ ] Manual testing (listen to every preset with a low and a high voice)

---

## MILESTONE 15: Live Vocal Spectrum

### Task 15-001: Live Spectrum Behind the Equalizer Curve (`src/visualizer/`)
- [x] Show the user's voice behind the equalizer curve as 1/6 octave bands from two FFT lengths (8192 and 2048, blended from 1.1 to 2.3 kHz), measured before and after `eq`, falling 35 dB/s, and streamed by its own endpoint `GET /api/spectrum/stream` only while the popup is open
  - [x] Plan
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review (2026-12-24, findings fixed)
  - [x] Write unit tests (a full-scale sine reads 0 ±0.5 dB in its band, fall of 35 ±2 dB/s, a +12 dB point reads 12 ±1 dB after minus before, flat gain exact within 0.1 dB)
  - [ ] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [ ] Manual testing (Speak into mic with Graphic EQ popup open and verify real-time vocal harmonics animate smoothly behind the EQ curve)

---

## MILESTONE 16: AI Denoise: DPDFNet, FastEnhancer & Inworld

Plan (approved 2026-12-22): [`docs/plans/m16_ai_denoise_plan.md`](./docs/plans/m16_ai_denoise_plan.md) · research: [`docs/dsp_research/ai_denoise.md`](./docs/dsp_research/ai_denoise.md)

Plan v2.3 for Tasks 16-004 to 16-007 (approved, implemented and automatically tested 2026-12-22): [`docs/plans/m16_people_first_denoise_plan.md`](./docs/plans/m16_people_first_denoise_plan.md) · people: [`docs/USER_STORIES.md`](./docs/USER_STORIES.md)

### Task 16-001: Denoise settings, GUI, API and shared model library
- [x] The shared model library and GPU detection, schema V5 settings, the model and status API, and the rebuilt AI Denoise panel. Built before the node (Task 16-003).
  - [x] Plan
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [x] Manual testing (deferred, see `BACKLOG.md`)

### Task 16-002: Inworld engine in its own process (high-tier NVIDIA)
- [x] Runs Inworld Voice Isolator with fused kernels and CUDA graphs in a separate Python environment and process, connected by shared memory, so PyTorch never enters the main app and a GPU crash only costs a ladder step.
  - [x] Plan
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [x] Manual testing (deferred, see `BACKLOG.md`)

### Task 16-003: AI Denoise node, DSP and DPDFNet on the processor
- [x] DPDFNet-8/-2 on the processor through ONNX Runtime on a worker thread, delay-aligned mixing, one fixed model per session (a model change restarts the app), GPU priority, a warning when a game starts, the DenoiseNode that replaces the stub, and the final documentation.
  - [x] Plan
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [x] Manual testing (deferred, see `BACKLOG.md`)

### Task 16-004: Choose where noise removal runs
- [x] One setting for processor, any graphics card or NPU, showing only the models that work there, with a one-second speed check at startup. Automatic uses the processor on Windows: DPDFNet-8 for decent PCs, DPDFNet-2 for weak ones.
  - [x] Plan
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [x] Manual testing (deferred, see `BACKLOG.md`)

### Task 16-005: Sleep while the speech gate is closed
- [x] When a speech gate comes before AI Denoise and closes to silence, the last words are played out, the denoise buffers and the model's memory are cleared, and no work is done until the gate opens.
  - [x] Plan
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [x] Manual testing (deferred, see `BACKLOG.md`)

### Task 16-006: Six people: stories, profiles and scenarios
- [x] User stories in `docs/USER_STORIES.md`, one question at first start that sets up the chain for six kinds of users, a hint for Bluetooth microphones, and Test Case 28.
  - [x] Plan
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [x] Manual testing (deferred, see `BACKLOG.md`)

### Task 16-007: Graphics cards and NPUs
- [x] FastEnhancer (S, M) instead of DPDFNet on every graphics card and on the Intel NPU (Windows ML, optional install), Inworld on a chosen second NVIDIA card, and Inworld on Mac graphics.
  - [x] Plan
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review
  - [x] Write unit tests
  - [x] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [x] Manual testing (deferred, see `BACKLOG.md`)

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

## MILESTONE M-GUI: New GUI and the Name Simply Voice

Plan: [`docs/plans/new_gui_simply_voice_plan.md`](./docs/plans/new_gui_simply_voice_plan.md). Named instead of numbered by the user, 2026-12-26. The open manual tests are `MANUAL_TESTING_PLAN.md` Test Case 32.

### Task GUI-001: Rename to Simply Voice and settings migration (`src/config/settings_folder_migrator/`)
- [x] The app is called Simply Voice everywhere. Settings, presets and backups are copied from the old folder on the first start; the old folder, old variables and old export files keep working.
  - [x] Plan
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review ([`m_gui_merge_readiness_review.md`](./docs/reviews/m_gui_merge_readiness_review.md), [`m_gui_final_merge_review.md`](./docs/reviews/m_gui_final_merge_review.md))
  - [x] Write unit tests
  - [ ] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [ ] Manual testing (start the app once with the real settings and compare them)

### Task GUI-002: App frame, Stats and Settings (`frontend/webapp/src/components/`)
- [x] Shared colours, fonts and controls after the Simply Voice design. Graph view, Stats, Settings and Compare are tabs with one status bar. Testing controls appear only with `--test-env`.
- [x] The status bar shows "Filter time" and "Total delay" (user, 2026-12-28): `VoiceDelayReporter.m_get_total_ms` adds microphone, filters (`ChainDelayReporter.m_get_delay_ms`), computing time and virtual input, and `GET /api/state` sends it as `voice_delay_ms`. Streams report their delay with `IManagedAudioStream.m_get_latency_ms`, and Echo Cancellation now reports its own.
  - [x] Plan
  - [ ] Plan review (2026-12-26 scope approved; 2026-12-28 Filter time / Total delay post-Go addition pending user sign-off — see `docs/plans/new_gui_simply_voice_plan.md`)
  - [x] Implement
  - [x] Implementation code review ([`m_gui_merge_readiness_review.md`](./docs/reviews/m_gui_merge_readiness_review.md), [`m_gui_final_merge_review.md`](./docs/reviews/m_gui_final_merge_review.md))
  - [x] Write unit tests
  - [ ] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [ ] Manual testing (open each tab at the smallest, default and largest window)

### Task GUI-003: Graph, menus and node settings (`src/config/canvas_layout_arranger/`, `frontend/webapp/src/components/panels/`)
- [x] Larger node cards with settings schema 9, a provisional right-click menu, the add node menu, the small dialogs, and node settings in sub-tabs that fit 720 x 480 without scrolling.
  - [x] Plan
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review ([`m_gui_merge_readiness_review.md`](./docs/reviews/m_gui_merge_readiness_review.md), [`m_gui_final_merge_review.md`](./docs/reviews/m_gui_final_merge_review.md))
  - [x] Write unit tests
  - [ ] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [ ] Manual testing (open every node in Basic and Advanced and use the right-click menu)

### Task GUI-004: Compare as a tab (`frontend/webapp/src/components/ComparePage.vue`)
- [x] Recordings are compared inside the app. `review.html` forwards to the tab, the browser monitor pauses while a take plays, and styles nothing used are removed.
  - [x] Plan
  - [x] Plan review
  - [x] Implement
  - [x] Implementation code review ([`m_gui_merge_readiness_review.md`](./docs/reviews/m_gui_merge_readiness_review.md), [`m_gui_final_merge_review.md`](./docs/reviews/m_gui_final_merge_review.md))
  - [x] Write unit tests
  - [ ] Testing
    - [x] Integration testing
    - [x] Smoke tests
    - [x] Black box testing
    - [ ] Manual testing (record a take with a real microphone and compare it)

### Task GUI-005: Final right-click menu
- [ ] The menu of GUI-003 in the user's own design. It is drawn by `ContextMenu.vue` alone, so nothing else has to change.
  - [ ] Plan
  - [ ] Plan review
  - [ ] Implement
  - [ ] Implementation code review
  - [ ] Write unit tests
  - [ ] Testing
    - [ ] Manual testing

---

# PHASE 5: Extensibility, MCP Agent Control & Packaging

Goal: Own order of the processing steps, safe scripting, control by AI agents over MCP, automatic setup of a virtual cable, and a packaged desktop app.

## MILESTONE 18: Multi-Instance Custom Node Spawning & Pipeline Reordering

### Task 18-001: Dynamic Node Factory & Custom Node Wizard Backend (`src/dsp_nodes/default_node_catalog/default_node_catalog.py` (registry-based; no separate factory))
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
- [ ] Implement an embedded MCP server exposing Simply Voice's live state and controls as MCP Tools & Resources (`get_graph_topology`, `spawn_node`, `remove_node`, `connect_nodes`, `get_node_parameters`, `set_node_parameter`, `get_live_telemetry`, `create_custom_script_node`), synchronized with both the `AudioGraph` and the browser mockup GUI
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

- [x] Serialize the audio setup as a shareable JSON document and load a partial, hand-edited file back into the live pipeline with a per-field report — `GET /api/settings/export` + `POST /api/settings/import` + three buttons in the ⚙ **Local Settings Storage** row *(deliverable landed on `main` as `7fdac30` — `feat: add settings export/import with tolerant partial loading (Task 21-001A)` — live-verified by the user on `--test-env` 2026-12-04; plan deck [`docs/plans/_legacy/settings_export_import_plan.html`](./docs/plans/_legacy/settings_export_import_plan.html) Views `S21A-EXP-*` / `S21A-IMP-*`)*
  - [x] Plan *(2-axis floating-island deck with interactive UML, data/enums, algorithms, decisions and verification lenses for both chunks; authored 2026-12-04 in `e9aac16`)*
  - [x] Plan review *(user decisions recorded 2026-12-04: audio-only export — `ui` / `graph.audition` / `saved_at_iso` never leave the machine; merge onto the **current** document, never onto factory defaults; clamp continuous numerics, reject discrete ones; apply-then-persist; export answers through the standard JSON envelope with the filename carried as data)*
  - [x] Implement *(2026-12-04, `7fdac30` on `main`)*
    - `src/config/settings_export_service/` — `SettingsExportSections`, `SettingsExportConstants`, `SettingsExportService` (stateless audio-only projection of `UserSettingsDocument.to_dict()`, stamped with `document_kind` / `schema_version` / `app_version` / `exported_at_iso` / `sections`, plus the `simplyvoice-settings-v9-YYYYMMDD.json` filename and `Content-Disposition` value)
    - `src/config/settings_import_report/` — `ImportAction`, `ImportReportJsonKeys`, `ImportReportConstants`, `ReportValueFormatter`, `SettingsImportEntry`, `SettingsImportReport` (bounded to 200 entries, counts kept past truncation)
    - `src/config/settings_value_domain_resolver/` — `ImportFieldKind`, `ImportDomainMessages`, `ImportFieldDomain`, `SettingsValueDomainConstants`, `SettingsValueDomainResolver` (bounds **named from** the owning node constants; stub nodes get type-only domains derived from `DefaultSettingsFactory.DEFAULT_NODE_PARAMS`)
    - `src/config/settings_import_service/` — `SettingsImportConstants`, `ImportReportPaths`, `ImportClassification`, `TolerantSettingsLoader`, `SettingsImportService` (migrate → merge → clamp/reject → report → apply → persist)
    - `src/api/api_router/api_router.py` + `src/api/*_controller/` — `ROUTE_SETTINGS_EXPORT` / `ROUTE_SETTINGS_IMPORT`, `ApiResponseKeys` transfer keys, `SettingsController.export_settings` / `import_settings` / `apply_imported_document`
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
- [x] Auto-detect installed VB-Audio cables / Voicemeeter inputs, let the user flag any other device as a virtual input (**＋ Add a new virtual input…**, persisted in `global.user_virtual_outputs`), and stream the master output into the selected one through a drift-corrected, allocation-free server-side output stream; virtual inputs hidden from the AEC reference list; default destination None; browser monitor, cable output and Rec A/B run at the same time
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

---

## Future Ideas (Planning Backlog — Not Yet Scheduled)

- Deferred manual tests of finished work are tracked in [`BACKLOG.md`](./BACKLOG.md).
- **"Debug My Audio" guided diagnostic button** *(logged 2026-12-10 at user request)*: A one-click workstation action that listens to live input and output audio alongside engine/ring-buffer diagnostics (DSP deadline headroom, input/output overruns & underruns, noise floor, 50/60 Hz hum, clipping, AEC loopback health, gate/VAD state) and suggests concrete settings changes (e.g., increasing buffer size, enabling HPF/gate, adjusting gain or node order) to fix detected audio issues. Planning-only note for now; not scheduled for immediate implementation.
