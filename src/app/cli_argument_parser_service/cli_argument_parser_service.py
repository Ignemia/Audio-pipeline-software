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
        """Parse raw argv strings into structured AppLaunchOptions."""
        try:
            parser = argparse.ArgumentParser(
                prog=AppMetadata.NAME,
                description=(
                    f"{AppMetadata.NAME} v{AppMetadata.VERSION} — {AppMetadata.DESCRIPTION}"
                ),
                add_help=False,
            )

            parser.add_argument(
                "--help",
                action="help",
                help="Show this help message and exit",
            )

            parser.add_argument(
                "-w",
                "-h",
                "--http",
                dest="http",
                nargs="?",
                const=HttpServerConstants.DEFAULT_PORT,
                type=int,
                default=HttpServerConstants.DEFAULT_PORT,
                help=(
                    "Launch embedded HTTP Control API Server "
                    f"(default port: {HttpServerConstants.DEFAULT_PORT})"
                ),
            )

            parser.add_argument(
                "-hh",
                "--http-host",
                dest="http_host",
                type=str,
                default=HttpServerConstants.DEFAULT_HOST,
                help=(
                    "Host network interface for HTTP Server "
                    f"(default: {HttpServerConstants.DEFAULT_HOST})"
                ),
            )

            parser.add_argument(
                "-hl",
                "--headless",
                "--no-gui",
                dest="no_gui",
                action="store_true",
                help="Run in headless background daemon mode without opening desktop GUI window",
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

            try:
                parsed = parser.parse_args(args)
                cfg_dir = Path(parsed.config_dir) if parsed.config_dir else None
                dbg_dir = Path(parsed.debug_dir) if parsed.debug_dir else None
                env_mode = (
                    RuntimeEnvironmentMode.IMPLEMENTED_ONLY
                    if bool(parsed.test_env)
                    else RuntimeEnvironmentMode.FULL_WORKSTATION
                )
                options = AppLaunchOptions(
                    enable_http=True,
                    http_port=parsed.http,
                    http_host=parsed.http_host,
                    no_gui=parsed.no_gui,
                    config_dir=cfg_dir,
                    no_persist=bool(parsed.no_persist),
                    environment_mode=env_mode,
                    dev_mode=bool(parsed.dev),
                    telemetry_trace=bool(parsed.telemetry),
                    debug_dir=dbg_dir,
                )
                return ServiceResult.s_Ok(options, "Arguments parsed successfully")
            except SystemExit as exc:
                if exc.code == 0:
                    return ServiceResult(
                        success=True,
                        code=StatusCode.OK,
                        message="Help requested and displayed",
                        data=None,
                    )
                return ServiceResult.s_Err(
                    f"CLI argument parsing error: exit code {exc.code}",
                    code=StatusCode.INVALID_PARAMETER,
                )
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Failed to parse CLI arguments: {exc}",
                code=StatusCode.INVALID_PARAMETER,
            )
        finally:
            pass
