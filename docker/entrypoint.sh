#!/bin/sh
# Starts the headless app in the container. The arguments (the image's CMD, or "command" in
# docker-compose.yml) are the HTTP port and further main.py flags.

# The ALSA -> PulseAudio bridge is wanted only with a pulse server (docker-compose.wslg.yml).
if [ -n "${PULSE_SERVER:-}" ]; then
    cp /etc/simply-voice/asound-pulse.conf "$HOME/.asoundrc"
fi

exec python main.py --headless --http-host 0.0.0.0 --config-dir /data/config "$@"
