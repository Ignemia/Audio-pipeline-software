# syntax=docker/dockerfile:1
# Multi-stage image: `base` (runtime deps) -> `test` (pytest env) / `runtime` (headless app).
#
# All dependencies are installed into a virtual environment at /opt/venv (put first on PATH).
# onnxruntime (speech detection and noise removal models) is installed by default to match requirements.txt;
# build with --build-arg INSTALL_AI=false for a lean image without it (heuristic detector, no AI denoise).

ARG PYTHON_VERSION=3.12

FROM python:${PYTHON_VERSION}-slim AS base

ARG INSTALL_AI=true

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:$PATH"

# PortAudio is required by the `sounddevice` wheel; libsndfile for audio file helpers.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libportaudio2 libsndfile1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt requirements-dev.txt ./
RUN python -m venv "$VIRTUAL_ENV" \
    && pip install --upgrade pip \
    && if [ "$INSTALL_AI" = "true" ]; then \
        pip install -r requirements.txt; \
    else \
        grep -v -E '^onnxruntime' requirements.txt > /tmp/requirements.lean.txt \
        && pip install -r /tmp/requirements.lean.txt; \
    fi

# ---------------------------------------------------------------------------
# Test environment: dev tooling + sources + tests. Default command runs the suite.
# ---------------------------------------------------------------------------
FROM base AS test

RUN pip install -r requirements-dev.txt

COPY . .

CMD ["python", "-m", "pytest"]

# ---------------------------------------------------------------------------
# Runtime (non-test) environment: headless app + HTTP control API / Vue webapp GUI.
# ---------------------------------------------------------------------------
FROM base AS runtime

# Optional ALSA -> PulseAudio bridge (WSLg). The pulse config is staged here and copied to the
# user's ~/.asoundrc by the entrypoint only when PULSE_SERVER is set (docker-compose.wslg.yml),
# so containers without a pulse server keep plain ALSA and no libpulse connect errors.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libasound2-plugins \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /etc/simply-voice \
    && printf 'pcm.!default {\n  type pulse\n  fallback "sysdefault"\n}\nctl.!default {\n  type pulse\n  fallback "sysdefault"\n}\npcm.pulse {\n  type pulse\n}\nctl.pulse {\n  type pulse\n}\n' > /etc/simply-voice/asound-pulse.conf

COPY pyproject.toml main.py ./
COPY src ./src
# The app imports the explicit Silero model fetcher (src/app/speech_gate_api_wiring).
COPY tools/__init__.py ./tools/__init__.py
COPY tools/model_fetcher ./tools/model_fetcher
COPY frontend/webapp/dist ./frontend/webapp/dist

# Recordings are written to <repo root>/recordings (/app/recordings); compose mounts the
# resonant-recordings volume there so takes survive container rebuilds.
RUN useradd --create-home --shell /usr/sbin/nologin simplyvoice \
    && mkdir -p /data/config /app/recordings \
    && chown -R simplyvoice:simplyvoice /data /app
USER simplyvoice

EXPOSE 8765

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import socket,sys; s=socket.create_connection(('127.0.0.1',8765),3); s.close()" || exit 1

ENTRYPOINT ["/bin/sh", "-c", "if [ -n \"${PULSE_SERVER:-}\" ]; then cp /etc/simply-voice/asound-pulse.conf \"$HOME/.asoundrc\"; fi; exec python main.py \"$@\"", "simply-voice"]
CMD ["--headless", "--http", "8765", "--http-host", "0.0.0.0", "--config-dir", "/data/config"]
