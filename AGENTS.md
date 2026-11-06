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

During the **`Plan`** phase of every deliverable subtask in `POC_DEVELOPMENT_PLAN.md`, **BEFORE writing any implementation code**, you MUST present the complete technical specification to the user for inspection:

1. **Full Class Interfaces**:
   - Every class to be created or modified, its single responsibility, base classes, attributes, and every method signature with full parameter types and explicit return types.
2. **Every Enumeration (`Enum`)**:
   - Exact enum class names, member names, and their assigned values.
3. **Every String & Identifier**:
   - Exact UI labels, log/error strings, dictionary keys, and node identifiers encapsulated in their respective classes/enums.
4. **Every Magic Number & Constant**:
   - Exact numerical values, units (Hz, dB, ms, samples, pixels, colors), and why each value was chosen.
5. **Every Formula & Algorithm**:
   - Exact mathematical equations and step-by-step logic used inside methods.

**STOP at `Plan review`**:
- Wait for the user to review the proposed design.
- The user has full authority to change interfaces, split classes, separate methods, rename identifiers, adjust constants/formulas, or ask for clarification.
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
1. **Plan & User Sign-Off**: Present all classes, interfaces, enums, strings, magic numbers, and formulas during `Plan` and obtain user sign-off during `Plan review`.
2. **Strict OOP & Return Types**: Verify everything is encapsulated in classes/enums and every method returns an explicit non-`None` output (`bool`, typed value, or result object).
3. **DSP Unit Tests**: Every newly created or modified class/service must have corresponding unit tests in `tests/` verifying:
   - Output buffer shape, dtype, and return status codes.
   - Mathematical stability (no `NaN` or `Inf` generated on edge-case inputs like absolute silence or maximum clipping).
   - Telemetry output accuracy.
4. **UI & HTTP API Isolation**: Ensure HTTP API handlers and telemetry streaming services do not trigger blocking locks on the real-time audio worker thread.
5. **Documentation**: Update `DSP_SPECIFICATION.md` and `ARCHITECTURE.md` whenever interfaces, formulas, or constants change.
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
