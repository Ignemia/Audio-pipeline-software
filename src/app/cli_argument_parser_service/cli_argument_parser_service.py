"""Parses and validates CLI arguments into an AppLaunchOptions container."""

import argparse
from pathlib import Path

from src import AppMetadata
from src.api import HttpServerConstants
from src.app.app_launch_options import AppLaunchOptions
from src.app.launcher_constants import LauncherConstants
from src.config import RuntimeEnvironmentMode
from src.diagnostics import DiagnosticsConstants
from src.dsp_core import ServiceResult, StatusCode


class CliArgumentParserService:
    """Parses and validates CLI arguments into an AppLaunchOptions container."""

    @staticmethod
    def s_ParseArguments(args: list[str]) -> ServiceResult[AppLaunchOptions]:
        """Parse raw argv strings into structured AppLaunchOptions.

        After --help the result is OK and its options say that the help was shown.
        """
        try:
            parser = CliArgumentParserService.c_BuildParser()
            try:
                parsed = parser.parse_args(args)
                if not HttpServerConstants.MIN_PORT <= parsed.http <= HttpServerConstants.MAX_PORT:
                    parser.error(LauncherConstants.MSG_PORT_RANGE.format(port=parsed.http))
            except SystemExit as exc:
                if exc.code == 0:
                    shown = AppLaunchOptions(m_is_help_shown=True)
                    return ServiceResult.s_Ok(shown, "Help requested and displayed")
                return ServiceResult.s_Err(
                    f"CLI argument parsing error: exit code {exc.code}",
                    code=StatusCode.INVALID_PARAMETER,
                )
            options = CliArgumentParserService.c_ToOptions(parsed)
            return ServiceResult.s_Ok(options, "Arguments parsed successfully")
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Failed to parse CLI arguments: {exc}",
                code=StatusCode.INVALID_PARAMETER,
            )
        finally:
            pass

    @staticmethod
    def c_BuildParser() -> argparse.ArgumentParser:
        """Return the parser with every flag of the app."""
        try:
            parser = argparse.ArgumentParser(
                prog=AppMetadata.NAME,
                description=(
                    f"{AppMetadata.NAME} v{AppMetadata.VERSION} — {AppMetadata.DESCRIPTION}"
                ),
                add_help=False,
            )

            parser.add_argument(
                LauncherConstants.FLAG_HELP,
                action="help",
                help=LauncherConstants.HELP_HELP,
            )

            parser.add_argument(
                LauncherConstants.FLAG_HTTP_WEB,
                LauncherConstants.FLAG_HTTP_SHORT,
                LauncherConstants.FLAG_HTTP,
                dest=LauncherConstants.DEST_HTTP,
                nargs="?",
                const=HttpServerConstants.DEFAULT_PORT,
                type=int,
                default=HttpServerConstants.DEFAULT_PORT,
                help=LauncherConstants.HELP_HTTP,
            )

            parser.add_argument(
                LauncherConstants.FLAG_HTTP_HOST_SHORT,
                LauncherConstants.FLAG_HTTP_HOST,
                dest=LauncherConstants.DEST_HTTP_HOST,
                type=str,
                default=HttpServerConstants.DEFAULT_HOST,
                help=LauncherConstants.HELP_HTTP_HOST,
            )

            parser.add_argument(
                LauncherConstants.FLAG_HEADLESS_SHORT,
                LauncherConstants.FLAG_HEADLESS,
                LauncherConstants.FLAG_NO_GUI,
                dest=LauncherConstants.DEST_NO_GUI,
                action="store_true",
                help=LauncherConstants.HELP_NO_GUI,
            )

            parser.add_argument(
                LauncherConstants.FLAG_CONFIG_DIR,
                dest=LauncherConstants.DEST_CONFIG_DIR,
                type=str,
                default=None,
                help=LauncherConstants.HELP_CONFIG_DIR,
            )

            parser.add_argument(
                LauncherConstants.FLAG_NO_PERSIST,
                dest=LauncherConstants.DEST_NO_PERSIST,
                action="store_true",
                help=LauncherConstants.HELP_NO_PERSIST,
            )

            parser.add_argument(
                LauncherConstants.FLAG_TEST_ENV,
                LauncherConstants.FLAG_IMPLEMENTED_ONLY,
                dest=LauncherConstants.DEST_TEST_ENV,
                action="store_true",
                help=LauncherConstants.HELP_TEST_ENV,
            )

            parser.add_argument(
                DiagnosticsConstants.FLAG_DEV,
                dest=DiagnosticsConstants.DEST_DEV,
                action="store_true",
                help=DiagnosticsConstants.HELP_DEV,
            )

            parser.add_argument(
                DiagnosticsConstants.FLAG_TELEMETRY,
                dest=DiagnosticsConstants.DEST_TELEMETRY,
                action="store_true",
                help=DiagnosticsConstants.HELP_TELEMETRY,
            )

            parser.add_argument(
                DiagnosticsConstants.FLAG_DEBUG_DIR,
                dest=DiagnosticsConstants.DEST_DEBUG_DIR,
                type=str,
                default=None,
                help=DiagnosticsConstants.HELP_DEBUG_DIR,
            )

            return parser
        except Exception as exc:
            raise RuntimeError(f"No argument parser: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_ToOptions(parsed: argparse.Namespace) -> AppLaunchOptions:
        """Return the launch options of the parsed arguments."""
        try:
            environment_mode = (
                RuntimeEnvironmentMode.IMPLEMENTED_ONLY
                if bool(parsed.test_env)
                else RuntimeEnvironmentMode.FULL_WORKSTATION
            )
            return AppLaunchOptions(
                m_is_http_enabled=True,
                m_http_port=parsed.http,
                m_http_host=parsed.http_host,
                m_is_headless=parsed.no_gui,
                m_config_dir=Path(parsed.config_dir) if parsed.config_dir else None,
                m_is_no_persist=bool(parsed.no_persist),
                m_environment_mode=environment_mode,
                m_is_dev_mode=bool(parsed.dev),
                m_is_telemetry_trace=bool(parsed.telemetry),
                m_debug_dir=Path(parsed.debug_dir) if parsed.debug_dir else None,
            )
        except Exception as exc:
            raise RuntimeError(f"No launch options: {exc}") from exc
        finally:
            pass
