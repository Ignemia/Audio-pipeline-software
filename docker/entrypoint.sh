#!/bin/sh
# Starts the headless app in the container on port SIMPLY_VOICE_CONTAINER_PORT with the settings
# in SIMPLY_VOICE_CONFIG_DIR (both set by the image).
# The arguments ("command" in docker-compose.yml) are further main.py flags.

# The ALSA -> PulseAudio bridge is wanted only with a pulse server (docker-compose.wslg.yml).
if [ -n "${PULSE_SERVER:-}" ]; then
    cp /etc/simply-voice/asound-pulse.conf "$HOME/.asoundrc"
    # The container shares no memory with the sound server of the host.
    export PULSE_CLIENTCONFIG=/etc/simply-voice/pulse-client.conf
fi

add_device() {
    # Give a device of the sound server a fixed name, which store_devices.py puts into the settings.
    # $1: the name, $2: capture or playback, $3: the device, or nothing
    [ -n "$3" ] || return 0
    cat >> "$HOME/.asoundrc" <<EOF
pcm.$1 {
  type asym
  $2.pcm { type pulse device "$3" }
}
EOF
}
if [ -n "${PULSE_SERVER:-}" ]; then   # chosen with "setup.sh --docker"
    add_device microphone capture "${SIMPLY_VOICE_MICROPHONE:-}"
    add_device anc_microphone capture "${SIMPLY_VOICE_ANC_MICROPHONE:-}"
    add_device virtual_cable playback "${SIMPLY_VOICE_VIRTUAL_CABLE:-}"
fi

exec python main.py --headless --http "$SIMPLY_VOICE_CONTAINER_PORT" \
    --http-host 0.0.0.0 --config-dir "$SIMPLY_VOICE_CONFIG_DIR" "$@"
