# Contributing to ResonantAudio

Thank you for contributing to ResonantAudio! Please follow these guidelines to ensure consistency, high performance, and code quality.

---

## 🛠️ Development Setup

### 1. Prerequisites
- **Python 3.12** (64-bit recommended; the POC and CI target 3.12)
- **Git**
- A working microphone and headphones (to prevent audio feedback loops during testing)
- A virtual audio cable driver (e.g. VB-Audio Virtual Cable) installed on your system

### 2. Environment Initialization
```bash
# Clone the repository
git clone https://github.com/your-org/resonant-audio.git
cd resonant-audio

# Create a virtual environment
python -m venv .venv

# Activate the virtual environment
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# Windows (cmd.exe):
.venv\Scripts\activate.bat
# Linux/macOS:
source .venv/bin/activate

# Install development and runtime dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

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

CI (`.github/workflows/tests.yml`) runs ruff, the smoke tests and the full suite on every push (Python 3.12).

### Writing Tests
- Put unit tests next to the library they cover: `tests/test_dsp_core/`, `tests/test_dsp_math/`, `tests/test_dsp_output_controls/`, `tests/test_dsp_graph/`, `tests/test_dsp_cli/`, and node tests in `tests/test_dsp/`.
- Every new node also needs: golden-vector cases in `tests/golden/golden_vectors.py` (record them before refactoring existing behaviour), a smoke test in `tests/smoke/`, and coverage in an integration test when it joins the default chain.
- Do not re-record golden vectors to make a failing test pass; re-record only after an intentional, reviewed behaviour change.
- Use `tests/support/sample_audio.py` for the real recording instead of reading the WAV directly.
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
pyrefly check --enabled-ignores pyre .

# Run architecture & coding standards guards
pytest tests/architecture/ -q

# Run frontend standards, typecheck, and build
npm --prefix frontend run check:standards
npm --prefix frontend run typecheck
npm --prefix frontend run build
```

### Conventions
- **One Class Per Directory & File**: Every class lives in `<subsystem>/<class_snake_case>/<class_snake_case>.py` (1 class, no more, no less) with `__init__.py` (re-export/docs, plus CLI entry for DSP modules) and optional supporting `utils.py`, `connector.py`, `api.py`, `dsp.py`, `constants.py`, or `enums.py` (related `Enum`s only).
- **Line Limits**: Python and JS/TS/Vue files must stay <= **500 lines** (soft target **250**); Stylus `.styl` files must stay <= **750 lines** (soft target **300**).
- **Extended Hungarian Notation**: `s_UpperCamelCase` (reusable `@staticmethod`), `c_UpperCamelCase` (internal `@staticmethod`/`@classmethod`), `m_snake_case` (public instance method/attribute), `__m_snake_case` (private instance method/attribute), `Capital_Snake_Case` (module-level utils with domain namespace).
- **Explicit Return Types & Safe `try...except...finally`**: Every non-`__init__` method/function declares an explicit non-`None` return type, starts with a docstring, wraps its body in `try...except...finally` (guard `if`s + early returns in `try:`, fail-state return or contextual `raise` in `except:`, cleanup only in `finally:`).
- **Webapp & Docs Deck**: Vue 3 + Vite + TypeScript + Stylus (`.ra-*` BEM classes, `#ra-*` landmark-only IDs), strictly using `vue`, `lodash-es`, `three`, and `axios`.
- **Zero Allocations in Loops**: Avoid allocating memory or creating new NumPy arrays inside real-time audio loops.

---

## 🧱 DSP Library Layout (where code goes)

| You are adding | Put it in |
| :--- | :--- |
| A shared formula, filter, window, or conversion | `src/dsp_math/` (one class per file; never re-implement `log10`, FFT, window or filter design elsewhere: `tests/test_dsp_math/test_math_library.py` fails if you do) |
| A gain, ceiling, or level-staging step | `src/dsp_output_controls/` |
| A new node or filter | `src/dsp_nodes/<node>/` plus one `CatalogEntry` in `default_node_catalog.py` and a `NodeIds` constant; add the `__init__.py` CLI entry so it runs offline |
| A new contract or capability interface | `src/dsp_core/` |
| Graph or pipeline behaviour | `src/dsp_graph/` |
| HTTP, device, settings, telemetry code | host packages; they must depend on capability interfaces, never on concrete node classes |

Rust is documentation only for now: do not add Rust code or FFI; see `RUST_MIGRATION_GUIDE.md` section 6.

---

## 🔀 Git Workflow & Pull Requests

1. **Branch Naming**:
   - `feature/<feature-name>` (e.g. `feature/http-telemetry-sse`)
   - `fix/<bug-description>` (e.g. `fix/gate-hysteresis-chatter`)
   - `dsp/<node-name>` (e.g. `dsp/compressor-soft-knee`)
2. **Commit Messages**:
   - Use clear, imperative commit messages:
     - `feat: implement biquad graphic eq engine`
     - `fix: resolve race condition in SPSC ring buffer`
     - `docs: update DSP specification with soft knee equation`
3. **Pull Request Checklist**:
   - [ ] Branch is rebased against `main`.
   - [ ] All tests pass cleanly.
   - [ ] Relevant documentation files (`DSP_SPECIFICATION.md`, `ARCHITECTURE.md`, etc.) have been updated.

