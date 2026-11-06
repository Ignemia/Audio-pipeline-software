"""ResonantAudio application entry point and CLI orchestrator."""

import argparse
import signal
import sys
import time
from typing import ClassVar

from src import AppMetadata
from src.api.server import HttpControlServerService, HttpServerConstants
from src.dsp.base import ServiceResult, StatusCode


class AppLaunchOptions:
    """Immutable data container encapsulating parsed command line launch options."""

    def __init__(
        self,
        enable_http: bool = True,
        http_port: int = HttpServerConstants.DEFAULT_PORT,
        http_host: str = HttpServerConstants.DEFAULT_HOST,
        no_gui: bool = False,
    ) -> None:
        self._enable_http: bool = enable_http
        self._http_port: int = http_port
        self._http_host: str = http_host
        self._no_gui: bool = no_gui

    def is_http_enabled(self) -> bool:
        """Return True if HTTP API server should boot."""
        return self._enable_http

    def get_http_port(self) -> int:
        """Return target HTTP port."""
        return self._http_port

    def get_http_host(self) -> str:
        """Return target HTTP host."""
        return self._http_host

    def is_headless(self) -> bool:
        """Return True if running in headless background mode without desktop GUI."""
        return self._no_gui


class CliArgumentParserService:
    """Parses and validates CLI arguments into an AppLaunchOptions container."""

    @classmethod
    def parse_arguments(cls, args: list[str]) -> ServiceResult[AppLaunchOptions]:
        """Parse raw argv strings into structured AppLaunchOptions."""
        parser = argparse.ArgumentParser(
            prog=AppMetadata.NAME,
            description=f"{AppMetadata.NAME} v{AppMetadata.VERSION} — {AppMetadata.DESCRIPTION}",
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
            help=f"Launch embedded HTTP Control API Server (default port: {HttpServerConstants.DEFAULT_PORT})",
        )

        parser.add_argument(
            "-hh",
            "--http-host",
            dest="http_host",
            type=str,
            default=HttpServerConstants.DEFAULT_HOST,
            help=f"Host network interface for HTTP Server (default: {HttpServerConstants.DEFAULT_HOST})",
        )

        parser.add_argument(
            "-hl",
            "--headless",
            "--no-gui",
            dest="no_gui",
            action="store_true",
            help="Run in headless background daemon mode without opening desktop GUI window",
        )

        try:
            parsed = parser.parse_args(args)
            options = AppLaunchOptions(
                enable_http=True,
                http_port=parsed.http,
                http_host=parsed.http_host,
                no_gui=parsed.no_gui,
            )
            return ServiceResult.ok(options, "Arguments parsed successfully")
        except SystemExit as e:
            if e.code == 0:
                # Normal termination (e.g. --help)
                return ServiceResult(
                    success=True,
                    code=StatusCode.OK,
                    message="Help requested and displayed",
                    data=None,
                )
            return ServiceResult.err(
                f"CLI argument parsing error: exit code {e.code}",
                code=StatusCode.INVALID_PARAMETER,
            )


class ApplicationLauncher:
    """Application boot sequence manager and signal lifecycle handler."""

    _active_instance: ClassVar["ApplicationLauncher | None"] = None

    def __init__(self, options: AppLaunchOptions) -> None:
        self._options: AppLaunchOptions = options
        self._http_server: HttpControlServerService | None = None
        self._running: bool = False
        ApplicationLauncher._active_instance = self

    def get_http_server(self) -> HttpControlServerService | None:
        """Return the HTTP server service instance if initiated."""
        return self._http_server

    def is_running(self) -> bool:
        """Return True if application event loop is running."""
        return self._running

    def start(self) -> ServiceResult[bool]:
        """Start required microservices according to launch options."""
        if self._options.is_http_enabled():
            self._http_server = HttpControlServerService(
                host=self._options.get_http_host(),
                port=self._options.get_http_port(),
            )
            start_res = self._http_server.start()
            if start_res.is_err():
                return start_res

            print(f"[{AppMetadata.NAME}] {start_res.get_message()}")

        self._running = True
        return ServiceResult.ok(True, "Application successfully started")

    def stop(self) -> ServiceResult[bool]:
        """Gracefully stop all microservices."""
        self._running = False
        if self._http_server is not None and self._http_server.is_running():
            stop_res = self._http_server.stop()
            print(f"[{AppMetadata.NAME}] {stop_res.get_message()}")
            return stop_res

        return ServiceResult.ok(True, "Application stopped cleanly")

    def run_blocking(self) -> int:
        """Block the main thread until SIGINT / SIGTERM or stop() is requested."""
        start_res = self.start()
        if start_res.is_err():
            print(f"[{AppMetadata.NAME}] Startup error: {start_res.get_message()}", file=sys.stderr)
            return 1

        # Register signal handlers for clean terminal exit
        def _signal_handler(signum: int, frame: object) -> None:
            print(f"\n[{AppMetadata.NAME}] Signal {signum} received, shutting down...")
            self.stop()

        signal.signal(signal.SIGINT, _signal_handler)
        signal.signal(signal.SIGTERM, _signal_handler)

        if self._options.is_headless():
            print(f"[{AppMetadata.NAME}] Running in headless daemon mode (--no-gui). Press Ctrl+C to terminate.")

        try:
            while self._running:
                time.sleep(0.1)
        except KeyboardInterrupt:
            self.stop()

        return 0


class MainEntryPoint:
    """Main execution class ensuring zero procedural top-level functions."""

    @classmethod
    def execute(cls, raw_argv: list[str]) -> int:
        """Parse arguments and launch application lifecycle."""
        parse_res = CliArgumentParserService.parse_arguments(raw_argv[1:])
        if parse_res.is_err():
            return 2

        options = parse_res.get_data()
        if options is None:
            # Clean exit (e.g. --help displayed)
            return 0

        launcher = ApplicationLauncher(options=options)
        return launcher.run_blocking()


if __name__ == "__main__":
    sys.exit(MainEntryPoint.execute(sys.argv))
