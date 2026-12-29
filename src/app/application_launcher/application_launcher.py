"""Application boot sequence manager, composition root, and signal lifecycle handler."""

import signal
import threading
import time

from src.api import (
    ApiRouter,
    DeviceController,
    EngineControlController,
    GraphController,
    HealthController,
    HostOriginGuard,
    HttpControlServerService,
    OutputRoutingController,
    RecordingController,
    SpectrumStreamService,
    TelemetryController,
    TelemetryStreamService,
    VadHealthReporter,
    VadHookBroadcasterService,
)
from src.app.app_launch_options import AppLaunchOptions
from src.app.application_launcher.utils import App_Freeze_Startup_Heap
from src.app.chain_delay_reporter import ChainDelayReporter
from src.app.console_notice import ConsoleNotice
from src.app.default_pipeline_catalog import DefaultPipelineCatalog
from src.app.denoise_api_wiring import DenoiseApiWiring
from src.app.diagnostics_bootstrapper import DiagnosticsBootstrapper
from src.app.enums import AppExitCode
from src.app.launch_storage_factory import LaunchStorageFactory
from src.app.launcher_constants import LauncherConstants
from src.app.settings_api_wiring import SettingsApiWiring
from src.app.spectrum_bootstrapper import SpectrumBootstrapper
from src.app.speech_gate_api_wiring import SpeechGateApiWiring
from src.app.start_failure_reporter import StartFailureReporter
from src.app.voice_delay_reporter import VoiceDelayReporter
from src.audio import (
    AudioEngineConfig,
    AudioEngineService,
    BrowserAudioStreamService,
    DeviceDiscoveryService,
    DualTrackRecorderService,
    IAudioStreamFactory,
    InputReconnectConstants,
    InputReconnectPass,
    ReconnectSupervisor,
)
from src.common import RepositoryRoot
from src.config import (
    EnvironmentConstants,
    ISettingsRepository,
    PipelineStateStoreService,
    RuntimeEnvironmentPolicy,
    SettingsRuntimeHydrator,
    StateStoreJsonKeys,
)
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_graph import AudioGraphService, AudioPipelineService
from src.visualizer import TelemetryCollectorService


class ApplicationLauncher:
    """Application boot sequence manager, composition root, and signal lifecycle handler."""

    def __init__(
        self,
        options: AppLaunchOptions,
        discovery: DeviceDiscoveryService | None = None,
        stream_factory: IAudioStreamFactory | None = None,
    ) -> None:
        """Compose discovery, graph, pipeline, engine, state store, controllers, and server.

        stream_factory replaces the sounddevice factory (tests pass a mock, because m_start opens
        the microphone stream).
        """
        try:
            self.__m_options: AppLaunchOptions = options
            repo_root = RepositoryRoot.s_Find()
            self.__m_diagnostics: DiagnosticsBootstrapper = DiagnosticsBootstrapper(
                options, repo_root
            )
            self.__m_diagnostics.m_configure()
            self.__m_discovery: DeviceDiscoveryService = (
                discovery if discovery is not None else DeviceDiscoveryService()
            )
            self.__m_env_policy: RuntimeEnvironmentPolicy = RuntimeEnvironmentPolicy(
                mode=options.m_environment_mode
            )
            DefaultPipelineCatalog.s_RegisterCatalog(self.__m_env_policy)
            self.__m_graph: AudioGraphService = DefaultPipelineCatalog.s_BuildGraph(
                self.__m_env_policy
            )
            self.__m_pipeline: AudioPipelineService = AudioPipelineService(
                graph_service=self.__m_graph
            )
            self.m_telemetry: TelemetryCollectorService = TelemetryCollectorService()
            self.__m_telemetry_stream: TelemetryStreamService = TelemetryStreamService(
                source=self.m_telemetry
            )
            self.__m_spectrum_stream: SpectrumStreamService = SpectrumBootstrapper.s_Build(
                self.__m_pipeline
            )
            self.__m_origin_guard: HostOriginGuard = HostOriginGuard.s_Build(
                options.m_http_host
            )
            self.__m_browser_stream: BrowserAudioStreamService = BrowserAudioStreamService()
            storage = LaunchStorageFactory(options, repo_root)
            self.m_recorder: DualTrackRecorderService = DualTrackRecorderService(
                storage_dir=storage.m_get_recordings_dir(),
                environment_mode=options.m_environment_mode,
            )
            self.__m_engine: AudioEngineService = AudioEngineService(
                pipeline=self.__m_pipeline,
                telemetry=self.m_telemetry,
                browser_stream=self.__m_browser_stream,
                recorder=self.m_recorder,
                stream_factory=stream_factory,
                config=AudioEngineConfig(),
            )
            self.__m_vad_hook: VadHookBroadcasterService = SpeechGateApiWiring.s_BuildHook(
                self.__m_pipeline, self.__m_engine
            )
            self.__m_diagnostics.m_attach_engine(
                self.__m_engine,
                self.__m_engine.m_output_bus.m_get_statuses,
                lambda: self.__m_state_store.m_get_document_snapshot()
                .m_get_global_settings()
                .m_get_device_facts(),
            )
            self.__m_settings_repo: ISettingsRepository = storage.m_create_settings_repository()
            self.__m_state_store: PipelineStateStoreService = PipelineStateStoreService(
                repository=self.__m_settings_repo,
                env_policy=self.__m_env_policy,
                graph=self.__m_graph,
            )
            self.__m_hydrator: SettingsRuntimeHydrator = SettingsRuntimeHydrator(
                discovery=self.__m_discovery,
                graph=self.__m_graph,
                pipeline=self.__m_pipeline,
                engine=self.__m_engine,
                env_policy=self.__m_env_policy,
            )
            self.__m_api_router: ApiRouter = ApiRouter()
            self.__m_recording_controller: RecordingController = RecordingController(
                recorder=self.m_recorder,
                engine=self.__m_engine,
                pipeline=self.__m_pipeline,
                discovery=self.__m_discovery,
            )
            # One write gate for routing writes, settings replace/reset/import, device refresh
            # and reconnect, so they never interleave across HTTP request threads.
            self.__m_write_lock: threading.RLock = threading.RLock()
            self.__m_output_routing: OutputRoutingController = OutputRoutingController(
                engine=self.__m_engine,
                discovery=self.__m_discovery,
                state_store=self.__m_state_store,
                write_lock=self.__m_write_lock,
            )
            self.__m_reconnect: ReconnectSupervisor = ReconnectSupervisor(
                self.__m_output_routing.m_retry_failed
            )
            self.__m_input_pass: InputReconnectPass = InputReconnectPass(
                engine=self.__m_engine,
                discovery=self.__m_discovery,
                get_saved_mic_name=lambda: self.__m_state_store.m_get_document_snapshot()
                .m_get_global_settings()
                .m_get_input_device_name(),
                run_refresh=self.__m_output_routing.m_run_refresh,
                is_shut_down=self.__m_output_routing.m_is_shut_down,
                write_lock=self.__m_write_lock,
            )
            self.__m_input_reconnect: ReconnectSupervisor = ReconnectSupervisor(
                self.__m_input_pass.m_run, thread_name=InputReconnectConstants.THREAD_NAME
            )
            self.__m_routes_wired: bool = self.__m_wire_api_controllers()
            self.__m_diagnostics.m_attach_probes(
                self.m_telemetry,
                self.__m_pipeline,
                lambda: {
                    "settings": self.__m_state_store.m_get_state_dict(),
                    "engine": self.__m_engine.m_get_config().m_to_dict(),
                    "test_env": options.m_is_test_env(),
                },
                lambda: self.__m_engine.m_get_config().m_get_sample_rate(),
                self.__m_api_router,
                self.__m_origin_guard,
            )

            self.__m_http_server: HttpControlServerService | None = None
            self.__m_running: bool = False
        except Exception:
            raise
        finally:
            pass

    def __m_wire_api_controllers(self) -> bool:
        """Register all REST controllers onto the shared ApiRouter."""
        try:
            voice_delay = VoiceDelayReporter(
                ChainDelayReporter(self.__m_graph),
                self.__m_engine,
                self.m_telemetry,
            )
            router = self.__m_api_router
            registered = [
                HealthController(
                    engine=self.__m_engine,
                    vad_reporter=VadHealthReporter(self.__m_pipeline.m_get_voice_activity_sources),
                ).m_register_routes(router),
                DenoiseApiWiring.s_Register(router, self.__m_graph),
                SpeechGateApiWiring.s_Register(
                    router,
                    self.__m_pipeline,
                    self.__m_vad_hook,
                    self.__m_engine.m_get_command_executor(),
                ),
                DeviceController(
                    discovery=self.__m_discovery,
                    loopback_service=self.__m_engine.m_get_loopback_service(),
                    virtual_classifier=self.__m_output_routing.m_classify,
                    refresh_guard=self.__m_input_pass.m_run_refresh,
                ).m_register_routes(router),
                self.__m_output_routing.m_register_routes(router),
                EngineControlController(
                    engine=self.__m_engine,
                    discovery=self.__m_discovery,
                    pipeline=self.__m_pipeline,
                    recorder=self.m_recorder,
                    browser_stream=self.__m_browser_stream,
                    state_store=self.__m_state_store,
                    env_policy=self.__m_env_policy,
                    get_voice_delay_ms=voice_delay.m_get_total_ms,
                    on_reconfigured=self.__m_output_routing.m_apply_saved,
                ).m_register_routes(router),
                GraphController(
                    graph=self.__m_graph,
                    pipeline=self.__m_pipeline,
                    state_store=self.__m_state_store,
                    env_policy=self.__m_env_policy,
                    engine=self.__m_engine,
                ).m_register_routes(router),
                TelemetryController(
                    telemetry=self.m_telemetry,
                    stream=self.__m_telemetry_stream,
                    guard=self.__m_origin_guard,
                ).m_register_routes(router),
                SettingsApiWiring.s_Register(
                    router,
                    self.__m_state_store,
                    self.__m_hydrator,
                    self.__m_graph,
                    self.__m_env_policy,
                    self.__m_output_routing.m_apply_saved,
                    self.__m_write_lock,
                ),
                self.__m_recording_controller.m_register_routes(router),
            ]
            return all(registered)
        except Exception:
            return False
        finally:
            pass

    def m_get_audio_engine(self) -> AudioEngineService:
        """Return composed real-time AudioEngineService."""
        try:
            return self.__m_engine
        except Exception:
            return self.__m_engine
        finally:
            pass

    def m_get_graph(self) -> AudioGraphService:
        """Return the live node graph."""
        try:
            return self.__m_graph
        except Exception:
            return self.__m_graph
        finally:
            pass

    def m_get_state_store(self) -> PipelineStateStoreService:
        """Return composed PipelineStateStoreService."""
        try:
            return self.__m_state_store
        except Exception:
            return self.__m_state_store
        finally:
            pass

    def m_is_running(self) -> bool:
        """Return True if application event loop is running."""
        try:
            return self.__m_running
        except Exception:
            return False
        finally:
            pass

    def __m_start_engine(self) -> bool:
        """Open the saved microphone and run the DSP engine as soon as the server starts.

        Every output (virtual input, server monitor, browser monitor, recording) is fed from a
        running engine, so it starts after settings hydration and routing, not on first use.
        A failure (no microphone) is a settings warning, not a startup failure.
        """
        try:
            if self.__m_engine.m_is_running():
                return True
            start_res = self.__m_engine.m_start()
            if start_res.m_is_ok():
                return True
            warn_msg = f"{LauncherConstants.MSG_ENGINE_START_ERR}: {start_res.m_get_message()}"
            self.__m_state_store.m_add_warning(warn_msg)
            ConsoleNotice.s_Problem(warn_msg)
            return False
        except Exception:
            return False
        finally:
            pass

    def __m_load_settings(self) -> ServiceResult[bool]:
        """Read the saved settings and put them into the running parts; warnings are kept."""
        try:
            init_res = self.__m_state_store.m_initialize()
            if init_res.m_is_err():
                warn_msg = (
                    f"{LauncherConstants.MSG_SETTINGS_LOAD_ERR}: {init_res.m_get_message()}"
                )
                self.__m_state_store.m_add_warning(warn_msg)
                ConsoleNotice.s_Warning(warn_msg)
            saved_doc = self.__m_state_store.m_get_document_snapshot()
            hyd_res = self.__m_hydrator.m_hydrate_runtime(saved_doc)
            cleaned_doc, removed = self.__m_hydrator.m_strip_invalid_params(saved_doc)
            if removed:  # an unstripped bad value would make every later full save fail
                self.__m_state_store.m_store_document(cleaned_doc)
            hyd_data = hyd_res.m_get_data()
            if isinstance(hyd_data, dict):
                raw_warnings = hyd_data.get(StateStoreJsonKeys.WARNINGS)
                if isinstance(raw_warnings, list):
                    for warn in raw_warnings:
                        self.__m_state_store.m_add_warning(str(warn))
            return ServiceResult.s_Ok(True)
        except Exception as exc:
            return ServiceResult.s_Err(f"{LauncherConstants.MSG_STARTUP_FAILED}: {exc}", data=False)
        finally:
            pass

    def __m_start_audio(self) -> ServiceResult[bool]:
        """Apply the output routing, then start the engine and the reconnect of lost devices."""
        try:
            report = StartFailureReporter.s_Check
            report(self.__m_output_routing.m_apply_saved(), LauncherConstants.PART_OUTPUT_ROUTING)
            report(self.__m_reconnect.m_start(), LauncherConstants.PART_OUTPUT_RECONNECT)
            App_Freeze_Startup_Heap()  # before the microphone starts
            self.__m_start_engine()  # without a microphone the app still starts
            report(self.__m_input_reconnect.m_start(), LauncherConstants.PART_INPUT_RECONNECT)
            return ServiceResult.s_Ok(True)
        except Exception as exc:
            return ServiceResult.s_Err(f"{LauncherConstants.MSG_STARTUP_FAILED}: {exc}", data=False)
        finally:
            pass

    def __m_start_http(self) -> ServiceResult[bool]:
        """Start the HTTP server, when it is wanted, and print where the pages are."""
        try:
            if not self.__m_options.m_is_http_enabled:
                return ServiceResult.s_Ok(True)
            self.__m_http_server = HttpControlServerService(
                host=self.__m_options.m_http_host,
                port=self.__m_options.m_http_port,
                api_router=self.__m_api_router,
                browser_audio_stream=self.__m_browser_stream,
                recording_controller=self.__m_recording_controller,
                origin_guard=self.__m_origin_guard,
                streams=(self.__m_telemetry_stream, self.__m_vad_hook, self.__m_spectrum_stream),
            )
            start_res = self.__m_http_server.m_start()
            if start_res.m_is_err():
                return start_res

            ConsoleNotice.s_Info(start_res.m_get_message())
            if self.__m_options.m_http_host in HostOriginGuard.WILDCARD_HOSTS:
                hosts = ", ".join(sorted(self.__m_origin_guard.m_get_allowed_hosts()))
                ConsoleNotice.s_Info(LauncherConstants.MSG_WILDCARD_HOSTS.format(hosts=hosts))
            url = self.__m_http_server.m_get_server_url()
            ConsoleNotice.s_Info(
                f"{LauncherConstants.MSG_OPEN_WORKSTATION}: {url}/"
                f"  |  {LauncherConstants.MSG_COMPARE_RECORDINGS}: "
                f"{url}/{LauncherConstants.COMPARE_PAGE_HASH}"
            )
            return ServiceResult.s_Ok(True)
        except Exception as exc:
            return ServiceResult.s_Err(f"{LauncherConstants.MSG_STARTUP_FAILED}: {exc}", data=False)
        finally:
            pass

    def m_start(self) -> ServiceResult[bool]:
        """Scan devices, load the saved settings, start the audio and then the HTTP server."""
        try:
            report = StartFailureReporter.s_Check
            report(self.__m_diagnostics.m_start(), LauncherConstants.PART_DIAGNOSTICS)
            if not report(self.__m_routes_wired, LauncherConstants.PART_API_ROUTES):
                return ServiceResult.s_Err(
                    LauncherConstants.MSG_API_ROUTES_ERR, StatusCode.ERROR, False
                )
            scanned = self.__m_discovery.m_scan_devices().m_is_ok()
            report(scanned, LauncherConstants.PART_DEVICE_SCAN)
            loaded = self.__m_load_settings()
            if loaded.m_is_err():
                return loaded
            audio = self.__m_start_audio()
            if audio.m_is_err():
                return audio
            storage_loc = self.__m_settings_repo.m_get_location_descriptor()
            ConsoleNotice.s_Info(f"{LauncherConstants.MSG_SETTINGS_STORAGE}: {storage_loc}")
            env_label = (
                EnvironmentConstants.LABEL_IMPLEMENTED_ONLY
                if self.__m_env_policy.m_is_implemented_only()
                else EnvironmentConstants.LABEL_FULL_WORKSTATION
            )
            ConsoleNotice.s_Info(f"{LauncherConstants.MSG_ENV_MODE}: {env_label}")
            served = self.__m_start_http()
            if served.m_is_err():
                return served

            self.__m_running = True
            return ServiceResult.s_Ok(True, LauncherConstants.MSG_STARTED)
        except Exception as exc:
            return ServiceResult.s_Err(f"{LauncherConstants.MSG_STARTUP_FAILED}: {exc}", data=False)
        finally:
            pass

    def m_stop(self) -> ServiceResult[bool]:
        """Gracefully stop recordings, audio engine, HTTP server, and flush settings."""
        try:
            self.__m_running = False
            self.__m_input_reconnect.m_stop()
            self.__m_reconnect.m_stop()
            if self.m_recorder.m_is_recording():
                self.m_recorder.m_stop_recording()
            if self.__m_engine.m_is_running():
                self.__m_engine.m_stop()
            # Under the write gate: waits for a reconnect pass still in flight (a timed-out
            # supervisor stop) and makes every later reopen a no-op.
            self.__m_output_routing.m_shutdown()
            stop_res: ServiceResult[bool] | None = None
            if self.__m_http_server is not None and self.__m_http_server.m_is_running():
                stop_res = self.__m_http_server.m_stop()
                ConsoleNotice.s_Info(stop_res.m_get_message())
            self.__m_state_store.m_shutdown()
            return stop_res or ServiceResult.s_Ok(True, LauncherConstants.MSG_STOPPED)
        except Exception as exc:
            return ServiceResult.s_Err(f"{LauncherConstants.MSG_STOP_ERR}: {exc}", data=False)
        finally:
            self.__m_diagnostics.m_stop()

    def m_signal_handler(self, signum: int, _frame: object) -> bool:
        """Handle POSIX/Windows interrupt signal by stopping cleanly."""
        try:
            print()  # off the line the terminal echoed ^C on
            ConsoleNotice.s_Info(LauncherConstants.MSG_SIGNAL.format(signum=signum))
            self.m_stop()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_run_blocking(self) -> int:
        """Block the main thread until SIGINT / SIGTERM or stop() is requested."""
        try:
            start_res = self.m_start()
            if start_res.m_is_err():
                ConsoleNotice.s_Problem(
                    f"{LauncherConstants.MSG_STARTUP_ERR}: {start_res.m_get_message()}"
                )
                return AppExitCode.FAILED

            signal.signal(signal.SIGINT, self.m_signal_handler)  # type: ignore[arg-type]
            signal.signal(signal.SIGTERM, self.m_signal_handler)  # type: ignore[arg-type]

            if self.__m_options.m_is_headless:
                ConsoleNotice.s_Info(LauncherConstants.MSG_HEADLESS)

            while self.__m_running:
                time.sleep(LauncherConstants.MAIN_LOOP_WAIT_S)

            return AppExitCode.OK
        except Exception:
            self.m_stop()
            return AppExitCode.FAILED
        finally:
            pass
