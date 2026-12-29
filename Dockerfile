# syntax=docker/dockerfile:1.29.0@sha256:572cebbc2b15e6f84c077742952674889cb63cd5e9b80abdffcbe587b6f19183
# Multi-stage image: `webapp` (Node.js, builds the web interface) and `base` (runtime deps) ->
# `test` (pytest env) / `runtime` (headless app). Beside them `docs-deck`: the documentation deck
# with a small web server and nothing of the app.
#
# The app's dependencies are installed into a virtual environment at /opt/venv (put first on PATH).

# Exact versions with checksums, as for the packages; CONTRIBUTING.md says how to renew them.
ARG PYTHON_IMAGE=python:3.12.16-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76
ARG NODE_IMAGE=node:22.24.0-slim@sha256:c88745c2d38bc82ba20d2bdfdb18423b1d2b8968dbcfc6dbae140044ed14b31e
ARG NGINX_IMAGE=nginx:1.30.9-alpine-slim@sha256:2192246648c6f5e77d39051cc572201eca0eb006a4bad0347eeab4768415b682

# ---------------------------------------------------------------------------
# The npm packages of both pages.
# ---------------------------------------------------------------------------
FROM ${NODE_IMAGE} AS frontend-packages

WORKDIR /build/frontend

# The packages first, so a changed page does not download them again.
COPY frontend/package.json frontend/package-lock.json ./
COPY frontend/shared/package.json ./shared/
COPY frontend/webapp/package.json ./webapp/
COPY frontend/docs-deck/package.json ./docs-deck/
RUN npm ci --include=dev --no-audit --no-fund

COPY frontend/tsconfig.base.json ./
COPY frontend/shared ./shared

# ---------------------------------------------------------------------------
# The web interface. Only its dist folder goes into the app image.
# ---------------------------------------------------------------------------
FROM frontend-packages AS webapp

COPY frontend/webapp ./webapp
RUN npm --workspace=webapp run build

# ---------------------------------------------------------------------------
# The documentation deck: its page, its data from the Python sources, and the web server.
# ---------------------------------------------------------------------------
FROM frontend-packages AS docs-deck-page

COPY frontend/docs-deck ./docs-deck
RUN npm --workspace=docs-deck run build -- --outDir /build/site --emptyOutDir

FROM ${PYTHON_IMAGE} AS docs-deck-data

WORKDIR /build

# The generator reads the sources without running them; of the packages it needs only NumPy.
# NumPy's line of the lock file and the checksum lines below it.
COPY requirements.lock ./
RUN awk '/^[^ \t]/{keep=/^numpy==/} keep' requirements.lock > numpy.lock \
    && pip install --no-cache-dir --disable-pip-version-check --root-user-action=ignore \
        --require-hashes -r numpy.lock

COPY main.py pyproject.toml POC_DEVELOPMENT_PLAN.md ./
COPY docs/deck_data ./docs/deck_data
COPY tools ./tools
COPY src ./src
RUN python tools/docs_extractor/__init__.py --bundles

FROM ${NGINX_IMAGE} AS docs-deck

COPY docker/docs-deck.conf /etc/nginx/nginx.conf
COPY --from=docs-deck-page /build/site /srv/docs-deck
COPY --from=docs-deck-data /build/docs/deck_data /srv/docs-deck/deck_data

USER nginx
EXPOSE 8080

# docker-compose.yml passes the address on the host, which the container cannot know.
ENTRYPOINT ["/bin/sh", "-c"]
CMD ["echo \"Documentation deck: ${DECK_ADDRESS:-port 8080 of this container}\"; exec nginx -g 'daemon off;'"]

FROM ${PYTHON_IMAGE} AS base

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

# Exact versions; pip refuses a download whose checksum the lock file does not name.
COPY requirements-pip.lock requirements.lock ./
RUN python -m venv "$VIRTUAL_ENV" \
    && pip install --require-hashes -r requirements-pip.lock \
    && pip install --require-hashes -r requirements.lock

# ---------------------------------------------------------------------------
# Test environment: dev tooling + sources + tests. Default command runs the suite.
# ---------------------------------------------------------------------------
FROM base AS test

# Copied here, so a changed development package does not rebuild the app image.
COPY requirements-dev.lock ./
RUN pip install --require-hashes -r requirements-dev.lock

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
COPY docker/asound-pulse.conf docker/pulse-client.conf /etc/simply-voice/

COPY docker/entrypoint.sh /usr/local/bin/simply-voice-entrypoint
COPY docker/healthcheck.py /usr/local/bin/simply-voice-healthcheck.py
COPY pyproject.toml main.py docker/store_devices.py ./
COPY src ./src
COPY --from=webapp /build/frontend/webapp/dist ./frontend/webapp/dist

# The folder of the settings. The entrypoint and store_devices.py read the variable;
# docker-compose.yml and setup_parts/setup_docker.sh name the same folder.
ENV SIMPLY_VOICE_CONFIG_DIR=/data/config

# Recordings are written to <repo root>/recordings (/app/recordings); compose mounts the
# resonant-recordings volume there so takes survive container rebuilds, and simply-voice-models at
# assets/models. A new volume takes the owner of the folder in the image. The user number counts
# for the host's debug_probes folder (docker-compose.yml) and for its sound server, which answers
# only its own user ("setup.sh --docker" passes that number).
ARG SIMPLY_VOICE_UID=1000
RUN useradd --uid "$SIMPLY_VOICE_UID" --create-home --shell /usr/sbin/nologin simplyvoice \
    && mkdir -p "$SIMPLY_VOICE_CONFIG_DIR" /app/recordings /app/assets/models \
    && chown -R simplyvoice:simplyvoice "$SIMPLY_VOICE_CONFIG_DIR" /app
USER simplyvoice

# The port the app listens on inside the container; the entrypoint and the health check read it.
ENV SIMPLY_VOICE_CONTAINER_PORT=8765

EXPOSE ${SIMPLY_VOICE_CONTAINER_PORT}

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD ["python", "/usr/local/bin/simply-voice-healthcheck.py"]

# The fixed start options stand in the entrypoint script; a "command" adds further main.py flags.
ENTRYPOINT ["/bin/sh", "/usr/local/bin/simply-voice-entrypoint"]
CMD []
