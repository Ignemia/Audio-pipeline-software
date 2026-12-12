#!/bin/sh
# One-shot ResonantAudio setup for Linux/macOS: Python, .venv, dependencies and the Silero VAD model.
#
# Safe to run again at any time (for example after every git pull). Steps:
#   1. Find Python 3.12-3.14 (python3.13, python3.14, python3.12, python3, python).
#   2. Create .venv, or rebuild it when it is broken or on an unsupported Python version.
#   3. Install requirements.txt (deepfilternet is skipped: unused and has no 3.12+ wheel, KD-012).
#   4. Download silero_vad.onnx into assets/models/ unless a verified copy is already there.
#   5. Check that onnxruntime opens the model, so the speech gate runs Silero instead of the
#      loudness heuristic.
#
# Usage: ./setup.sh [--dev] [--rebuild]
#   --dev      also install test/lint tools (requirements-dev.txt)
#   --rebuild  delete and recreate .venv

set -u

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
VENV_DIR="$ROOT/.venv"
STATE_DIR="$ROOT/.run"
SUPPORTED_MINORS="13 14 12"   # preference order; all are CI-gated

WANT_DEV=0
WANT_REBUILD=0
for arg in "$@"; do
    case "$arg" in
        --dev) WANT_DEV=1 ;;
        --rebuild) WANT_REBUILD=1 ;;
        *) echo "Unknown option: $arg" >&2; exit 2 ;;
    esac
done

step() { printf '\033[36m==> %s\033[0m\n' "$1"; }
ok() { printf '\033[32m    %s\033[0m\n' "$1"; }
warn() { printf '\033[33m    %s\033[0m\n' "$1"; }
fail() { printf '\n\033[31mSetup failed: %s\033[0m\n' "$1" >&2; exit 1; }

venv_python() {
    if [ -x "$VENV_DIR/bin/python" ]; then echo "$VENV_DIR/bin/python"
    elif [ -x "$VENV_DIR/Scripts/python.exe" ]; then echo "$VENV_DIR/Scripts/python.exe"
    else echo ""; fi
}

py_version() {
    "$1" -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>/dev/null || echo ""
}

is_supported() {
    case "$1" in
        3.12|3.13|3.14) return 0 ;;
        *) return 1 ;;
    esac
}

find_python() {
    for minor in $SUPPORTED_MINORS; do
        if command -v "python3.$minor" >/dev/null 2>&1; then
            command -v "python3.$minor"; return 0
        fi
    done
    for name in python3 python; do
        if command -v "$name" >/dev/null 2>&1 && is_supported "$(py_version "$name")"; then
            command -v "$name"; return 0
        fi
    done
    return 1
}

requirements_hash() {
    cat "$ROOT/requirements.txt" "$ROOT/requirements-dev.txt" 2>/dev/null | "$1" -c \
        "import sys, hashlib; print(hashlib.sha256(sys.stdin.buffer.read()).hexdigest().upper())"
}

cd "$ROOT" || fail "cannot enter $ROOT"
mkdir -p "$STATE_DIR"

# 1-2. Interpreter and virtual environment
step "Checking .venv"
VPY=$(venv_python)
VVER=""
[ -n "$VPY" ] && VVER=$(py_version "$VPY")
if [ -d "$VENV_DIR" ] && { [ "$WANT_REBUILD" -eq 1 ] || ! is_supported "$VVER"; }; then
    if [ -n "$VVER" ]; then warn ".venv uses Python $VVER (supported: 3.12-3.14); rebuilding it"
    else warn ".venv is broken or forced to rebuild; recreating it"; fi
    [ -x "$ROOT/run.sh" ] && "$ROOT/run.sh" stop >/dev/null 2>&1
    rm -rf "$VENV_DIR"
fi
if [ -z "$(venv_python)" ]; then
    PY=$(find_python) || fail "No Python 3.12-3.14 found. Install one, e.g. 'sudo apt install python3.12 python3.12-venv' (Debian/Ubuntu) or 'brew install python@3.13' (macOS), then run setup again."
    step "Creating .venv with $PY (Python $(py_version "$PY"))"
    "$PY" -m venv "$VENV_DIR" || fail "Creating .venv failed (on Debian/Ubuntu install the matching pythonX.Y-venv package)."
fi
VPY=$(venv_python)
[ -n "$VPY" ] || fail ".venv has no python executable"
ok ".venv ready (Python $(py_version "$VPY"))"

# 3. Dependencies
step "Installing dependencies"
"$VPY" -m pip install --disable-pip-version-check -q --upgrade pip || fail "upgrading pip failed"
grep -v -i '^[[:space:]]*deepfilternet' "$ROOT/requirements.txt" > "$STATE_DIR/requirements.setup.txt"
"$VPY" -m pip install --disable-pip-version-check -q -r "$STATE_DIR/requirements.setup.txt" \
    || fail "installing requirements.txt failed (see pip output above)"
if [ "$WANT_DEV" -eq 1 ]; then
    "$VPY" -m pip install --disable-pip-version-check -q -r "$ROOT/requirements-dev.txt" \
        || fail "installing requirements-dev.txt failed"
fi
if ! "$VPY" -c "import sounddevice" >/dev/null 2>&1; then
    warn "sounddevice cannot load PortAudio. Install it: 'sudo apt install libportaudio2' or 'brew install portaudio'."
fi
ok "Dependencies installed (deepfilternet skipped, KD-012)"

# 4. Silero model
step "Checking the Silero VAD model"
RESOLVE="import sys; sys.path.insert(0, '.'); from src.dsp_nodes.speech_gate.model_asset_locator import ModelAssetLocator as L; r = L().m_resolve(''); sys.exit(0 if r.m_is_ok() else 1)"
if ! "$VPY" -c "$RESOLVE" >/dev/null 2>&1; then
    warn "Model missing or wrong hash; downloading it"
    "$VPY" "$ROOT/tools/model_fetcher/__init__.py" || fail "downloading the Silero model failed (network or hash mismatch)"
fi

# 5. End-to-end check: onnxruntime must open the verified model
VERIFY="import sys; sys.path.insert(0, '.'); import onnxruntime as ort; from src.dsp_nodes.speech_gate.model_asset_locator import ModelAssetLocator as L; r = L().m_resolve(''); assert r.m_is_ok(), r.m_get_message(); ort.InferenceSession(r.m_get_data(), providers=['CPUExecutionProvider']); print('onnxruntime ' + ort.__version__ + ', model ' + r.m_get_data())"
VERIFY_OUT=$("$VPY" -c "$VERIFY" 2>&1) || fail "Silero check failed; the speech gate would fall back to the heuristic:
$VERIFY_OUT"
ok "Silero ready: $VERIFY_OUT"

requirements_hash "$VPY" > "$STATE_DIR/setup.hash"
printf '\n\033[32mSetup complete. Start the server with:  ./run.sh --test-env\033[0m\n'
exit 0
