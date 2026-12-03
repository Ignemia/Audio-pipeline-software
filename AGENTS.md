# AI Agent Guidelines & Operating Manual

Welcome, Agent. You are assisting in the design, development, and maintenance of **ResonantAudio**, a real-time vocal audio processing pipeline engineered as a Python Proof of Concept (POC) leading to a production Rust implementation.

---

## 🏛️ Mandatory Architectural Paradigm: Strict SOLID OOP & Microservices

1. **Strict SOLID Object-Oriented Design**:
   - **Single Responsibility Principle (SRP)**: Every class must have one—and only one—well-defined responsibility and reason to change. If a class does two things, split it into two classes.
   - **Open/Closed Principle (OCP)**: Classes and services must be open for extension via inheritance/composition/interfaces, but closed for modification.
   - **Liskov Substitution Principle (LSP)**: Every concrete node or service implementation must be completely substitutable for its abstract base interface without altering system correctness.
   - **Interface Segregation Principle (ISP)**: Prefer small, focused abstract base classes/protocols over monolithic interfaces.
   - **Dependency Inversion Principle (DIP)**: High-level orchestrators and microservices depend strictly on abstractions (interfaces), never on concrete low-level implementations.
2. **Microservice Component Architecture**:
   - Every subsystem (HTTP Control API Server, State Store, Device Discovery, Virtual Cable Provisioning, Ring Buffer Transport, Graph Topology, Audition Routing, Telemetry Collection, RTA Spectrum Analysis, Scripting Sandbox, MCP Server) is architected as an isolated, decoupled service class with explicit input/output contracts.
3. **Everything Is a Class**:
   - **Zero procedural module-level functions**: Every piece of logic, math formula, validator, factory, constant container, and string catalog must live inside a class or `Enum`.
   - **Zero raw magic numbers or inline string literals**: Every constant, threshold, buffer size, UI label, error message, and configuration key must be declared in dedicated `Enum` or Constant classes.
4. **Every Method Must Have an Explicit Output (No `-> None`)**:
   - **Every function/method (except `__init__` where Python requires `None`) MUST return a typed value**.
   - Methods that perform state mutations, setters, lifecycle transitions, or UI updates must return at minimum a `bool` indicating success/failure (e.g. `-> bool`) or a structured status/result object (mirroring Rust's `Result<T, E>`).

---

## 📚 Mandatory Academic & Specialist DSP Research Gate (`docs/dsp_research/`)

**Every single DSP filter, conditioning stage, analyzer, or audio algorithm** (`MicInput`, `VirtualOutput`, `NoiseGate`, `EchoCancellation` & `Dereverb`, `HighPassFilter`, `Compressor`, `PeakLimiter`, `GraphicEQ`, `RtaAnalyzer`, `AiDenoise`, `DualMicAnc`, etc.) **MUST** be grounded in existing, trustworthy peer-reviewed research and specialist audio-engineering documentation **before** its plan can pass `Plan review` or enter `Implement`:

1. **Dedicated Source-Cited Dossier (`docs/dsp_research/<filter>.md`)**:
   - Before finalizing any filter plan, research and save a structured Markdown dossier in [`docs/dsp_research/`](./docs/dsp_research/README.md) registered in its coverage table.
   - Cite **trustworthy peer-reviewed papers** (IEEE, JAES/AES, Acta Acustica, EURASIP, arXiv, or foundational DSP textbooks such as Zölzer *DAFX*, Reiss & McPherson, Julius O. Smith III, Haykin, Widrow) **and/or authoritative specialist documentation** (ITU-T / ITU-R / EBU standards, WebRTC / SpeexDSP upstream specs, FabFilter / Shure / DPA / iZotope engineering guides) with verified DOIs and URLs.
2. **Imperative Implementation Mandate**:
   - Cited research papers and specialist guides are **imperative to how we implement each filter**—they directly govern the mathematical equations, detector/sidechain topology, filter orders, time constants, attenuation range/floor behavior, stability guards, and scenario-specific default presets.
   - Never invent arbitrary magic numbers, window sizes, or presets without citing a documented engineering or academic rationale.
3. **Mandatory Cross-Referencing**:
   - Every HTML plan deck (`docs/plans/*.html` `Decisions` & `Data` lenses), `DSP_SPECIFICATION.md` section, and `src/dsp_nodes/**/*.py` module docstring MUST reference its corresponding `docs/dsp_research/<filter>.md` dossier.

---

## 🔍 Mandatory Planning & User Approval Gate (`Plan` $\rightarrow$ `Plan review`)

During the **`Plan`** phase of every phase, milestone, or deliverable subtask in `POC_DEVELOPMENT_PLAN.md`, **BEFORE writing any implementation code**, you MUST produce an **interactive, slide-based HTML specification webpage** in `docs/plans/` (registered in [`docs/plans/index.html`](./docs/plans/index.html)) using the shared presentation framework (`docs/plans/shared/deck.css`, `docs/plans/shared/deck.js`).

Every phase/milestone HTML plan presentation MUST follow the **2-Axis Floating Island & Interactive UML** layout so the user can review effortlessly without information overload:

- **Left Floating Island (Vertically Centered)**: Collapsed icon rail (with status dots & hover tooltips) that expands horizontally to show task/story/chunk titles.
- **Top Floating Island (Horizontally Centered, Icon-Only)**: Strictly icon-only view switcher (no text inside the pill; hover tooltips only) separating each chunk into spacious, scannable lenses:
  1. **Overview** — Crisp, airy scope summary and KPIs.
  2. **Interactive UML Class Graph** — Dedicated draggable, zoomable, pannable UML canvas (`<script type="application/json" class="uml-spec">`) with Compact/Detailed toggle, relationship filters, live adaptive connectors, and click-to-inspect class drawer showing SRP, typed attributes, explicit non-`None` return signatures, and Rust 1:1 parity.
  3. **Algorithms & Pseudocode** — Clean step flows, exact mathematical equations, and line-numbered syntax-highlighted pseudocode.
  4. **Data, Enums & Constants** — Encapsulated `Enum` members, string catalogs, JSON schemas, and magic numbers with units & rationale.
  5. **Decisions & Technologies** — Architectural trade-offs, SOLID/DIP rationales, and technology/Rust mappings.
  6. **Verification & Tests** — Planned unit, integration, smoke, black-box, and manual test coverage.
- **Airy Legible Format & View-Based Review**: Keep each view spacious, well-padded, and rapidly scannable with stable View IDs (`P2-M06-RB-UML`, etc.) integrated into the **Review Notes (`N`)** drawer so the user can flag and export view-level issues cleanly.

Additionally, the overarching 5-Phase / 21-Milestone development plan MUST be kept synchronized with the interactive roadmap presentation at [`docs/plans/overarching_plan.html`](./docs/plans/overarching_plan.html).

**STOP at `Plan review`**:
- Provide a direct link to the generated HTML plan presentation (and relevant View IDs) and wait for the user to step through and review the views.
- The user has full authority to address issues per View ID—changing interfaces, splitting classes, separating methods, renaming identifiers, adjusting constants/formulas/pseudocode, or requesting clarification.
- **Never proceed to `Implement` until the user explicitly approves the plan.**

### 🔄 Mandatory Post-Implementation Plan Sync (`Implement` $\rightarrow$ `Testing` $\rightarrow$ `Sync`)

Plan files in `docs/plans/` are **living as-built architecture documents**, never throwaway drafts. Whenever any task, milestone, or code modification is implemented, you MUST synchronize all affected plan files **before** marking the task `[x]` complete in `POC_DEVELOPMENT_PLAN.md`:

1. **Phase Plan Deck (`docs/plans/phase<N>_*.html`)**:
   - Flip the completed chunk's `data-status` from `review` / `planned` to `done` (updates the Left Floating Island status dot) and update visible `.status-pill` badges to `Implemented`.
   - Reconcile every `<script type="application/json" class="uml-spec">` node (`attributes`, `methods`, explicit return types, `module`, `edges`) against the **exact implemented Python classes** (reflecting any splits, renames, or additions made during implementation).
   - Update `Data, Enums & Constants`, `Algorithms & Pseudocode`, and `Verification & Tests` views with exact final constants, real file paths, and actual passing test counts.
2. **Overarching Roadmap (`docs/plans/overarching_plan.html`)**:
   - Update the milestone row status pill, phase chunk `data-status`, and top-level progress KPIs (completed milestones & total automated tests).
3. **Plan Hub (`docs/plans/index.html`)**:
   - Update hero KPI counters (`Implemented`, `In Plan Review`, passing test counts) and the phase card's status badges and counts.
4. **Hard Completion Gate**:
   - Never check off a deliverable or `Testing` subtask in `POC_DEVELOPMENT_PLAN.md` until `docs/plans/phase<N>_*.html`, `docs/plans/overarching_plan.html`, and `docs/plans/index.html` accurately reflect the implemented code and test results.

---

## 🧱 Library Set, Test Gates & Scope Rules

- **Layout** (details in `ARCHITECTURE.md` section 10): `dsp_core` (contracts) <- `dsp_math` <- `dsp_output_controls` <- `dsp_nodes`; `dsp_graph` and `dsp_cli` on top; host code (`src/api`, `src/audio`, `src/config`, `src/visualizer`, `main.py`) uses nodes only through `NodeRegistry` and capability interfaces. `tests/architecture/` fails the build on any other import, on node-to-node imports, and on files with more than one class (except the listed bundles).
- **One home per formula**: dB/linear, RMS/peak, one-pole smoothing, FFT, windows, Butterworth design, scratch growth live only in `src/dsp_math`. Never inline `math.log10`, `np.fft`, `np.hanning` or `signal.butter` in nodes.
- **Adding a node**: `NodeIds` constant, `CatalogEntry` in `default_node_catalog.py`, package under `src/dsp_nodes/<node>/` with the guarded CLI entry in `__init__.py`, golden-vector cases, smoke test, unit tests. Run `pytest -q` (golden vectors must stay green) before committing.
- **Golden vectors** (`tests/golden/`) are the refactor safety net: never re-record them to silence a failure; re-record only after an intentional, reviewed behaviour change and say so in the commit.
- **CI** (`.github/workflows/tests.yml`, Python 3.12): ruff + smoke + full suite on every push. Keep it green; do not add other Python versions.
- **Rust is documentation only.** The POC is being reworked so a later migration is easy, but no Rust code, Cargo files, FFI shims or Rust CI may be added. Rust-related material belongs in `RUST_MIGRATION_GUIDE.md` section 6.

---

## 🧭 Core Audio & Engineering Principles

1. **Audio Real-Time Safety**:
   - The audio callback must remain lock-free, zero-allocation, and non-blocking.
   - Heavy computations (e.g. AI inference) must be decoupled from the primary audio stream or chunked predictably.
   - Never write to disk, make network calls, or log excessively within audio callback or DSP loops.
2. **Modular DSP Node Architecture**:
   - Every audio effect (Gate, Compressor, EQ, Denoise, Limiter, High-Pass, Custom Script) must adhere strictly to the `AudioNode` interface in `src/dsp_core/`.
   - Never hardcode the pipeline order; the pipeline sequence is resolved dynamically via the DAG service.
3. **Visual-First Priority**:
   - The RTA spectrum analyzer integrated into the Graphic EQ is a primary UX deliverable. When adjusting EQ or visualizer logic, ensure visual responsiveness is preserved with minimal UI latency.
4. **Rust-Ready Code Structure**:
   - Strict SOLID classes, explicit return types (`bool` / `Result`), and decoupled microservice boundaries are designed to map 1:1 to Rust structs, traits, enums, and crates (`cpal`, `rtrb`, `egui`).

---

## 🛠️ Technology Stack & Dependencies

- **Runtime**: Python 3.12 (64-bit)
- **Audio I/O**: `sounddevice` (PortAudio wrapper) / WASAPI backend
- **DSP & Array Processing**: `numpy`, `scipy`
- **User Interface & Control Plane**: Embedded Python HTTP API Server (`src/api/`) serving and synchronizing with the interactive Web Mockup GUI (`design/mockup/index.html`, `mockup.js`, `style.css`)
- **AI Denoising**: `deepfilternet` / `onnxruntime` / `scikit-learn`
- **Testing**: `pytest`, `numpy.testing`

---

## 📋 Task & Commit Checklist

When developing or modifying features:
1. **Academic & Specialist DSP Research Dossier (`docs/dsp_research/`)**: For any DSP filter or audio algorithm, create/update its source-cited dossier in [`docs/dsp_research/`](./docs/dsp_research/README.md) with verified DOIs/URLs and recommended default matrices, and derive the filter's equations and defaults directly from those sources.
2. **Interactive HTML Plan & User Sign-Off**: Generate/update the 2-axis floating-island HTML plan in `docs/plans/` (with Interactive UML JSON specs, data/enums/constants, algorithms/formulas/pseudocode, decisions, and verification targets) during `Plan`, register it in `docs/plans/index.html`, and obtain user sign-off during `Plan review`.
2. **Strict OOP & Return Types**: Verify everything is encapsulated in classes/enums and every method returns an explicit non-`None` output (`bool`, typed value, or result object).
3. **DSP Unit Tests**: Every newly created or modified class/service must have corresponding unit tests in `tests/` verifying:
   - Output buffer shape, dtype, and return status codes.
   - Mathematical stability (no `NaN` or `Inf` generated on edge-case inputs like absolute silence or maximum clipping).
   - Telemetry output accuracy.
4. **UI & HTTP API Isolation**: Ensure HTTP API handlers and telemetry streaming services do not trigger blocking locks on the real-time audio worker thread.
5. **Mandatory Post-Implementation Plan Sync**: Immediately after implementation and tests pass, update `docs/plans/phase<N>_*.html` (`data-status="done"`, as-built UML JSON, final constants/pseudocode, actual test counts), `docs/plans/overarching_plan.html`, `docs/plans/index.html`, `DSP_SPECIFICATION.md`, and `ARCHITECTURE.md` so no plan file ever drifts behind the codebase.
6. **Session Resumability (`POC_DEVELOPMENT_PLAN.md`)**:
   - Work strictly step-by-step through the subtasks (`Plan` $\rightarrow$ `Plan review` $\rightarrow$ `Implement` $\rightarrow$ `Implementation code review` $\rightarrow$ `Write unit tests` $\rightarrow$ `Testing` $\rightarrow$ `Sync plan files`) in `POC_DEVELOPMENT_PLAN.md`.
   - Immediately mark completed subtasks with `[x]` (only after plan files are synced!) and update the **Current Session Pointer** at the top of `POC_DEVELOPMENT_PLAN.md` so work can pause and resume at any time without losing state.
7. **Mandatory Pre-Commit SCA Gate (Ruff + Pyrefly = 0 Errors, 0 Warnings)**:
   - Before every single commit, both **Ruff** (`ruff check .`) and **Pyrefly** (`pyrefly check --enabled-ignores pyre`) MUST pass with **0 errors and 0 warnings** (enforced by `.git/hooks/pre-commit`, `.gitlab-ci.yml`, and `docker compose run --rm sca`). Any findings must be fixed, never suppressed.
   - Local containerized SCA writes findings to `reports/ruff_findings.txt` and `reports/pyrefly_findings.txt` via `docker compose run --rm sca`.

---

## 🚫 Common Pitfalls to Avoid

- **Implementing or Planning a Filter Without Cited Specialist Research**: Never design, tune, or implement any DSP filter without first documenting trustworthy academic papers and/or specialist engineering references in `docs/dsp_research/` and deriving its equations and default settings from them.
- **Writing Code Before Plan Approval**: Never jump to `Implement` without showing the user every class interface, enum, string, constant, and formula first.
- **Leaving Plan HTML Files Stale After Implementation**: Never mark a task complete without flipping its chunk/milestone status to `done` and reconciling its Interactive UML JSON, constants, pseudocode, and test counts in `docs/plans/phase<N>_*.html`, `overarching_plan.html`, and `index.html`.
- **Procedural Functions or `-> None` Methods**: Never write standalone `def foo():` functions outside a class, and never write methods without a return value.
- **Inline Magic Numbers or Strings**: Never scatter raw numbers (`48000`, `-42.0`, `0.7071`) or strings (`"Noise Gate"`) inside method bodies—always reference the designated Constant or `Enum` class.
- **Blocking HTTP/Network Calls on the Audio Thread**: Never perform HTTP serialization or network I/O on the audio callback or DSP worker threads. Push data through the lock-free Telemetry Queue and serve strictly from the HTTP API service thread.
- **Dynamic Array Allocations in Audio Loops**: Do not call `np.zeros()` or `np.append()` inside `process()` per buffer. Pre-allocate state arrays during initialization or `reset()`.
