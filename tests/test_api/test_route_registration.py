"""A route the router refuses is reported by its controller and fails the start."""

import threading
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from src.api import ApiRoute, ApiRouteConstants, ApiRouter
from src.api.denoise_controller import DenoiseController
from src.api.device_controller import DeviceController
from src.api.output_routing_controller import OutputRoutingController
from src.app import AppLaunchOptions, ApplicationLauncher
from src.audio import DeviceDiscoveryService, LoopbackReferenceService
from tests.support.api_harness import ApiHarness
from tests.support.mock_audio_backend_provider import MockAudioBackendProvider
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory
from tests.support.mock_loopback_factory import MockLoopbackFactory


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
            OutputRoutingController(MagicMock(), write_lock=threading.RLock()),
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

    def test_the_test_server_has_the_routes_of_the_app(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A route the app gains must reach ApiHarness too, or the API tests miss it."""
        app_router = ApiRouter()
        monkeypatch.setattr(
            "src.app.core_api_wiring.core_api_wiring.ApiRouter", lambda: app_router
        )
        launcher = ApplicationLauncher(
            AppLaunchOptions(m_config_dir=tmp_path / "app", m_is_no_persist=True),
            discovery=DeviceDiscoveryService(backend=MockAudioBackendProvider()),
            stream_factory=MockAudioStreamFactory(),
            loopback_service=LoopbackReferenceService(factory=MockLoopbackFactory()),
        )
        harness = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            app_routes, test_routes = (
                {route.m_get_template() for route in router.m_routes}
                for router in (app_router, harness.m_router)
            )
            assert app_routes - test_routes == {ApiRouteConstants.ROUTE_DENOISE_STATUS}
            assert test_routes <= app_routes
        except Exception:
            raise
        finally:
            harness.m_shutdown()
            launcher.m_stop()

    def test_start_fails_when_a_route_is_refused(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The launcher returns the failure before it scans devices or starts the engine."""
        monkeypatch.setattr(ApiRouter, "m_register_route", self.c_RefuseRoute)
        launcher = ApplicationLauncher(
            AppLaunchOptions(
                m_config_dir=tmp_path,
                m_is_no_persist=True,
            ),
            discovery=DeviceDiscoveryService(backend=MockAudioBackendProvider()),
            stream_factory=MockAudioStreamFactory(),
            loopback_service=LoopbackReferenceService(factory=MockLoopbackFactory()),
        )
        try:
            assert launcher.m_start().m_is_err()
            assert launcher.m_get_audio_engine().m_is_running() is False
        except Exception:
            raise
        finally:
            launcher.m_stop()
