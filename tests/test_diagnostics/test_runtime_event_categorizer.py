"""Unit tests for RuntimeEventCategorizer (API path to log category, polling-noise filter)."""

from src.diagnostics import RuntimeEventCategorizer, RuntimeEventCategory


class TestRuntimeEventCategorizer:
    """Prefix table lookup and the unlogged polling routes."""

    def test_categories_by_path_prefix(self) -> None:
        """Each API area maps to its category; unknown paths fall back to API."""
        try:
            f = RuntimeEventCategorizer.s_FromApiPath
            assert f("/api/nodes/gate") == RuntimeEventCategory.NODE
            assert f("/api/graph/edges") == RuntimeEventCategory.GRAPH
            assert f("/api/audition") == RuntimeEventCategory.AUDITION
            assert f("/api/settings/save") == RuntimeEventCategory.SETTINGS
            assert f("/api/global") == RuntimeEventCategory.SETTINGS
            assert f("/api/devices/refresh") == RuntimeEventCategory.DEVICE
            assert f("/api/output-routing") == RuntimeEventCategory.DEVICE
            assert f("/api/recordings/start") == RuntimeEventCategory.RECORDING
            assert f("/api/debug/mark") == RuntimeEventCategory.PROBE
            assert f("/api/health") == RuntimeEventCategory.API
        except Exception:
            raise
        finally:
            pass

    def test_polling_gets_are_not_logged(self) -> None:
        """Telemetry and status polling GETs are skipped; writes and other GETs are logged."""
        try:
            assert not RuntimeEventCategorizer.s_IsLogged("GET", "/api/telemetry/snapshot")
            assert not RuntimeEventCategorizer.s_IsLogged("GET", "/api/telemetry/stream/status")
            assert not RuntimeEventCategorizer.s_IsLogged("GET", "/api/state")
            assert RuntimeEventCategorizer.s_IsLogged("PUT", "/api/nodes/gate")
            assert RuntimeEventCategorizer.s_IsLogged("GET", "/api/devices")
            assert RuntimeEventCategorizer.s_IsLogged("POST", "/api/telemetry/snapshot")
        except Exception:
            raise
        finally:
            pass
