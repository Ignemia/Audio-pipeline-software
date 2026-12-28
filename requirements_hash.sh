# Sourced by setup.sh and run.sh, so both compare the same hash. Needs $ROOT.
# $1: the Python that computes it.
requirements_hash() {
    cat "$ROOT/requirements.txt" "$ROOT/requirements-dev.txt" 2>/dev/null | "$1" -c \
        "import sys, hashlib; print(hashlib.sha256(sys.stdin.buffer.read()).hexdigest().upper())"
}
