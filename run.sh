#!/bin/sh
# Start, stop and restart the Simply Voice server in the background (Linux/macOS).
#
# Usage: ./run.sh [start|stop|restart|status|logs] [options] [-- extra main.py args]
#
# Commands
#   start     (default) start the server in the background and wait until it answers
#   stop      stop the server, also one started by hand from this folder (SIGINT for a clean
#             shutdown, then SIGTERM/SIGKILL)
#   restart   stop, re-run setup if requirements changed or a model is missing, start again
#             with the same flags as last time (or with the flags given now). Use after git pull.
#             Every start builds the web interface first when its sources changed, and refreshes
#             the documentation deck in the background once the app is up.
#   status    show whether it runs, its flags, URL and which speech-gate backend is active
#   logs      show the last 60 log lines; --follow keeps streaming
#
# Options
#   --test-env      the usual test setup: main.py -w 8765 -hl --test-env
#   --port N        HTTP port (default 8765)
#   --dev, --telemetry, --no-persist, --config-dir DIR, --debug-dir DIR are passed to main.py
#   --setup         restart/start: always run setup.sh first
#   --follow        logs: keep streaming
#
# Without --test-env the server runs with all nodes: main.py -w 8765 -hl
# State and the console log live in the git-ignored .run/ folder.
#
# Example:  git pull && ./run.sh restart

set -u

case "$(uname -s 2>/dev/null)" in
    MINGW*|MSYS*|CYGWIN*) echo "This script is for Linux and macOS: on Windows use run.ps1 / stop.ps1." >&2; exit 1 ;;
esac

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
REAL_ROOT=$(cd -- "$ROOT" && pwd -P)
MAIN_PY="$ROOT/main.py"
STATE_DIR="$ROOT/.run"
PID_FILE="$STATE_DIR/server.pid"
ARGS_FILE="$STATE_DIR/server.args"
LOG_FILE="$STATE_DIR/server.log"
SETUP_HASH_FILE="$STATE_DIR/setup.hash"
BUILDER="$ROOT/tools/frontend_builder/__init__.py"
DECK_LOG_FILE="$STATE_DIR/deck-build.log"
BUILD_ENDED_WITH_OLD_ONE=3   # exit code of the builder: the earlier build stays in use
LOWEST_PRIORITY=19
DEFAULT_PORT=8765
MAX_PORT=65535
START_TIMEOUT_S=45
STOP_TIMEOUT_S=10   # per signal
HTTP_TIMEOUT_S=3
POLL_INTERVAL_S=0.5
POLLS_PER_S=2       # 1 / POLL_INTERVAL_S: sh has no fraction arithmetic
LOG_TAIL_LINES=60
FAILED_START_LOG_LINES=30

info() { printf '\033[36m%s\033[0m\n' "$1"; }
bad() { printf '\033[31m%s\033[0m\n' "$1" >&2; }
die() { bad "run.sh: $1"; exit 1; }

venv_python() {
    if [ -x "$ROOT/.venv/bin/python" ]; then echo "$ROOT/.venv/bin/python"; else echo ""; fi
}

# ---------- argument parsing ----------
COMMAND=start
case "${1:-}" in
    start|stop|restart|status|logs) COMMAND=$1; shift ;;
    install-inworld|remove-inworld)
        die "'$1' is not a run.sh command. Use: .venv/bin/python tools/inworld_runtime/__init__.py ${1%-inworld}" ;;
    install-npu|remove-npu) die "'$1' works on Windows only: run.ps1 $1" ;;
    ""|-*) ;;
    *) die "unknown command '$1'. Commands: start, stop, restart, status, logs" ;;
esac
PORT=""
TEST_ENV=0
FORCE_SETUP=0
FOLLOW=0
FLAGS_GIVEN=0
# What is left in "$@" after this loop are the extra main.py arguments, each still one word.
words_left=$#
while [ "$words_left" -gt 0 ]; do
    word=$1; shift; words_left=$((words_left - 1))
    case "$word" in
        --test-env) TEST_ENV=1; FLAGS_GIVEN=1 ;;
        --port)
            PORT=${1:-}; FLAGS_GIVEN=1
            wrong_port="--port needs a number from 1 to $MAX_PORT, not '$PORT'"
            case "$PORT" in ""|*[!0-9]*|??????*) die "$wrong_port" ;; esac
            [ "$PORT" -ge 1 ] && [ "$PORT" -le "$MAX_PORT" ] || die "$wrong_port"
            shift; words_left=$((words_left - 1)) ;;
        --setup) FORCE_SETUP=1 ;;
        --follow) FOLLOW=1 ;;
        --) ;;
        *) set -- "$@" "$word"; FLAGS_GIVEN=1 ;;
    esac
done

# ---------- helpers ----------
server_pids() {
    # Every process running this folder's main.py: the recorded one and all that can be found.
    {
        cat "$PID_FILE" 2>/dev/null
        command -v pgrep >/dev/null 2>&1 && pgrep -f -- 'main\.py' 2>/dev/null
    } | sort -u | while read -r candidate; do
        runs_this_server "$candidate" && echo "$candidate"
    done
}

runs_this_server() {
    # $1: a process id. True for a Python whose script is this folder's main.py. A recorded number
    # can belong to any other program after a restart of the computer, and an editor names the file.
    if [ -e "/proc/$1/cmdline" ]; then words=$(tr '\0' ' ' < "/proc/$1/cmdline" 2>/dev/null)
    else words=$(ps -ww -o args= -p "$1" 2>/dev/null); fi
    for script in "$MAIN_PY" "$REAL_ROOT/main.py" ./main.py main.py; do
        case "$words " in *" $script "*) ;; *) continue ;; esac
        # Only options may stand between Python and its script.
        printf '%s' "${words%%" $script"*}" |
            grep -Eq '(^|/)[Pp]ython[0-9.]*( -[XW] [^ ]+| -[^ ]+)*$' || return 1
        case "$script" in /*) return 0 ;; esac
        [ "$(working_folder "$1")" = "$REAL_ROOT" ]   # "python main.py" typed in some folder
        return
    done
    return 1
}

working_folder() {
    if [ -e "/proc/$1/cwd" ]; then readlink "/proc/$1/cwd" 2>/dev/null
    else lsof -a -p "$1" -d cwd -Fn 2>/dev/null | sed -n 's/^n//p'; fi
}

http_get() {
    if command -v curl >/dev/null 2>&1; then curl -fsS --max-time "$HTTP_TIMEOUT_S" "$1" 2>/dev/null
    elif command -v wget >/dev/null 2>&1; then wget -q -T "$HTTP_TIMEOUT_S" -O - "$1" 2>/dev/null
    else "$(venv_python)" -c "import sys, urllib.request; sys.stdout.write(urllib.request.urlopen(sys.argv[1], timeout=float(sys.argv[2])).read().decode())" "$1" "$HTTP_TIMEOUT_S" 2>/dev/null
    fi
}

base_url() { echo "http://127.0.0.1:$1"; }

healthy() { http_get "$(base_url "$1")/api/health" >/dev/null; }

speech_gate_backend() {
    # $1: the answer of GET /api/health. Prints its first speech gate.
    vpy=$(venv_python)
    [ -n "$vpy" ] || { echo "unknown (.venv is missing)"; return; }
    printf '%s' "$1" | "$vpy" -c '
import json, sys
try:
    nodes = json.load(sys.stdin)["data"]["vad"]["nodes"]
except (ValueError, KeyError, TypeError):
    sys.exit(print("unknown (health answer not readable)"))
gate = nodes[0] if nodes else {}
if not gate.get("backend"):
    sys.exit(print("unknown (speech gate not in the chain?)"))
print("%s (model_loaded: %s)" % (gate["backend"], "true" if gate.get("model_loaded") else "false"))
'
}

# shellcheck source=requirements_hash.sh
. "$ROOT/requirements_hash.sh"

setup_needed() {
    vpy=$(venv_python)
    [ "$FORCE_SETUP" -eq 1 ] && return 0
    [ -z "$vpy" ] && return 0
    [ -f "$SETUP_HASH_FILE" ] || return 0
    [ "$(cat "$SETUP_HASH_FILE")" = "$(setup_record "$vpy" "$(dev_recorded "$SETUP_HASH_FILE")")" ] || return 0
    "$vpy" "$ROOT/tools/model_fetcher/__init__.py" --check >/dev/null 2>&1 || return 0
    return 1
}

update_web_interface() {
    # Builds the page only when its sources changed; a failed build leaves the earlier one in use.
    "$(venv_python)" "$BUILDER" webapp
    case $? in
        0|"$BUILD_ENDED_WITH_OLD_ONE") return 0 ;;
        *) die "there is no web interface to show. Run: ./setup.sh --install" ;;
    esac
}

refresh_deck() {
    # In the background and at the lowest priority: the app is up and must not notice it.
    nohup nice -n "$LOWEST_PRIORITY" "$(venv_python)" "$BUILDER" deck > "$DECK_LOG_FILE" 2>&1 < /dev/null &
}

stop_server() {
    pids=$(server_pids)
    if [ -z "$pids" ]; then info "Server is not running."; rm -f "$PID_FILE"; return 0; fi
    for sig in INT TERM KILL; do
        # shellcheck disable=SC2086
        kill -s "$sig" $pids 2>/dev/null
        waited=0
        while [ -n "$(server_pids)" ] && [ "$waited" -lt $((STOP_TIMEOUT_S * POLLS_PER_S)) ]; do sleep "$POLL_INTERVAL_S"; waited=$((waited + 1)); done
        [ -z "$(server_pids)" ] && break
    done
    pids=$(server_pids)
    [ -z "$pids" ] || die "the server still runs after SIGKILL (pid $(echo $pids)). It may hang in a driver call; restart the computer to end it."
    rm -f "$PID_FILE"
    info "Server stopped."
}

show_status() {
    pids=$(server_pids)
    if [ -z "$pids" ]; then echo "Status : stopped"; return; fi
    port=${PORT:-$DEFAULT_PORT}
    # Without a recorded process the file holds the flags of an earlier start.
    recorded=0; [ -f "$PID_FILE" ] && [ -f "$ARGS_FILE" ] && recorded=1
    [ "$recorded" -eq 1 ] && port=$(sed -n 's/^port=//p' "$ARGS_FILE")
    echo "Status : running (pid $(echo $pids | tr '\n' ' '))"
    if [ "$recorded" -eq 1 ]; then
        test_flag=$(sed -n 's/^test_env=1$/ --test-env/p' "$ARGS_FILE")
        more=$(sed -n 's/^arg=/ /p' "$ARGS_FILE" | tr -d '\n')
        echo "Flags  : main.py -w $port -hl$test_flag$more"
    else echo "Flags  : unknown (started outside run.sh)"; fi
    if health=$(http_get "$(base_url "$port")/api/health"); then
        healthy_text=True; gate_text=$(speech_gate_backend "$health")
    else
        healthy_text=False; gate_text="unknown (health not reachable)"
    fi
    echo "URL    : $(base_url "$port")  (healthy: $healthy_text)"
    echo "VAD    : $gate_text"
    echo "Logs   : ./run.sh logs   ($LOG_FILE)"
}

start_server() {
    # $1: port, $2: 1 for --test-env, the rest: extra main.py arguments.
    port=$1; use_test=$2; shift 2
    if [ -n "$(server_pids)" ]; then info "Server is already running. Use: ./run.sh restart"; show_status; return 0; fi
    if setup_needed; then
        info "Running setup.sh (dependencies or models changed / missing)..."
        "$ROOT/setup.sh" || die "setup.sh failed; the server was not started."
    fi
    if [ -z "$(venv_python)" ]; then
        info "Setup ended without an installation in this folder, so there is nothing to start here."
        return 0
    fi
    healthy "$port" && die "Port $port already answers; another server is running there. Stop it or use --port."
    update_web_interface

    mkdir -p "$STATE_DIR"
    {
        printf 'port=%s\ntest_env=%s\n' "$port" "$use_test"
        for word in "$@"; do printf 'arg=%s\n' "$word"; done
    } > "$ARGS_FILE"
    [ "$use_test" = 1 ] && set -- --test-env "$@"
    set -- -w "$port" -hl "$@"
    [ -f "$LOG_FILE" ] && mv -f "$LOG_FILE" "$LOG_FILE.1"
    cd "$ROOT" || die "cannot enter $ROOT"
    PYTHONUNBUFFERED=1 nohup "$(venv_python)" "$MAIN_PY" "$@" > "$LOG_FILE" 2>&1 &
    pid=$!
    echo "$pid" > "$PID_FILE"

    info "Starting: python main.py $*"
    waited=0
    while [ "$waited" -lt $((START_TIMEOUT_S * POLLS_PER_S)) ]; do
        if healthy "$port"; then printf '\033[32mServer is up: %s\033[0m\n' "$(base_url "$port")"; show_status; refresh_deck; return 0; fi
        kill -0 "$pid" 2>/dev/null || break
        sleep "$POLL_INTERVAL_S"; waited=$((waited + 1))
    done
    bad "Server did not come up within $START_TIMEOUT_S s. Last log lines:"
    tail -n "$FAILED_START_LOG_LINES" "$LOG_FILE" >&2
    stop_server
    die "Start failed."
}

# ---------- dispatch ----------
case "$COMMAND" in
    start)
        start_server "${PORT:-$DEFAULT_PORT}" "$TEST_ENV" "$@" ;;
    stop)
        stop_server ;;
    restart)
        port=${PORT:-$DEFAULT_PORT}; use_test=$TEST_ENV
        if [ "$FLAGS_GIVEN" -eq 0 ] && [ -f "$ARGS_FILE" ]; then
            port=$(sed -n 's/^port=//p' "$ARGS_FILE")
            use_test=$(sed -n 's/^test_env=//p' "$ARGS_FILE")
            while IFS= read -r line; do
                case "$line" in
                    arg=*) set -- "$@" "${line#arg=}" ;;
                    # Written before each argument had its own line: words split at spaces.
                    extra=*) set -f; for word in ${line#extra=}; do set -- "$@" "$word"; done; set +f ;;
                esac
            done < "$ARGS_FILE"
        fi
        stop_server
        start_server "$port" "$use_test" "$@" ;;
    status)
        show_status ;;
    logs)
        [ -f "$LOG_FILE" ] || die "there is no log yet: $LOG_FILE"
        if [ "$FOLLOW" -eq 1 ]; then exec tail -n "$LOG_TAIL_LINES" -f "$LOG_FILE"
        else tail -n "$LOG_TAIL_LINES" "$LOG_FILE"; fi ;;
esac
exit 0
