# syntax=docker/dockerfile:1
# Multi-stage image: `rust-wheels` (compiles DeepFilterLib) -> `base` (runtime deps)
# -> `test` (pytest env) / `runtime` (headless app).
#
# All dependencies are installed into a virtual environment at /opt/venv (put first on PATH).
# The heavy AI-denoise packages (deepfilternet pulls in PyTorch, onnxruntime) are installed by
# default to match requirements.txt; build with --build-arg INSTALL_AI=false for a lean image.

ARG PYTHON_VERSION=3.12

# ---------------------------------------------------------------------------
# Rust wheel builder: DeepFilterLib (pulled in by deepfilternet) ships no wheel for Python 3.12,
# so pip must compile its Rust extension. The toolchain lives only in this stage; later stages
# install the finished wheel from /wheels and never contain Rust.
# ---------------------------------------------------------------------------
FROM python:${PYTHON_VERSION}-slim AS rust-wheels

ARG INSTALL_AI=true
ARG RUST_TOOLCHAIN=stable
ARG DEEPFILTERLIB_VERSION=0.5.6

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    CARGO_HOME=/opt/cargo \
    RUSTUP_HOME=/opt/rustup \
    PATH="/opt/cargo/bin:$PATH"

RUN mkdir -p /wheels \
    && if [ "$INSTALL_AI" = "true" ]; then \
        apt-get update \
        && apt-get install -y --no-install-recommends build-essential curl ca-certificates pkg-config \
        && rm -rf /var/lib/apt/lists/* \
        && curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs \
            | sh -s -- -y --profile minimal --default-toolchain "$RUST_TOOLCHAIN" \
        && pip wheel --no-deps "deepfilterlib==${DEEPFILTERLIB_VERSION}" "deepfilternet==${DEEPFILTERLIB_VERSION}" -w /wheels; \
    fi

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
COPY --from=rust-wheels /wheels /wheels
# deepfilternet 0.5.6 declares numpy<2.0 / packaging<24, which would downgrade the numpy 2.x stack
# the project is developed and golden-vector-tested on. Its prebuilt wheels are therefore installed
# with --no-deps and only its unpinned runtime deps (appdirs, loguru, requests, sympy) are added.
RUN python -m venv "$VIRTUAL_ENV" \
    && pip install --upgrade pip \
    && if [ "$INSTALL_AI" = "true" ]; then \
        grep -v -E '^deepfilternet' requirements.txt > /tmp/requirements.core.txt \
        && pip install -r /tmp/requirements.core.txt \
        && pip install --no-deps /wheels/*.whl \
        && pip install "appdirs>=1.4,<2.0" "loguru>=0.5" "requests>=2.27,<3.0" "sympy>=1.6"; \
    else \
        grep -v -E '^(deepfilternet|onnxruntime)' requirements.txt > /tmp/requirements.lean.txt \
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
    && mkdir -p /etc/resonant \
    && printf 'pcm.!default {\n  type pulse\n  fallback "sysdefault"\n}\nctl.!default {\n  type pulse\n  fallback "sysdefault"\n}\npcm.pulse {\n  type pulse\n}\nctl.pulse {\n  type pulse\n}\n' > /etc/resonant/asound-pulse.conf

COPY pyproject.toml main.py ./
COPY src ./src
# The app imports the explicit Silero model fetcher (src/app/speech_gate_api_wiring).
COPY tools/__init__.py ./tools/__init__.py
COPY tools/model_fetcher ./tools/model_fetcher
COPY frontend/webapp/dist ./frontend/webapp/dist

# Recordings are written to <repo root>/recordings (/app/recordings); compose mounts the
# resonant-recordings volume there so takes survive container rebuilds.
RUN useradd --create-home --shell /usr/sbin/nologin resonant \
    && mkdir -p /data/config /app/recordings \
    && chown -R resonant:resonant /data /app
USER resonant

EXPOSE 8765

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import socket,sys; s=socket.create_connection(('127.0.0.1',8765),3); s.close()" || exit 1

ENTRYPOINT ["/bin/sh", "-c", "if [ -n \"${PULSE_SERVER:-}\" ]; then cp /etc/resonant/asound-pulse.conf \"$HOME/.asoundrc\"; fi; exec python main.py \"$@\"", "resonant"]
CMD ["--headless", "--http", "8765", "--http-host", "0.0.0.0", "--config-dir", "/data/config"]
