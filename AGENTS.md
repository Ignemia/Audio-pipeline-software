# AI Agent Guidelines & Operating Manual

Welcome, Agent. You are assisting in the design, development, and maintenance of **Simply Voice**, a real-time vocal audio processing pipeline engineered as a Python Proof of Concept (POC).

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
   - `s_UpperCamelCase`: `@staticmethod` or `@classmethod` public and reusable across classes.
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
8. **Human Legibility & Descriptive Naming**:
   - **Descriptive Variables & Parameters**: Every variable, attribute, and parameter must use a descriptive, human-readable name (or include a brief inline comment next to its declaration when a standard mathematical/DSP symbol is used). Do not use opaque 1–2 letter names (`a`, `b`, `k`, `r`, `w`, `rf`, `rs`, `om_*`) for state, flags, counters, or buffers, and do not alias classes or imports to 1-letter names (`as K`, `as C`, `d = ClassName`).
   - **No AI-Shorthand / Unreadable Syntax**: Never name callbacks or callables `fn`, `fn_*`, or `*_fn` — name them by their action (e.g. `run_refresh`, `retry_pass`, `scan_devices`). Avoid assigned lambdas, nested ternaries, undocumented magic tuple/list indices (use named constants or attributes), and overly dense one-liners.
   - **Complete Docstrings**: Every module, class, function, and method (including nested helpers) must have a complete, non-truncated docstring. Opening any file at random must be immediately understandable to a human reader.

---

## 🌐 Mandatory Webapp & Documentation Deck Stack

1. **Webapp (`frontend/webapp/`) & Shared Layer (`frontend/shared/`)**:
   - **Framework & Build**: **Vue 3** + **Vite** + **TypeScript** + **Stylus** (`.styl`).
   - **Allowed External JS Libraries**: Strictly limited to **`lodash`** (`lodash-es`) and **`axios`** (plus Vue 3 core; no Next.js or unapproved UI frameworks). Client-side routing uses a lightweight typed Vue composable.
   - **Stylus Naming Conventions**:
     - **Classes**: `ra-` prefix + BEM (`.ra-block__element--modifier`, boolean states `.is-*`, `.has-*`). A part never hides behind a single hyphen: `.ra-card__title`, not `.ra-card-title`; the standards check reads the style files and templates for both. The webapp keeps one style file per block or group of blocks.
     - **IDs**: `#ra-<scope>-<name>` kebab-case reserved solely for unique landmarks/mount hooks/test selectors (never styled via `#id` in `.styl`).
     - **Elements**: `<ra-*>` kebab-case custom elements and `<Ra*>` PascalCase Vue SFCs.
   - **Reusability**: `frontend/shared/` holds what is really shared. `frontend/webapp/` and `frontend/docs-deck/` both use its Stylus mixins (`mixins.styl`), `clampNumber` and the test page that mounts components (`tests/mountComponent.ts`). Its tokens (`tokens.styl`), base styles, `RaPillBadge` and HTTP client serve the docs deck only; the webapp has its own tokens and request code. Code goes there once both need it, and what nothing imports is deleted.

2. **6-Page Documentation Deck (`frontend/docs-deck/`) & AST/CFG Pipeline (`tools/docs_extractor/`)**:
   - Uses the exact same Vue 3 + Vite + TypeScript + Stylus + `lodash-es`/`axios` stack and one standardized page envelope loader.
   - **Compact Information Carrier Formats**:
     1. **Page Transition Token (`NavState`)**: Compact URL hash/query carrier (`#/<page>?p=...&m=...&mod=...&cls=...&fn=...`).
     2. **String-Interned Graph Bundles (`uml.bundle.json`, `modules.bundle.json`)**: Deduplicated symbol table + integer-indexed node/edge tuples.
     3. **Lazy CFG Flowchart Chunks (`cfg/<class_id>.json`)**: AST-derived per-function control-flow graphs loaded via `axios` on demand.
   - **Required 6 Page Documents**:
     1. **Main Page** (`#/main`) — Phases and high-level goals.
     2. **Phase Detail** (`#/phase`) — Expanded non-technical phase scope and outcomes.
     3. **Milestone Overview** (`#/milestones`) — All milestones and their progression.
     4. **Milestone Detail** (`#/milestone`) — Specific milestone progression, planning, and next steps.
     5. **Interactive General UML View** (`#/uml`) — Full-application UML graph; opening a class and clicking any function renders its AST-derived implementation flowchart. **Keeping this synchronized with implementation is the single most important act of documentation in the entire process—even more than docstrings.**
     6. **Interactive Module View** (`#/module`) — Per-module inputs, outputs, and inter-class data flow.

---

## 📚 Mandatory Academic & Specialist DSP Research Gate (`docs/dsp_research/`)

**Every single DSP filter, conditioning stage, analyzer, or audio algorithm** (`MicInput`, `VirtualOutput`, `NoiseGate`, `EchoCancellation` & `Dereverb`, `HighPassFilter`, `Compressor`, `PeakLimiter`, `GraphicEQ`, `RtaAnalyzer`, `AiDenoise`, `DualMicAnc`, etc.) **MUST** be grounded in trustworthy peer-reviewed research and specialist audio-engineering documentation in [`docs/dsp_research/`](./docs/dsp_research/README.md) with verified DOIs/URLs before its plan can pass `Plan review` or enter `Implement`.

**Only research that can be downloaded (constant rule).** A research paper or other source is used only when it can be downloaded. Before it is cited, download a copy, check that it is the cited work and store it for later reference. Where its licence does not allow sharing, the copy stays outside git (`agent_memory/artifacts/papers/`, listed in its `catalog.md`). A source that cannot be downloaded is not used.

---

## 🔍 Mandatory Planning, Approval & Post-Implementation Sync

1. **`Plan` $\rightarrow$ `Plan review` Gate**: Update `docs/deck_data/` planning data (and review artifact) showing every class, enum, method signature, constant, and algorithm before writing implementation code. Never proceed to `Implement` without explicit user sign-off. Plan data lives in `docs/deck_data/plans/<milestone_id>.json`, with a further task plan of a milestone in `<milestone_id>_t<task>.json` (schema 1, listed in `plans/index.json`, validated by `PlanDataValidator` in `docs_extractor --verify`) and renders in the docs deck Plan tab (`#/milestone?m=<id>&tab=plan`).
2. **Mandatory Post-Implementation Sync**: Immediately after implementation and tests pass, update `DSP_SPECIFICATION.md`, `ARCHITECTURE.md`, and `POC_DEVELOPMENT_PLAN.md`, then run `py tools/docs_extractor/__init__.py`. It updates `docs/deck_data/phases.json` and `milestones.json` (tracked: commit them) and the AST/CFG Documentation Deck bundles (not in git, like the built deck; setup and run build them). Never mark a task `[x]` complete while the UML/flowchart deck or tests drift behind the code.
3. **Deferred Manual Testing**: When the maintainer defers or skips a manual hardware test, mark the task finished (tick `Manual testing` with a pointer to `BACKLOG.md`) and add an entry to [`BACKLOG.md`](./BACKLOG.md) tagged `Manual testing pending`. `README.md` never lists pending manual checks. Bugs found later arrive as GitHub issues; the maintainer then tags the entry `Manual testing failed`.

---

## 🧱 Library Set, Test Gates & Scope Rules

- **Layout** (details in `ARCHITECTURE.md` section 10): `dsp_core` (contracts) <- `dsp_math` <- `dsp_output_controls` <- `dsp_nodes`; `dsp_inference` (models; no `dsp_math`, because the Inworld process has no SciPy) sits below `dsp_nodes`; `dsp_graph` and `dsp_cli` on top; `common` (threads, files, downloads) and `win32` (Windows calls) build on `dsp_core` only and are open to `dsp_inference`, `dsp_nodes`, host code and tools; host code (`src/api`, `src/app`, `src/audio`, `src/config`, `src/diagnostics`, `src/hardware`, `src/visualizer`, `main.py`) imports no node classes and uses nodes through `NodeRegistry` and capability interfaces; API, app, settings and hardware code still import constants, keys, presets and enums from node packages until the split into layers (`KD-079`). `tests/architecture/` fails the build on forbidden imports (node classes in host code among them), node-to-node imports, directory/one-class violations, line-limit violations, naming violations, missing return types, or non-compliant control flow.
- **One home per formula**: dB/linear, RMS/peak, one-pole smoothing, FFT, windows, Butterworth design, scratch growth live only in `src/dsp_math`. Never inline `math.log10`, `np.fft`, `np.hanning` or `signal.butter` in nodes.
- **Golden vectors** (`tests/golden/`) are the refactor safety net: never re-record them to silence a failure; re-record only after an intentional, reviewed behaviour change.
- **CI & Pre-Commit SCA Gate**: Ruff (`ruff check .`), Pyrefly (`pyrefly check --enabled-ignores pyre .`), `pytest tests/architecture/ -q`, `pytest -q`, AST docs drift check (`py tools/docs_extractor/__init__.py --verify`), and frontend `check:standards` + `typecheck` + `test` + `build` must all pass with **0 errors and 0 warnings**.
- **Branching model** (details in `CONTRIBUTING.md`):
  - `main` (protected, source of truth, merged from `testing`), `experimental` (unapproved experiments), `testing` (staging, merged from `dev` daily), `dev` (active development).
  - Create work branches from `dev`: `bugfixing/<KD|Issue>-<ID>_<short_description>` and `feature/<M|FP>-<id>-<short_description>` (`FP` = Feature Proposal, requires an open GitHub issue). Merge into `dev` via pull request.
- **Commit messages & signing**:
  - Standard commit format with a **subject line only**: one line, `type(area): <id> - description`, ideally 72 characters or fewer. `<id>` is the milestone, known defect, issue or feature proposal the commit belongs to (`M-GUI`, `M14`, `KD-061`, `Issue-42`, `FP-12`); when none applies, leave out the id and its dash: `type(area): description`. The area is always given, and the description is an imperative summary. Pull request titles use the same format. No body, no bullet lists, no footers or trailers.
  - **No co-author taglines in the commit message** (never add `Co-Authored-By`, `Generated with`, or any AI/agent attribution lines).
  - **All commits must be signed!** Every commit must be signed with the user's SSH signing key (`commit.gpgsign=true`, `gpg.format=ssh`); never pass `--no-gpg-sign`, and verify signatures after any amend, rebase, or history rewrite.
  - Commit only when the user asks.
- **No Rust in this repository.** No Rust code, Cargo files, FFI shims, or Rust CI may be added: the Rust rewrite is a separate project.
- **Restart the running server after every server change** (user rule, 2026-12-08): the webapp is served by `main.py`, so a browser reload picks up a rebuilt `frontend/webapp/dist` but **never** new Python code. The build is not in git: `run.ps1` / `run.sh` build it at every start when its sources changed. After any change to server-side code (`src/`, `main.py`, settings defaults) or to the webapp, the agent itself stops the running `main.py` process(es) and starts it again **with the same command-line flags** (e.g. `main.py -w 8765 -hl --test-env`), waits until the HTTP port answers, and tells the user to reload the page. Prefer `.\run.ps1 restart` (or `./run.sh restart`): it keeps the saved flags, re-runs setup when requirements changed or a model is missing, builds the webapp when its sources changed, and waits for `/api/health`. Do not ask first and do not leave a stale server running; a stale backend shows up as missing telemetry or ignored parameters.

---

## 🧭 Core Audio & Engineering Principles

1. **Audio Real-Time Safety**: Lock-free, zero-allocation, non-blocking audio callbacks; Python 3.12 zero-cost `try...except` on hot paths must never allocate arrays or call blocking I/O inside `try:` or `finally:`.
2. **Modular DSP Node Architecture**: Every audio effect adheres strictly to `AudioNode` in `src/dsp_core/`, resolved dynamically via the DAG service.
3. **Visual-First Priority**: Preserve real-time RTA and telemetry responsiveness with minimal UI latency.
4. **Clear Code Structure**: Strict SOLID classes, explicit return types (`bool` / `ServiceResult`), and decoupled microservice boundaries.
5. **Logging & Live Debugging**: Host code logs through `RuntimeLog`, DSP libraries through `DspLog` (control paths) or `DspLog.s_RtEvent` / `s_RtException` (audio path only; enforced by `RtLogCallScanner`); never `print`/`logging` for diagnostics and never log from audio callbacks. To debug a live issue, ask the user to start the app with `--dev` (and `--telemetry` only on a development machine: **EXPERIMENTAL - SAFETY NOT GUARANTEED - USE AT YOUR OWN RISK**), then read `debug_probes/logs/*.log` and use `/api/debug/*` (mark, log tail, samples); see `CONTRIBUTING.md`. `debug_probes/` is untracked: never commit it.

---

## 🧠 Mandatory Artifacts & Outsourced Memory (`agent_memory/`)

`agent_memory/` is the **provider-neutral continuity store** shared by every agent and AI provider (Claude, Gemini/Antigravity, Qwen, others). Agent-harness-private memory (e.g. Antigravity knowledge, Claude auto-memory) is invisible to other agents, so **anything worth remembering must be written here**. The directory is **untracked**: it is listed in `.gitignore` and must never be committed or pushed. Because it is local-only, never store secrets, API keys or credentials in it.

### 1. Reading Protocol (Start of Every Session)

**Context budget rule: never flood the context before work starts.** The store may grow to weeks of memories and gigabytes of artifacts. Load the minimum, search for the rest on demand.

1. Read `agent_memory/memories/current_state.md` (hard cap 100 lines) and skim `agent_memory/memories/INDEX.md` (one short line per entry).
2. **Search, do not bulk-read.** Select entries from the index by topic/tag/date (grep or the future vector search, see 8) and open only the few `active` entries that touch the current task. Follow `supersedes`/`superseded_by` links only as needed to reach the current truth.
3. Never load `conversations/`, `artifacts/dossiers/`, `artifacts/papers/` or index archives wholesale. Open a specific file only when the index/catalog points to it and the task needs it. Never read PDFs/papers in full when a dossier or `sources.md` answers the question.
4. If `agent_memory/` is missing, recreate the skeleton below (empty `INDEX.md`, `current_state.md`) and tell the user.
5. **The user's latest statement wins.** If a memory conflicts with the user's current message, follow the user and record the change (see Writing Protocol).

### 2. Directory Layout

```
agent_memory/
  memories/                 # MOST IMPORTANT: what the user said, claimed, corrected, changed their mind on
    INDEX.md                # PURE INDEX, nothing else (see 2a): one line per entry
    index_archive/          # rolled-over index lines of old months: <YYYY-MM>.md (searched on demand only)
    current_state.md        # rolling handoff: goal, done, in-progress, next step, open questions, blockers
    entries/                # one file per memory: <YYYYMMDD>-<NNN>-<slug>.md
  conversations/            # conversation flow logs, one file per session: <YYYYMMDD>-<provider>-<slug>.md
  artifacts/
    dossiers/               # research dossiers: <topic_slug>/dossier.md (+ sources.md)
    papers/                 # downloaded full-text PDFs / HTML: <topic_slug>/<firstauthor><year>-<slug>.pdf
    catalog.md              # index of every dossier and paper with DOI/URL, access date, status
```

### 2a. `INDEX.md` Is Only An Index

`INDEX.md` exists solely to make memory search fast and cheap. It is a lookup table, never a store of content.

- **Exactly one line per entry**, fixed format: `id | date | type | status | topic | tags | file`, with a one-line gist of at most ~120 characters in `topic`. No bodies, quotes, rationale, headings, prose or notes. Detail lives only in the entry file.
- **Line cap ~200 characters.** Keep `tags` to a few lowercase keywords (e.g. `noise-gate,latency,gui`) so grep finds entries without opening them.
- Status changes (`superseded`, `disputed`) are edited in place on the one line; lines are never removed.
- **Rollover:** when `INDEX.md` exceeds ~500 lines, move lines of entries older than the current and previous month to `index_archive/<YYYY-MM>.md` (same format, same one-line rule). Archived lines remain searchable; `active` entries that are still relevant stay in `INDEX.md`.
- **Size caps to protect context and disk:** entry file ≤ 40 lines; `current_state.md` ≤ 100 lines; conversation log ≤ 300 lines. Large raw material (transcripts, logs, audio, big PDFs) belongs in `artifacts/` and is referenced, never inlined into entries.
- Every entry has exactly one index line, and every index line points to an existing file (verify during end-of-session sync).

### 3. Memory Entry Format (`memories/entries/`)

Each entry is one Markdown file with this front matter followed by a short body:

```
id: <YYYYMMDD>-<NNN>
date: <ISO date>
provider: <claude | gemini | qwen | other>
type: <statement | claim | decision | correction | reversal | preference | constraint | question>
status: <active | superseded | disputed>
topic: <short slug>
supersedes: <id or none>
superseded_by: <id or none>
confidence: <explicit | inferred>
```
Body: (a) the user's wording, **quoted verbatim where it matters**; (b) a one-line interpretation; (c) why it matters / what it affects; (d) pointer to the conversation log line or file, if any.

**Types:**
- `statement` / `claim`: facts or beliefs the user asserted. Record them as the user's claims, not as verified truth. If checked later, add a verification note and sources.
- `decision` / `preference` / `constraint`: choices, tastes and hard limits the user set.
- `correction`: the user corrected an agent or their own earlier input. Mark the corrected entry `superseded`.
- `reversal`: the user changed their mind. **Never delete or rewrite the old entry.** Create a new entry, set `supersedes`, flip the old one to `superseded` and set its `superseded_by`. History is the point.
- `question`: open items the user must answer; keep them listed in `current_state.md`.

### 4. Writing Protocol (Mandatory Triggers)

Memory is updated **ad hoc and continuously, not at end of session**. There are three cadences:

**A. On message receipt (first action, before any other work).** As soon as a user message arrives, and before tool calls or implementation, write an entry (and its one index line) for each of the following it contains:
- a requirement, preference, constraint, approval or rejection;
- a claim about the domain, hardware, environment or project history;
- a correction of an agent's output or assumption;
- a change or withdrawal of an earlier decision (`reversal`);
- explicit sign-off at a `Plan review` gate (record what exactly was approved).

**B. While progressing.** Do not wait for a natural stopping point. Append to the session conversation log and refresh `current_state.md` at each of these checkpoints:
- after a meaningful batch of tool calls or a discovery that changes the plan;
- when reasoning reaches a decision, assumption or inference that later work depends on (record as `confidence: inferred`);
- immediately **before** asking the user a question (record it as a `question` entry) and immediately **after** the answer arrives;
- after each implementation step (class/file/layer completed) and after running tests, linters or gates, with the result;
- on errors, blockers or dead ends worth not repeating;
- when switching task, agent or provider.

**C. Session close, before context compaction, and at hand-off.** Finalize the conversation log, refresh `current_state.md`, and verify `INDEX.md` consistency (see 2a).

Keep every write small and atomic so frequent updates stay cheap; progress notes go in the log and `current_state.md`, never as bloated entries or index lines. User statements always get their own entry, immediately.

Rules:
- **Distinguish what is user-sourced from what is agent-inferred** via `confidence`. Never invent user statements or paraphrase approval that was not given.
- Record the *user's intent*, not agent chatter. Keep entries atomic (one idea per entry) and short.
- Never delete entries. Only supersede.
- Keep `INDEX.md` consistent with `entries/` (every entry has exactly one line).
- Do not duplicate content from tracked docs: if a decision becomes a project rule, put the rule in `AGENTS.md`/`ARCHITECTURE.md` (with the user's approval) and leave a memory entry pointing to it.

### 5. Conversation Flow Logs (`conversations/`)

One file per session with: provider and model, start/end time, user goal, ordered list of **user requests and agent outcomes** (not full transcripts), decisions made, files changed, commands/gates run with results, and unresolved items. Link to the memory entry ids created. Keep each log under 300 lines; split by topic if longer.

### 6. Research Dossiers & Source Documents (`artifacts/`)

- **Dossier** (`artifacts/dossiers/<topic>/dossier.md`): question/scope, method, key findings, formulas and parameter ranges that matter for the code, recommendation, limitations, and open questions. Every claim cites an entry in `sources.md`. Dossiers feed `docs/dsp_research/` (the tracked, plan-gating research); promote the vetted summary there with verified DOIs/URLs when a DSP stage is planned.
- **`sources.md`**: per source: full citation, DOI/URL, access date, license/open-access status, local file path (if downloaded), and a one-line relevance note.
- **Downloads** (`artifacts/papers/`): when full text is legitimately accessible (arXiv, Europe PMC, open-access publishers, standards bodies' free documents, manufacturer datasheets/manuals), download the PDF or HTML and record it in `catalog.md`. Use the available literature/paper tools or skills where present. Prefer the DOI-resolved or arXiv canonical version; note version (e.g. arXiv v2).
- **Access limits**: never bypass paywalls, logins, CAPTCHAs or anti-bot gates. If a document is not accessible, record the citation and URL, mark `status: not-downloaded` with the reason, and move on.
- **Verification**: confirm that a downloaded file is the cited work (title/authors match) before cataloging; flag fabricated or unverifiable references instead of citing them.
- Do not commit documents to git. Respect copyright: the store is for local research use only.

### 7. Hand-off Between Agents & Providers

When switching agent or provider (or when context is about to be compacted): update `current_state.md` with goal, what is done, what is in progress, exact next step, files touched, gate status, open questions for the user, and the ids of the most relevant memory entries. A fresh agent must be able to continue from `agent_memory/` plus the tracked docs alone.

### 8. Future: Vector Database for Memory Search (Planned, Not Yet Adopted)

As the store grows, grep over `INDEX.md` will stop being enough, and a local vector database is expected to be added for semantic recall. Design constraints, so the store stays ready:

- **Markdown stays the source of truth.** Entries, logs and dossiers remain provider-neutral files. The vector store is a **derived, rebuildable index** (e.g. `agent_memory/vector/`, untracked); deleting it loses nothing.
- Embed per entry/section chunk with metadata mirroring the index fields (`id`, `date`, `type`, `status`, `topic`, `tags`, `provider`) so queries can filter on `status: active` and return only top-k small hits, preserving the context budget.
- It must be **provider-neutral**: local embedded store plus a CLI or MCP interface usable by every agent. No dependency on any single vendor's hosted memory. `INDEX.md` grep remains the fallback.
- Superseded entries are indexed but ranked below the active entry that supersedes them.
- Adopting it is a new dependency and subsystem: it needs a `Plan` → `Plan review` approval from the user first (library choice, embedding model, update hook, rebuild command). Until then, keep entries atomic, tagged and short; that is what makes migration cheap.

### 9. Relationship to the Rest of This Manual

- Memory never overrides this file's rules, but a **recorded user decision made after** a rule's adoption must be raised with the user before the rule is changed.
- The `Plan` → `Plan review` gate still applies; record the sign-off as a `decision` entry.
- Creating or editing files under `agent_memory/` is exempt from the Python class/line-limit rules and from the docs-deck sync.

---

## 🚫 Common Pitfalls to Avoid

- **Skipping Outsourced Memory**: Never start work without reading `agent_memory/memories/`, and never end work without logging user statements, corrections and reversals.
- **Committing `agent_memory/`**: It is untracked by design; never `git add` it or remove it from `.gitignore`.
- **Multi-line Commit Messages & Co-Author Taglines**: Generated commit messages are a single subject line only; never add a body, trailers, or any `Co-Authored-By` / attribution tagline.
- **Unsigned Commits**: All commits must be signed with the user's SSH key; never pass `--no-gpg-sign` and always preserve/re-apply signatures on amends or history rewrites.
- **Overwriting History**: Never delete or edit a past memory; supersede it with a new entry.

- **Writing Code Before Plan Approval**: Never jump to `Implement` without explicit plan approval.
- **Violating Directory/Class/Line Limits**: Never put 2 classes in 1 file, never omit `<class_snake_case>/`, and never let `.py`/`.ts`/`.vue` exceed 500 lines or `.styl` exceed 750 lines.
- **`return` Inside `finally:`**: Never write `return` inside a `finally:` block—it swallows exceptions and overrides branch returns.
- **Ignoring Fallible Return Values**: Never consume a function's return value without an `if` guard check.
- **Stale UML / Function Flowcharts**: Never finish an implementation without regenerating the Documentation Deck AST/CFG bundles (`py tools/docs_extractor/__init__.py`) and verifying them (`--verify`).
- **Dynamic Allocations in Audio Loops**: Never allocate arrays (`np.zeros`, `np.append`) inside `m_process()` per buffer.
