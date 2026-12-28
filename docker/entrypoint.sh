#!/bin/sh
# Starts the headless app in the container on port SIMPLY_VOICE_CONTAINER_PORT (set by the image).
# The arguments ("command" in docker-compose.yml) are further main.py flags.

# The ALSA -> PulseAudio bridge is wanted only with a pulse server (docker-compose.wslg.yml).
if [ -n "${PULSE_SERVER:-}" ]; then
    cp /etc/simply-voice/asound-pulse.conf "$HOME/.asoundrc"
fi

exec python main.py --headless --http "$SIMPLY_VOICE_CONTAINER_PORT" \
    --http-host 0.0.0.0 --config-dir /data/config "$@"
