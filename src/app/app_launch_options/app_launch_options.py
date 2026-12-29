"""Immutable data container encapsulating parsed command line launch options."""

from pathlib import Path

from src.api import HttpServerConstants
from src.config import EnvironmentConstants, RuntimeEnvironmentMode


class AppLaunchOptions:
    """Immutable data container encapsulating parsed command line launch options."""

    def __init__(
        self,
        enable_http: bool = True,
        http_port: int = HttpServerConstants.DEFAULT_PORT,
        http_host: str = HttpServerConstants.DEFAULT_HOST,
        no_gui: bool = False,
        config_dir: Path | None = None,
        no_persist: bool = False,
        environment_mode: RuntimeEnvironmentMode = EnvironmentConstants.DEFAULT_MODE,
        dev_mode: bool = False,
        telemetry_trace: bool = False,
        debug_dir: Path | None = None,
        is_help_shown: bool = False,
    ) -> None:
        """Store immutable CLI launch flags and runtime persistence options."""
        try:
            self.__m_enable_http: bool = enable_http
            self.__m_http_port: int = http_port
            self.__m_http_host: str = http_host
            self.__m_no_gui: bool = no_gui
            self.__m_config_dir: Path | None = config_dir
            self.__m_no_persist: bool = no_persist
            self.__m_environment_mode: RuntimeEnvironmentMode = environment_mode
            self.__m_dev_mode: bool = dev_mode
            self.__m_telemetry_trace: bool = telemetry_trace
            self.__m_debug_dir: Path | None = debug_dir
            self.__m_is_help_shown: bool = is_help_shown
        except Exception:
            raise
        finally:
            pass

    def m_is_http_enabled(self) -> bool:
        """Return True if HTTP API server should boot."""
        try:
            return self.__m_enable_http
        except Exception:
            return True
        finally:
            pass

    def m_get_http_port(self) -> int:
        """Return target HTTP port."""
        try:
            return self.__m_http_port
        except Exception:
            return HttpServerConstants.DEFAULT_PORT
        finally:
            pass

    def m_get_http_host(self) -> str:
        """Return target HTTP host."""
        try:
            return self.__m_http_host
        except Exception:
            return HttpServerConstants.DEFAULT_HOST
        finally:
            pass

    def m_is_headless(self) -> bool:
        """Return True if running in headless background mode without desktop GUI."""
        try:
            return self.__m_no_gui
        except Exception:
            return False
        finally:
            pass

    def m_get_config_dir(self) -> Path | None:
        """Return custom configuration directory override if provided."""
        try:
            return self.__m_config_dir
        except Exception:
            return None
        finally:
            pass

    def m_is_no_persist(self) -> bool:
        """Return True if disk settings persistence is disabled (in-memory only)."""
        try:
            return self.__m_no_persist
        except Exception:
            return False
        finally:
            pass

    def m_get_environment_mode(self) -> RuntimeEnvironmentMode:
        """Return selected RuntimeEnvironmentMode."""
        try:
            return self.__m_environment_mode
        except Exception:
            return EnvironmentConstants.DEFAULT_MODE
        finally:
            pass

    def m_is_test_env(self) -> bool:
        """Return True when launched in implemented-only testing environment."""
        try:
            return self.__m_environment_mode == RuntimeEnvironmentMode.IMPLEMENTED_ONLY
        except Exception:
            return False
        finally:
            pass

    def m_is_dev_mode(self) -> bool:
        """Return True when --dev was given (every log severity, /api/debug status/tail/mark)."""
        try:
            return self.__m_dev_mode
        except Exception:
            return False
        finally:
            pass

    def m_is_telemetry_trace(self) -> bool:
        """Return True when --telemetry was given (experimental trace and sample capture)."""
        try:
            return self.__m_telemetry_trace
        except Exception:
            return False
        finally:
            pass

    def m_get_debug_dir(self) -> Path | None:
        """Return the --debug-dir override if provided."""
        try:
            return self.__m_debug_dir
        except Exception:
            return None
        finally:
            pass

    def m_is_help_shown(self) -> bool:
        """Return True when --help was answered, so there is nothing to launch."""
        try:
            return self.__m_is_help_shown
        except Exception:
            return False
        finally:
            pass
