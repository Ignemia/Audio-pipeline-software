"""Starts and stops the app, and waits in between for the signal that ends it."""

import threading
import time

from src.app.app_launch_options import AppLaunchOptions
from src.app.app_restart_constants import AppRestartConstants
from src.app.console_notice import ConsoleNotice
from src.app.core_api_wiring import CoreApiWiring
from src.app.default_pipeline_catalog import DefaultPipelineCatalog
from src.app.denoise_node_lookup import DenoiseNodeLookup
from src.app.denoise_status_publisher import DenoiseStatusPublisher
from src.app.device_routing_parts import DeviceRoutingParts
from src.app.diagnostics_bootstrapper import DiagnosticsBootstrapper
from src.app.enums import AppExitCode
from src.app.launch_storage_factory import LaunchStorageFactory
from src.app.launcher_constants import LauncherConstants
from src.app.part_stopper import PartStopper
from src.app.settings_parts import SettingsParts
from src.app.sound_parts import SoundParts
from src.app.start_failure_reporter import StartFailureReporter
from src.app.start_sequence import StartSequence
from src.app.stop_signal_listener import StopSignalListener
from src.audio import (
    AudioEngineService,
    DeviceDiscoveryService,
    DualTrackRecorderService,
    IAudioStreamFactory,
    LoopbackReferenceService,
)
from src.common import RepositoryRoot
from src.config import PipelineStateStoreService, RuntimeEnvironmentPolicy
from src.diagnostics import FirstErrorLog, LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult
from src.dsp_graph import AudioGraphService
from src.hardware import HardwareFactReader
from src.visualizer import TelemetryCollectorService


class ApplicationLauncher:
    """Starts the composed app, keeps it running and stops it in the right order."""

    def __init__(
        self,
        options: AppLaunchOptions,
        discovery: DeviceDiscoveryService | None = None,
        stream_factory: IAudioStreamFactory | None = None,
        loopback_service: LoopbackReferenceService | None = None,
        hardware_reader: HardwareFactReader | None = None,
    ) -> None:
        """Compose sound, settings, device routing and API; nothing is opened yet.

        Tests pass mocks for stream_factory and loopback_service, because m_start opens the
        microphone and, for the echo canceller, listens to the speakers; and hardware_reader,
        because it asks the graphics cards and the registry.
        """
        try:
            self.__m_options: AppLaunchOptions = options
            repo_root = RepositoryRoot.s_Find()
            self.__m_diagnostics: DiagnosticsBootstrapper = DiagnosticsBootstrapper(
                options, repo_root
            )
            StartFailureReporter.s_Check(
                self.__m_diagnostics.m_configure().m_is_ok(), LauncherConstants.PART_DIAGNOSTICS
            )
            self.__m_env_policy: RuntimeEnvironmentPolicy = DefaultPipelineCatalog.s_BuildPolicy(
                options.m_environment_mode
            )
            storage = LaunchStorageFactory(options, repo_root)
            self.__m_sound: SoundParts = SoundParts(
                self.__m_env_policy,
                storage.m_get_recordings_dir(),
                discovery,
                stream_factory,
                loopback_service,
            )
            self.m_telemetry: TelemetryCollectorService = self.__m_sound.m_telemetry
            self.m_recorder: DualTrackRecorderService = self.__m_sound.m_recorder
            self.__m_engine: AudioEngineService = self.__m_sound.m_engine
            self.__m_settings: SettingsParts = SettingsParts(
                storage, self.__m_env_policy, self.__m_sound
            )
            self.__m_state_store: PipelineStateStoreService = self.__m_settings.m_state_store
            self.__m_routing: DeviceRoutingParts = DeviceRoutingParts(
                self.__m_engine, self.__m_sound.m_discovery, self.__m_state_store
            )
            self.__m_api: CoreApiWiring = CoreApiWiring(
                options.m_http_host,
                self.__m_env_policy,
                self.__m_sound,
                self.__m_settings,
                self.__m_routing,
                hardware_reader,
            )
            self.__m_denoise_status: DenoiseStatusPublisher = DenoiseStatusPublisher(
                DenoiseNodeLookup(self.__m_sound.m_graph)
            )
            is_wired = self.__m_api.m_register()
            self.__m_attach_diagnostics()
            self.__m_sequence: StartSequence = StartSequence(
                options,
                self.__m_diagnostics,
                self.__m_env_policy,
                self.__m_sound,
                self.__m_settings,
                self.__m_routing,
                self.__m_api,
                self.__m_denoise_status,
                is_wired,
            )
            self.__m_running: bool = False
            self.__m_signals: StopSignalListener = StopSignalListener()
            self.__m_stop_lock: threading.Lock = threading.Lock()  # a restart stops it too
            self.__m_errors: FirstErrorLog = FirstErrorLog(RuntimeEventCategory.LIFECYCLE)
        except Exception:
            raise
        finally:
            pass

    def __m_attach_diagnostics(self) -> bool:
        """Let the diagnostics watch the engine, the devices and the audio chain."""
        try:
            report = StartFailureReporter.s_Check
            attached = self.__m_diagnostics.m_attach_engine(
                self.__m_engine,
                self.__m_engine.m_get_output_bus().m_get_statuses,
                lambda: self.__m_state_store.m_get_document_snapshot()
                .m_get_global_settings()
                .m_get_device_facts(),
            )
            probed = self.__m_diagnostics.m_attach_probes(
                self.m_telemetry,
                self.__m_sound.m_pipeline,
                lambda: {
                    "settings": self.__m_state_store.m_get_state_dict(),
                    "engine": self.__m_engine.m_get_config().m_to_dict(),
                    "test_env": self.__m_options.m_is_test_env(),
                },
                lambda: self.__m_engine.m_get_config().m_sample_rate,
                self.__m_api.m_router,
                self.__m_api.m_origin_guard,
            )
            report(attached, LauncherConstants.PART_ENGINE_PROBE)
            report(probed, LauncherConstants.PART_DEBUG_PROBES)
            return attached and probed
        except Exception:
            return False
        finally:
            pass

    def m_get_audio_engine(self) -> AudioEngineService:
        """Return the composed AudioEngineService; only tests use it, to see it run."""
        try:
            return self.__m_engine
        except Exception:
            return self.__m_engine
        finally:
            pass

    def m_get_graph(self) -> AudioGraphService:
        """Return the live node graph."""
        try:
            return self.__m_sound.m_graph
        except Exception:
            return self.__m_sound.m_graph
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

    def m_is_stop_requested(self) -> bool:
        """Return True once a signal asked the app to end."""
        try:
            return self.__m_signals.m_is_stop_requested()
        except Exception:
            return False
        finally:
            pass

    def m_get_busy_reason(self) -> str:
        """Return what a restart has to wait for; empty when it would cut nothing off.

        A check that fails counts as busy: a recording may be running.
        """
        try:
            if self.m_recorder.m_is_recording():
                return AppRestartConstants.MSG_WAITS_FOR_RECORDING
            if self.__m_api.m_downloads.m_is_running():
                return AppRestartConstants.MSG_WAITS_FOR_DOWNLOAD
            return ""
        except Exception as exc:
            self.__m_errors.m_report("The check for a running recording failed", exc)
            return AppRestartConstants.MSG_WAITS_FOR_CHECK
        finally:
            pass

    def m_start(self) -> ServiceResult[bool]:
        """Take the port, scan devices, load the settings, start the audio, then answer requests.

        A signal in between ends the start before its next step.
        """
        try:
            started = self.__m_sequence.m_run(self.m_is_stop_requested)
            if started.m_is_ok():
                self.__m_running = True
            return started
        except Exception as exc:
            return LoggedFailure.s_Answer(
                LauncherConstants.MSG_INNER_ERROR, exc, RuntimeEventCategory.LIFECYCLE, data=False
            )
        finally:
            pass

    def m_stop(self) -> ServiceResult[bool]:
        """Stop every part of the app and close the log."""
        try:
            return self.m_stop_parts()
        except Exception as exc:
            return LoggedFailure.s_Answer(
                LauncherConstants.MSG_STOP_ERR, exc, RuntimeEventCategory.LIFECYCLE, data=False
            )
        finally:
            self.m_close_log()

    def m_close_log(self) -> bool:
        """Stop the probes and write the log for the last time (idempotent)."""
        try:
            return self.__m_diagnostics.m_stop()
        except Exception:
            return False
        finally:
            pass

    def m_stop_parts(self) -> ServiceResult[bool]:
        """Stop everything but the log: a restart has more to say.

        A second stop waits for the first and finds nothing left to do.
        """
        try:
            with self.__m_stop_lock:
                return self.__m_stop_in_order()
        except Exception as exc:
            return LoggedFailure.s_Answer(
                LauncherConstants.MSG_STOP_ERR, exc, RuntimeEventCategory.LIFECYCLE, data=False
            )
        finally:
            pass

    def __m_stop_in_order(self) -> ServiceResult[bool]:
        """Stop the HTTP server, the recording and the engine, then write the settings.

        The server goes first: a request in between would start the engine again. The result
        names the parts that did not end well.
        """
        try:
            self.__m_running = False
            stopper, routing = PartStopper(), self.__m_routing
            stop_part = stopper.m_stop_part
            stop_part(LauncherConstants.PART_INPUT_RECONNECT, routing.m_input_reconnect.m_stop)
            stop_part(LauncherConstants.PART_OUTPUT_RECONNECT, routing.m_output_reconnect.m_stop)
            stop_part(LauncherConstants.PART_HTTP_SERVER, self.__m_sequence.m_stop_http)
            stop_part(LauncherConstants.PART_DENOISE_STATUS, self.__m_denoise_status.m_stop)
            stop_part(LauncherConstants.PART_DOWNLOADS, self.__m_api.m_downloads.m_stop)
            if self.m_recorder.m_is_recording():
                stop_part(LauncherConstants.PART_RECORDING, self.m_recorder.m_stop_recording)
            # whatever its state: it may be starting just now
            stop_part(LauncherConstants.PART_ENGINE, self.__m_engine.m_stop)
            # Under the write gate: waits for a reconnect pass still in flight (a timed-out
            # supervisor stop) and makes every later reopen a no-op.
            stop_part(LauncherConstants.PART_OUTPUTS, routing.m_output_routing.m_shutdown)
            # such a pass may have opened the microphone again: a restart needs it free
            stop_part(LauncherConstants.PART_ENGINE, self.__m_engine.m_stop)
            stop_part(LauncherConstants.PART_SETTINGS_SAVING, self.__m_state_store.m_shutdown)
            return stopper.m_get_result()
        except Exception as exc:
            return LoggedFailure.s_Answer(
                LauncherConstants.MSG_STOP_ERR, exc, RuntimeEventCategory.LIFECYCLE, data=False
            )
        finally:
            pass

    def __m_end_after_signal(self) -> int:
        """Stop the app because a signal asked for it."""
        try:
            print()  # off the line the terminal echoed ^C on
            signum = self.__m_signals.m_get_signum()
            ConsoleNotice.s_Info(LauncherConstants.MSG_SIGNAL.format(signum=signum))
            self.m_stop()
            return AppExitCode.OK
        except Exception:
            return AppExitCode.FAILED
        finally:
            pass

    def m_run_blocking(self) -> int:
        """Main thread: start the app and wait until a signal or a restart stops it.

        The signals stay taken over afterwards: during a restart Ctrl+C keeps the new process
        from starting.
        """
        try:
            has_signals = self.__m_signals.m_install()
            StartFailureReporter.s_Check(has_signals, LauncherConstants.PART_STOP_SIGNALS)
            start_res = self.m_start()
            if self.m_is_stop_requested():
                return self.__m_end_after_signal()
            if start_res.m_is_err():
                ConsoleNotice.s_Problem(
                    f"{LauncherConstants.MSG_STARTUP_ERR}: {start_res.m_get_message()}"
                )
                self.m_stop()  # the microphone and the outputs may be open already
                self.__m_signals.m_restore()
                return AppExitCode.FAILED

            while self.__m_running and not self.m_is_stop_requested():
                time.sleep(LauncherConstants.MAIN_LOOP_WAIT_S)
            return self.__m_end_after_signal() if self.m_is_stop_requested() else AppExitCode.OK
        except Exception:
            self.m_stop()
            return AppExitCode.FAILED
        finally:
            pass
