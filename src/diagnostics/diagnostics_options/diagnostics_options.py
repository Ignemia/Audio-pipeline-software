"""Immutable debug-probe switches derived from the launch options."""

from pathlib import Path

from src.diagnostics.diagnostics_constants import DiagnosticsConstants


class DiagnosticsOptions:
    """Immutable --dev / --telemetry switches and the resolved probe root directory."""

    def __init__(self, dev_enabled: bool, telemetry_enabled: bool, root_dir: Path) -> None:
        """Store the switches and the resolved root directory."""
        try:
            self.__m_dev_enabled: bool = dev_enabled
            self.__m_telemetry_enabled: bool = telemetry_enabled
            self.__m_root_dir: Path = root_dir
        except Exception:
            raise
        finally:
            pass

    def m_is_dev_enabled(self) -> bool:
        """Return True when --dev was given."""
        try:
            return self.__m_dev_enabled
        except Exception:
            return False
        finally:
            pass

    def m_is_telemetry_enabled(self) -> bool:
        """Return True when --telemetry was given."""
        try:
            return self.__m_telemetry_enabled
        except Exception:
            return False
        finally:
            pass

    def m_is_any_enabled(self) -> bool:
        """Return True when either flag was given."""
        try:
            return self.__m_dev_enabled or self.__m_telemetry_enabled
        except Exception:
            return False
        finally:
            pass

    def m_get_root_dir(self) -> Path:
        """Return the resolved probe root directory."""
        try:
            return self.__m_root_dir
        except Exception:
            return Path(DiagnosticsConstants.DEFAULT_DIR_NAME)
        finally:
            pass

    def m_to_status_dict(self) -> dict[str, object]:
        """Return the switches, the root and (with --telemetry) the risk notice."""
        try:
            status: dict[str, object] = {
                "dev": self.__m_dev_enabled,
                "telemetry": self.__m_telemetry_enabled,
                "root_dir": str(self.__m_root_dir),
            }
            if self.__m_telemetry_enabled:
                status["telemetry_warning"] = DiagnosticsConstants.TELEMETRY_RISK_NOTICE
            return status
        except Exception:
            return {}
        finally:
            pass
