"""Builds and owns the runtime log, DSP log sink and debug probes from the launch options."""

import importlib.metadata
import os
import platform
import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from src import AppMetadata
from src.api import ApiRouter, DebugController, HostOriginGuard
from src.app.app_launch_options import AppLaunchOptions
from src.app.console_notice import ConsoleNotice
from src.app.launcher_constants import LauncherConstants
from src.app.part_stopper import PartStopper
from src.app.start_failure_reporter import StartFailureReporter
from src.audio import Float32WavFileWriter, OutputSinkStatus
from src.diagnostics import (
    DeadlineWatcher,
    DebugDirectoryResolver,
    DebugRetentionPolicy,
    DebugSampleCaptureService,
    DeviceFactsWatcher,
    DiagnosticsConstants,
    DiagnosticsOptions,
    DspEventDrain,
    EngineStateWatcher,
    EngineStatusProbe,
    IEngineStatusView,
    IProbeWatcher,
    OutputSinkWatcher,
    ProcessLoadProbe,
    ProcessLoadWatcher,
    RingWatcher,
    RuntimeEventCategory,
    RuntimeLog,
    RuntimeLogDspSink,
    RuntimeLogTailReader,
    TelemetryTraceRecorder,
)
from src.dsp_core import DspBaseConstants, DspLog, ServiceResult
from src.dsp_graph import AudioPipelineService
from src.visualizer import ITelemetryPacketSource


class DiagnosticsBootstrapper:
    """Keeps the launcher small: configure first (boot errors are logged), shut down last."""

    def __init__(
        self,
        options: AppLaunchOptions,
        repo_root: Path,
        env: Mapping[str, str] | None = None,
    ) -> None:
        """Resolve the probe root; nothing is created on disk or started yet."""
        try:
            self.__m_options: AppLaunchOptions = options
            root = DebugDirectoryResolver.s_Resolve(
                options.m_debug_dir, env if env is not None else os.environ, repo_root
            )
            self.__m_diag: DiagnosticsOptions = DiagnosticsOptions(
                options.m_is_dev_mode, options.m_is_telemetry_trace, root
            )
            self.__m_run_stamp: str = RuntimeLog.s_MakeStamp()  # log and trace share it
            self.__m_probe: EngineStatusProbe | None = None
            self.__m_drain: DspEventDrain = DspEventDrain()
            self.__m_load: ProcessLoadProbe = ProcessLoadProbe()
            self.__m_trace: TelemetryTraceRecorder | None = None
            self.__m_capture: DebugSampleCaptureService | None = None
            self.__m_pipeline: AudioPipelineService | None = None
            self.__m_started: bool = False
            self.__m_generation: int = -1
            self.__m_allowed_hosts: list[str] = []
        except Exception:
            raise
        finally:
            pass

    def m_configure(self) -> ServiceResult[DiagnosticsOptions]:
        """Configure RuntimeLog (always) and install the DSP log sink; creates no files yet."""
        try:
            logs_dir = self.__m_diag.m_root_dir / DiagnosticsConstants.LOGS_SUBDIR
            res = RuntimeLog.s_Configure(
                self.__m_diag.m_is_dev_enabled, logs_dir, run_stamp=self.__m_run_stamp
            )
            if res.m_is_err():
                return res.m_as_error()
            DspLog.s_InstallSink(RuntimeLogDspSink())
            RuntimeLog.s_SetPreFlushHook(self.__m_drain.m_drain_once)
            self.__m_generation = RuntimeLog.s_GetGeneration()
            return ServiceResult.s_Ok(self.__m_diag)
        except Exception as exc:
            return ServiceResult.s_Err(f"Diagnostics configure failed: {exc}")
        finally:
            pass

    def m_attach_engine(
        self,
        view: IEngineStatusView,
        read_output_status: Callable[[], dict[str, OutputSinkStatus]] | None = None,
        read_device_facts: Callable[[], dict[str, Any]] | None = None,
    ) -> bool:
        """Create the engine status probe (always on, it only logs through RuntimeLog)."""
        try:
            watchers: list[IProbeWatcher] = [EngineStateWatcher(view), RingWatcher(view)]
            if read_output_status is not None:
                watchers.append(OutputSinkWatcher(read_output_status))
            if read_device_facts is not None:
                watchers.append(DeviceFactsWatcher(read_device_facts))
            watchers.append(ProcessLoadWatcher(self.__m_load))
            self.__m_probe = EngineStatusProbe(watchers, drain=self.__m_drain)
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_LibraryVersions() -> dict[str, str]:
        """Return installed versions of the audio-relevant libraries ('not installed' if absent).

        Of the ONNX Runtime packages only the installed ones are listed; none at all is reported
        under the plain name.
        """
        try:
            versions: dict[str, str] = {}
            names = DiagnosticsConstants.LIBRARIES + DiagnosticsConstants.ONNXRUNTIME_PACKAGES
            for name in names:
                try:
                    versions[name] = importlib.metadata.version(name)
                except importlib.metadata.PackageNotFoundError:
                    if name not in DiagnosticsConstants.ONNXRUNTIME_PACKAGES:
                        versions[name] = LauncherConstants.MSG_NOT_INSTALLED
            if not set(versions).intersection(DiagnosticsConstants.ONNXRUNTIME_PACKAGES):
                plain = DiagnosticsConstants.ONNXRUNTIME_PACKAGES[0]
                versions[plain] = LauncherConstants.MSG_NOT_INSTALLED
            return versions
        except Exception:
            return {}
        finally:
            pass

    @staticmethod
    def c_LogWindow(start_wall_ns: int, end_wall_ns: int) -> list[str]:
        """Return the log entries written between two wall-clock marks (for capture manifests)."""
        try:
            RuntimeLog.s_Flush()
            path = RuntimeLog.s_GetLogPath()
            if path is None:
                return []
            res = RuntimeLogTailReader.s_ReadWindow(
                path, start_wall_ns, end_wall_ns, DiagnosticsConstants.CAPTURE_LOG_MAX_ENTRIES
            )
            return res.m_get_data() or []
        except Exception:
            return []
        finally:
            pass

    def __m_print_telemetry_banner(self) -> bool:
        """Print the multi-line use-at-your-own-risk banner for --telemetry to stderr."""
        try:
            root = self.__m_diag.m_root_dir
            bytes_per_mb = DspBaseConstants.BYTES_PER_MB
            disk = LauncherConstants.MSG_TELEMETRY_DISK.format(
                limit_mb=DiagnosticsConstants.SAMPLES_MAX_TOTAL_BYTES // bytes_per_mb,
                runs=DiagnosticsConstants.RUNS_KEPT,
                total_mb=DiagnosticsConstants.DEBUG_MAX_TOTAL_BYTES // bytes_per_mb,
            )
            bar = "=" * 78
            lines = (
                bar,
                f"[{AppMetadata.NAME}] --telemetry: {DiagnosticsConstants.TELEMETRY_RISK_NOTICE}",
                LauncherConstants.MSG_TELEMETRY_WORK,
                disk,
                LauncherConstants.MSG_TELEMETRY_DIR.format(root=root),
                LauncherConstants.MSG_TELEMETRY_SCOPE,
                bar,
            )
            sys.stderr.write("\n".join(lines) + "\n")
            return True
        except Exception:
            return False
        finally:
            pass

    def m_attach_probes(
        self,
        telemetry: ITelemetryPacketSource,
        pipeline: AudioPipelineService,
        describe_context: Callable[[], dict[str, Any]],
        get_sample_rate: Callable[[], int],
        router: ApiRouter,
        guard: HostOriginGuard | None,
    ) -> bool:
        """Create the --telemetry services and register the /api/debug routes for active flags.

        False when the services or the routes could not be set up; the routes are registered
        even without the services.
        """
        try:
            if guard is not None:
                self.__m_allowed_hosts = sorted(guard.m_get_allowed_hosts())
            if self.__m_probe is not None:
                self.__m_probe.m_add_watcher(DeadlineWatcher(telemetry))
            services_ready = True
            if self.__m_diag.m_is_telemetry_enabled:
                services_ready = self.__m_create_telemetry_services(
                    telemetry, pipeline, get_sample_rate
                )
            registered = self.__m_register_debug_routes(
                pipeline, describe_context, get_sample_rate, router, guard
            )
            return services_ready and registered
        except Exception:
            return False
        finally:
            pass

    def __m_create_telemetry_services(
        self,
        telemetry: ITelemetryPacketSource,
        pipeline: AudioPipelineService,
        get_sample_rate: Callable[[], int],
    ) -> bool:
        """Create the trace recorder and the sample capture; False without their folders."""
        try:
            root = self.__m_diag.m_root_dir
            subdirs = (DiagnosticsConstants.TELEMETRY_SUBDIR, DiagnosticsConstants.SAMPLES_SUBDIR)
            layout = DebugDirectoryResolver.s_EnsureLayout(root, subdirs)
            if layout.m_is_err():
                RuntimeLog.s_Error(layout.m_get_message(), RuntimeEventCategory.PROBE)
                return False
            self.__m_trace = TelemetryTraceRecorder(
                telemetry,
                root / DiagnosticsConstants.TELEMETRY_SUBDIR,
                read_load=self.__m_load.m_get_last,
                run_stamp=self.__m_run_stamp,
            )
            self.__m_capture = DebugSampleCaptureService(
                root / DiagnosticsConstants.SAMPLES_SUBDIR, Float32WavFileWriter.s_Write
            )
            self.__m_capture.m_set_providers(
                self.__m_trace.m_get_recent_packets, self.c_LogWindow, get_sample_rate
            )
            has_tap = pipeline.m_add_tap_sink(self.__m_capture)
            StartFailureReporter.s_Check(has_tap, LauncherConstants.PART_CAPTURE_TAP)
            self.__m_pipeline = pipeline if has_tap else None
            self.__m_print_telemetry_banner()
            RuntimeLog.s_Debug(
                f"--telemetry enabled: {DiagnosticsConstants.TELEMETRY_RISK_NOTICE}",
                RuntimeEventCategory.PROBE,
                root=str(root),
            )
            return True
        except Exception as exc:
            RuntimeLog.s_Error("No telemetry services", RuntimeEventCategory.PROBE, exc=exc)
            return False
        finally:
            pass

    def __m_register_debug_routes(
        self,
        pipeline: AudioPipelineService,
        describe_context: Callable[[], dict[str, Any]],
        get_sample_rate: Callable[[], int],
        router: ApiRouter,
        guard: HostOriginGuard | None,
    ) -> bool:
        """Register the /api/debug routes for the active flags."""
        try:

            def list_known_taps() -> frozenset[str]:
                """Return node ids of the active master chain."""
                try:
                    plan = pipeline.m_get_graph().m_get_active_plan()
                    return frozenset(node.m_get_node_id() for node in plan.m_ordered_nodes)
                except Exception:
                    return frozenset()
                finally:
                    pass

            return DebugController(
                options=self.__m_diag,
                capture=self.__m_capture,
                trace=self.__m_trace,
                list_known_taps=list_known_taps,
                get_sample_rate=get_sample_rate,
                describe_context=describe_context,
                guard=guard,
            ).m_register_routes(router)
        except Exception:
            return False
        finally:
            pass

    def __m_remove_old_runs(self) -> bool:
        """Delete the logs and traces of old runs; True when both folders are within the limit."""
        try:
            is_clean = True
            for subdir in (DiagnosticsConstants.LOGS_SUBDIR, DiagnosticsConstants.TELEMETRY_SUBDIR):
                removed = DebugRetentionPolicy.s_KeepNewestRuns(
                    self.__m_diag.m_root_dir / subdir, DiagnosticsConstants.RUNS_KEPT
                )
                if removed.m_is_err():
                    RuntimeLog.s_Error(removed.m_get_message(), RuntimeEventCategory.PROBE)
                    is_clean = False
            return is_clean
        except Exception:
            return False
        finally:
            pass

    def m_start(self) -> bool:
        """Start the log sync thread and probes, log the boot facts."""
        try:
            if self.__m_started:
                return True
            report = StartFailureReporter.s_Check
            report(RuntimeLog.s_Start(), LauncherConstants.PART_LOG_SYNC)
            self.__m_remove_old_runs()
            if self.__m_diag.m_is_any_enabled():
                report(self.__m_load.m_start(), LauncherConstants.PART_LOAD_PROBE)
            if self.__m_probe is not None:
                report(self.__m_probe.m_start(), LauncherConstants.PART_ENGINE_PROBE)
            if self.__m_capture is not None:
                report(self.__m_capture.m_start(), LauncherConstants.PART_CAPTURE_WRITER)
            if self.__m_trace is not None:
                report(self.__m_trace.m_start(), LauncherConstants.PART_TRACE_RECORDER)
            RuntimeLog.s_Info(
                "boot",
                RuntimeEventCategory.LIFECYCLE,
                app=f"{AppMetadata.NAME} {AppMetadata.VERSION}",
                python=sys.version.split()[0],
                platform=platform.platform(),
                dev=self.__m_diag.m_is_dev_enabled,
                telemetry=self.__m_diag.m_is_telemetry_enabled,
                http=f"{self.__m_options.m_http_host}:{self.__m_options.m_http_port}",
                test_env=self.__m_options.m_is_test_env(),
                allowed_hosts=self.__m_allowed_hosts,
                libraries=self.c_LibraryVersions(),
            )
            if self.__m_diag.m_is_dev_enabled:
                logs_dir = self.__m_diag.m_root_dir / DiagnosticsConstants.LOGS_SUBDIR
                ConsoleNotice.s_Info(LauncherConstants.MSG_DEV_LOG.format(logs_dir=logs_dir))
            self.__m_started = True
            return True
        except Exception:
            return False
        finally:
            pass

    def m_stop(self) -> bool:
        """Stop probes, make the final log push (drains DSP events), then remove sink and hook.

        The shared log, sink and hook are only torn down when this instance installed the current
        setup; a newer launcher in the same process keeps its logging. False when a part did not
        end well: it is named in the log, a log that cannot be written on the console alone.
        """
        try:
            stopper = PartStopper()
            stop_part = stopper.m_stop_part
            stop_part(LauncherConstants.PART_LOAD_PROBE, self.__m_load.m_stop)
            capture, pipeline = self.__m_capture, self.__m_pipeline
            if capture is not None:
                stop_part(LauncherConstants.PART_CAPTURE_WRITER, capture.m_stop)
                if pipeline is not None:
                    self.__m_pipeline = None  # a second stop has no tap left to remove
                    stop_part(
                        LauncherConstants.PART_CAPTURE_TAP,
                        lambda: pipeline.m_remove_tap_sink(capture),
                    )
            if self.__m_trace is not None:
                stop_part(LauncherConstants.PART_TRACE_RECORDER, self.__m_trace.m_stop)
            if self.__m_probe is not None:
                stop_part(LauncherConstants.PART_ENGINE_PROBE, self.__m_probe.m_stop)
            self.__m_started = False
            if RuntimeLog.s_GetGeneration() == self.__m_generation:
                stop_part(LauncherConstants.PART_LOG_SYNC, RuntimeLog.s_Shutdown)
                RuntimeLog.s_SetPreFlushHook(None)
                DspLog.s_InstallSink(None)
            return stopper.m_get_result().m_is_ok()
        except Exception as exc:
            ConsoleNotice.s_Problem(f"{LauncherConstants.MSG_STOP_ERR}: {exc}")
            return False
        finally:
            pass
