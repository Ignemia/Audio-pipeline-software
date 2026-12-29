# Sourced by setup.sh and run.sh, so both compare the same record. Needs $ROOT.
# requirements_hash.ps1 is the same for Windows.

# The hash of the lock files that setup installs from, then their names: this shows whether
# --dev was used, and a change in a file that is not installed starts no setup.
# $1: the Python that computes it. $2: 1 with the test and lint tools.
setup_record() {
    names="requirements-pip.lock requirements.lock"
    [ "$2" -eq 1 ] && names="$names requirements-dev.lock"
    hash=$(for name in $names; do cat "$ROOT/$name" 2>/dev/null; done | "$1" -c \
        "import sys, hashlib; print(hashlib.sha256(sys.stdin.buffer.read()).hexdigest().upper())")
    echo "$hash $names"
}

# $1: the record file. Prints 1 when the last setup installed the test and lint tools too.
dev_recorded() {
    if grep -q 'requirements-dev\.' "$1" 2>/dev/null; then echo 1; else echo 0; fi
}
