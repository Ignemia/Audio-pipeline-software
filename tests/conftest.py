"""Session-wide pytest fixtures: keep test runs off the repository files and the speakers."""

import os
from collections.abc import Iterator
from pathlib import Path

import pytest

from src.audio.loopback_reference_service import loopback_reference_service
from src.diagnostics import DiagnosticsConstants
from src.dsp_inference import ModelAssetCatalog, ModelAssetLocator
from tests.support.mock_loopback_factory import MockLoopbackFactory


@pytest.fixture(scope="session", autouse=True)
def Isolate_Debug_Directory(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Path]:
    """Point SIMPLY_VOICE_DEBUG_DIR at a temporary directory for the whole test session."""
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
def Mute_Real_Speaker_Capture() -> Iterator[None]:
    """An app or engine that a test builds without a speaker capture gets a fake one."""
    patch = pytest.MonkeyPatch()
    try:
        patch.setattr(
            loopback_reference_service, "WasapiLoopbackStreamFactory", MockLoopbackFactory
        )
        yield
    except Exception:
        raise
    finally:
        patch.undo()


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
