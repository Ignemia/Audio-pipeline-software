"""Immutable data container encapsulating parsed command line launch options."""

from dataclasses import dataclass
from pathlib import Path

from src.api import HttpServerConstants
from src.config import EnvironmentConstants, RuntimeEnvironmentMode


@dataclass(frozen=True)
class AppLaunchOptions:
    """The command line flags and runtime persistence options of one launch."""

    m_is_http_enabled: bool = True
    m_http_port: int = HttpServerConstants.DEFAULT_PORT
    m_http_host: str = HttpServerConstants.DEFAULT_HOST
    m_is_headless: bool = False  # background mode without a desktop window
    m_config_dir: Path | None = None  # overrides the folder of the settings
    m_is_no_persist: bool = False  # settings stay in memory
    m_environment_mode: RuntimeEnvironmentMode = EnvironmentConstants.DEFAULT_MODE
    m_is_dev_mode: bool = False  # --dev: every log severity, /api/debug status, tail and mark
    m_is_telemetry_trace: bool = False  # --telemetry: experimental trace and sample capture
    m_debug_dir: Path | None = None  # the --debug-dir override
    m_is_help_shown: bool = False  # --help was answered, so there is nothing to launch

    def m_is_test_env(self) -> bool:
        """Return True when launched in implemented-only testing environment."""
        try:
            return self.m_environment_mode == RuntimeEnvironmentMode.IMPLEMENTED_ONLY
        except Exception:
            return False
        finally:
            pass
