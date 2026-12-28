"""Maps API paths to runtime log categories and filters polling noise."""

from src.diagnostics.diagnostics_constants import DiagnosticsConstants
from src.diagnostics.enums import RuntimeEventCategory


class RuntimeEventCategorizer:
    """Prefix table lookup for log categories; the unlogged polling GET routes."""

    TAIL_PREFIX: str = "/api/debug/log/tail/"
    PREFIX_TABLE: tuple[tuple[str, RuntimeEventCategory], ...] = (
        ("/api/settings", RuntimeEventCategory.SETTINGS),
        ("/api/layout", RuntimeEventCategory.SETTINGS),
        ("/api/global", RuntimeEventCategory.SETTINGS),
        ("/api/nodes", RuntimeEventCategory.NODE),
        ("/api/graph", RuntimeEventCategory.GRAPH),
        ("/api/audition", RuntimeEventCategory.AUDITION),
        ("/api/devices", RuntimeEventCategory.DEVICE),
        ("/api/output-routing", RuntimeEventCategory.DEVICE),
        ("/api/monitor", RuntimeEventCategory.DEVICE),
        ("/api/audio", RuntimeEventCategory.DEVICE),
        ("/api/recordings", RuntimeEventCategory.RECORDING),
        ("/api/debug", RuntimeEventCategory.PROBE),
    )

    @staticmethod
    def s_CleanPath(path: str) -> str:
        """Strip query, fragment and trailing slash."""
        try:
            return path.split("?")[0].split("#")[0].rstrip("/") or "/"
        except Exception:
            return "/"
        finally:
            pass

    @staticmethod
    def s_FromApiPath(path: str) -> RuntimeEventCategory:
        """Return the category of an API path (API when no prefix matches)."""
        try:
            clean = RuntimeEventCategorizer.s_CleanPath(path)
            for prefix, category in RuntimeEventCategorizer.PREFIX_TABLE:
                if clean == prefix or clean.startswith(prefix + "/"):
                    return category
            return RuntimeEventCategory.API
        except Exception:
            return RuntimeEventCategory.API
        finally:
            pass

    @staticmethod
    def s_IsLogged(method: str, path: str) -> bool:
        """Return False only for polling GETs listed in UNLOGGED_GET_ROUTES."""
        try:
            if method.upper() != "GET":
                return True
            clean = RuntimeEventCategorizer.s_CleanPath(path)
            if clean.startswith(RuntimeEventCategorizer.TAIL_PREFIX):
                return False
            return clean not in DiagnosticsConstants.UNLOGGED_GET_ROUTES
        except Exception:
            return True
        finally:
            pass
