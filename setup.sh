#!/bin/sh
# One-shot Simply Voice setup for Linux/macOS: Python, .venv, dependencies and the models.
#
# Safe to run again at any time (for example after every git pull). Steps:
#   1. Find Python 3.12-3.14 (python3.13, python3.14, python3.12, python3, python).
#   2. Create .venv, or rebuild it when it is broken or on an unsupported Python version.
#      A .venv that is a link to another folder is never deleted or rebuilt.
#   3. Install requirements.txt.
#   4. Download the speech model (Silero VAD) and the AI Denoise models (DPDFNet, FastEnhancer),
#      about 31 MB, into assets/models/; verified copies are kept.
#   5. Check that onnxruntime opens the speech model, so the speech gate runs Silero instead of the
#      loudness heuristic.
#
# The optional Inworld extra is not installed; see the last lines of this script's output.
#
# Usage: ./setup.sh [--dev] [--rebuild]
#   --dev      also install test/lint tools (requirements-dev.txt) and switch the commit hook on;
#              later runs without --dev keep the tools up to date
#   --rebuild  delete and recreate .venv

set -u

case "$(uname -s 2>/dev/null)" in
    MINGW*|MSYS*|CYGWIN*) echo "This script is for Linux and macOS: on Windows use setup.ps1." >&2; exit 1 ;;
esac

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
VENV_DIR="$ROOT/.venv"
STATE_DIR="$ROOT/.run"
SETUP_HASH_FILE="$STATE_DIR/setup.hash"
HOOKS_DIR=".githooks"         # the tracked commit gate
SUPPORTED_MINORS="13 14 12"   # preference order; all are CI-gated
OLDEST_MINOR=99
NEWEST_MINOR=0
for minor in $SUPPORTED_MINORS; do
    [ "$minor" -lt "$OLDEST_MINOR" ] && OLDEST_MINOR=$minor
    [ "$minor" -gt "$NEWEST_MINOR" ] && NEWEST_MINOR=$minor
done
SUPPORTED_RANGE="3.$OLDEST_MINOR-3.$NEWEST_MINOR"

WANT_DEV=0
WANT_REBUILD=0
for arg in "$@"; do
    case "$arg" in
        --dev) WANT_DEV=1 ;;
        --rebuild) WANT_REBUILD=1 ;;
        *) echo "Unknown option: $arg. Valid: --dev, --rebuild" >&2; exit 2 ;;
    esac
done

step() { printf '\033[36m==> %s\033[0m\n' "$1"; }
ok() { printf '\033[32m    %s\033[0m\n' "$1"; }
warn() { printf '\033[33m    %s\033[0m\n' "$1"; }
fail() { printf '\n\033[31mSetup failed: %s\033[0m\n' "$1" >&2; exit 1; }

venv_python() {
    if [ -x "$VENV_DIR/bin/python" ]; then echo "$VENV_DIR/bin/python"; else echo ""; fi
}

py_version() {
    "$1" -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>/dev/null || echo ""
}

is_supported() {
    for minor in $SUPPORTED_MINORS; do
        [ "$1" = "3.$minor" ] && return 0
    done
    return 1
}

find_python() {
    for minor in $SUPPORTED_MINORS; do
        # Started once: a pyenv placeholder is on PATH but runs nothing.
        if is_supported "$(py_version "python3.$minor")"; then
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

enable_commit_hook() {
    # --dev switches the tracked commit gate on. A hook or hooks folder of your own stays.
    command -v git >/dev/null 2>&1 && [ -e "$ROOT/.git" ] || return 0
    current=$(git -C "$ROOT" config --get core.hooksPath)
    [ "$current" = "$HOOKS_DIR" ] && return 0
    own_hook="$(git -C "$ROOT" rev-parse --git-path hooks)/pre-commit"
    if [ -n "$current" ] || [ -f "$own_hook" ]; then
        warn "Your own git hook stays. To use the repository's gate: git config core.hooksPath $HOOKS_DIR"
        return 0
    fi
    git -C "$ROOT" config core.hooksPath "$HOOKS_DIR" || fail "switching the commit hook on failed"
    ok "Commit hook on (core.hooksPath $HOOKS_DIR)"
}

# shellcheck source=requirements_hash.sh
. "$ROOT/requirements_hash.sh"

cd "$ROOT" || fail "cannot enter $ROOT"
mkdir -p "$STATE_DIR"

# 1-2. Interpreter and virtual environment
step "Checking .venv"
VPY=$(venv_python)
VVER=""
[ -n "$VPY" ] && VVER=$(py_version "$VPY")
# An interrupted or incomplete "-m venv" leaves a Python that runs but has no pip.
VENV_USABLE=0
is_supported "$VVER" && "$VPY" -m pip --version >/dev/null 2>&1 && VENV_USABLE=1
if [ -L "$VENV_DIR" ]; then
    # Deleting or rebuilding through a link would change a folder another checkout may be using.
    VENV_TARGET=$(readlink "$VENV_DIR" 2>/dev/null || echo "another folder")
    if [ "$WANT_REBUILD" -eq 1 ] || [ "$VENV_USABLE" -eq 0 ]; then
        fail ".venv is a link to $VENV_TARGET, so setup will not delete or rebuild it. To give this folder its own .venv, remove only the link (rm \"$VENV_DIR\") and run setup again."
    fi
    warn ".venv is a link to $VENV_TARGET; packages are installed there, for every folder that uses it"
fi
if [ -d "$VENV_DIR" ] && { [ "$WANT_REBUILD" -eq 1 ] || [ "$VENV_USABLE" -eq 0 ]; }; then
    if [ "$WANT_REBUILD" -eq 1 ]; then warn "Rebuilding .venv as asked (--rebuild)"
    elif [ -n "$VVER" ] && ! is_supported "$VVER"; then warn ".venv uses Python $VVER (supported: $SUPPORTED_RANGE); rebuilding it"
    else warn ".venv is broken; recreating it"; fi
    [ -x "$ROOT/run.sh" ] && "$ROOT/run.sh" stop >/dev/null 2>&1
    rm -rf "$VENV_DIR"
fi
if [ -z "$(venv_python)" ]; then
    PY=$(find_python) || fail "No Python $SUPPORTED_RANGE found. Install one, e.g. 'sudo apt install python3.12 python3.12-venv' (Debian/Ubuntu) or 'brew install python@3.13' (macOS), then run setup again."
    step "Creating .venv with $PY (Python $(py_version "$PY"))"
    if ! "$PY" -m venv "$VENV_DIR"; then
        rm -rf "$VENV_DIR"   # a half-made one would be kept next time
        fail "Creating .venv failed (on Debian/Ubuntu install the matching pythonX.Y-venv package)."
    fi
fi
VPY=$(venv_python)
[ -n "$VPY" ] || fail ".venv has no python executable"
ok ".venv ready (Python $(py_version "$VPY"))"

# 3. Dependencies
step "Installing dependencies"
"$VPY" -m pip install --disable-pip-version-check -q --upgrade pip || fail "upgrading pip failed"
"$VPY" -m pip install --disable-pip-version-check -q -r "$ROOT/requirements.txt" \
    || fail "installing requirements.txt failed (see pip output above)"
# The tools of an earlier --dev stay up to date, also when run.sh starts this script.
WITH_DEV=$WANT_DEV
[ "$WANT_REBUILD" -eq 0 ] && [ "$(dev_recorded "$SETUP_HASH_FILE")" -eq 1 ] && WITH_DEV=1
if [ "$WITH_DEV" -eq 1 ]; then
    "$VPY" -m pip install --disable-pip-version-check -q -r "$ROOT/requirements-dev.txt" \
        || fail "installing requirements-dev.txt failed"
fi
[ "$WANT_DEV" -eq 1 ] && enable_commit_hook
if ! "$VPY" -c "import sounddevice" >/dev/null 2>&1; then
    warn "sounddevice cannot load PortAudio. Install it: 'sudo apt install libportaudio2' or 'brew install portaudio'."
fi
ok "Dependencies installed"

# 4. Speech and AI denoise models. Exit 3: only denoise models could not be downloaded.
step "Checking the speech and AI Denoise models"
"$VPY" "$ROOT/tools/model_fetcher/__init__.py" --all
case $? in
    0) ok "Models ready" ;;
    3) warn "Some AI Denoise models could not be downloaded. Run setup again, or download them in the app." ;;
    *) fail "downloading the Silero model failed (network or hash mismatch)" ;;
esac

# 5. End-to-end check: onnxruntime must open the verified model
VERIFY_OUT=$("$VPY" "$ROOT/tools/model_fetcher/__init__.py" --verify 2>&1) || fail "Silero check failed; the speech gate would fall back to the heuristic:
$VERIFY_OUT"
ok "Silero ready: $VERIFY_OUT"

[ -f "$ROOT/frontend/webapp/dist/index.html" ] \
    || warn "The built web interface is missing; restore it with: git checkout -- frontend/webapp/dist"

setup_record "$VPY" "$WITH_DEV" > "$SETUP_HASH_FILE"
printf '\n\033[32mSetup complete. Start the server with:  ./run.sh --test-env\033[0m\n'
echo "Optional extra that setup does not install (NVIDIA or Apple chips only, several GB, its own licence):"
echo "  $VPY tools/inworld_runtime/__init__.py install   Inworld noise remover"
exit 0
