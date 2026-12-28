"""REST controller for the --dev / --telemetry debug probes (status, log tail, mark, captures)."""

from collections.abc import Callable
from typing import Any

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
            ok = router.m_register_route(
                ApiRoute(
                    HttpMethod.GET,
                    DebugRouteConstants.ROUTE_STATUS,
                    self.m_get_status,
                    RuntimeEventCategory.PROBE,
                    is_polled=True,
                )
            )
            if self.__m_options.m_is_dev_enabled():
                for route in (
                    DebugRouteConstants.ROUTE_LOG_TAIL,
                    DebugRouteConstants.ROUTE_LOG_TAIL_LINES,
                ):
                    ok = ok and router.m_register_route(
                        ApiRoute(
                            HttpMethod.GET,
                            route,
                            self.m_get_log_tail,
                            RuntimeEventCategory.PROBE,
                            is_polled=True,
                        )
                    )
                ok = ok and router.m_register_route(
                    ApiRoute(
                        HttpMethod.POST,
                        DebugRouteConstants.ROUTE_MARK,
                        self.m_post_mark,
                        RuntimeEventCategory.PROBE,
                    )
                )
            if self.__m_options.m_is_telemetry_enabled() and self.__m_capture is not None:
                ok = ok and router.m_register_route(
                    ApiRoute(
                        HttpMethod.POST,
                        DebugRouteConstants.ROUTE_SAMPLES,
                        self.m_post_capture,
                        RuntimeEventCategory.PROBE,
                    )
                )
                ok = ok and router.m_register_route(
                    ApiRoute(
                        HttpMethod.GET,
                        DebugRouteConstants.ROUTE_SAMPLES,
                        self.m_list_captures,
                        RuntimeEventCategory.PROBE,
                    )
                )
                ok = ok and router.m_register_route(
                    ApiRoute(
                        HttpMethod.GET,
                        DebugRouteConstants.ROUTE_SAMPLE,
                        self.m_get_capture,
                        RuntimeEventCategory.PROBE,
                    )
                )
            return ok
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_Summary(manifest_dict: dict[str, Any]) -> dict[str, Any]:
        """Reduce a manifest to the listing fields (no telemetry or log excerpt)."""
        try:
            keys = ("capture_id", "label", "state", "created_utc", "seconds", "taps", "error")
            return {key: manifest_dict.get(key) for key in keys}
        except Exception:
            return {}
        finally:
            pass

    def m_get_status(
        self, _params: dict[str, str], _payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """Return flags, log counters, trace path, last captures and the allowed hosts."""
        try:
            trace_path = self.__m_trace.m_get_trace_path() if self.__m_trace is not None else None
            status: dict[str, object] = {
                "flags": self.__m_options.m_to_status_dict(),
                "log": RuntimeLog.s_GetStatusDict(),
                "trace": (
                    {
                        "path": str(trace_path) if trace_path is not None else None,
                        "capped": self.__m_trace.m_is_capped(),
                    }
                    if self.__m_trace is not None
                    else None
                ),
                "captures": (
                    [
                        self.c_Summary(manifest.m_to_dict())
                        for manifest in self.__m_capture.m_list_captures()[:5]
                    ]
                    if self.__m_capture is not None
                    else None
                ),
            }
            if self.__m_guard is not None:
                status["allowed_hosts"] = sorted(self.__m_guard.m_get_allowed_hosts())
            return ServiceResult.s_Ok(status, DebugRouteConstants.MSG_STATUS)
        except Exception as exc:
            return ServiceResult.s_Err(f"Debug status failed: {exc}")
        finally:
            pass

    def m_get_log_tail(
        self, params: dict[str, str], _payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """Sync the log, then return the newest entries (path parameter: number of entries)."""
        try:
            lines = DiagnosticsConstants.TAIL_DEFAULT_LINES
            raw = params.get("lines")
            if raw is not None:
                if not raw.isdigit():
                    return ServiceResult.s_Err(
                        "lines must be a positive integer", code=StatusCode.INVALID_PARAMETER
                    )
                lines = int(raw)
            RuntimeLog.s_Flush()
            path = RuntimeLog.s_GetLogPath()
            if path is None:
                return ServiceResult.s_Ok(
                    {"entries": [], "path": None}, DebugRouteConstants.MSG_NO_LOG
                )
            res = RuntimeLogTailReader.s_ReadTail(path, lines)
            entries = res.m_get_data()
            if res.m_is_err() or entries is None:
                return ServiceResult.s_Err(res.m_get_message(), code=res.m_get_code())
            return ServiceResult.s_Ok({"entries": entries, "path": str(path)}, "Log tail")
        except Exception as exc:
            return ServiceResult.s_Err(f"Log tail failed: {exc}")
        finally:
            pass

    def m_post_mark(
        self, _params: dict[str, str], payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """Write a PROBE mark entry (reproduction boundary) and sync the log."""
        try:
            note = payload.get("note")
            if (
                not isinstance(note, str)
                or not note.strip()
                or len(note) > DebugRouteConstants.MARK_MAX_CHARS
            ):
                return ServiceResult.s_Err(
                    DebugRouteConstants.MSG_MARK_REQUIRED, code=StatusCode.INVALID_PARAMETER
                )
            logged = RuntimeLog.s_Info(f"mark: {note}", RuntimeEventCategory.PROBE, note=note)
            RuntimeLog.s_Flush()
            return ServiceResult.s_Ok({"note": note, "logged": logged}, "Mark written")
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
                return ServiceResult.s_Err("Captures are not enabled")
            taps = payload.get("taps")
            if not isinstance(taps, list) or not all(isinstance(tap, str) for tap in taps):
                return ServiceResult.s_Err(
                    DebugRouteConstants.MSG_TAPS_REQUIRED, code=StatusCode.INVALID_PARAMETER
                )
            seconds = JsonNumber.s_Float(
                payload.get("seconds", DebugRouteConstants.DEFAULT_CAPTURE_SECONDS)
            )
            if seconds is None:
                return ServiceResult.s_Err(
                    DebugRouteConstants.MSG_SECONDS_NUMBER, code=StatusCode.INVALID_PARAMETER
                )
            label = payload.get("label", "")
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
                return ServiceResult.s_Err(res.m_get_message(), code=res.m_get_code())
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
                return ServiceResult.s_Err("Captures are not enabled")
            items = [
                self.c_Summary(manifest.m_to_dict())
                for manifest in self.__m_capture.m_list_captures()
            ]
            return ServiceResult.s_Ok({"captures": items}, "Captures")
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
                return ServiceResult.s_Err("Captures are not enabled")
            res = self.__m_capture.m_get_capture(params.get("capture_id", ""))
            manifest = res.m_get_data()
            if res.m_is_err() or manifest is None:
                return ServiceResult.s_Err(res.m_get_message(), code=res.m_get_code())
            return ServiceResult.s_Ok(manifest.m_to_dict(), "Capture")
        except Exception as exc:
            return ServiceResult.s_Err(f"Capture lookup failed: {exc}")
        finally:
            pass
