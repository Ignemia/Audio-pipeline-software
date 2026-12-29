"""The start-up objects are frozen once, after start-up and before the engine starts."""

from pathlib import Path
from types import SimpleNamespace

import pytest

from src.api import HttpControlServerService
from src.app import AppLaunchOptions, ApplicationLauncher
from src.app.start_sequence.utils import App_Freeze_Startup_Heap
from src.audio import AudioEngineService, DeviceDiscoveryService, LoopbackReferenceService
from src.dsp_core import ServiceResult
from src.hardware import HardwareFactReader
from tests.support.mock_audio_backend_provider import MockAudioBackendProvider
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory
from tests.support.mock_loopback_factory import MockLoopbackFactory


class TestStartupHeapFreeze:
    """The garbage collector calls are replaced, so the test process is never frozen."""

    def test_start_collects_and_freezes_once_before_the_engine(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Start-up ends with collect and freeze; only then does the engine start."""
        calls: list[str] = []
        fake_collector = SimpleNamespace(
            get_freeze_count=lambda: calls.count("freeze"),
            collect=lambda: calls.append("collect"),
            freeze=lambda: calls.append("freeze"),
        )
        monkeypatch.setattr("src.app.start_sequence.utils.gc", fake_collector)

        def Record_Engine_Start(_engine: AudioEngineService) -> ServiceResult[bool]:
            """Stand in for the engine start without opening any stream."""
            calls.append("engine")
            return ServiceResult.s_Ok(True, "")

        monkeypatch.setattr(AudioEngineService, "m_start", Record_Engine_Start)
        for step in ("m_bind", "m_start"):  # no network port is opened
            monkeypatch.setattr(
                HttpControlServerService, step, lambda _server: ServiceResult.s_Ok(True, "")
            )
        launcher = ApplicationLauncher(
            AppLaunchOptions(
                m_config_dir=tmp_path,
                m_is_no_persist=True,
            ),
            discovery=DeviceDiscoveryService(backend=MockAudioBackendProvider()),
            stream_factory=MockAudioStreamFactory(),
            loopback_service=LoopbackReferenceService(factory=MockLoopbackFactory()),
            hardware_reader=HardwareFactReader(is_windows=False),
        )
        try:
            assert launcher.m_start().m_is_ok()
            assert calls == ["collect", "freeze", "engine"]
            assert App_Freeze_Startup_Heap() is False
            assert calls == ["collect", "freeze", "engine"]
        except Exception:
            raise
        finally:
            launcher.m_stop()
