# syntax=docker/dockerfile:1
# Multi-stage image: `base` (runtime deps) -> `test` (pytest env) / `runtime` (headless app).
#
# All dependencies are installed into a virtual environment at /opt/venv (put first on PATH).

ARG PYTHON_VERSION=3.12

FROM python:${PYTHON_VERSION}-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:$PATH"

# PortAudio is required by the `sounddevice` wheel.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libportaudio2 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt ./
RUN python -m venv "$VIRTUAL_ENV" \
    && pip install --upgrade pip \
    && pip install -r requirements.txt

# ---------------------------------------------------------------------------
# Test environment: dev tooling + sources + tests. Default command runs the suite.
# ---------------------------------------------------------------------------
FROM base AS test

# Copied here, so a changed development package does not rebuild the app image.
COPY requirements-dev.txt ./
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
    && rm -rf /var/lib/apt/lists/*
COPY docker/asound-pulse.conf /etc/simply-voice/asound-pulse.conf

COPY docker/entrypoint.sh /usr/local/bin/simply-voice-entrypoint
COPY docker/healthcheck.py /usr/local/bin/simply-voice-healthcheck.py
COPY pyproject.toml main.py ./
COPY src ./src
COPY frontend/webapp/dist ./frontend/webapp/dist

# Recordings are written to <repo root>/recordings (/app/recordings); compose mounts the
# resonant-recordings volume there so takes survive container rebuilds, and simply-voice-models at
# assets/models. A new volume takes the owner of the folder in the image. The user number is fixed
# for the host's debug_probes folder (docker-compose.yml).
RUN useradd --uid 1000 --create-home --shell /usr/sbin/nologin simplyvoice \
    && mkdir -p /data/config /app/recordings /app/assets/models \
    && chown -R simplyvoice:simplyvoice /data /app
USER simplyvoice

# The port the app listens on inside the container; the entrypoint and the health check read it.
ENV SIMPLY_VOICE_CONTAINER_PORT=8765

EXPOSE ${SIMPLY_VOICE_CONTAINER_PORT}

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD ["python", "/usr/local/bin/simply-voice-healthcheck.py"]

# The fixed start options stand in the entrypoint script; a "command" adds further main.py flags.
ENTRYPOINT ["/bin/sh", "/usr/local/bin/simply-voice-entrypoint"]
CMD []
