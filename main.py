"""ResonantAudio application entry point, CLI orchestrator, and Phase 2 composition root."""

import argparse
from pathlib import Path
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
    SettingsController,
    TelemetryController,
)
from src.api.routes import ApiRouter
from src.api.server import HttpControlServerService, HttpServerConstants
from src.audio.devices import DeviceDiscoveryService
from src.audio.engine import AudioEngineConfig, AudioEngineService
from src.audio.recorder import DualTrackRecorderService, RecorderConstants
from src.config.environment import (
    EnvironmentConstants,
    RuntimeEnvironmentMode,
    RuntimeEnvironmentPolicy,
)
from src.config.state_store import (
    PipelineStateStoreService,
    SettingsRuntimeHydrator,
    StateStoreJsonKeys,
)
from src.config.storage import (
    InMemorySettingsRepository,
    ISettingsRepository,
    LocalJsonSettingsRepository,
    SettingsPathResolver,
)
from src.dsp.aec import EchoCancellationNode
from src.dsp.base import AudioNode, NodeImplementationStatus, ServiceResult, StatusCode
from src.dsp.gate import NoiseGateNode
from src.dsp.graph import AudioGraphService, GraphEdge
from src.dsp.io_nodes import MicInputNode, VirtualOutputNode
from src.dsp.pipeline import AudioPipelineService, PassthroughAudioNode
from src.visualizer.telemetry import TelemetryCollectorService


class LauncherConstants:
    """CLI argument flags, help strings, and launcher diagnostic constants."""

    FLAG_CONFIG_DIR: str = "--config-dir"
    DEST_CONFIG_DIR: str = "config_dir"
    HELP_CONFIG_DIR: str = "Custom directory path for local user settings.json persistence"
    FLAG_NO_PERSIST: str = "--no-persist"
    DEST_NO_PERSIST: str = "no_persist"
    HELP_NO_PERSIST: str = (
        "Run with ephemeral in-memory settings without reading or writing disk"
    )
    FLAG_TEST_ENV: str = EnvironmentConstants.CLI_FLAG_TEST_ENV
    FLAG_IMPLEMENTED_ONLY: str = EnvironmentConstants.CLI_FLAG_IMPLEMENTED_ONLY
    DEST_TEST_ENV: str = "test_env"
    HELP_TEST_ENV: str = (
        "Launch isolated implemented-only testing environment (locks unimplemented DSP stubs)"
    )
    MSG_SETTINGS_LOAD_ERR: str = "Settings load warning"
    MSG_SETTINGS_STORAGE: str = "Settings storage"
    MSG_ENV_MODE: str = "Environment mode"


class DefaultPipelineCatalog:
    """Default node definitions and linear chain edges matching the browser workstation."""

    DEFAULT_NODES: ClassVar[tuple[tuple[str, str], ...]] = (
        ("input", "Mic Input"),
        ("aec", "Echo Cancellation"),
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
    IMPLEMENTATION_MATRIX: ClassVar[dict[str, NodeImplementationStatus]] = {
        "input": NodeImplementationStatus.IMPLEMENTED,
        "gate": NodeImplementationStatus.IMPLEMENTED,
        "aec": NodeImplementationStatus.IMPLEMENTED,
        "denoise": NodeImplementationStatus.PASSTHROUGH_STUB,
        "hpf": NodeImplementationStatus.PASSTHROUGH_STUB,
        "comp": NodeImplementationStatus.PASSTHROUGH_STUB,
        "eq": NodeImplementationStatus.PASSTHROUGH_STUB,
        "limiter": NodeImplementationStatus.PASSTHROUGH_STUB,
        "output": NodeImplementationStatus.IMPLEMENTED,
        "anc_input": NodeImplementationStatus.PASSTHROUGH_STUB,
        "anc_filter": NodeImplementationStatus.PASSTHROUGH_STUB,
    }

    @classmethod
    def get_implementation_status(cls, node_id: str) -> NodeImplementationStatus:
        """Return configured implementation status for a catalog node ID."""
        return cls.IMPLEMENTATION_MATRIX.get(
            node_id,
            NodeImplementationStatus.PASSTHROUGH_STUB,
        )

    @classmethod
    def create_node_for_id(
        cls,
        node_id: str,
        display_name: str,
        impl_status: NodeImplementationStatus,
    ) -> AudioNode:
        """Instantiate concrete DSP implementation class for implemented nodes, else stub."""
        if node_id == "input":
            return MicInputNode(node_id=node_id, name=display_name, implementation_status=impl_status)
        if node_id == "output":
            return VirtualOutputNode(node_id=node_id, name=display_name, implementation_status=impl_status)
        if node_id == "gate":
            return NoiseGateNode(node_id=node_id, name=display_name, implementation_status=impl_status)
        if node_id == "aec":
            return EchoCancellationNode(node_id=node_id, name=display_name, implementation_status=impl_status)
        return PassthroughAudioNode(
            node_id=node_id,
            name=display_name,
            implementation_status=impl_status,
        )

    @classmethod
    def build_graph(
        cls,
        env_mode: RuntimeEnvironmentMode = RuntimeEnvironmentMode.FULL_WORKSTATION,
        env_policy: RuntimeEnvironmentPolicy | None = None,
    ) -> AudioGraphService:
        """Instantiate an AudioGraphService for full workstation or implemented-only testing."""
        graph = AudioGraphService()
        policy = env_policy if env_policy is not None else RuntimeEnvironmentPolicy(mode=env_mode)
        policy.clear_catalog_tracking()

        all_specs = (*cls.DEFAULT_NODES, *cls.OPTIONAL_NODES)
        default_order_ids: list[str] = []
        for node_id, display_name in all_specs:
            impl_status = cls.get_implementation_status(node_id)
            policy.register_catalog_node(node_id, display_name, impl_status)
            if (
                env_mode == RuntimeEnvironmentMode.IMPLEMENTED_ONLY
                and impl_status != NodeImplementationStatus.IMPLEMENTED
            ):
                continue
            graph.register_node(cls.create_node_for_id(node_id, display_name, impl_status))
            if any(nid == node_id for nid, _ in cls.DEFAULT_NODES):
                default_order_ids.append(node_id)

        if env_mode == RuntimeEnvironmentMode.IMPLEMENTED_ONLY:
            edges = policy.build_default_edges(
                tuple(default_order_ids),
                cls.DEFAULT_NODES[0][0],
                cls.DEFAULT_NODES[-1][0],
            )
        else:
            edges = [
                GraphEdge(cls.DEFAULT_NODES[i][0], cls.DEFAULT_NODES[i + 1][0])
                for i in range(len(cls.DEFAULT_NODES) - 1)
            ]
        graph.replace_edges(edges)
        return graph

    @classmethod
    def build_default_graph(cls) -> AudioGraphService:
        """Instantiate an AudioGraphService populated with the full default linear vocal chain."""
        return cls.build_graph(env_mode=RuntimeEnvironmentMode.FULL_WORKSTATION)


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
    ) -> None:
        self._enable_http: bool = enable_http
        self._http_port: int = http_port
        self._http_host: str = http_host
        self._no_gui: bool = no_gui
        self._config_dir: Path | None = config_dir
        self._no_persist: bool = no_persist
        self._environment_mode: RuntimeEnvironmentMode = environment_mode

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

    def get_config_dir(self) -> Path | None:
        """Return custom configuration directory override if provided."""
        return self._config_dir

    def is_no_persist(self) -> bool:
        """Return True if disk settings persistence is disabled (in-memory only)."""
        return self._no_persist

    def get_environment_mode(self) -> RuntimeEnvironmentMode:
        """Return selected RuntimeEnvironmentMode."""
        return self._environment_mode

    def is_test_env(self) -> bool:
        """Return True when launched in implemented-only testing environment."""
        return self._environment_mode == RuntimeEnvironmentMode.IMPLEMENTED_ONLY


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

        try:
            parsed = parser.parse_args(args)
            cfg_dir = Path(parsed.config_dir) if parsed.config_dir else None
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

    def __init__(
        self,
        options: AppLaunchOptions,
        discovery: DeviceDiscoveryService | None = None,
    ) -> None:
        self._options: AppLaunchOptions = options
        self._discovery: DeviceDiscoveryService = (
            discovery if discovery is not None else DeviceDiscoveryService()
        )
        self._env_policy: RuntimeEnvironmentPolicy = RuntimeEnvironmentPolicy(
            mode=options.get_environment_mode()
        )
        self._graph: AudioGraphService = DefaultPipelineCatalog.build_graph(
            env_mode=options.get_environment_mode(),
            env_policy=self._env_policy,
        )
        self._pipeline: AudioPipelineService = AudioPipelineService(graph_service=self._graph)
        self._telemetry: TelemetryCollectorService = TelemetryCollectorService()
        self._browser_stream: BrowserAudioStreamService = BrowserAudioStreamService()
        repo_root = Path(__file__).resolve().parent
        recordings_dir = (
            (repo_root / RecorderConstants.RECORDINGS_REL_DIR / EnvironmentConstants.TEST_ENV_RECORDINGS_SUBDIR)
            if options.is_test_env()
            else (repo_root / RecorderConstants.RECORDINGS_REL_DIR)
        )
        self._recorder: DualTrackRecorderService = DualTrackRecorderService(
            storage_dir=recordings_dir,
            environment_mode=options.get_environment_mode().value,
        )
        self._engine: AudioEngineService = AudioEngineService(
            pipeline=self._pipeline,
            telemetry=self._telemetry,
            browser_stream=self._browser_stream,
            recorder=self._recorder,
            config=AudioEngineConfig(),
        )
        effective_config_dir = options.get_config_dir()
        if effective_config_dir is None and options.is_test_env():
            effective_config_dir = (
                SettingsPathResolver.resolve_config_dir()
                / EnvironmentConstants.TEST_ENV_CONFIG_SUBDIR
            )
        self._settings_repo: ISettingsRepository = (
            InMemorySettingsRepository()
            if options.is_no_persist()
            else LocalJsonSettingsRepository(config_dir=effective_config_dir)
        )
        self._state_store: PipelineStateStoreService = PipelineStateStoreService(
            repository=self._settings_repo,
            env_policy=self._env_policy,
            graph=self._graph,
        )
        self._hydrator: SettingsRuntimeHydrator = SettingsRuntimeHydrator(
            discovery=self._discovery,
            graph=self._graph,
            pipeline=self._pipeline,
            engine=self._engine,
            env_policy=self._env_policy,
        )
        self._api_router: ApiRouter = ApiRouter()
        self._recording_controller: RecordingController = RecordingController(
            recorder=self._recorder,
            engine=self._engine,
            pipeline=self._pipeline,
            browser_stream=self._browser_stream,
            discovery=self._discovery,
        )
        self._wire_api_controllers()

        self._http_server: HttpControlServerService | None = None
        self._running: bool = False
        ApplicationLauncher._active_instance = self

    def _wire_api_controllers(self) -> bool:
        """Register all REST controllers onto the shared ApiRouter."""
        HealthController(engine=self._engine).register_routes(self._api_router)
        DeviceController(
            discovery=self._discovery,
            loopback_service=self._engine.get_loopback_service(),
        ).register_routes(self._api_router)
        EngineControlController(
            engine=self._engine,
            discovery=self._discovery,
            pipeline=self._pipeline,
            recorder=self._recorder,
            browser_stream=self._browser_stream,
            state_store=self._state_store,
            env_policy=self._env_policy,
        ).register_routes(self._api_router)
        GraphController(
            graph=self._graph,
            pipeline=self._pipeline,
            state_store=self._state_store,
            env_policy=self._env_policy,
            engine=self._engine,
        ).register_routes(self._api_router)
        TelemetryController(telemetry=self._telemetry).register_routes(self._api_router)
        SettingsController(
            state_store=self._state_store,
            hydrator=self._hydrator,
            graph=self._graph,
            env_policy=self._env_policy,
        ).register_routes(self._api_router)
        self._recording_controller.register_routes(self._api_router)
        return True

    def get_http_server(self) -> HttpControlServerService | None:
        """Return the HTTP server service instance if initiated."""
        return self._http_server

    def get_audio_engine(self) -> AudioEngineService:
        """Return composed real-time AudioEngineService."""
        return self._engine

    def get_state_store(self) -> PipelineStateStoreService:
        """Return composed PipelineStateStoreService."""
        return self._state_store

    def get_environment_policy(self) -> RuntimeEnvironmentPolicy:
        """Return active RuntimeEnvironmentPolicy."""
        return self._env_policy

    def is_running(self) -> bool:
        """Return True if application event loop is running."""
        return self._running

    def start(self) -> ServiceResult[bool]:
        """Scan devices, hydrate saved user settings, and start HTTP control server."""
        self._discovery.scan_devices(force_refresh=False)
        init_res = self._state_store.initialize()
        if init_res.is_err():
            warn_msg = f"{LauncherConstants.MSG_SETTINGS_LOAD_ERR}: {init_res.get_message()}"
            self._state_store.add_warning(warn_msg)
            print(f"[{AppMetadata.NAME}] {warn_msg}", file=sys.stderr)
        hyd_res = self._hydrator.hydrate_runtime(self._state_store.get_document_snapshot())
        hyd_data = hyd_res.get_data()
        if isinstance(hyd_data, dict):
            raw_warnings = hyd_data.get(StateStoreJsonKeys.WARNINGS)
            if isinstance(raw_warnings, list):
                for warn in raw_warnings:
                    self._state_store.add_warning(str(warn))
        storage_loc = self._settings_repo.get_location_descriptor()
        print(f"[{AppMetadata.NAME}] {LauncherConstants.MSG_SETTINGS_STORAGE}: {storage_loc}")
        env_label = (
            EnvironmentConstants.LABEL_IMPLEMENTED_ONLY
            if self._env_policy.is_implemented_only()
            else EnvironmentConstants.LABEL_FULL_WORKSTATION
        )
        print(f"[{AppMetadata.NAME}] {LauncherConstants.MSG_ENV_MODE}: {env_label}")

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
        """Gracefully stop recordings, audio engine, HTTP server, and flush settings."""
        self._running = False
        if self._recorder.is_recording():
            self._recorder.stop_recording()
        if self._engine.is_running():
            self._engine.stop()
        stop_res: ServiceResult[bool] | None = None
        if self._http_server is not None and self._http_server.is_running():
            stop_res = self._http_server.stop()
            print(f"[{AppMetadata.NAME}] {stop_res.get_message()}")
        self._state_store.shutdown()
        if stop_res is not None:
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
