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

## 🔍 Mandatory Planning & User Approval Gate (`Plan` $\rightarrow$ `Plan review`)

During the **`Plan`** phase of every phase, milestone, or deliverable subtask in `POC_DEVELOPMENT_PLAN.md`, **BEFORE writing any implementation code**, you MUST produce an **interactive, slide-based HTML specification webpage** in `docs/plans/` (registered in [`docs/plans/index.html`](./docs/plans/index.html)) using the shared presentation framework (`docs/plans/shared/deck.css`, `docs/plans/shared/deck.js`).

Every phase/milestone HTML plan presentation MUST be organized into discrete, stably-numbered slides (e.g., `P1-01`, `P1-02`, ...) so the user can review stepwise and raise feedback on a **slide-by-slide basis** instead of parsing long Markdown walls of text. Each plan presentation MUST include:

1. **UML Class Diagrams (Vector SVG)**:
   - Every class to be created or modified, its single responsibility (SRP), inheritance/interface implementations, composition/associations, typed attributes, and complete method signatures with explicit input parameter types and non-`None` return types.
2. **Data Structures, Enumerations, Constants & String Catalogs**:
   - Exact `Enum` class names, member names, and assigned values.
   - Every string literal, UI label, JSON key, route path, and error/log message encapsulated in its class/enum.
   - Every magic number and constant with its exact numerical value, unit (Hz, dB, ms, samples, pixels, colors, HTTP codes), and engineering rationale.
3. **Algorithm Flowcharts, State Machines & Sequence Diagrams (Vector SVG)**:
   - Visual control-flow, threading/message-passing sequences, and finite state machine transitions for non-trivial orchestration and DSP logic.
4. **Step-by-Step Pseudocode & Exact Mathematical Formulas**:
   - Line-numbered, syntax-highlighted pseudocode for every core algorithm, lifecycle method, security check, and DSP processing routine, paired with exact mathematical equations.
5. **Verification & Slide-Review Readiness**:
   - Planned unit, integration, smoke, black-box, and manual test coverage matrix.
   - Stable Slide IDs (`P<phase>-<nn>`) integrated with the built-in **Slide Review Notes** panel so the user can flag and export slide-level issues directly.

Additionally, the overarching 5-Phase / 20-Milestone development plan MUST be kept synchronized with the interactive roadmap presentation at [`docs/plans/overarching_plan.html`](./docs/plans/overarching_plan.html).

**STOP at `Plan review`**:
- Provide a direct link to the generated HTML plan presentation (and relevant Slide IDs) and wait for the user to step through and review the slides.
- The user has full authority to address issues per Slide ID—changing interfaces, splitting classes, separating methods, renaming identifiers, adjusting constants/formulas/pseudocode, or requesting clarification.
- **Never proceed to `Implement` until the user explicitly approves the plan.**

---

## 🧭 Core Audio & Engineering Principles

1. **Audio Real-Time Safety**:
   - The audio callback must remain lock-free, zero-allocation, and non-blocking.
   - Heavy computations (e.g. AI inference) must be decoupled from the primary audio stream or chunked predictably.
   - Never write to disk, make network calls, or log excessively within audio callback or DSP loops.
2. **Modular DSP Node Architecture**:
   - Every audio effect (Gate, Compressor, EQ, Denoise, Limiter, High-Pass, Custom Script) must adhere strictly to the `AudioNode` interface in `src/dsp/base.py`.
   - Never hardcode the pipeline order; the pipeline sequence is resolved dynamically via the DAG service.
3. **Visual-First Priority**:
   - The RTA spectrum analyzer integrated into the Graphic EQ is a primary UX deliverable. When adjusting EQ or visualizer logic, ensure visual responsiveness is preserved with minimal UI latency.
4. **Rust-Ready Code Structure**:
   - Strict SOLID classes, explicit return types (`bool` / `Result`), and decoupled microservice boundaries are designed to map 1:1 to Rust structs, traits, enums, and crates (`cpal`, `rtrb`, `egui`).

---

## 🛠️ Technology Stack & Dependencies

- **Runtime**: Python 3.10+ (64-bit)
- **Audio I/O**: `sounddevice` (PortAudio wrapper) / WASAPI backend
- **DSP & Array Processing**: `numpy`, `scipy`
- **User Interface & Control Plane**: Embedded Python HTTP API Server (`src/api/`) serving and synchronizing with the interactive Web Mockup GUI (`design/mockup/index.html`, `mockup.js`, `style.css`)
- **AI Denoising**: `deepfilternet` / `onnxruntime` / `scikit-learn`
- **Testing**: `pytest`, `numpy.testing`

---

## 📋 Task & Commit Checklist

When developing or modifying features:
1. **Interactive HTML Plan & Slide-Based User Sign-Off**: Generate/update the slide-based HTML implementation plan in `docs/plans/` (with SVG UML class diagrams, data structures, enums/constants, algorithm flow/sequence diagrams, formulas, and pseudocode) during `Plan`, update `docs/plans/index.html`, and obtain user sign-off during `Plan review`.
2. **Strict OOP & Return Types**: Verify everything is encapsulated in classes/enums and every method returns an explicit non-`None` output (`bool`, typed value, or result object).
3. **DSP Unit Tests**: Every newly created or modified class/service must have corresponding unit tests in `tests/` verifying:
   - Output buffer shape, dtype, and return status codes.
   - Mathematical stability (no `NaN` or `Inf` generated on edge-case inputs like absolute silence or maximum clipping).
   - Telemetry output accuracy.
4. **UI & HTTP API Isolation**: Ensure HTTP API handlers and telemetry streaming services do not trigger blocking locks on the real-time audio worker thread.
5. **Documentation & Plan Decks**: Update `DSP_SPECIFICATION.md`, `ARCHITECTURE.md`, and the corresponding `docs/plans/` HTML presentation whenever interfaces, formulas, constants, or phasing splits change.
6. **Session Resumability (`POC_DEVELOPMENT_PLAN.md`)**:
   - Work strictly step-by-step through the subtasks (`Plan` $\rightarrow$ `Plan review` $\rightarrow$ `Implement` $\rightarrow$ `Implementation code review` $\rightarrow$ `Write unit tests` $\rightarrow$ `Testing`) in `POC_DEVELOPMENT_PLAN.md`.
   - Immediately mark completed subtasks with `[x]` and update the **Current Session Pointer** at the top of `POC_DEVELOPMENT_PLAN.md` so work can pause and resume at any time without losing state.

---

## 🚫 Common Pitfalls to Avoid

- **Writing Code Before Plan Approval**: Never jump to `Implement` without showing the user every class interface, enum, string, constant, and formula first.
- **Procedural Functions or `-> None` Methods**: Never write standalone `def foo():` functions outside a class, and never write methods without a return value.
- **Inline Magic Numbers or Strings**: Never scatter raw numbers (`48000`, `-42.0`, `0.7071`) or strings (`"Noise Gate"`) inside method bodies—always reference the designated Constant or `Enum` class.
- **Blocking HTTP/Network Calls on the Audio Thread**: Never perform HTTP serialization or network I/O on the audio callback or DSP worker threads. Push data through the lock-free Telemetry Queue and serve strictly from the HTTP API service thread.
- **Dynamic Array Allocations in Audio Loops**: Do not call `np.zeros()` or `np.append()` inside `process()` per buffer. Pre-allocate state arrays during initialization or `reset()`.
