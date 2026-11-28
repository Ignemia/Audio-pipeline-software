"""ResonantAudio application entry point, CLI orchestrator, and Phase 2 composition root."""

import argparse
import signal
import sys
import time
from typing import ClassVar

from src import AppMetadata
from src.api.audio_stream import BrowserAudioStreamService
from src.api.controllers import (
    DeviceController,
    EngineControlController,
    GraphController,
    HealthController,
    RecordingController,
    TelemetryController,
)
from src.api.routes import ApiRouter
from src.api.server import HttpControlServerService, HttpServerConstants
from src.audio.devices import DeviceDiscoveryService
from src.audio.engine import AudioEngineConfig, AudioEngineService
from src.audio.recorder import DualTrackRecorderService
from src.dsp.base import DspBaseConstants, ServiceResult, StatusCode
from src.dsp.graph import AudioGraphService, GraphEdge
from src.dsp.pipeline import AudioPipelineService, PassthroughAudioNode
from src.visualizer.telemetry import TelemetryCollectorService


class DefaultPipelineCatalog:
    """Default node definitions and linear chain edges matching the browser workstation."""

    DEFAULT_NODES: ClassVar[tuple[tuple[str, str], ...]] = (
        ("input", "Mic Input"),
        ("gate", "Noise Gate"),
        ("denoise", "AI Denoise"),
        ("hpf", "High-Pass Filter"),
        ("comp", "Compressor"),
        ("eq", "Graphic EQ"),
        ("limiter", "Peak Limiter"),
        ("output", "Virtual Output"),
    )
    OPTIONAL_NODES: ClassVar[tuple[tuple[str, str], ...]] = (
        ("anc_input", "ANC Mic Input"),
        ("anc_filter", "ANC Filter"),
    )

    @classmethod
    def build_default_graph(cls) -> AudioGraphService:
        """Instantiate an AudioGraphService populated with the default linear vocal chain."""
        graph = AudioGraphService()
        for node_id, display_name in cls.DEFAULT_NODES:
            graph.register_node(PassthroughAudioNode(node_id=node_id, name=display_name))
        for node_id, display_name in cls.OPTIONAL_NODES:
            graph.register_node(PassthroughAudioNode(node_id=node_id, name=display_name))

        edges = [
            GraphEdge(cls.DEFAULT_NODES[i][0], cls.DEFAULT_NODES[i + 1][0])
            for i in range(len(cls.DEFAULT_NODES) - 1)
        ]
        graph.replace_edges(edges)
        return graph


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
        except SystemExit as exc:
            if exc.code == 0:
                return ServiceResult(
                    success=True,
                    code=StatusCode.OK,
                    message="Help requested and displayed",
                    data=None,
                )
            return ServiceResult.err(
                f"CLI argument parsing error: exit code {exc.code}",
                code=StatusCode.INVALID_PARAMETER,
            )


class ApplicationLauncher:
    """Application boot sequence manager, dependency composition root, and signal lifecycle handler."""

    _active_instance: ClassVar["ApplicationLauncher | None"] = None

    def __init__(self, options: AppLaunchOptions) -> None:
        self._options: AppLaunchOptions = options
        self._discovery: DeviceDiscoveryService = DeviceDiscoveryService()
        self._graph: AudioGraphService = DefaultPipelineCatalog.build_default_graph()
        self._pipeline: AudioPipelineService = AudioPipelineService(graph_service=self._graph)
        self._telemetry: TelemetryCollectorService = TelemetryCollectorService()
        self._browser_stream: BrowserAudioStreamService = BrowserAudioStreamService()
        self._recorder: DualTrackRecorderService = DualTrackRecorderService()
        self._engine: AudioEngineService = AudioEngineService(
            pipeline=self._pipeline,
            telemetry=self._telemetry,
            browser_stream=self._browser_stream,
            recorder=self._recorder,
            config=AudioEngineConfig(),
        )
        self._api_router: ApiRouter = ApiRouter()
        self._recording_controller: RecordingController = RecordingController(
            recorder=self._recorder,
            engine=self._engine,
            pipeline=self._pipeline,
            browser_stream=self._browser_stream,
        )
        self._wire_api_controllers()

        self._http_server: HttpControlServerService | None = None
        self._running: bool = False
        ApplicationLauncher._active_instance = self

    def _wire_api_controllers(self) -> bool:
        """Register all Phase 2 REST controllers onto the shared ApiRouter."""
        HealthController(engine=self._engine).register_routes(self._api_router)
        DeviceController(discovery=self._discovery).register_routes(self._api_router)
        EngineControlController(
            engine=self._engine,
            discovery=self._discovery,
            pipeline=self._pipeline,
            recorder=self._recorder,
            browser_stream=self._browser_stream,
        ).register_routes(self._api_router)
        GraphController(graph=self._graph, pipeline=self._pipeline).register_routes(self._api_router)
        TelemetryController(telemetry=self._telemetry).register_routes(self._api_router)
        self._recording_controller.register_routes(self._api_router)
        return True

    def get_http_server(self) -> HttpControlServerService | None:
        """Return the HTTP server service instance if initiated."""
        return self._http_server

    def get_audio_engine(self) -> AudioEngineService:
        """Return composed real-time AudioEngineService."""
        return self._engine

    def is_running(self) -> bool:
        """Return True if application event loop is running."""
        return self._running

    def start(self) -> ServiceResult[bool]:
        """Scan devices and start HTTP control server according to launch options."""
        self._discovery.scan_devices(force_refresh=False)
        def_in = self._discovery.get_default_input().get_data()
        if def_in is not None:
            std_rate = DspBaseConstants.DEFAULT_SAMPLE_RATE
            in_rate = std_rate if def_in.supports_rate(std_rate) else (
                def_in.get_supported_rates()[0] if def_in.get_supported_rates() else std_rate
            )
            self._engine.reconfigure(
                AudioEngineConfig(
                    input_device_index=def_in.get_index(),
                    sample_rate=std_rate,
                    input_sample_rate=in_rate,
                )
            )

        if self._options.is_http_enabled():
            self._http_server = HttpControlServerService(
                host=self._options.get_http_host(),
                port=self._options.get_http_port(),
                api_router=self._api_router,
                browser_audio_stream=self._browser_stream,
                recording_controller=self._recording_controller,
            )
            start_res = self._http_server.start()
            if start_res.is_err():
                return start_res

            print(f"[{AppMetadata.NAME}] {start_res.get_message()}")
            print(
                f"[{AppMetadata.NAME}] Open Workstation: {self._http_server.get_server_url()}/"
                f"  |  A/B Filter Review: {self._http_server.get_server_url()}/review.html"
            )

        self._running = True
        return ServiceResult.ok(True, "Application successfully started")

    def stop(self) -> ServiceResult[bool]:
        """Gracefully stop recordings, audio engine, and HTTP server."""
        self._running = False
        if self._recorder.is_recording():
            self._recorder.stop_recording()
        if self._engine.is_running():
            self._engine.stop()
        if self._http_server is not None and self._http_server.is_running():
            stop_res = self._http_server.stop()
            print(f"[{AppMetadata.NAME}] {stop_res.get_message()}")
            return stop_res

        return ServiceResult.ok(True, "Application stopped cleanly")

    def run_blocking(self) -> int:
        """Block the main thread until SIGINT / SIGTERM or stop() is requested."""
        start_res = self.start()
        if start_res.is_err():
            print(
                f"[{AppMetadata.NAME}] Startup error: {start_res.get_message()}",
                file=sys.stderr,
            )
            return 1

        def _signal_handler(signum: int, _frame: object) -> bool:
            print(f"\n[{AppMetadata.NAME}] Signal {signum} received, shutting down...")
            self.stop()
            return True

        signal.signal(signal.SIGINT, _signal_handler)  # type: ignore[arg-type]
        signal.signal(signal.SIGTERM, _signal_handler)  # type: ignore[arg-type]

        if self._options.is_headless():
            print(
                f"[{AppMetadata.NAME}] Running in headless daemon mode (--no-gui). Press Ctrl+C to terminate."
            )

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
            return 0

        launcher = ApplicationLauncher(options=options)
        return launcher.run_blocking()


if __name__ == "__main__":
    sys.exit(MainEntryPoint.execute(sys.argv))
