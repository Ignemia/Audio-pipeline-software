"""Session-wide pytest fixtures: keep debug probe output out of the repository."""

import os
from collections.abc import Iterator
from pathlib import Path

import pytest

from src.diagnostics import DiagnosticsConstants
from src.dsp_inference import ModelAssetCatalog, ModelAssetLocator
from tests.support.second_screen import SecondScreen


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


@pytest.fixture(scope="session", autouse=True)
def Guard_Real_Model_Assets() -> Iterator[None]:
    """Fail the session when a test overwrote the real Silero model in assets/models."""
    spec = ModelAssetCatalog.s_Get("silero").m_get_data()
    assert spec is not None
    path = Path(ModelAssetLocator.s_PathFor(spec))
    before = path.read_bytes() if path.is_file() else None
    try:
        yield
    except Exception:
        raise
    finally:
        after = path.read_bytes() if path.is_file() else None
        if after != before:
            if before is None:
                path.unlink(missing_ok=True)
            pytest.fail(f"A test modified the real model file {path}; use tmp_path model paths")


@pytest.fixture(scope="session", autouse=True)
def Windows_On_Second_Screen() -> Iterator[None]:
    """Open test windows on the second screen, so that they do not cover the main one."""
    tkinter = None
    original = None
    try:
        try:
            import tkinter

            original = tkinter.Tk.__init__
            tkinter.Tk.__init__ = SecondScreen.s_Opening(original)
        except ImportError:
            tkinter = None
        yield
    except Exception:
        raise
    finally:
        if tkinter is not None and original is not None:
            tkinter.Tk.__init__ = original
