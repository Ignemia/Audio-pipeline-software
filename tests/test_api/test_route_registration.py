"""A route the router refuses is reported by its controller and fails the start."""

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from src.api import ApiRoute, ApiRouter
from src.api.denoise_controller import DenoiseController
from src.api.device_controller import DeviceController
from src.api.output_routing_controller import OutputRoutingController
from src.app import AppLaunchOptions, ApplicationLauncher
from src.audio import DeviceDiscoveryService
from tests.support.mock_audio_backend_provider import MockAudioBackendProvider
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory


class TestRouteRegistration:
    """A missing route must not show only as a 404 later."""

    @staticmethod
    def c_RefuseRoute(_router: ApiRouter, _route: ApiRoute) -> bool:
        """Stand in for a router that accepts no route."""
        try:
            return False
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        "controller",
        [
            DenoiseController(MagicMock(), MagicMock(), MagicMock()),
            DeviceController(MagicMock()),
            OutputRoutingController(MagicMock(), MagicMock()),
        ],
    )
    def test_controller_reports_a_refused_route(
        self, controller: DeviceController, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Every controller answers False when the router refuses a route."""
        try:
            monkeypatch.setattr(ApiRouter, "m_register_route", self.c_RefuseRoute)
            assert controller.m_register_routes(ApiRouter()) is False
        except Exception:
            raise
        finally:
            pass

    def test_start_fails_when_a_route_is_refused(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The launcher returns the failure before it scans devices or starts the engine."""
        monkeypatch.setattr(ApiRouter, "m_register_route", self.c_RefuseRoute)
        launcher = ApplicationLauncher(
            AppLaunchOptions(
                m_is_http_enabled=False,
                m_is_headless=True,
                m_config_dir=tmp_path,
                m_is_no_persist=True,
            ),
            discovery=DeviceDiscoveryService(backend=MockAudioBackendProvider()),
            stream_factory=MockAudioStreamFactory(),
        )
        try:
            assert launcher.m_start().m_is_err()
            assert launcher.m_get_audio_engine().m_is_running() is False
        except Exception:
            raise
        finally:
            launcher.m_stop()
