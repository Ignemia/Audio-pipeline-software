"""Writes one runtime log entry per API request (INFO with --dev, 5xx always as ERROR)."""

import json
from collections.abc import Mapping
from http import HTTPStatus

from src.common import UrlPath
from src.diagnostics.enums import RuntimeEventCategory
from src.diagnostics.runtime_log import RuntimeLog
from src.dsp_core import DspLogSeverity, ServiceResultKeys


class ApiActionLogger:
    """Keeps the HTTP handler small: all request logging decisions live here."""

    HTTP_SERVER_ERROR: int = HTTPStatus.INTERNAL_SERVER_ERROR
    HTTP_CLIENT_ERROR: int = HTTPStatus.BAD_REQUEST
    MS_FORMAT: str = ".1f"

    @staticmethod
    def c_DecodeBody(body: bytes) -> object:
        """Return the JSON value of a request body, or its text when it is not JSON."""
        try:
            if not body:
                return None
            text = body.decode("utf-8", errors="replace")
            try:
                return json.loads(text)
            except ValueError:
                return text
        except Exception:
            return None
        finally:
            pass

    @staticmethod
    def s_LogDispatch(
        method: str,
        path: str,
        status: int,
        duration_ms: float,
        body: bytes,
        response: Mapping[str, object],
        category: RuntimeEventCategory = RuntimeEventCategory.API,
        is_polled: bool = False,
    ) -> bool:
        """Log one dispatched request; returns True when an entry was kept.

        ``category`` and ``is_polled`` come from the route that answered; a successful GET of
        a polled route is left out.
        """
        try:
            clean = UrlPath.s_Clean(path)
            message = f"{method} {clean} {status} ({duration_ms:{ApiActionLogger.MS_FORMAT}} ms)"
            fields: dict[str, object] = {}
            if status >= ApiActionLogger.HTTP_SERVER_ERROR:
                fields["response_message"] = response.get(ServiceResultKeys.MESSAGE)
                sent = ApiActionLogger.c_DecodeBody(body)
                # Logs go into bug reports: without --dev (no INFO) the values stay out.
                if RuntimeLog.s_IsEnabled(DspLogSeverity.INFO):
                    fields["body"] = sent
                elif isinstance(sent, dict):
                    fields["body_keys"] = sorted(sent)
                return RuntimeLog.s_Write(
                    DspLogSeverity.ERROR, message, category, fields, None, 1
                )
            if not RuntimeLog.s_IsEnabled(DspLogSeverity.INFO):
                return False
            if is_polled and method.upper() == "GET":
                return False
            decoded = ApiActionLogger.c_DecodeBody(body)
            if decoded is not None:
                fields["body"] = decoded
            severity = DspLogSeverity.INFO
            if status >= ApiActionLogger.HTTP_CLIENT_ERROR:
                severity = DspLogSeverity.WARNING
                fields["response_message"] = response.get(ServiceResultKeys.MESSAGE)
            return RuntimeLog.s_Write(severity, message, category, fields, None, 1)
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_LogFailure(
        method: str,
        path: str,
        exc: BaseException,
        category: RuntimeEventCategory = RuntimeEventCategory.API,
    ) -> bool:
        """Log an exception that escaped the API dispatch (always written, with traceback)."""
        try:
            clean = UrlPath.s_Clean(path)
            return RuntimeLog.s_Write(
                DspLogSeverity.ERROR,
                f"{method} {clean} dispatch failed",
                category,
                {},
                exc,
                1,
            )
        except Exception:
            return False
        finally:
            pass
