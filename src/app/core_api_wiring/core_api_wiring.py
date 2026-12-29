"""The control API of the app: router, streams, downloads and the routes of every controller."""

from src.api import (
    ApiRouter,
    DeviceController,
    EngineControlController,
    GlobalSettingsController,
    HealthController,
    HostOriginGuard,
    ModelDownloadService,
    OutputRoutingController,
    RecordingController,
    SpeakerCaptureSwitch,
    SpectrumStreamService,
    TelemetryController,
    TelemetryStreamService,
    VadHealthReporter,
    VadHookBroadcasterService,
)
from src.app.denoise_api_wiring import DenoiseApiWiring
from src.app.device_routing_parts import DeviceRoutingParts
from src.app.graph_api_wiring import GraphApiWiring
from src.app.hardware_api_wiring import HardwareApiWiring
from src.app.launcher_constants import LauncherConstants
from src.app.node_delay_estimator import NodeDelayEstimator
from src.app.settings_api_wiring import SettingsApiWiring
from src.app.settings_parts import SettingsParts
from src.app.sound_parts import SoundParts
from src.app.spectrum_bootstrapper import SpectrumBootstrapper
from src.app.speech_gate_api_wiring import SpeechGateApiWiring
from src.app.voice_delay_reporter import VoiceDelayReporter
from src.config import GlobalSettingsApplyService, RuntimeEnvironmentPolicy
from src.diagnostics import RuntimeLog
from src.hardware import HardwareFactReader, HardwareReportService


class CoreApiWiring:
    """Holds what the HTTP server serves; the server itself belongs to the launcher."""

    def __init__(
        self,
        http_host: str,
        env_policy: RuntimeEnvironmentPolicy,
        sound: SoundParts,
        settings: SettingsParts,
        routing: DeviceRoutingParts,
        hardware_reader: HardwareFactReader | None = None,
    ) -> None:
        """Build router and streams; http_host decides which Host names are answered."""
        try:
            self.__m_env_policy: RuntimeEnvironmentPolicy = env_policy
            self.__m_sound: SoundParts = sound
            self.__m_settings: SettingsParts = settings
            self.__m_routing: DeviceRoutingParts = routing
            self.m_router: ApiRouter = ApiRouter()
            self.m_hardware: HardwareReportService = HardwareApiWiring.s_Build(
                sound.m_graph, hardware_reader
            )
            self.m_origin_guard: HostOriginGuard = HostOriginGuard.s_Build(http_host)
            self.m_telemetry_stream: TelemetryStreamService = TelemetryStreamService(
                source=sound.m_telemetry
            )
            self.m_spectrum_stream: SpectrumStreamService = SpectrumBootstrapper.s_Build(
                sound.m_pipeline
            )
            self.m_vad_hook: VadHookBroadcasterService = SpeechGateApiWiring.s_BuildHook(
                sound.m_pipeline, sound.m_engine
            )
            self.m_downloads: ModelDownloadService = SpeechGateApiWiring.s_BuildDownloads(
                sound.m_pipeline, sound.m_engine.m_get_command_executor()
            )
            self.m_recording_controller: RecordingController = RecordingController(
                recorder=sound.m_recorder,
                engine=sound.m_engine,
                pipeline=sound.m_pipeline,
                discovery=sound.m_discovery,
                write_lock=routing.m_write_lock,
            )
        except Exception as exc:
            raise RuntimeError(f"No control API: {exc}") from exc
        finally:
            pass

    def m_register(self) -> bool:
        """Register the routes of every controller; False when one of them is missing."""
        try:
            registered = [
                self.__m_register_sound(),
                self.__m_register_settings(),
                self.m_recording_controller.m_register_routes(self.m_router),
            ]
            return all(registered)
        except Exception as exc:
            RuntimeLog.s_Error(LauncherConstants.MSG_API_ROUTES_ERR, exc=exc)
            return False
        finally:
            pass

    def __m_register_sound(self) -> bool:
        """Register health, engine, node, model and telemetry routes."""
        try:
            router, sound = self.m_router, self.__m_sound
            voice_delay = VoiceDelayReporter(
                NodeDelayEstimator(sound.m_graph), sound.m_engine, sound.m_telemetry
            )
            capture = SpeakerCaptureSwitch(sound.m_engine, sound.m_pipeline)
            registered = [
                HealthController(
                    engine=sound.m_engine,
                    vad_reporter=VadHealthReporter(sound.m_pipeline.m_get_voice_activity_sources),
                ).m_register_routes(router),
                DenoiseApiWiring.s_Register(router, sound.m_graph),
                HardwareApiWiring.s_Register(router, self.m_hardware),
                SpeechGateApiWiring.s_Register(router, self.m_downloads, self.m_vad_hook),
                EngineControlController(
                    engine=sound.m_engine,
                    pipeline=sound.m_pipeline,
                    recorder=sound.m_recorder,
                    state_store=self.__m_settings.m_state_store,
                    env_policy=self.__m_env_policy,
                    get_voice_delays=voice_delay.m_get_state_fields,
                    write_lock=self.__m_routing.m_write_lock,
                ).m_register_routes(router),
                GlobalSettingsController(
                    apply_service=GlobalSettingsApplyService(
                        engine=sound.m_engine,
                        discovery=sound.m_discovery,
                        pipeline=sound.m_pipeline,
                        state_store=self.__m_settings.m_state_store,
                        sync_speaker_capture=capture.m_sync,
                        on_reconfigured=self.__m_routing.m_output_routing.m_apply_saved,
                        write_lock=self.__m_routing.m_write_lock,
                    ),
                    engine=sound.m_engine,
                    state_store=self.__m_settings.m_state_store,
                    write_lock=self.__m_routing.m_write_lock,
                ).m_register_routes(router),
                GraphApiWiring.s_Register(
                    router,
                    sound.m_graph,
                    sound.m_pipeline,
                    sound.m_engine,
                    self.__m_settings.m_state_store,
                    self.__m_env_policy,
                ),
                TelemetryController(
                    telemetry=sound.m_telemetry,
                    stream=self.m_telemetry_stream,
                    guard=self.m_origin_guard,
                ).m_register_routes(router),
            ]
            return all(registered)
        except Exception as exc:
            RuntimeLog.s_Error(LauncherConstants.MSG_API_ROUTES_ERR, exc=exc)
            return False
        finally:
            pass

    def __m_register_settings(self) -> bool:
        """Register the routes of devices, output routing and saved settings."""
        try:
            router, routing = self.m_router, self.__m_routing
            registered = [
                DeviceController(
                    discovery=self.__m_sound.m_discovery,
                    loopback_service=self.__m_sound.m_engine.m_get_loopback_service(),
                    virtual_classifier=routing.m_output_routing.m_classify,
                    refresh_guard=routing.m_input_pass.m_run_refresh,
                ).m_register_routes(router),
                OutputRoutingController(
                    routing.m_output_routing, write_lock=routing.m_write_lock
                ).m_register_routes(router),
                SettingsApiWiring.s_Register(
                    router,
                    self.__m_settings.m_state_store,
                    self.__m_settings.m_hydrator,
                    self.__m_sound.m_graph,
                    self.__m_env_policy,
                    routing.m_output_routing.m_apply_saved,
                    routing.m_write_lock,
                ),
            ]
            return all(registered)
        except Exception as exc:
            RuntimeLog.s_Error(LauncherConstants.MSG_API_ROUTES_ERR, exc=exc)
            return False
        finally:
            pass
