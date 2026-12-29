"""Unit tests verifying CliArgumentParserService flags and aliases."""

from pathlib import Path

import pytest

from src.api import HttpServerConstants
from src.app import CliArgumentParserService
from src.app.launcher_constants import LauncherConstants
from src.diagnostics import DiagnosticsConstants
from src.dsp_core import StatusCode


class TestCliArgumentParserService:
    """Test suite verifying CLI argument parsing and flag aliases."""

    def test_default_cli_options(self) -> None:
        """Verify default launch options when no arguments are provided."""
        try:
            res = CliArgumentParserService.s_ParseArguments([])
            assert res.m_is_ok()
            options = res.m_get_data()
            assert options is not None
            assert options.m_http_port == HttpServerConstants.DEFAULT_PORT
            assert options.m_http_host == HttpServerConstants.DEFAULT_HOST
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("port", ["-1", "65536"])
    def test_port_outside_the_range_is_refused(self, port: str) -> None:
        """The parser names a port that cannot exist as a usage error."""
        try:
            res = CliArgumentParserService.s_ParseArguments(["-w", port])
            assert res.m_is_err()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("args", "named"),
        [
            (["--no-such-flag"], "unrecognized arguments: --no-such-flag"),
            (["-w", "abc"], "invalid int value: 'abc'"),
            (["-w", "65536"], LauncherConstants.MSG_PORT_RANGE.format(port=65536)),
        ],
    )
    def test_refused_arguments_name_the_problem(
        self, args: list[str], named: str, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """A usage error gives the refusal code and message; the console names the argument."""
        try:
            res = CliArgumentParserService.s_ParseArguments(args)
            assert res.m_is_err()
            assert res.m_get_code() == StatusCode.INVALID_PARAMETER
            assert res.m_get_message() == "CLI argument parsing error: exit code 2"
            assert named in capsys.readouterr().err
        except Exception:
            raise
        finally:
            pass

    def test_web_flag_without_a_number_takes_the_default_port(self) -> None:
        """`-w` alone is accepted and keeps the default port."""
        try:
            options = CliArgumentParserService.s_ParseArguments(["-w"]).m_get_data()
            assert options is not None
            assert options.m_http_port == HttpServerConstants.DEFAULT_PORT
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
            assert options.m_http_port == 9123
            assert options.m_http_host == "0.0.0.0"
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
            assert options.m_http_port == 8888
            assert options.m_http_host == "127.0.0.2"
        except Exception:
            raise
        finally:
            pass

    def test_no_gui_alias(self) -> None:
        """--no-gui has no effect but start scripts still pass it."""
        try:
            res = CliArgumentParserService.s_ParseArguments(["--no-gui"])
            assert res.m_is_ok()
            options = res.m_get_data()
            assert options is not None
        except Exception:
            raise
        finally:
            pass

    def test_help_flag_returns_clean_exit(self) -> None:
        """Verify that --help returns a successful result that says so, for a clean exit."""
        try:
            res = CliArgumentParserService.s_ParseArguments(["--help"])
            assert res.m_is_ok()
            options = res.m_get_data()
            assert options is not None and options.m_is_help_shown
            assert res.m_get_message() == "Help requested and displayed"
        except Exception:
            raise
        finally:
            pass

    def test_dev_telemetry_debug_dir_flags_parse(self) -> None:
        """Verify --dev, --telemetry, --debug-dir parse; defaults off; -h stays --http."""
        try:
            default = CliArgumentParserService.s_ParseArguments([]).m_get_data()
            assert default is not None
            assert not default.m_is_dev_mode
            assert not default.m_is_telemetry_trace
            assert default.m_debug_dir is None
            res = CliArgumentParserService.s_ParseArguments(
                ["--dev", "--telemetry", "--debug-dir", "probe_out", "-h", "9001"]
            )
            assert res.m_is_ok()
            options = res.m_get_data()
            assert options is not None
            assert options.m_is_dev_mode
            assert options.m_is_telemetry_trace
            assert options.m_debug_dir == Path("probe_out")
            assert options.m_http_port == 9001
        except Exception:
            raise
        finally:
            pass

    def test_help_text_carries_the_telemetry_risk_notice(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """--help documents --telemetry as experimental and use-at-your-own-risk."""
        try:
            CliArgumentParserService.s_ParseArguments(["--help"])
            out = " ".join(capsys.readouterr().out.split())
            assert DiagnosticsConstants.TELEMETRY_RISK_NOTICE in out
            assert "--telemetry" in out and "--dev" in out
        except Exception:
            raise
        finally:
            pass
