# Sourced by setup.sh: runs the app in Docker with a chosen microphone and virtual cable (Linux).
# Needs $ROOT, step, ok, warn, fail, is_macos, is_root, sudo_user, has_terminal.
#
# The container uses the sound server of the desktop (PulseAudio, or PipeWire, which speaks the
# same protocol) and not /dev/snd: a device in /dev/snd belongs to one program at a time, and a
# virtual cable is known only to the sound server.

DOCKER_OVERRIDE="docker-compose.override.yml"   # git-ignored; "docker compose" reads it by itself
OVERRIDE_MARK="# Written by ./setup.sh --docker"
SOUND_SOCKET_DIR="/run/simply-voice-pulse"      # inside the container
DOCKER_PORT="${SIMPLY_VOICE_HTTP_PORT:-${RESONANT_HTTP_PORT:-8765}}"   # as in docker-compose.yml
SKIP_WORD="none"

docker_works() { docker info >/dev/null 2>&1 && docker compose version >/dev/null 2>&1; }

docker_facts() { docker info --format '{{.OperatingSystem}} {{.SecurityOptions}}' 2>/dev/null; }

show_docker_commands() {
    # $1: further options of "docker compose", if any
    echo "  start   docker compose ${1:+$1 }up -d app"
    echo "  open    http://127.0.0.1:$DOCKER_PORT/"
    echo "  stop    docker compose stop app"
    echo "  log     docker compose logs app"
}

show_docker_limits() {
    # $1: the system. Docker runs in a virtual machine there.
    step "The app in Docker on $1"
    echo "  Its limits here:"
    if [ "$1" = macOS ]; then
        echo "  - no sound at all: Docker cannot reach the microphone or the speakers of a Mac"
        echo "  - only the web page and its settings work"
    elif [ "$1" = Windows ]; then
        echo "  - it hears only the default microphone and plays only to the default speakers of Windows,"
        echo "    through WSLg; you cannot choose a single microphone or a virtual cable"
        echo "  - echo cancelling does not work, because the speaker sound cannot be read"
    else
        echo "  - no sound: this kind of Docker cannot use the sound server of your desktop"
        echo "    (Docker Engine, installed as a system service, can)"
    fi
    if [ "$1" = Windows ]; then
        printf '\033[32m  Recommended instead, in PowerShell: .\\setup.ps1 --install\033[0m\n'
    else
        printf '\033[32m  Recommended instead: ./setup.sh --install\033[0m\n'
    fi
    echo "  To use it all the same:"
    if [ "$1" = Windows ]; then
        show_docker_commands "-f docker-compose.yml -f docker-compose.wslg.yml"
    else show_docker_commands; fi
}

as_desktop_user() {
    # The sound server answers only the user who is logged in, also when setup runs with sudo.
    user=$(sudo_user)
    if [ -n "$user" ]; then sudo -u "$user" env XDG_RUNTIME_DIR="$RUNTIME_DIR" "$@"; else "$@"; fi
}

list_sound_devices() {
    # $1: sources (microphones) or sinks (outputs). One line per device: name, tab, description
    # Asks the socket that the container gets: PULSE_SERVER of this terminal may name another one.
    as_desktop_user env LC_ALL=C PULSE_SERVER="unix:$RUNTIME_DIR/pulse/native" pactl list "$1" 2>/dev/null | awk -F': ' '
        /^[[:space:]]*Name: / { name = $2 }
        /^[[:space:]]*Description: / { sub(/^[^:]*: /, ""); if (name !~ /\.monitor$/) print name "\t" $0; name = "" }'
}

ask_device() {
    # $1: the question, $2: the lines of list_sound_devices, $3: 1 when none is allowed.
    # Sets DEVICE to the name, or to "".
    printf '\n%s\n' "$1"
    printf '%s\n' "$2" | awk -F'\t' '{ printf "  %d  %s\n", NR, $2 }'
    count=$(printf '%s\n' "$2" | wc -l)
    [ "$3" -eq 1 ] && echo "  Enter  $SKIP_WORD"
    while :; do
        printf 'Number: '
        read -r answer || fail "stopped; nothing was started"
        case "$answer" in
            '') [ "$3" -eq 1 ] && { DEVICE=""; return 0; } ;;
            *[!0-9]*) ;;
            *) if [ "$answer" -ge 1 ] && [ "$answer" -le "$count" ]; then
                   DEVICE=$(printf '%s\n' "$2" | sed -n "${answer}p" | cut -f1)
                   return 0
               fi ;;
        esac
        echo "Please type a number from 1 to $count."
    done
}

check_device_name() {
    # The names go into a settings file and into the sound configuration of the container.
    case "$1" in
        *[!A-Za-z0-9._:@+-]*) fail "the device name '$1' has characters that cannot be passed on" ;;
    esac
}

write_docker_override() {
    # $1: main microphone, $2: ANC microphone, $3: output. An own file of the user is never replaced.
    if [ -f "$DOCKER_OVERRIDE" ] && ! grep -qF "$OVERRIDE_MARK" "$DOCKER_OVERRIDE"; then
        fail "$DOCKER_OVERRIDE is a file of your own. Rename it and run this again."
    fi
    cat > "$DOCKER_OVERRIDE" <<EOF || fail "$DOCKER_OVERRIDE cannot be written"
$OVERRIDE_MARK: the sound devices of this computer. Run it again to choose
# others. To run the container without sound, delete only "environment" and "volumes" below: the
# saved settings belong to the user number, so the image must keep it.
services:
  app-test-env:   # builds the same image
    build:
      args:
        SIMPLY_VOICE_UID: "$USER_NUMBER"
  app:
    build:
      args:
        SIMPLY_VOICE_UID: "$USER_NUMBER"
    # Not at the start of the computer: the sound server runs only while you are logged in.
    restart: "no"
    environment:
      PULSE_SERVER: "unix:$SOUND_SOCKET_DIR/native"
      SIMPLY_VOICE_MICROPHONE: "$1"
      SIMPLY_VOICE_ANC_MICROPHONE: "$2"
      SIMPLY_VOICE_VIRTUAL_CABLE: "$3"
    volumes:
      - type: bind
        source: "$RUNTIME_DIR/pulse"
        target: $SOUND_SOCKET_DIR
        read_only: true
        bind:
          create_host_path: false
EOF
    user=$(sudo_user)
    [ -n "$user" ] && chown "$user" "$DOCKER_OVERRIDE"
    return 0
}

give_volumes_to_user() {
    # Settings, recordings and models of an image with another user number stay readable but could
    # not be saved any more. The user of the image just built gets them, and the debug_probes folder
    # of the checkout: an earlier start or "chown 1000" may have given it to somebody else.
    for service in app app-test-env; do
        folders="/data/config /app/assets/models"
        [ "$service" = app ] && folders="$folders /app/recordings /app/debug_probes"
        # shellcheck disable=SC2086
        docker compose run --rm --no-deps --user root --entrypoint chown "$service" \
            -R simplyvoice:simplyvoice $folders || return 1
    done
}

find_sound_server() {
    # Sets USER_NUMBER and RUNTIME_DIR, or ends setup when no sound server can be asked.
    if [ -n "$(sudo_user)" ]; then
        USER_NUMBER=$(id -u "$SUDO_USER")
        RUNTIME_DIR="/run/user/$USER_NUMBER"
    else
        USER_NUMBER=$(id -u)
        RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$USER_NUMBER}"
    fi
    [ "$USER_NUMBER" -ne 0 ] || fail "run this as your normal user (or with sudo from it), not as root: root has no sound server"
    [ -S "$RUNTIME_DIR/pulse/native" ] \
        || fail "no PulseAudio or PipeWire sound server was found ($RUNTIME_DIR/pulse/native). Log in to your desktop first, or use: ./setup.sh --install"
    command -v pactl >/dev/null 2>&1 \
        || fail "pactl is needed to list your sound devices (package pulseaudio-utils, on Arch Linux libpulse)"
}

run_docker_path() {
    # Ends setup.
    docker_works || fail "Docker does not answer. Start it, or let your user use it (group docker), or use: ./setup.sh --install"
    is_macos && { show_docker_limits macOS; exit 0; }
    case "$(uname -r)" in *[Mm]icrosoft*) show_docker_limits Windows; exit 0 ;; esac
    case "$(docker_facts)" in *"Docker Desktop"*|*rootless*) show_docker_limits "this system"; exit 0 ;; esac
    has_terminal || fail "choosing the sound devices needs a terminal. Run ./setup.sh --docker in one."
    cd "$ROOT" || fail "cannot enter $ROOT"
    find_sound_server

    step "Choosing the sound devices"
    microphones=$(list_sound_devices sources)
    outputs=$(list_sound_devices sinks)
    [ -n "$microphones" ] || fail "the sound server lists no microphone. Plug one in and run this again."
    ask_device "Which is your main microphone?" "$microphones" 0
    microphone=$DEVICE
    ask_device "Which microphone hears the noise around you (ANC)? The ANC filters do not work yet, so most people skip this." "$microphones" 1
    anc_microphone=$DEVICE
    echo ""
    echo "The processed voice goes to a virtual cable, and other programs record from that cable."
    echo "Without one, make one first in another terminal, for example:"
    echo "  pactl load-module module-null-sink sink_name=voice_cable sink_properties=device.description=VoiceCable"
    echo "Other programs then use the microphone \"Monitor of VoiceCable\"."
    virtual_cable=""
    if [ -n "$outputs" ]; then
        ask_device "Which output is your virtual cable?" "$outputs" 1
        virtual_cable=$DEVICE
    fi
    for name in "$microphone" "$anc_microphone" "$virtual_cable"; do check_device_name "$name"; done
    write_docker_override "$microphone" "$anc_microphone" "$virtual_cable"
    as_desktop_user mkdir -p debug_probes   # Docker would make it as root, and the app could not write there

    step "Building the image (the first time this takes some minutes)"
    docker compose build app || fail "the image could not be built (see above)"
    step "Saving your choice in the settings of the app"
    docker compose stop app >/dev/null 2>&1   # a running app would write its old settings over it
    give_volumes_to_user || fail "the saved settings could not be given to your user (see above)"
    docker compose run --rm --no-deps --entrypoint python app store_devices.py \
        || fail "the devices could not be saved (see above)"
    step "Starting the app"
    docker compose up -d --wait app || fail "the app did not start. See: docker compose logs app"
    printf '\n\033[32mThe app runs in Docker.\033[0m\n'
    show_docker_commands
    echo "  other devices   ./setup.sh --docker"
    exit 0
}
