"""The steps that start the app, and the HTTP server they build."""

from collections.abc import Callable

from src.api import HostOriginGuard, HttpControlServerService
from src.app.app_launch_options import AppLaunchOptions
from src.app.console_notice import ConsoleNotice
from src.app.core_api_wiring import CoreApiWiring
from src.app.denoise_status_publisher import DenoiseStatusPublisher
from src.app.device_routing_parts import DeviceRoutingParts
from src.app.diagnostics_bootstrapper import DiagnosticsBootstrapper
from src.app.launcher_constants import LauncherConstants
from src.app.saved_settings_applier import SavedSettingsApplier
from src.app.settings_parts import SettingsParts
from src.app.sound_parts import SoundParts
from src.app.start_failure_reporter import StartFailureReporter
from src.app.start_sequence.utils import App_Freeze_Startup_Heap
from src.config import EnvironmentConstants, RuntimeEnvironmentPolicy
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult, StatusCode


class StartSequence:
    """Takes the port, finds the devices, loads the settings, starts the audio, then answers."""

    def __init__(
        self,
        options: AppLaunchOptions,
        diagnostics: DiagnosticsBootstrapper,
        env_policy: RuntimeEnvironmentPolicy,
        sound: SoundParts,
        settings: SettingsParts,
        routing: DeviceRoutingParts,
        api: CoreApiWiring,
        denoise_status: DenoiseStatusPublisher,
        is_wired: bool,
    ) -> None:
        """Bind the composed parts; nothing is opened yet. is_wired: every route was added."""
        try:
            self.__m_options: AppLaunchOptions = options
            self.__m_diagnostics: DiagnosticsBootstrapper = diagnostics
            self.__m_env_policy: RuntimeEnvironmentPolicy = env_policy
            self.__m_sound: SoundParts = sound
            self.__m_settings: SettingsParts = settings
            self.__m_routing: DeviceRoutingParts = routing
            self.__m_api: CoreApiWiring = api
            self.__m_denoise_status: DenoiseStatusPublisher = denoise_status
            self.__m_routes_wired: bool = is_wired
            self.__m_http_server: HttpControlServerService | None = None
        except Exception:
            raise
        finally:
            pass

    def m_run(self, is_stop_requested: Callable[[], bool]) -> ServiceResult[bool]:
        """Run the steps in order; is_stop_requested ends the start before its next step."""
        try:
            for run_step in (
                self.__m_prepare,
                self.__m_load_settings,
                self.__m_start_audio,
                self.__m_start_http,
            ):
                if is_stop_requested():
                    return ServiceResult.s_Err(LauncherConstants.MSG_START_ENDED, data=False)
                step_res = run_step()
                if step_res.m_is_err():
                    return step_res
            return ServiceResult.s_Ok(True, LauncherConstants.MSG_STARTED)
        except Exception as exc:
            return LoggedFailure.s_Answer(
                LauncherConstants.MSG_INNER_ERROR, exc, RuntimeEventCategory.LIFECYCLE, data=False
            )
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
            hardware = self.__m_api.m_hardware.m_start()  # reads in the background
            report(hardware.m_is_ok(), LauncherConstants.PART_HARDWARE_REPORT)
            scanned = self.__m_sound.m_discovery.m_scan_devices().m_is_ok()
            report(scanned, LauncherConstants.PART_DEVICE_SCAN)
            self.__m_sound.m_recorder.m_restore_interrupted_takes()
            return ServiceResult.s_Ok(True)
        except Exception as exc:
            return LoggedFailure.s_Answer(
                LauncherConstants.MSG_INNER_ERROR, exc, RuntimeEventCategory.LIFECYCLE, data=False
            )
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
            return LoggedFailure.s_Answer(
                LauncherConstants.MSG_INNER_ERROR, exc, RuntimeEventCategory.LIFECYCLE, data=False
            )
        finally:
            pass

    def __m_start_engine(self) -> bool:
        """Open the saved microphone and run the DSP engine as soon as the server starts.

        Every output (virtual input, server monitor, browser monitor, recording) is fed from a
        running engine, so it starts after settings hydration and routing, not on first use.
        A failure (no microphone) is a settings warning, not a startup failure.
        """
        try:
            if self.__m_sound.m_engine.m_is_running():
                return True
            start_res = self.__m_sound.m_engine.m_start()
            if start_res.m_is_ok():
                return True
            warn_msg = f"{LauncherConstants.MSG_ENGINE_START_ERR}: {start_res.m_get_message()}"
            self.__m_settings.m_state_store.m_add_warning(warn_msg)
            ConsoleNotice.s_Problem(warn_msg)
            return False
        except Exception:
            return False
        finally:
            pass

    def __m_load_settings(self) -> ServiceResult[bool]:
        """Read the saved settings and put them into the running parts; warnings are kept."""
        try:
            init_res = self.__m_settings.m_state_store.m_initialize()
            if init_res.m_is_err():
                warn_msg = (
                    f"{LauncherConstants.MSG_SETTINGS_LOAD_ERR}: {init_res.m_get_message()}"
                )
                self.__m_settings.m_state_store.m_add_warning(warn_msg)
                ConsoleNotice.s_Problem(warn_msg)
            applied = SavedSettingsApplier(
                self.__m_settings.m_state_store, self.__m_settings.m_hydrator
            ).m_apply()
            if applied.m_is_err():
                return applied.m_as_error(False)
            return ServiceResult.s_Ok(True)
        except Exception as exc:
            return LoggedFailure.s_Answer(
                LauncherConstants.MSG_INNER_ERROR, exc, RuntimeEventCategory.LIFECYCLE, data=False
            )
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
            return LoggedFailure.s_Answer(
                LauncherConstants.MSG_INNER_ERROR, exc, RuntimeEventCategory.LIFECYCLE, data=False
            )
        finally:
            pass

    def __m_start_http(self) -> ServiceResult[bool]:
        """Let the HTTP server answer; print where the settings and the pages are."""
        try:
            if self.__m_http_server is None:
                return ServiceResult.s_Err(LauncherConstants.MSG_INNER_ERROR, data=False)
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
            return LoggedFailure.s_Answer(
                LauncherConstants.MSG_INNER_ERROR, exc, RuntimeEventCategory.LIFECYCLE, data=False
            )
        finally:
            pass

    def m_stop_http(self) -> ServiceResult[bool]:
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
            return LoggedFailure.s_Answer(
                LauncherConstants.MSG_INNER_ERROR, exc, RuntimeEventCategory.LIFECYCLE, data=False
            )
        finally:
            pass
