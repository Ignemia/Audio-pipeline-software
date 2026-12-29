"""The whole app as main.py builds it, on mock sound devices and temporary folders."""

import json
import urllib.request
from pathlib import Path
from typing import Any

import pytest

from src.api import HttpControlServerService
from src.app import AppLaunchOptions, ApplicationLauncher, LaunchStorageFactory
from src.app.start_sequence import start_sequence
from src.audio import DeviceDiscoveryService, LoopbackReferenceService
from src.hardware import HardwareFactReader
from tests.support.mock_audio_backend_provider import MockAudioBackendProvider
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory
from tests.support.mock_loopback_factory import MockLoopbackFactory


class LauncherRig:
    """Keeps recordings out of the repository and the garbage collector of the tests working."""

    HOST: str = "127.0.0.1"
    WAIT_S: float = 20.0  # how long a test waits at most for a thread of the app

    def __init__(
        self,
        folder: Path,
        monkeypatch: pytest.MonkeyPatch,
        port: int = 0,
        is_no_persist: bool = False,
        hardware_reader: HardwareFactReader | None = None,
    ) -> None:
        """Build the app; port 0 lets the system choose a free one."""
        try:
            self.m_config_dir: Path = folder / "cfg"
            self.m_recordings_dir: Path = folder / "rec"
            self.m_streams: MockAudioStreamFactory = MockAudioStreamFactory()
            self.m_backend: MockAudioBackendProvider = MockAudioBackendProvider()
            self.m_server: HttpControlServerService | None = None
            monkeypatch.setattr(
                LaunchStorageFactory, "m_get_recordings_dir", lambda _storage: self.m_recordings_dir
            )
            monkeypatch.setattr(start_sequence, "App_Freeze_Startup_Heap", lambda: True)
            monkeypatch.setattr(start_sequence, "HttpControlServerService", self.m_serve)
            self.m_loopback: LoopbackReferenceService = LoopbackReferenceService(
                factory=MockLoopbackFactory()
            )
            self.m_launcher: ApplicationLauncher = ApplicationLauncher(
                AppLaunchOptions(
                    m_http_port=port,
                    m_http_host=self.HOST,
                    m_config_dir=self.m_config_dir,
                    m_is_no_persist=is_no_persist,
                ),
                discovery=DeviceDiscoveryService(backend=self.m_backend),
                stream_factory=self.m_streams,
                loopback_service=self.m_loopback,
                # the graphics cards and the registry of this computer are not asked
                hardware_reader=hardware_reader or HardwareFactReader(is_windows=False),
            )
        except Exception:
            raise
        finally:
            pass

    def m_serve(self, **wiring: Any) -> HttpControlServerService:
        """Build the server of the app and keep it, for its port."""
        try:
            self.m_server = HttpControlServerService(**wiring)
            return self.m_server
        except Exception:
            raise
        finally:
            pass

    def m_request(
        self, method: str, path: str, payload: dict[str, object] | None = None
    ) -> dict[str, Any]:
        """Send a request to the running app and return the data of its answer."""
        try:
            assert self.m_server is not None
            url = f"{self.m_server.m_get_server_url()}{path}"
            body = None if method == "GET" else json.dumps(payload or {}).encode()
            request = urllib.request.Request(url, data=body, method=method)
            with urllib.request.urlopen(request, timeout=10) as reply:
                return dict(json.loads(reply.read())["data"])
        except Exception:
            raise
        finally:
            pass
