"""Session-wide pytest fixtures: keep debug probe output out of the repository."""

import os
from collections.abc import Iterator
from pathlib import Path

import pytest

from src.diagnostics import DiagnosticsConstants


@pytest.fixture(scope="session", autouse=True)
def Isolate_Debug_Directory(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Path]:
    """Point RESONANT_AUDIO_DEBUG_DIR at a temporary directory for the whole test session."""
    previous = os.environ.get(DiagnosticsConstants.ENV_DEBUG_DIR)
    try:
        debug_dir = tmp_path_factory.mktemp("debug_probes")
        os.environ[DiagnosticsConstants.ENV_DEBUG_DIR] = str(debug_dir)
        yield debug_dir
    except Exception:
        raise
    finally:
        if previous is None:
            os.environ.pop(DiagnosticsConstants.ENV_DEBUG_DIR, None)
        else:
            os.environ[DiagnosticsConstants.ENV_DEBUG_DIR] = previous
