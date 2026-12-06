"""Unit tests verifying CliArgumentParserService flags and aliases."""

from main import CliArgumentParserService
from src.api import HttpServerConstants


class TestCliArgumentParserService:
    """Test suite verifying CLI argument parsing and flag aliases."""

    def test_default_cli_options(self) -> None:
        """Verify default launch options when no arguments are provided."""
        try:
            res = CliArgumentParserService.s_ParseArguments([])
            assert res.m_is_ok()
            options = res.m_get_data()
            assert options is not None
            assert options.m_is_http_enabled()
            assert options.m_get_http_port() == HttpServerConstants.DEFAULT_PORT
            assert options.m_get_http_host() == HttpServerConstants.DEFAULT_HOST
            assert not options.m_is_headless()
        except Exception:
            raise
        finally:
            pass

    def test_short_form_flags(self) -> None:
        """Verify -w (http port), -hh (host), and -hl (headless) flag aliases."""
        try:
            res = CliArgumentParserService.s_ParseArguments(["-w", "9123", "-hh", "0.0.0.0", "-hl"])
            assert res.m_is_ok()
            options = res.m_get_data()
            assert options is not None
            assert options.m_get_http_port() == 9123
            assert options.m_get_http_host() == "0.0.0.0"
            assert options.m_is_headless()
        except Exception:
            raise
        finally:
            pass

    def test_alternate_short_and_long_flags(self) -> None:
        """Verify -h (http port), --http-host, and --headless flags."""
        try:
            res = CliArgumentParserService.s_ParseArguments(
                ["-h", "8888", "--http-host", "127.0.0.2", "--headless"]
            )
            assert res.m_is_ok()
            options = res.m_get_data()
            assert options is not None
            assert options.m_get_http_port() == 8888
            assert options.m_get_http_host() == "127.0.0.2"
            assert options.m_is_headless()
        except Exception:
            raise
        finally:
            pass

    def test_no_gui_alias(self) -> None:
        """Verify --no-gui alias."""
        try:
            res = CliArgumentParserService.s_ParseArguments(["--no-gui"])
            assert res.m_is_ok()
            options = res.m_get_data()
            assert options is not None
            assert options.m_is_headless()
        except Exception:
            raise
        finally:
            pass

    def test_help_flag_returns_clean_exit(self) -> None:
        """Verify that --help returns a successful result with None payload for clean exit."""
        try:
            res = CliArgumentParserService.s_ParseArguments(["--help"])
            assert res.m_is_ok()
            assert res.m_get_data() is None
            assert res.m_get_message() == "Help requested and displayed"
        except Exception:
            raise
        finally:
            pass
