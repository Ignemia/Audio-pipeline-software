"""Immutable debug-probe switches derived from the launch options."""

from dataclasses import dataclass
from pathlib import Path

from src.diagnostics.diagnostics_constants import DiagnosticsConstants


@dataclass(frozen=True)
class DiagnosticsOptions:
    """Immutable --dev / --telemetry switches and the resolved probe root directory."""

    m_is_dev_enabled: bool
    m_is_telemetry_enabled: bool
    m_root_dir: Path

    def m_is_any_enabled(self) -> bool:
        """Return True when either flag was given."""
        try:
            return self.m_is_dev_enabled or self.m_is_telemetry_enabled
        except Exception:
            return False
        finally:
            pass

    def m_to_status_dict(self) -> dict[str, object]:
        """Return the switches, the root and (with --telemetry) the risk notice."""
        try:
            status: dict[str, object] = {
                "dev": self.m_is_dev_enabled,
                "telemetry": self.m_is_telemetry_enabled,
                "root_dir": str(self.m_root_dir),
            }
            if self.m_is_telemetry_enabled:
                status["telemetry_warning"] = DiagnosticsConstants.TELEMETRY_RISK_NOTICE
            return status
        except Exception:
            return {}
        finally:
            pass
