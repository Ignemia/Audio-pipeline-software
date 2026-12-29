"""REST controller for the --dev / --telemetry debug probes (status, log tail, mark, captures)."""

from collections.abc import Callable
from typing import Any

from src.api.api_response_keys import ApiResponseKeys
from src.api.api_route import ApiRoute
from src.api.api_router import ApiRouter
from src.api.base_api_controller import BaseApiController
from src.api.debug_route_constants import DebugRouteConstants
from src.api.enums import HttpMethod
from src.api.host_origin_guard import HostOriginGuard
from src.common import JsonNumber
from src.diagnostics import (
    DebugSampleCaptureService,
    DiagnosticsConstants,
    DiagnosticsOptions,
    RuntimeEventCategory,
    RuntimeLog,
    RuntimeLogTailReader,
    TelemetryTraceRecorder,
)
from src.dsp_core import ServiceResult, StatusCode


class DebugController(BaseApiController):
    """Registers only the routes whose flag is set; everything else stays a plain 404."""

    def __init__(
        self,
        options: DiagnosticsOptions,
        capture: DebugSampleCaptureService | None,
        trace: TelemetryTraceRecorder | None,
        list_known_taps: Callable[[], frozenset[str]],
        get_sample_rate: Callable[[], int],
        describe_context: Callable[[], dict[str, Any]],
        guard: HostOriginGuard | None = None,
    ) -> None:
        """Bind the probe services and the providers used to describe a capture."""
        try:
            self.__m_options: DiagnosticsOptions = options
            self.__m_capture: DebugSampleCaptureService | None = capture
            self.__m_trace: TelemetryTraceRecorder | None = trace
            self.__m_list_known_taps: Callable[[], frozenset[str]] = list_known_taps
            self.__m_get_sample_rate: Callable[[], int] = get_sample_rate
            self.__m_describe_context: Callable[[], dict[str, Any]] = describe_context
            self.__m_guard: HostOriginGuard | None = guard
        except Exception:
            raise
        finally:
            pass

    def m_register_routes(self, router: ApiRouter) -> bool:
        """Register status always, log routes with --dev, capture routes with --telemetry."""
        try:
            if not self.__m_options.m_is_any_enabled():
                return True
            routes = [
                ApiRoute(
                    HttpMethod.GET,
                    DebugRouteConstants.ROUTE_STATUS,
                    self.m_get_status,
                    RuntimeEventCategory.PROBE,
                    is_polled=True,
                ),
            ]
            if self.__m_options.m_is_dev_enabled:
                routes += [
                    ApiRoute(
                        HttpMethod.GET,
                        DebugRouteConstants.ROUTE_LOG_TAIL,
                        self.m_get_log_tail,
                        RuntimeEventCategory.PROBE,
                        is_polled=True,
                    ),
                    ApiRoute(
                        HttpMethod.GET,
                        DebugRouteConstants.ROUTE_LOG_TAIL_LINES,
                        self.m_get_log_tail,
                        RuntimeEventCategory.PROBE,
                        is_polled=True,
                    ),
                    ApiRoute(
                        HttpMethod.POST,
                        DebugRouteConstants.ROUTE_MARK,
                        self.m_post_mark,
                        RuntimeEventCategory.PROBE,
                    ),
                ]
            if self.__m_options.m_is_telemetry_enabled and self.__m_capture is not None:
                routes += [
                    ApiRoute(
                        HttpMethod.POST,
                        DebugRouteConstants.ROUTE_SAMPLES,
                        self.m_post_capture,
                        RuntimeEventCategory.PROBE,
                    ),
                    ApiRoute(
                        HttpMethod.GET,
                        DebugRouteConstants.ROUTE_SAMPLES,
                        self.m_list_captures,
                        RuntimeEventCategory.PROBE,
                    ),
                    ApiRoute(
                        HttpMethod.GET,
                        DebugRouteConstants.ROUTE_SAMPLE,
                        self.m_get_capture,
                        RuntimeEventCategory.PROBE,
                    ),
                ]
            return self.m_register_all(router, routes)
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_Summary(manifest_dict: dict[str, Any]) -> dict[str, Any]:
        """Reduce a manifest to the listing fields (no telemetry or log excerpt)."""
        try:
            return {key: manifest_dict.get(key) for key in DebugRouteConstants.SUMMARY_KEYS}
        except Exception as exc:
            raise RuntimeError(f"A capture could not be summarised: {exc}") from exc
        finally:
            pass

    def m_get_status(
        self, _params: dict[str, str], _payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """Return flags, log counters, trace path, last captures and the allowed hosts."""
        try:
            trace: dict[str, object] | None = None
            if self.__m_trace is not None:
                trace_path = self.__m_trace.m_get_trace_path()
                trace = {
                    ApiResponseKeys.PATH: str(trace_path) if trace_path is not None else None,
                    ApiResponseKeys.CAPPED: self.__m_trace.m_is_capped(),
                }
            status: dict[str, object] = {
                ApiResponseKeys.FLAGS: self.__m_options.m_to_status_dict(),
                ApiResponseKeys.LOG: RuntimeLog.s_GetStatusDict(),
                ApiResponseKeys.TRACE: trace,
                ApiResponseKeys.CAPTURES: (
                    [
                        self.c_Summary(manifest.m_to_dict())
                        for manifest in self.__m_capture.m_list_captures()[
                            : DebugRouteConstants.STATUS_CAPTURE_COUNT
                        ]
                    ]
                    if self.__m_capture is not None
                    else None
                ),
            }
            if self.__m_guard is not None:
                status[ApiResponseKeys.ALLOWED_HOSTS] = sorted(self.__m_guard.m_get_allowed_hosts())
            return ServiceResult.s_Ok(status, DebugRouteConstants.MSG_STATUS)
        except Exception as exc:
            return ServiceResult.s_Err(f"Debug status failed: {exc}")
        finally:
            pass

    @staticmethod
    def c_FlushLog() -> dict[str, object]:
        """Write the buffered log; returns the reason as a warning when the disk refuses."""
        try:
            flushed = RuntimeLog.s_Flush()
            return {ApiResponseKeys.WARNING: flushed.m_get_message()} if flushed.m_is_err() else {}
        except Exception:
            raise
        finally:
            pass

    def m_get_log_tail(
        self, params: dict[str, str], _payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """Sync the log, then return the newest entries (path parameter: number of entries)."""
        try:
            lines = DiagnosticsConstants.TAIL_DEFAULT_LINES
            raw = params.get(DebugRouteConstants.PARAM_LINES)
            if raw is not None:
                if not raw.isdecimal():
                    return ServiceResult.s_Err(
                        DebugRouteConstants.MSG_LINES_INVALID, code=StatusCode.INVALID_PARAMETER
                    )
                lines = int(raw)
            problem = DebugController.c_FlushLog()
            path = RuntimeLog.s_GetLogPath()
            if path is None:
                empty: dict[str, object] = {ApiResponseKeys.ENTRIES: [], ApiResponseKeys.PATH: None}
                return ServiceResult.s_Ok({**empty, **problem}, DebugRouteConstants.MSG_NO_LOG)
            res = RuntimeLogTailReader.s_ReadTail(path, lines)
            entries = res.m_get_data()
            if res.m_is_err() or entries is None:
                return res.m_as_error()
            found: dict[str, object] = {
                ApiResponseKeys.ENTRIES: entries,
                ApiResponseKeys.PATH: str(path),
                **problem,
            }
            return ServiceResult.s_Ok(found, DebugRouteConstants.MSG_LOG_TAIL)
        except Exception as exc:
            return ServiceResult.s_Err(f"Log tail failed: {exc}")
        finally:
            pass

    def m_post_mark(
        self, _params: dict[str, str], payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """Write a PROBE mark entry (reproduction boundary) and sync the log."""
        try:
            note = payload.get(DebugRouteConstants.KEY_NOTE)
            if (
                not isinstance(note, str)
                or not note.strip()
                or len(note) > DebugRouteConstants.MARK_MAX_CHARS
            ):
                return ServiceResult.s_Err(
                    DebugRouteConstants.MSG_MARK_REQUIRED, code=StatusCode.INVALID_PARAMETER
                )
            logged = RuntimeLog.s_Info(f"mark: {note}", RuntimeEventCategory.PROBE, note=note)
            marked: dict[str, object] = {
                ApiResponseKeys.NOTE: note,
                ApiResponseKeys.LOGGED: logged,
                **DebugController.c_FlushLog(),
            }
            return ServiceResult.s_Ok(marked, DebugRouteConstants.MSG_MARK_WRITTEN)
        except Exception as exc:
            return ServiceResult.s_Err(f"Mark failed: {exc}")
        finally:
            pass

    def m_post_capture(
        self, _params: dict[str, str], payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """Validate and arm a capture of the requested taps; returns the ARMED manifest."""
        try:
            if self.__m_capture is None:
                return ServiceResult.s_Err(DebugRouteConstants.MSG_CAPTURES_DISABLED)
            taps = payload.get(DebugRouteConstants.KEY_TAPS)
            if not isinstance(taps, list) or not all(isinstance(tap, str) for tap in taps):
                return ServiceResult.s_Err(
                    DebugRouteConstants.MSG_TAPS_REQUIRED, code=StatusCode.INVALID_PARAMETER
                )
            seconds = JsonNumber.s_Float(
                payload.get(
                    DebugRouteConstants.KEY_SECONDS, DebugRouteConstants.DEFAULT_CAPTURE_SECONDS
                )
            )
            if seconds is None:
                return ServiceResult.s_Err(
                    DebugRouteConstants.MSG_SECONDS_NUMBER, code=StatusCode.INVALID_PARAMETER
                )
            label = payload.get(DebugRouteConstants.KEY_LABEL, "")
            res = self.__m_capture.m_request_capture(
                taps,
                seconds,
                label if isinstance(label, str) else "",
                self.__m_list_known_taps(),
                self.__m_get_sample_rate(),
                self.__m_describe_context(),
            )
            manifest = res.m_get_data()
            if res.m_is_err() or manifest is None:
                return res.m_as_error()
            RuntimeLog.s_Info(
                f"capture armed: {manifest.m_get_capture_id()}",
                RuntimeEventCategory.PROBE,
                taps=list(manifest.m_get_taps()),
                seconds=seconds,
            )
            return ServiceResult.s_Ok(manifest.m_to_dict(), DebugRouteConstants.MSG_CAPTURE_ARMED)
        except Exception as exc:
            return ServiceResult.s_Err(f"Capture request failed: {exc}")
        finally:
            pass

    def m_list_captures(
        self, _params: dict[str, str], _payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """List stored and active captures (summaries, newest first)."""
        try:
            if self.__m_capture is None:
                return ServiceResult.s_Err(DebugRouteConstants.MSG_CAPTURES_DISABLED)
            items = [
                self.c_Summary(manifest.m_to_dict())
                for manifest in self.__m_capture.m_list_captures()
            ]
            listed: dict[str, object] = {ApiResponseKeys.CAPTURES: items}
            return ServiceResult.s_Ok(listed, DebugRouteConstants.MSG_CAPTURES)
        except Exception as exc:
            return ServiceResult.s_Err(f"Capture listing failed: {exc}")
        finally:
            pass

    def m_get_capture(
        self, params: dict[str, str], _payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """Return one capture manifest by id."""
        try:
            if self.__m_capture is None:
                return ServiceResult.s_Err(DebugRouteConstants.MSG_CAPTURES_DISABLED)
            capture_id = params.get(DebugRouteConstants.PARAM_CAPTURE_ID, "")
            res = self.__m_capture.m_get_capture(capture_id)
            manifest = res.m_get_data()
            if res.m_is_err() or manifest is None:
                return res.m_as_error()
            return ServiceResult.s_Ok(manifest.m_to_dict(), DebugRouteConstants.MSG_CAPTURE)
        except Exception as exc:
            return ServiceResult.s_Err(f"Capture lookup failed: {exc}")
        finally:
            pass
