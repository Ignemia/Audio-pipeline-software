# Contributing to ResonantAudio

Thank you for contributing to ResonantAudio! Please follow these guidelines to ensure consistency, high performance, and code quality.

---

## 🛠️ Development Setup

### 1. Prerequisites
- **Python 3.10 or higher** (64-bit recommended)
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

### Writing Tests
- All DSP node tests should be placed in `tests/test_dsp/`.
- Ensure tests verify edge cases:
  - Feeding completely silent input (`np.zeros`).
  - Feeding DC bias or full-scale impulse inputs.
  - Verifying proper latency and parameter continuity.

---

## 🎨 Code Style & Quality Standards

We use `ruff` and `black` for formatting and linting, and `mypy` for static type checking:

```bash
# Format code
black src/ tests/

# Check linting rules
ruff check src/ tests/

# Run static type checking
mypy src/
```

### Conventions
- **Strict SOLID OOP & Microservices**:
  - **Everything is a Class**: No standalone module-level functions are allowed. Every service, node, validator, formula, string catalog, and constant container must be a class or `Enum`.
  - **Single Responsibility**: Each class must have one well-defined responsibility. Split classes whenever responsibilities diverge.
- **Every Method Must Return an Output**:
  - No `-> None` return annotations (except `__init__`). Every method must return an explicit typed value (at minimum `-> bool` indicating success/failure, or a structured result object).
- **Zero Magic Numbers or Raw Strings**:
  - All numbers, thresholds, frequencies, UI strings, and identifiers must be declared in dedicated `Enum` or Constant classes.
- **Plan Review Gate**:
  - Before implementing any subtask in `POC_DEVELOPMENT_PLAN.md`, present all proposed class interfaces, enums, strings, magic numbers, and formulas during the `Plan` step and wait for explicit approval in `Plan review`.
- **Explicit Types**: Always include type hints for function arguments and return values.
- **Docstrings**: Provide clear Google-style or standard Sphinx docstrings for all classes and public methods.
- **Zero Allocations in Loops**: Avoid allocating memory or creating new NumPy arrays inside real-time audio loops.

---

## 🔀 Git Workflow & Pull Requests

1. **Branch Naming**:
   - `feature/<feature-name>` (e.g. `feature/dearpygui-rta-plot`)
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

