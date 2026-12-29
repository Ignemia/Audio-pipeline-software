# Sourced by setup.sh: what is missing on this computer, and how to get it.
# setup_paths.ps1 is the same for Windows. Needs $ROOT, $SUPPORTED_RANGE, step, ok, warn, fail,
# py_version, is_supported, find_python.

NODE_MINIMUM="22.18"   # as "engines" in frontend/webapp/package.json
PYTHON_URL="https://www.python.org/downloads/"
NODE_URL="https://nodejs.org/en/download"
OS_RELEASE_FILE="/etc/os-release"
MENU_ATTEMPTS=3

# manager | tool | package whose version decides | packages that come with it
# The first row of a tool whose version is supported is installed. A further tool (CMake, Cargo)
# is a set of rows here, a line in tool_* below and a check in find_missing.
PACKAGE_TABLE="
apt-get|python|python3.13|python3.13-venv
apt-get|python|python3.14|python3.14-venv
apt-get|python|python3.12|python3.12-venv
apt-get|python|python3|python3-venv
apt-get|node|nodejs|npm
apt-get|portaudio|libportaudio2|
dnf|python|python3.13|
dnf|python|python3.14|
dnf|python|python3.12|
dnf|python|python3|
dnf|node|nodejs|npm
dnf|portaudio|portaudio|
pacman|python|python|
pacman|node|nodejs|npm
pacman|portaudio|portaudio|
zypper|python|python313|
zypper|python|python314|
zypper|python|python312|
zypper|node|nodejs24|npm24
zypper|node|nodejs22|npm22
zypper|portaudio|libportaudio2|
apk|python|python3|
apk|node|nodejs|npm
apk|portaudio|portaudio|
brew|python|python@3.13|
brew|node|node|
"

is_macos() { [ "$(uname -s)" = Darwin ]; }

is_root() { [ "$(id -u)" -eq 0 ]; }

# The user who called sudo; nothing for a normal user and for a real root login.
sudo_user() {
    if is_root && [ "${SUDO_USER:-root}" != root ]; then echo "$SUDO_USER"; fi
}

# Whether somebody can answer: not in CI, and not when input or output is a pipe or file.
has_terminal() { [ -z "${CI:-}" ] && [ -t 0 ] && [ -t 1 ]; }

system_name() {
    if is_macos; then echo "macOS"; return; fi
    name=$(sed -n 's/^PRETTY_NAME=//p' "$OS_RELEASE_FILE" 2>/dev/null | tr -d '"')
    echo "${name:-this system}"
}

package_manager() {
    managers="apt-get dnf pacman zypper apk"
    is_macos && managers="brew"
    for candidate in $managers; do
        if command -v "$candidate" >/dev/null 2>&1; then echo "$candidate"; return 0; fi
    done
    return 1
}

node_version() {
    # Prints nothing when Node.js or its npm is missing.
    command -v npm >/dev/null 2>&1 || return 0
    node --version 2>/dev/null | sed 's/^v//'
}

is_node_supported() {
    # $1: a version such as 22.18.0
    major=${1%%.*}
    minor=${1#*.}; minor=${minor%%.*}
    case "$major$minor" in ''|*[!0-9]*) return 1 ;; esac
    [ "$major" -gt "${NODE_MINIMUM%.*}" ] && return 0
    [ "$major" -eq "${NODE_MINIMUM%.*}" ] && [ "$minor" -ge "${NODE_MINIMUM#*.}" ]
}

is_version_supported() {
    # $1: python or node, $2: the version
    case "$1" in
        python) is_supported "$(printf '%s' "$2" | sed 's/^\([0-9]*\.[0-9]*\).*/\1/')" ;;
        node) is_node_supported "$2" ;;
        *) [ -n "$2" ] ;;
    esac
}

find_missing() {
    # $1: 1 when .venv has to be made. Prints the tools that this computer lacks.
    python=$(find_python)
    if [ "$1" -eq 1 ]; then
        if [ -z "$python" ]; then echo python
        # Debian and Ubuntu keep a part of "python -m venv" in a package of its own.
        elif ! "$python" -c "import venv, ensurepip" >/dev/null 2>&1; then echo venv; fi
    fi
    is_node_supported "$(node_version)" || echo node
    # The macOS package of sounddevice brings PortAudio along.
    if ! is_macos && ! "${python:-python3}" -c "import ctypes.util, sys
sys.exit(ctypes.util.find_library('portaudio') is None)" >/dev/null 2>&1; then echo portaudio; fi
}

tool_name() {
    case "$1" in
        python) echo "Python $SUPPORTED_RANGE (64-bit)" ;;
        venv) echo "The venv part of Python" ;;
        node) echo "Node.js $NODE_MINIMUM or later" ;;
        portaudio) echo "PortAudio (the sound library)" ;;
    esac
}

tool_found() {
    # The unusable version this computer has.
    case "$1" in
        python) py_version python3 ;;
        node) node_version ;;
    esac
}

tool_source() {
    # Where to get it by hand. $1: the tool, $2: the package manager, if any
    case "$1" in
        python) echo "$PYTHON_URL" ;;
        node) echo "$NODE_URL" ;;
        *) package=$(tool_packages "$1" "$2" | head -n 1); echo "package ${package:-$1} of your system" ;;
    esac
}

tool_packages() {
    # The packages of the first row for a tool, whatever their version. $1: tool, $2: manager
    if [ "$1" = venv ]; then echo "python$(py_version "$(find_python)")-venv"; return; fi
    echo "$PACKAGE_TABLE" | awk -F'|' -v manager="$2" -v tool="$1" \
        '$1 == manager && $2 == tool { print $3 }'
}

show_missing() {
    # $1: the tools, $2: 1 to add where to get them
    manager=$(package_manager)
    for tool in $1; do
        found=$(tool_found "$tool")
        if [ -n "$found" ]; then found="found: $found"; else found="not found"; fi
        echo "  $(tool_name "$tool")   ($found)"
        [ "$2" -eq 1 ] && echo "    $(tool_source "$tool" "$manager")"
    done
    return 0
}

show_manual_path() {
    if [ -z "$1" ]; then ok "Nothing is missing. Go on with: ./setup.sh"; return; fi
    step "Install these yourself on $(system_name)"
    show_missing "$1" 1
    echo "Then run: ./setup.sh"
}

ask_setup_path() {
    # Asks how to go on. $1: the missing tools. Sets CHOSEN to an option of setup.sh, or to "".
    with_docker=0; docker_works && with_docker=1
    printf '\n\033[33mThis computer lacks:\033[0m\n'
    show_missing "$1" 0
    echo "How do you want to go on?"
    echo "  i  Install it for me with the package manager of $(system_name)"
    echo "  m  Only show me what to install"
    [ "$with_docker" -eq 1 ] && echo "  d  Run the app in Docker instead"
    echo "  q  Stop"
    CHOSEN=""
    attempt=0
    while [ "$attempt" -lt "$MENU_ATTEMPTS" ]; do
        attempt=$((attempt + 1))
        printf 'Your choice: '
        read -r answer || return 0
        case "$answer" in
            i|I) CHOSEN=--install; return 0 ;;
            m|M) CHOSEN=--manual; return 0 ;;
            d|D) [ "$with_docker" -eq 1 ] && { CHOSEN=--docker; return 0; } ;;
            q|Q) return 0 ;;
        esac
    done
}

available_version() {
    # The version of a package that the package manager would install. $1: manager, $2: package
    case "$1" in
        apt-get) LC_ALL=C apt-cache policy "$2" 2>/dev/null | sed -n 's/^ *Candidate: *//p' ;;
        dnf) LC_ALL=C dnf -q repoquery --latest-limit 1 --queryformat '%{version}\n' "$2" 2>/dev/null ;;
        pacman) LC_ALL=C pacman -Si "$2" 2>/dev/null | sed -n 's/^Version *: *//p' ;;
        zypper) LC_ALL=C zypper --non-interactive info "$2" 2>/dev/null | sed -n 's/^Version *: *//p' ;;
        apk) apk policy "$2" 2>/dev/null | sed -n 's/^  *\([0-9][^ ]*\):$/\1/p' | sort -V ;;
        brew) brew info --formula "$2" 2>/dev/null | sed -n 's/.*stable \([0-9][^ ,]*\).*/\1/p' | head -n 1 ;;
    esac | sed -e 's/^[0-9]*://' -e '/^$/d' -e '/^(none)$/d' | tail -n 1
}

choose_packages() {
    # Sets PACKAGES to what can be installed and UNFIT to one line per tool that cannot.
    # $1: manager, $2: the missing tools
    PACKAGES=""
    UNFIT=""
    for tool in $2; do
        if [ "$tool" = venv ]; then PACKAGES="$PACKAGES $(tool_packages venv "$1")"; continue; fi
        offered=""
        chosen=""
        for package in $(tool_packages "$tool" "$1"); do
            version=$(available_version "$1" "$package")
            [ -n "$version" ] || continue
            offered=$version
            if is_version_supported "$tool" "$version"; then chosen=$package; break; fi
        done
        if [ -n "$chosen" ]; then
            more=$(echo "$PACKAGE_TABLE" | awk -F'|' -v manager="$1" -v tool="$tool" -v package="$chosen" \
                '$1 == manager && $2 == tool && $3 == package { print $4 }')
            case "$version" in *nodesource*) more="" ;; esac   # that package holds npm already
            PACKAGES="$PACKAGES $chosen${more:+ $more}"
        else
            UNFIT="$UNFIT  $(tool_name "$tool"): $(system_name) offers ${offered:-none}
    $(tool_source "$tool" "$1")
"
        fi
    done
    PACKAGES=${PACKAGES# }
}

install_packages() {
    # $1: manager, the rest: packages. No question of its own: the overview was shown before.
    manager=$1; shift
    case "$manager" in
        apt-get) DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "$@" ;;
        dnf) dnf install -y "$@" ;;
        pacman) pacman -S --needed --noconfirm "$@" ;;
        zypper) zypper --non-interactive install --no-recommends "$@" ;;
        apk) apk add "$@" ;;
        brew) brew install "$@" ;;
    esac
}

install_missing() {
    # $1: the missing tools. Returns after the installation, or ends setup with the way out.
    if [ -z "$1" ]; then ok "Nothing to install"; return 0; fi
    manager=$(package_manager)
    if [ -z "$manager" ]; then
        is_macos && echo "Homebrew is not installed. Get it from https://brew.sh/ and run this again."
        show_manual_path "$1"
        fail "no known package manager was found on $(system_name)"
    fi
    if [ "$manager" = brew ]; then
        is_root && fail "Homebrew must not run as root. Run it without sudo: ./setup.sh --install"
    elif ! is_root; then
        step "Installing for you needs administrator rights"
        show_missing "$1" 0
        echo "Choose one:"
        echo "  sudo ./setup.sh --install   install them with $manager (only $manager runs as root)"
        echo "  ./setup.sh --manual         see what to install yourself"
        exit 1
    fi
    step "Asking $manager what it offers"
    case "$manager" in
        apt-get) apt-get update -q || warn "apt-get update failed; going on with the lists it has" ;;
        apk) apk update || warn "apk update failed; going on with the lists it has" ;;
    esac
    choose_packages "$manager" "$1"
    if [ -n "$PACKAGES" ]; then
        step "Installing with $manager on $(system_name): $PACKAGES"
        # shellcheck disable=SC2086
        install_packages "$manager" $PACKAGES \
            || fail "$manager could not install the packages (see above). By hand: ./setup.sh --manual"
        hash -r
    fi
    if [ "$manager" = apk ]; then
        warn "onnxruntime has no package for Alpine Linux, so setup cannot finish here. Use Docker instead."
    fi
    if [ -n "$UNFIT" ]; then
        warn "$manager has no version that fits. Setup adds no other package source, so get this yourself:"
        printf '%s' "$UNFIT"
        [ -n "$(sudo_user)" ] && echo "  If only your own user has it (nvm, pyenv), run ./setup.sh without sudo."
    fi
    return 0
}

go_on_as_user() {
    # Everything in this folder belongs to the user who called sudo. The arguments: setup's options
    user=$(sudo_user)
    [ -n "$user" ] || return 0
    ok "Going on as $user"
    exec sudo -u "$user" -H sh "$ROOT/setup.sh" "$@"
}
