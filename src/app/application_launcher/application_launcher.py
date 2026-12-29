"""Starts and stops the app, and waits in between for the signal that ends it."""

import threading
import time

from src.api import HostOriginGuard, HttpControlServerService
from src.app.app_launch_options import AppLaunchOptions
from src.app.app_restart_constants import AppRestartConstants
from src.app.application_launcher.utils import App_Freeze_Startup_Heap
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
from src.app.saved_settings_applier import SavedSettingsApplier
from src.app.settings_parts import SettingsParts
from src.app.sound_parts import SoundParts
from src.app.start_failure_reporter import StartFailureReporter
from src.app.stop_signal_listener import StopSignalListener
from src.audio import (
    AudioEngineService,
    DeviceDiscoveryService,
    DualTrackRecorderService,
    IAudioStreamFactory,
    LoopbackReferenceService,
)
from src.common import RepositoryRoot
from src.config import EnvironmentConstants, PipelineStateStoreService, RuntimeEnvironmentPolicy
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_graph import AudioGraphService
from src.visualizer import TelemetryCollectorService


class ApplicationLauncher:
    """Starts the composed app, keeps it running and stops it in the right order."""

    def __init__(
        self,
        options: AppLaunchOptions,
        discovery: DeviceDiscoveryService | None = None,
        stream_factory: IAudioStreamFactory | None = None,
        loopback_service: LoopbackReferenceService | None = None,
    ) -> None:
        """Compose sound, settings, device routing and API; nothing is opened yet.

        Tests pass mocks for stream_factory and loopback_service, because m_start opens the
        microphone and, for the echo canceller, listens to the speakers.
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
                self.__m_sound, self.__m_state_store
            )
            self.__m_api: CoreApiWiring = CoreApiWiring(
                options.m_http_host,
                self.__m_env_policy,
                self.__m_sound,
                self.__m_settings,
                self.__m_routing,
            )
            self.__m_denoise_status: DenoiseStatusPublisher = DenoiseStatusPublisher(
                DenoiseNodeLookup(self.__m_sound.m_graph)
            )
            self.__m_routes_wired: bool = self.__m_api.m_register()
            self.__m_attach_diagnostics()
            self.__m_http_server: HttpControlServerService | None = None
            self.__m_running: bool = False
            self.__m_signals: StopSignalListener = StopSignalListener()
            self.__m_stop_lock: threading.Lock = threading.Lock()  # a restart stops it too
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
                self.__m_engine.m_output_bus.m_get_statuses,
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
        """Return what a restart has to wait for; empty when it would cut nothing off."""
        try:
            if self.m_recorder.m_is_recording():
                return AppRestartConstants.MSG_WAITS_FOR_RECORDING
            if self.__m_api.m_downloads.m_is_running():
                return AppRestartConstants.MSG_WAITS_FOR_DOWNLOAD
            return ""
        except Exception:
            return ""
        finally:
            pass

    def __m_prepare(self) -> ServiceResult[bool]:
        """Start the log and the probes, take the port and look which sound devices there are."""
        try:
            report = StartFailureReporter.s_Check
            report(self.__m_diagnostics.m_start(), LauncherConstants.PART_DIAGNOSTICS)
            if not report(self.__m_routes_wired, LauncherConstants.PART_API_ROUTES):
                return ServiceResult.s_Err(
                    LauncherConstants.MSG_API_ROUTES_ERR, StatusCode.ERROR, False
                )
            bound = self.__m_take_port()  # a second app ends here, before it repairs any file
            if bound.m_is_err():
                return bound
            scanned = self.__m_sound.m_discovery.m_scan_devices().m_is_ok()
            report(scanned, LauncherConstants.PART_DEVICE_SCAN)
            self.m_recorder.m_restore_interrupted_takes()
            return ServiceResult.s_Ok(True)
        except Exception as exc:
            return ServiceResult.s_Err(f"{LauncherConstants.MSG_STARTUP_FAILED}: {exc}", data=False)
        finally:
            pass

    def __m_take_port(self) -> ServiceResult[bool]:
        """Build the HTTP server and take its port; it answers once __m_start_http ran."""
        try:
            self.__m_http_server = HttpControlServerService(
                host=self.__m_options.m_http_host,
                port=self.__m_options.m_http_port,
                api_router=self.__m_api.m_router,
                browser_audio_stream=self.__m_sound.m_browser_stream,
                recording_controller=self.__m_api.m_recording_controller,
                origin_guard=self.__m_api.m_origin_guard,
                streams=(
                    self.__m_api.m_telemetry_stream,
                    self.__m_api.m_vad_hook,
                    self.__m_api.m_spectrum_stream,
                ),
            )
            return self.__m_http_server.m_bind()
        except Exception as exc:
            return ServiceResult.s_Err(f"{LauncherConstants.MSG_STARTUP_FAILED}: {exc}", data=False)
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
                ConsoleNotice.s_Problem(warn_msg)
            applied = SavedSettingsApplier(
                self.__m_state_store, self.__m_settings.m_hydrator
            ).m_apply()
            if applied.m_is_err():
                reason = f"{LauncherConstants.MSG_STARTUP_FAILED}: {applied.m_get_message()}"
                return ServiceResult.s_Err(reason, data=False)
            return ServiceResult.s_Ok(True)
        except Exception as exc:
            return ServiceResult.s_Err(f"{LauncherConstants.MSG_STARTUP_FAILED}: {exc}", data=False)
        finally:
            pass

    def __m_start_audio(self) -> ServiceResult[bool]:
        """Apply the output routing, then start the engine and the reconnect of lost devices."""
        try:
            report = StartFailureReporter.s_Check
            routing = self.__m_routing
            is_routed = routing.m_output_routing.m_apply_saved()
            report(is_routed, LauncherConstants.PART_OUTPUT_ROUTING)
            is_watching = routing.m_output_reconnect.m_start()
            report(is_watching, LauncherConstants.PART_OUTPUT_RECONNECT)
            App_Freeze_Startup_Heap()  # before the microphone starts
            with routing.m_write_lock:  # the output reconnect may be at work already
                self.__m_start_engine()  # without a microphone the app still starts
            is_watching = routing.m_input_reconnect.m_start()
            report(is_watching, LauncherConstants.PART_INPUT_RECONNECT)
            is_published = self.__m_denoise_status.m_start().m_is_ok()
            report(is_published, LauncherConstants.PART_DENOISE_STATUS)
            return ServiceResult.s_Ok(True)
        except Exception as exc:
            return ServiceResult.s_Err(f"{LauncherConstants.MSG_STARTUP_FAILED}: {exc}", data=False)
        finally:
            pass

    def __m_start_http(self) -> ServiceResult[bool]:
        """Let the HTTP server answer; print where the settings and the pages are."""
        try:
            if self.__m_http_server is None:
                return ServiceResult.s_Err(LauncherConstants.MSG_STARTUP_FAILED, data=False)
            storage_loc = self.__m_settings.m_repository.m_get_location_descriptor()
            ConsoleNotice.s_Info(f"{LauncherConstants.MSG_SETTINGS_STORAGE}: {storage_loc}")
            env_label = (
                EnvironmentConstants.LABEL_IMPLEMENTED_ONLY
                if self.__m_env_policy.m_is_implemented_only()
                else EnvironmentConstants.LABEL_FULL_WORKSTATION
            )
            ConsoleNotice.s_Info(f"{LauncherConstants.MSG_ENV_MODE}: {env_label}")
            start_res = self.__m_http_server.m_start()
            if start_res.m_is_err():
                return start_res

            ConsoleNotice.s_Info(start_res.m_get_message())
            if self.__m_options.m_http_host not in HostOriginGuard.LOOPBACK_HOSTS:
                hosts = ", ".join(sorted(self.__m_api.m_origin_guard.m_get_allowed_hosts()))
                ConsoleNotice.s_Info(LauncherConstants.MSG_NETWORK_HOSTS.format(hosts=hosts))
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
        """Take the port, scan devices, load the settings, start the audio, then answer requests.

        A signal in between ends the start before its next step.
        """
        try:
            for run_step in (
                self.__m_prepare,
                self.__m_load_settings,
                self.__m_start_audio,
                self.__m_start_http,
            ):
                if self.m_is_stop_requested():
                    return ServiceResult.s_Err(LauncherConstants.MSG_START_ENDED, data=False)
                step_res = run_step()
                if step_res.m_is_err():
                    return step_res
            self.__m_running = True
            return ServiceResult.s_Ok(True, LauncherConstants.MSG_STARTED)
        except Exception as exc:
            return ServiceResult.s_Err(f"{LauncherConstants.MSG_STARTUP_FAILED}: {exc}", data=False)
        finally:
            pass

    def __m_stop_http(self) -> ServiceResult[bool]:
        """Stop the HTTP server or free the port it only took; say so when it was running."""
        try:
            if self.__m_http_server is None:
                return ServiceResult.s_Ok(True)
            was_running = self.__m_http_server.m_is_running()
            stop_res = self.__m_http_server.m_stop()
            if was_running and stop_res.m_is_ok():
                ConsoleNotice.s_Info(stop_res.m_get_message())
            return stop_res
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), data=False)
        finally:
            pass

    def m_stop(self) -> ServiceResult[bool]:
        """Stop every part of the app and close the log."""
        try:
            return self.m_stop_parts()
        except Exception as exc:
            return ServiceResult.s_Err(f"{LauncherConstants.MSG_STOP_ERR}: {exc}", data=False)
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
            return ServiceResult.s_Err(f"{LauncherConstants.MSG_STOP_ERR}: {exc}", data=False)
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
            stop_part(LauncherConstants.PART_HTTP_SERVER, self.__m_stop_http)
            stop_part(LauncherConstants.PART_DENOISE_STATUS, self.__m_denoise_status.m_stop)
            stop_part(LauncherConstants.PART_DOWNLOADS, self.__m_api.m_downloads.m_stop)
            if self.m_recorder.m_is_recording():
                stop_part(LauncherConstants.PART_RECORDING, self.m_recorder.m_stop_recording)
            # whatever its state: it may be starting just now
            stop_part(LauncherConstants.PART_ENGINE, self.__m_engine.m_stop)
            # Under the write gate: waits for a reconnect pass still in flight (a timed-out
            # supervisor stop) and makes every later reopen a no-op.
            stop_part(LauncherConstants.PART_OUTPUTS, routing.m_output_routing.m_shutdown)
            stop_part(LauncherConstants.PART_SETTINGS_SAVING, self.__m_state_store.m_shutdown)
            return stopper.m_get_result()
        except Exception as exc:
            return ServiceResult.s_Err(f"{LauncherConstants.MSG_STOP_ERR}: {exc}", data=False)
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
