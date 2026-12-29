"""Every registered route says its log category and whether the page polls it."""

import threading
from unittest.mock import MagicMock

from src.api import ApiRouter, HttpMethod
from src.api.denoise_controller import DenoiseController
from src.api.device_controller import DeviceController
from src.api.eq_preset_controller import EqPresetController
from src.api.output_routing_controller import OutputRoutingController
from src.api.profile_controller import ProfileController
from src.diagnostics import RuntimeEventCategory


class TestApiRouteLogFields:
    """The polled reads stay out of the log; presets and profiles count as settings."""

    @staticmethod
    def c_Router() -> ApiRouter:
        """Return a router holding the routes of the controllers under test."""
        try:
            router = ApiRouter()
            DenoiseController(MagicMock(), MagicMock(), MagicMock()).m_register_routes(router)
            DeviceController(MagicMock()).m_register_routes(router)
            OutputRoutingController(
                MagicMock(), MagicMock(), write_lock=threading.RLock()
            ).m_register_routes(router)
            EqPresetController(MagicMock(), threading.RLock()).m_register_routes(router)
            ProfileController(MagicMock(), threading.RLock()).m_register_routes(router)
            return router
        except Exception:
            raise
        finally:
            pass

    def test_reads_the_page_repeats_are_polled(self) -> None:
        """Denoise status, output routing and devices are asked every two seconds."""
        try:
            router = self.c_Router()
            for path in ("/api/denoise/status", "/api/output-routing", "/api/devices?x=1"):
                route = router.m_find_route(HttpMethod.GET, path)
                assert route is not None and route.m_is_polled(), path
            put = router.m_find_route(HttpMethod.PUT, "/api/output-routing")
            assert put is not None and not put.m_is_polled()
        except Exception:
            raise
        finally:
            pass

    def test_presets_and_profiles_are_settings(self) -> None:
        """Both were missing in the former category table and counted as plain API."""
        try:
            router = self.c_Router()
            for path in ("/api/eq/presets", "/api/profiles"):
                route = router.m_find_route(HttpMethod.GET, path)
                assert route is not None
                assert route.m_get_category() == RuntimeEventCategory.SETTINGS, path
            assert router.m_find_route(HttpMethod.GET, "/api/unknown") is None
        except Exception:
            raise
        finally:
            pass
