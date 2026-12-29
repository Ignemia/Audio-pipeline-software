# Contributing to Simply Voice

Thank you for contributing to Simply Voice! Please follow these guidelines to ensure consistency, high performance, and code quality.

---

## 🛠️ Development Setup

### 1. Prerequisites
- **Python 3.12–3.14** (64-bit; CI requires Windows 3.12–3.14; 3.15 is informational because onnxruntime/Silero has no wheel yet, `KD-012`)
- **Node.js 22.18 or later** (setup and start build the web interface with it; the webapp tests run TypeScript directly with `node --test`)
- **Git**
- A working microphone and headphones (to prevent audio feedback loops during testing)
- A virtual audio cable driver (e.g. VB-Audio Virtual Cable) installed on your system

### 2. Environment Initialization
```bash
# Clone the repository
git clone https://github.com/Ignemia/Audio-pipeline-software.git
cd Audio-pipeline-software

# Python 3.12-3.14 .venv, runtime + dev dependencies, speech and AI Denoise models (verified)
.\setup.ps1 --dev            # Linux/macOS: ./setup.sh --dev
# --dev also switches on the commit gate .githooks/pre-commit (git config core.hooksPath .githooks).
# A git hook of your own is left in place; setup then prints that command.

# Activate the virtual environment for pytest / ruff / pyrefly
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# Windows (cmd.exe):
.venv\Scripts\activate.bat
# Linux/macOS:
source .venv/bin/activate

# Run the server in the background (main.py -w 8765 -hl --test-env); after git pull or a server change:
.\run.ps1 --test-env         # ./run.sh --test-env
.\run.ps1 restart            # same flags; re-runs setup when requirements changed
.\stop.ps1                   # ./stop.sh
```
Missing Python or Node.js (on Linux also PortAudio and, on Debian and Ubuntu, `python3-venv`): `.\setup.ps1 --install` (`sudo ./setup.sh --install`) gets them, `--manual` lists them.

Setup can be run again at any time. It rebuilds `.venv` when it is broken or uses an unsupported Python version. The full command list is in the README section *Install and run*.

**Package versions.** Setup, Docker and CI install only from the `requirements*.lock` files (`pip install --require-hashes`): exact versions with checksums for Windows, Linux and macOS. The `requirements*.txt` files say which packages and ranges are wanted. After a change there, renew the lock files and commit them too; `--upgrade` takes the newest versions the ranges allow:
```bash
python tools/lock_renewer/__init__.py [--upgrade]
```

The CI actions (`.github/workflows/tests.yml`) and the Docker images (the `syntax` line and the `ARG` lines at the top of the `Dockerfile`) have fixed versions too; `tests/test_tools/test_lock_files.py` checks it. Renew them by hand, about as often as the lock files:
1. Choose the newest release of the same major version (Python: the same 3.x; nginx: the stable line, whose second number is even) that is at least a week old, so a hijacked release is noticed before it gets here.
2. Action: `git ls-remote https://github.com/actions/checkout "refs/tags/v5*"` lists the commits. Take the one of the full version (`v5.1.0`; when there is also a line ending in `^{}`, that one) and write `actions/checkout@<commit> # v5.1.0` at every place that uses the action.
3. Image: `docker buildx imagetools inspect python:3.12.16-slim` shows the digest. Take the `Digest:` at the top, which covers all platforms, not one from the list below it, and write `python:3.12.16-slim@sha256:<digest>`.
4. Run that test and `docker build --target base .`.

### 3. Built pages (not in git)
`frontend/webapp/dist/`, the built docs deck (`docs/plans/index.html`, `assets/`, `deck_data/`) and the generated deck data (`docs/deck_data/cfg/`, `*.bundle.json`, `metadata.json`) are ignored by git: never commit a build. One tool makes them all:

```bash
python tools/frontend_builder/__init__.py          # both; "webapp" or "deck" builds only that one
```

It compares a fingerprint of the sources with the one in the last build (`build-stamp.json`, written by the tool) and does nothing when they agree. `npm --prefix frontend run build`, setup and every start call it. It builds beside the old build and swaps at the end, so a failed build changes nothing, and it runs `npm ci` only when `package-lock.json` changed. A `frontend/node_modules` that is a link to another folder is used as it is. While you work on a page, `npm --prefix frontend run dev` (or `dev:deck`) shows changes at once.

Only the documentation deck, without Python and Node.js on the host: `docker compose up docs-deck` builds the page and its data from the checkout and serves them on http://127.0.0.1:8770/ (`SIMPLY_VOICE_DECK_PORT` changes the port). It mounts no sources, so a change shows after the same command again, or let `docker compose watch docs-deck` rebuild after every saved file and reload the page. The stages are `docs-deck-page`, `docs-deck-data` and `docs-deck` in the `Dockerfile`; the web server's settings are in `docker/docs-deck.conf`.

Tracked beside them, and edited by hand or generated from the roadmap: `docs/plans/*.md`, `docs/plans/_legacy/`, `docs/deck_data/plans/`, `phases.json` and `milestones.json`.

---

## 🧪 Testing Guidelines

Before submitting any code, verify that all unit and integration tests pass:

```bash
# Run the test suite
pytest

# Run tests with coverage report
pytest --cov=src --cov-report=term-missing
```

```bash
pytest -m smoke          # fast per-module checks on the real vocal sample
pytest -m integration    # multi-module end-to-end checks
```

CI (`.github/workflows/tests.yml`) runs Ruff + Pyrefly, the docs-deck check (`tools/docs_extractor/__init__.py --verify`: the bundles can be generated, the roadmap and plan data are current) and the architecture tests in its `lint` job, and the full suite with coverage (smoke tests included) in its test jobs, on pushes to `dev`, `testing`, `main`, and `experimental`, and on pull requests targeting those branches (pushes to `feature/*` and `bugfixing/*` do not trigger CI until a PR is opened): Windows Python 3.12–3.14 must pass; Windows 3.15 and Ubuntu are informational. A push to `testing` (a merge) also starts the `validation` job: it runs `tests/validation`, with the speech gate and the real Silero model against recordings with known speech times. The other jobs leave that one file out (`test_gate_labeled_corpus.py`; it fails when the model is missing, about 15 s). The frontend gate runs in its own `frontend` job on Windows: it builds both pages with `tools/frontend_builder`, as setup does, and fails when a build changes a tracked file.

### Writing Tests
- Tests that need a graphics card are opt-in. Inworld's 60 s live test: run `.\run.ps1 install-inworld`, close games, then set `RA_LIVE_GPU=1` and run `pytest tests/validation/test_m16_inworld_live.py -s`. Model files come from setup, or from `py tools/model_fetcher/__init__.py --all` (`--check` only reports what is missing). On a Mac, `python tools/inworld_runtime/__init__.py install` gets Inworld.
- Put unit tests next to the library they cover: `tests/test_dsp_core/`, `tests/test_dsp_math/`, `tests/test_dsp_output_controls/`, `tests/test_dsp_inference/`, `tests/test_dsp_graph/`, `tests/test_dsp_cli/`, `tests/test_common/`, `tests/test_win32/`, `tests/test_diagnostics/`, `tests/test_api/`, `tests/test_app/`, `tests/test_audio/`, `tests/test_config/`, `tests/test_hardware/`, `tests/test_visualizer/` and `tests/test_tools/`; node tests go in `tests/test_dsp/`.
- Every new node also needs: golden-vector cases in `tests/golden/golden_vector_suite/golden_vector_suite.py` (record them with `python -m tests.golden.golden_recorder_cli --append` before refactoring existing behaviour), a smoke test in `tests/smoke/`, coverage in an integration test when it joins the default chain, and a row in `tests/support/batch_contract_constants/` (valid key, invalid key) with a side-effect-free `m_validate_parameter` so `tests/test_dsp/test_parameter_batch_atomicity_contract.py` passes (standing gate, Task 12-003).
- Do not re-record golden vectors to make a failing test pass; re-record only after an intentional, reviewed behaviour change.
- Use `SampleAudio` from `tests/support/sample_audio/` for the real recording instead of reading the WAV directly.
- Never let a test write into the real `assets/models/` or `recordings/`: give `ModelDownloadService` / `SpeechGateApiWiring` a `tmp_path` model path. The session fixture `Guard_Real_Model_Assets` in `tests/conftest.py` fails the run when a real file changes and puts back the models that were there; a new file is only named, so remove it yourself if a test made it. `Isolate_User_Folders` points `LOCALAPPDATA` and `XDG_CONFIG_HOME` to a temporary folder; on Linux and macOS the settings are in the home folder, so give the app a `config_dir` there.
- No test may open a real sound device: `Refuse_Real_Sound_Devices` in `tests/conftest.py` makes the import of `sounddevice` fail. Give an app or engine the mock factories from `tests/support/`.
- No test may read the parts of the computer it runs on: `Read_No_Real_Hardware` in `tests/conftest.py` answers for the processor, the memory, the graphics cards and the NPU. A test that wants parts scripts them. The one exception is opt-in and only reads: `RA_REAL_HARDWARE=1` with `pytest tests/validation/test_real_windows_facts.py`; the `validation` job sets it.
- A program that a test starts gets no console window (`Open_No_Console_Windows` in `tests/conftest.py`). Give every start and every wait a time limit, so that a fault fails one test and does not hang the run.
- A node that fails in a block hands its input back, which looks like clean audio. `Fail_On_Node_Faults` in `tests/conftest.py` therefore fails every test in which a node failed; mark a test that makes a node fail with `@pytest.mark.expects_node_faults`.
- The setup scripts are tested with stand-ins for `winget`, `docker` and every package manager (`tests/test_tools/test_setup_paths_windows.py`, `test_setup_paths_unix.py`); never let a test install a program. `setup.sh` tests run on Linux only, for example in WSL.
- Tests stay behind the programs in use on the computer: `Keep_Test_Priority` in `tests/conftest.py` keeps every test from raising its process. Start a copy of the app for a check below normal priority (`start /belownormal`, `nice`); it then keeps that instead of going to high.
- No test may need a build: a fresh clone has none.
- Respect the architecture tests in `tests/architecture/` (library import rules, one class per file, no node-to-node imports).
- Ensure tests verify edge cases:
  - Feeding completely silent input (`np.zeros`).
  - Feeding DC bias or full-scale impulse inputs.
  - Verifying proper latency and parameter continuity.

---

## 🎨 Code Style & Quality Standards

We use `ruff`, `pyrefly`, and our custom AST standards suite (`tests/architecture/`), plus `vite`, `vue-tsc`, and Stylus checks for the frontend:

```bash
# Run Python linting & type checking (0 errors / 0 warnings)
ruff check .
pyrefly check .

# Run architecture & coding standards guards
pytest tests/architecture/ -q

# Run frontend standards, typecheck, tests, and build
npm --prefix frontend run check:standards
npm --prefix frontend run typecheck
npm --prefix frontend test
python tools/frontend_builder/__init__.py

# After a change to the look: does something scroll, overlap or get cut off? (about 20 s; needs the build)
npm --prefix frontend run check:layout
```

`check:layout` opens the built webapp in the Edge or Chrome of this computer, without a window, with an empty profile and sample answers: no app and no sound device. It installs nothing and is skipped without a browser. A folder as argument (`-- <folder>`) gets a picture of every place with a problem.

### Conventions
- **One Class Per Directory & File**: Every class lives in `<subsystem>/<class_snake_case>/<class_snake_case>.py` (1 class, no more, no less) with `__init__.py` (re-export/docs, plus CLI entry for DSP modules) and optional supporting `utils.py`, `connector.py`, `api.py`, `dsp.py`, `constants.py`, or `enums.py` (related `Enum`s only).
- **Line Limits**: Python and JS/TS/Vue files must stay <= **500 lines** (soft target **250**); Stylus `.styl` files must stay <= **750 lines** (soft target **300**).
- **Extended Hungarian Notation**: `s_UpperCamelCase` (reusable `@staticmethod`/`@classmethod`), `c_UpperCamelCase` (internal `@staticmethod`/`@classmethod`), `m_snake_case` (public instance method/attribute), `__m_snake_case` (private instance method/attribute), `Capital_Snake_Case` (module-level utils with domain namespace).
- **Explicit Return Types & Safe `try...except...finally`**: Every non-`__init__` method/function declares an explicit non-`None` return type, starts with a docstring, wraps its body in `try...except...finally` (guard `if`s + early returns in `try:`, fail-state return or contextual `raise` in `except:`, cleanup only in `finally:`).
- **Human Legibility & Descriptive Naming**: Use descriptive names for all variables, parameters, and attributes (or explain standard math/DSP symbols inline at declaration). Avoid opaque 1–2 letter names (`a`, `b`, `k`, `rf`, `rs`), 1-letter class/import aliases (`as K`, `as C`), `fn`/`fn_*`/`*_fn` callback names (name callables by action, e.g. `run_refresh`, `retry_pass`), assigned lambdas, nested ternaries, undocumented magic list/tuple indices, and truncated docstrings.
- **Webapp & Docs Deck**: Vue 3 + Vite + TypeScript + Stylus (`.ra-*` BEM classes, `#ra-*` landmark-only IDs), strictly using `vue`, `lodash-es`, and `axios`.
- **Zero Allocations in Loops**: Avoid allocating memory or creating new NumPy arrays inside real-time audio loops.

---

## 🧱 DSP Library Layout (where code goes)

| You are adding | Put it in |
| :--- | :--- |
| A helper without audio (background thread, file, download, command, reading options and numbers) | `src/common/`; Windows calls go to `src/win32/`. In the web app: `workstation/apiValues.ts`, `polling.ts`, `modelsApi.ts` |
| A shared formula, filter, window, or conversion | `src/dsp_math/` (one class per file; never re-implement `log10`, FFT, window or filter design elsewhere: `tests/architecture/test_no_ad_hoc_math_guard.py` fails if you do) |
| A gain, ceiling, or level-staging step | `src/dsp_output_controls/` |
| A new node or filter | `src/dsp_nodes/<node>/`, then every step under *Add a node* below |
| A new contract or capability interface | `src/dsp_core/` |
| Graph or pipeline behaviour | `src/dsp_graph/` |
| HTTP, device, settings, telemetry code | host packages; they must depend on capability interfaces, never on concrete node classes |

### Add a node

A node is finished only when all of these are done:

1. **The node**: `src/dsp_nodes/<node>/`, one class per directory, with an `__init__.py` that re-exports and has the guarded CLI entry, so that it runs offline.
2. **Its name**: an id in `NodeIds` (`src/dsp_core/node_ids/`) and one `CatalogEntry` in `src/dsp_nodes/default_node_catalog/default_node_catalog.py` (metadata, node class and, for a node that lists its defaults, checks values together or has a choice that brings other values along, its `NodeParameterRules`).
3. **Its settings**: factory defaults in `DefaultSettingsFactory` (parameters, `DEFAULT_ACTIVE_NODE_IDS`, and `DEFAULT_EDGE_CHAIN` if it joins the default chain), its card place in `CanvasLayoutConstants`, and the range of every parameter in `SettingsValueDomainConstants`.
4. **The web app** (`frontend/webapp/src/`): `types/pipeline.ts`, `constants/pipelineDefaults.ts`, `constants/addNodeMenu.ts`, `workstation/nodeCardStats.ts`, and a panel in `components/panels/` that `components/RaNodeModal.vue` opens. Built-in presets go in `constants/nodePresets.ts`, and the rows the Compare tab shows in `constants/reviewSnapshot.ts`. Every setting in the panel needs a help mark with its text in `constants/clarifications/` (`tests/helpMarks.test.ts` fails otherwise).
5. **Its tests**: everything listed for a new node under *Writing Tests*, and the bypass contract below.

### Make a node's bypass click-free

A node whose output differs from its input should fade when it is switched off or on. Every implemented node does; only the placeholder nodes switch at once.

1. **Install the fade** in the constructor, after `super().__init__`:
   ```python
   self.m_install_bypass_transition(FaultCoverCrossfader(sample_rate))
   ```
2. **Override `m_prepare_resume() -> int`**. It runs once, on the DSP thread, before the first block after a bypass.
   - **Clear** everything that holds sound: filter state, delay lines, FIFOs, STFT overlap, level history.
   - **Keep** what the node has learned or decided: noise floors, adaptive filters, calibration, open / closed state.
   - **Return** the node's latency in samples, so that its delay lines are full before the fade starts. Return `0` if it has none.
   - Do not call `m_reset()`: it also closes the fault breaker and drops learned state. Do not allocate.
3. **Join the contract test**: add a row to `NODE_CASES` in `tests/support/bypass_test_constants/`, with a second row for a long lookahead if the node has one. `tests/test_dsp/test_bypass_click_contract.py` then checks clicks (≤ -50 dBFS) and silence for it.

Background: [`docs/plans/m10_002_click_free_bypass_plan.md`](./docs/plans/m10_002_click_free_bypass_plan.md).

---

## 🪵 Logging and debugging with probes

**Which logger where** (`ARCHITECTURE.md` section 6c):

| Code | Use |
| :--- | :--- |
| Host layer (`src/api`, `src/audio`, `src/config`, `src/app`, `src/hardware`, `main.py`) | `RuntimeLog.s_Debug / s_Info / s_Warning / s_Error / s_Critical(message, RuntimeEventCategory.X, **fields)`; pass `exc=` to errors. Never `print` or the stdlib `logging` module for diagnostics. |
| DSP libraries, control paths (parameter changes, reset, design maths, workers) | `DspLog.s_*` from `src.dsp_core` (silent unless the host installed a sink). |
| DSP libraries, audio path (`m_process`, `m_process_core`, the callbacks of the audio engine and everything they call) | **Only** `DspLog.s_RtEvent(DspEventCode.X, slot, first_value, second_value)` / `s_RtException(...)`. Blocking calls fail `tests/architecture/test_rt_logging_rule.py`. Add a code to `DspEventCode` and `DspEventCatalog` (append-only). |

Without `--dev` only DEBUG, ERROR and CRITICAL are written, so keep DEBUG for rare diagnostic events (it is always kept and carries a call stack). Never call `RuntimeLog` from an audio callback. `message` and `category` (and `component` for `DspLog`) are positional-only, so they may be used as `**fields` keys; only `exc` is a keyword parameter of the error/critical methods and cannot be a field name.

**Starting the app with probes** (an agent asks you to do this when debugging a live problem):

```powershell
python main.py -w 8765 -hl --test-env --dev                 # log every severity
python main.py -w 8765 -hl --test-env --dev --telemetry     # plus trace and audio captures
```

> ⚠️ `--telemetry` is **EXPERIMENTAL - SAFETY NOT GUARANTEED - USE AT YOUR OWN RISK**: it adds work to the audio path while a capture is armed, can use up to about 460 MB of RAM per capture (5 minutes with 8 taps) and writes recordings of your voice and room unencrypted to `debug_probes/`. Use it only on a development machine, never during a live broadcast or call. The directory is untracked (git and docker ignored); delete it when you are done.

Output (`--debug-dir` or `SIMPLY_VOICE_DEBUG_DIR` moves it):

```
debug_probes/logs/run-<utc>.log[.1-.4]   standard log layout with UTC offset (2026-12-10 16:52:29.116+0100), 10 MB x 5, written every 10 s and at exit;
                                        logs and traces of the newest 20 runs are kept, older ones go at the start
debug_probes/telemetry/run-<utc>.jsonl   --telemetry, 10 Hz JSON lines
debug_probes/samples/<id>/{raw,<node>}.wav + manifest.json   --telemetry, on request, float32 mono
```

**What a log contains** (with `--dev`): the boot facts (versions of Python, numpy, scipy, sounddevice, onnxruntime), `engine baseline`, `audio devices` and `output sink <name>` at start, every API action with its full body (without `--dev` a server error names only the keys of the body), device changes, output-sink underruns / overruns / state changes, ring overruns, DSP deadline misses (count, worst block, headroom), gate and speech-gate open/close edges (stamped with the time they happened), garbage-collector pauses of 2 ms or more, a process CPU above 90 % of one core, node exceptions with tracebacks and breaker trips. The 10 Hz trace adds per-node metrics, a `load` block (`cpu_pct`, `threads`, `gc_pauses`, `gc_max_pause_ms`) and the cumulative `deadline_miss_count`, `max_dsp_us`, `overrun_count` and `underrun_count`; a capture manifest adds the settings, engine configuration, 30 s of log before the request and a completion entry in the log.

**Agent workflow**: `POST /api/debug/mark {"note":"repro start"}`, reproduce the problem, `GET /api/debug/log/tail/200` (forces a sync; a `warning` in the answer says that it failed, and the entries are then old), and for audio `POST /api/debug/samples {"taps":["raw","gate","output"],"seconds":5,"label":"gate cuts onset"}` then `GET /api/debug/samples/<capture_id>` until `DONE`. Capture limits: 1-300 s (a 5-minute capture with 8 taps holds about 460 MB in RAM until written; use fewer taps for long windows), at most 8 taps, 500 MB kept (oldest deleted first), one at a time. A capture that cannot finish (deadline missed, app stopped, sample rate changed) ends `FAILED` with `incomplete: true` and keeps the audio collected so far. All `/api/debug/*` routes exist only with their flag, answer 403 to a foreign `Host`/`Origin`, and are loopback-oriented. Details: [`docs/plans/m04_003_debug_probes_plan.md`](./docs/plans/m04_003_debug_probes_plan.md), manual Test Case 24.

---

## ✍️ Git Identity, Attribution & Commit Signing

**GitHub links a commit to your account solely by matching its author email against the
verified emails on that account.** Signing is an unrelated axis: an unsigned commit whose
email is verified still attributes to you and counts toward the contribution graph, while a
signed commit whose email is not verified still shows up as an anonymous author. A typo in
`user.email` therefore silently breaks attribution for every commit made with it — GitHub
reports no error, it simply cannot find the account.

### Required identity

Set the identity to the account's name and one of its **verified** email addresses (list them
at **GitHub → Settings → Emails**). Do not paste a personal address or key material into a
tracked file — this repository is public, and both are routinely scraped.

```bash
git config --global user.name  "<GitHub login>"
git config --global user.email "<verified email on that account>"
```

Check it before your first commit of a session — an agent or a fresh clone inherits the
machine-wide value, which is where the wrong address originally came from:

```bash
git config user.email                               # must be a verified address
git log -3 --pretty=format:"%h | %an <%ae> | %G?"   # %G? : N=unsigned G=good signature
```

Two failure modes this project actually hit, both invisible at commit time: a mistyped variant
of the real address differing by a single dropped character, which matches no GitHub account at
all, and a former employer address that was never added to the account. GitHub's ID-scoped
noreply address (`<userID>+<login>@users.noreply.github.com`) is a usable fallback if the
primary address is ever unavailable, and it always maps to the owning account.

### Commit signing (SSH)

Signing is enabled with an existing `~/.ssh/id_ed25519` key — Git 2.34+ supports SSH-signed
commits without GPG:

```bash
git config --global gpg.format ssh
git config --global user.signingkey "$HOME/.ssh/id_ed25519.pub"
git config --global commit.gpgsign true
git config --global gpg.ssh.allowedSignersFile "$HOME/.ssh/allowed_signers"
```

Then register the public key at **GitHub → Settings → SSH and GPG keys → New SSH key** and
select **Key usage: Signing**. An *Authentication*-usage key will not produce a Verified badge.
Read the key from `~/.ssh/id_ed25519.pub` on the signing machine; never commit it here.

`allowed_signers` must contain one line per signing principal so `git verify-commit` can check
signatures locally. Build it from the local key instead of transcribing it, and keep the
`namespaces="git"` extension — without it git reports `No principal matched` and `git log`
shows `%G?` = `U` instead of `G`:

```bash
printf '%s %s namespaces="git"\n' "$(git config user.name)" \
    "$(cut -d' ' -f1,2 ~/.ssh/id_ed25519.pub)" > ~/.ssh/allowed_signers
```

Write that file from a POSIX shell or an editor rather than `cmd.exe echo`, which wraps the
line in literal double quotes and makes it unparseable. Confirm with:

```bash
git verify-commit -v HEAD   # expect: Good "git" signature for <login> with ED25519 key ...
```

Commits made before 2026-12-06 were never signed and were not retro-signed, so they show no
Verified badge; attribution for them is fixed by email alone. Everything committed from now on
is signed automatically.

### If you are working alongside a history rewrite

On 2026-12-06 the full history of `main` was rewritten identity-only (identical trees,
messages, authors' dates — new hashes for every commit, including already-correct ones,
because a commit hash covers its parents). This matters only for a clone made before that
day. Never `git pull` across that boundary. Re-align `main` deliberately, in this order:

```bash
git status                     # commit or stash every change first: the reset discards them
git switch main                # the reset moves the branch that is checked out
git log --oneline              # note local commits you still need, to cherry-pick them later
git fetch origin
git reset --hard origin/main   # discards the local commits of main
```

---

## 🔀 Git Workflow & Pull Requests

### Branching Model

```text
feature/<M|FP>-<id>-<short_description> ──(PR)──┐
                                                ├──▶ dev ──(daily)──▶ testing ──(PR)──▶ main
bugfixing/<KD|Issue>-<ID>_<short_description> ──┘

experimental  (standalone: unapproved experiments, not integrated into main)
```

| Branch | Role | Merge Policy |
| :--- | :--- | :--- |
| `main` | **Protected** — the only reliable source of truth; releases are cut from here. | Merged from `testing` via pull request. |
| `experimental` | Similar to `main`, but for experimental features not yet approved for release or application integration. | Separate experimental track. |
| `testing` | Staging — final stage before `main`. Early adopters may clone from here, but stability and quality are not guaranteed until merged into `main`. | Merged from `dev` on a daily basis. |
| `dev` | Active development branch — step before `testing`. | Receives feature and bugfix branches via pull requests; merged into `testing` daily. |
| `bugfixing/<KD\|Issue>-<ID>_<short_description>` | Bugfix development branches (e.g. `bugfixing/KD-061_aec-divergence-reset`, `bugfixing/Issue-42_hpf-bypass-click`). | Merged into `dev` via pull request. |
| `feature/<M\|FP>-<id>-<short_description>` | New feature development branches: `M` for milestone tasks, `FP` for Feature Proposals (must have an open GitHub issue; e.g. `feature/M-14-graphic-eq`, `feature/FP-12-spatial-output`). | Merged into `dev` via pull request. |

### Commit Messages & Signing (binding rules in `AGENTS.md`)
- One subject line only, `type(area): <id> - description`, ideally 72 characters or fewer. `<id>` is the milestone,
  known defect, issue or feature proposal (`M-GUI`, `M14`, `KD-061`, `Issue-42`, `FP-12`); when none applies, write
  `type(area): description`. The area is always given, and pull request titles use the same format; no body, no trailers, no co-author or AI attribution lines:
  - `feat(dsp_nodes): M14 - implement biquad graphic eq engine`
  - `fix(dsp_math): KD-061 - resolve race condition in SPSC ring buffer`
  - `docs(dsp): update DSP specification with soft knee equation`
- Every commit is SSH-signed (see above); never pass `--no-gpg-sign`.

### Pull Request Checklist
- [ ] Branch follows the naming convention (`feature/<M|FP>-<id>-<short_description>` or `bugfixing/<KD|Issue>-<ID>_<short_description>`) and targets `dev` (or `testing` -> `main` for release promotion).
- [ ] Feature Proposals (`FP-*`) link to an open GitHub issue.
- [ ] Branch is up to date with its target branch (`dev`).
- [ ] All tests pass cleanly.
- [ ] Ruff, Pyrefly, `pytest tests/architecture/`, `pytest -q` and the frontend gate pass with 0 errors / 0 warnings.
- [ ] `python tools/docs_extractor/__init__.py` was re-run when the roadmap changed, and `--verify` reports no drift. No built page or generated bundle is in the commit.
- [ ] Relevant documentation files (`DSP_SPECIFICATION.md`, `ARCHITECTURE.md`, `POC_DEVELOPMENT_PLAN.md`, `CHANGELOG.md`, etc.) have been updated.

## Licence of contributions

The Python version is AGPL-3.0-or-later. The planned separate Rust version will be closed source and sold (see
[LICENSING.md](./LICENSING.md)), and it may build on code from this repository. By submitting a contribution you
confirm that you may do so, you license it under AGPL-3.0-or-later, and you grant Ignemia a perpetual, worldwide,
royalty-free right to license it under other terms as well, including in the paid separate Rust version. You keep your copyright.

Please do not submit voice recordings or other training data; submissions are not open yet.
