# AI Agent Guidelines & Operating Manual

Welcome, Agent. You are assisting in the design, development, and maintenance of **ResonantAudio**, a real-time vocal audio processing pipeline engineered as a Python Proof of Concept (POC) leading to a production Rust implementation.

---

## 🏛️ Mandatory Architectural Paradigm: Strict SOLID OOP & Microservices

1. **Strict SOLID Object-Oriented Design**:
   - **Single Responsibility Principle (SRP)**: Every class must have one—and only one—well-defined responsibility and reason to change. If a class does two things, split it into two classes. A class is the smallest functional unit; there is no such thing as "too many classes".
   - **Open/Closed Principle (OCP)**: Classes and services must be open for extension via inheritance/composition/interfaces, but closed for modification.
   - **Liskov Substitution Principle (LSP)**: Every concrete node or service implementation must be completely substitutable for its abstract base interface without altering system correctness.
   - **Interface Segregation Principle (ISP)**: Prefer small, focused abstract base classes/protocols over monolithic interfaces.
   - **Dependency Inversion Principle (DIP)**: High-level orchestrators and microservices depend strictly on abstractions (interfaces), never on concrete low-level implementations.
2. **Microservice Component Architecture**:
   - Every subsystem (HTTP Control API Server, State Store, Device Discovery, Virtual Cable Provisioning, Ring Buffer Transport, Graph Topology, Audition Routing, Telemetry Collection, RTA Spectrum Analysis, Scripting Sandbox, MCP Server) is architected as an isolated, decoupled service class with explicit input/output contracts.
3. **One Class Per Directory & One Class Per File (No More, No Less)**:
   - Every class in `src/` (and `tools/`) lives in its own directory `<subsystem>/<class_snake_case>/` containing:
     - `__init__.py`: package re-export, module documentation, and—for DSP implementations—the CLI entry point (`if __name__ == "__main__":`) accepting an audio file for processing. Contains 0 classes.
     - `<class_snake_case>.py`: **exactly 1 class** (no more, no less).
     - Optional class-scoped supporting files (`utils.py`, `connector.py`, `api.py`, `dsp.py`, `constants.py`, `enums.py`) relating strictly to that class:
       - `enums.py`: `Enum` / `IntEnum` / `StrEnum` types are treated as data structures, not classes, and may share one `enums.py` when related in scope/use case.
       - `utils.py`, `connector.py`, `api.py`, `dsp.py`, `constants.py`: do not hold classes unless reused elsewhere (cross-module reuse inside supporting files is a code smell—promote reusable functions to global utility/supporting modules).
4. **Hard & Soft File Line Limits**:
   - **Python** (every class file, supporting module, test, and run script): **500 lines hard limit** (CI fail; split into multiple classes/files if exceeded), **250 lines soft target**.
   - **Webapp / Docs Deck JS, TS & Vue**: **500 lines hard limit**, **250 lines soft target**.
   - **Stylus (`.styl`)**: **750 lines hard limit**, **300 lines soft target**.
5. **Extended Hungarian Notation**:
   - `s_UpperCamelCase`: `@staticmethod` public and reusable across classes.
   - `c_UpperCamelCase`: `@staticmethod` or `@classmethod` internal to the module/class.
   - `m_snake_case`: public instance method and public instance attribute (`self.m_*`).
   - `__m_snake_case`: private instance method and private instance attribute (`self.__m_*`).
   - `Capital_Snake_Case`: module-level helper/utility functions in `utils.py` or global utility modules with a domain namespace prefix (e.g., `Math_Db_To_Linear`, `Io_Atomic_Write`).
   - **Exemptions**: Python data-model dunders (`__init__`, `__repr__`, `__enter__`, `__exit__`, etc.) and required third-party/stdlib base overrides (`BaseHTTPRequestHandler.do_GET`, `do_POST`, `log_message`).
6. **Every Method Must Have an Explicit Output (No `-> None`)**:
   - **Every function and method (except `__init__` where Python requires `None`) MUST declare and return a typed non-`None` value** (minimum `bool`, better `float`/`str`/Class/`Enum`/`ServiceResult[T]`).
7. **Standard Control Flow, Guard Clauses & Early Returns**:
   - Every function/method starts with a docstring specifying what it does, initializes a default fail result if needed, and wraps its body in `try ... except ... finally`:
     - `try:`: guard every fallible input and function call output with `if` checks before consuming it; prioritize early branch returns (`return`) to reduce nesting, decrease runtime, and simplify debugging.
     - `except ...:`: return an explicit fail state matching the expected output type, or raise a contextual error preserving a clear class stack.
     - `finally:`: perform deterministic cleanup/state finalization only (never place `return` inside `finally:`, which swallows exceptions and overrides branch returns in Python).

---

## 🌐 Mandatory Webapp & Documentation Deck Stack

1. **Webapp (`frontend/webapp/`) & Shared Layer (`frontend/shared/`)**:
   - **Framework & Build**: **Vue 3** + **Vite** + **TypeScript** + **Stylus** (`.styl`).
   - **Allowed External JS Libraries**: Strictly limited to **`lodash`** (`lodash-es`), **`three.js`**, and **`axios`** (plus Vue 3 core; no Next.js or unapproved UI frameworks). Client-side routing uses a lightweight typed Vue composable.
   - **Stylus Naming Conventions**:
     - **Classes**: `ra-` prefix + BEM (`.ra-block__element--modifier`, boolean states `.is-*`, `.has-*`).
     - **IDs**: `#ra-<scope>-<name>` kebab-case reserved solely for unique landmarks/mount hooks/test selectors (never styled via `#id` in `.styl`).
     - **Elements**: `<ra-*>` kebab-case custom elements and `<Ra*>` PascalCase Vue SFCs.
   - **Reusability**: Shared Stylus tokens (`tokens.styl`), mixins (`mixins.styl`), and UI primitives live in `frontend/shared/` and are consumed by both `frontend/webapp/` and `frontend/docs-deck/`.

2. **6-Page Documentation Deck (`frontend/docs-deck/`) & AST/CFG Pipeline (`tools/docs_extractor/`)**:
   - Uses the exact same Vue 3 + Vite + TypeScript + Stylus + `lodash`/`three`/`axios` stack and one standardized page envelope loader.
   - **Compact Information Carrier Formats**:
     1. **Page Transition Token (`NavState`)**: Compact URL hash/query carrier (`#/<page>?p=...&m=...&mod=...&cls=...&fn=...`).
     2. **String-Interned Graph Bundles (`uml.bundle.json`, `modules.bundle.json`)**: Deduplicated symbol table + integer-indexed node/edge tuples.
     3. **Lazy CFG Flowchart Chunks (`cfg/<class_id>.json`)**: AST-derived per-function control-flow graphs loaded via `axios` on demand.
   - **Required 6 Page Documents**:
     1. **Main Page** (`#/main`) — Phases and high-level goals.
     2. **Phase Detail** (`#/phase`) — Expanded non-technical phase scope and outcomes.
     3. **Milestone Overview** (`#/milestones`) — All 21 milestones and their progression.
     4. **Milestone Detail** (`#/milestone`) — Specific milestone progression, planning, and next steps.
     5. **Interactive General UML View** (`#/uml`) — Full-application UML graph; opening a class and clicking any function renders its AST-derived implementation flowchart. **Keeping this synchronized with implementation is the single most important act of documentation in the entire process—even more than docstrings.**
     6. **Interactive Module View** (`#/module`) — Per-module inputs, outputs, and inter-class data flow.

---

## 📚 Mandatory Academic & Specialist DSP Research Gate (`docs/dsp_research/`)

**Every single DSP filter, conditioning stage, analyzer, or audio algorithm** (`MicInput`, `VirtualOutput`, `NoiseGate`, `EchoCancellation` & `Dereverb`, `HighPassFilter`, `Compressor`, `PeakLimiter`, `GraphicEQ`, `RtaAnalyzer`, `AiDenoise`, `DualMicAnc`, etc.) **MUST** be grounded in trustworthy peer-reviewed research and specialist audio-engineering documentation in [`docs/dsp_research/`](./docs/dsp_research/README.md) with verified DOIs/URLs before its plan can pass `Plan review` or enter `Implement`.

---

## 🔍 Mandatory Planning, Approval & Post-Implementation Sync

1. **`Plan` $\rightarrow$ `Plan review` Gate**: Update `docs/deck_data/` planning data (and review artifact) showing every class, enum, method signature, constant, and algorithm before writing implementation code. Never proceed to `Implement` without explicit user sign-off.
2. **Mandatory Post-Implementation Sync**: Immediately after implementation and tests pass, regenerate the AST/CFG Documentation Deck bundles (`py tools/docs_extractor/__init__.py`) and update `docs/deck_data/` (`phases.json`, `milestones.json`), `DSP_SPECIFICATION.md`, `ARCHITECTURE.md`, and `POC_DEVELOPMENT_PLAN.md`. Never mark a task `[x]` complete while the UML/flowchart deck or tests drift behind the code.

---

## 🧱 Library Set, Test Gates & Scope Rules

- **Layout** (details in `ARCHITECTURE.md` section 10): `dsp_core` (contracts) <- `dsp_math` <- `dsp_output_controls` <- `dsp_nodes`; `dsp_graph` and `dsp_cli` on top; host code (`src/api`, `src/audio`, `src/config`, `src/visualizer`, `main.py`) uses nodes only through `NodeRegistry` and capability interfaces. `tests/architecture/` fails the build on forbidden imports, node-to-node imports, directory/one-class violations, line-limit violations, naming violations, missing return types, or non-compliant control flow.
- **One home per formula**: dB/linear, RMS/peak, one-pole smoothing, FFT, windows, Butterworth design, scratch growth live only in `src/dsp_math`. Never inline `math.log10`, `np.fft`, `np.hanning` or `signal.butter` in nodes.
- **Golden vectors** (`tests/golden/`) are the refactor safety net: never re-record them to silence a failure; re-record only after an intentional, reviewed behaviour change.
- **CI & Pre-Commit SCA Gate**: Ruff (`ruff check .`), Pyrefly (`pyrefly check --enabled-ignores pyre .`), `pytest tests/architecture/ -q`, `pytest -q`, AST docs drift check, and frontend `check:standards` + `typecheck` + `build` must all pass with **0 errors and 0 warnings**.
- **Rust is documentation only.** No Rust code, Cargo files, FFI shims, or Rust CI may be added (`RUST_MIGRATION_GUIDE.md` section 6).

---

## 🧭 Core Audio & Engineering Principles

1. **Audio Real-Time Safety**: Lock-free, zero-allocation, non-blocking audio callbacks; Python 3.12 zero-cost `try...except` on hot paths must never allocate arrays or call blocking I/O inside `try:` or `finally:`.
2. **Modular DSP Node Architecture**: Every audio effect adheres strictly to `AudioNode` in `src/dsp_core/`, resolved dynamically via the DAG service.
3. **Visual-First Priority**: Preserve real-time RTA and telemetry responsiveness with minimal UI latency.
4. **Rust-Ready Code Structure**: Strict SOLID classes, explicit return types (`bool` / `ServiceResult`), and decoupled microservice boundaries map 1:1 to Rust structs, traits, and enums.

---

## 🚫 Common Pitfalls to Avoid

- **Writing Code Before Plan Approval**: Never jump to `Implement` without explicit plan approval.
- **Violating Directory/Class/Line Limits**: Never put 2 classes in 1 file, never omit `<class_snake_case>/`, and never let `.py`/`.ts`/`.vue` exceed 500 lines or `.styl` exceed 750 lines.
- **`return` Inside `finally:`**: Never write `return` inside a `finally:` block—it swallows exceptions and overrides branch returns.
- **Ignoring Fallible Return Values**: Never consume a function's return value without an `if` guard check.
- **Stale UML / Function Flowcharts**: Never finish an implementation without regenerating and verifying the Documentation Deck AST/CFG bundles.
- **Dynamic Allocations in Audio Loops**: Never allocate arrays (`np.zeros`, `np.append`) inside `m_process()` per buffer.
