"""Writes one runtime log entry per API request (INFO with --dev, 5xx always as ERROR)."""

import json
from collections.abc import Mapping
from http import HTTPStatus

from src.diagnostics.enums import RuntimeEventCategory, RuntimeLogSeverity
from src.diagnostics.runtime_log import RuntimeLog


class ApiActionLogger:
    """Keeps the HTTP handler small: all request logging decisions live here."""

    HTTP_SERVER_ERROR: int = HTTPStatus.INTERNAL_SERVER_ERROR
    HTTP_CLIENT_ERROR: int = HTTPStatus.BAD_REQUEST
    MS_FORMAT: str = ".1f"

    @staticmethod
    def c_CleanPath(path: str) -> str:
        """Strip query, fragment and trailing slash."""
        try:
            return path.split("?")[0].split("#")[0].rstrip("/") or "/"
        except Exception:
            return "/"
        finally:
            pass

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
            clean = ApiActionLogger.c_CleanPath(path)
            message = f"{method} {clean} {status} ({duration_ms:{ApiActionLogger.MS_FORMAT}} ms)"
            fields: dict[str, object] = {}
            if status >= ApiActionLogger.HTTP_SERVER_ERROR:
                fields["response_message"] = response.get("message")
                fields["body"] = ApiActionLogger.c_DecodeBody(body)
                return RuntimeLog.s_Write(
                    RuntimeLogSeverity.ERROR, message, category, fields, None, 1
                )
            if not RuntimeLog.s_IsEnabled(RuntimeLogSeverity.INFO):
                return False
            if is_polled and method.upper() == "GET":
                return False
            decoded = ApiActionLogger.c_DecodeBody(body)
            if decoded is not None:
                fields["body"] = decoded
            severity = RuntimeLogSeverity.INFO
            if status >= ApiActionLogger.HTTP_CLIENT_ERROR:
                severity = RuntimeLogSeverity.WARNING
                fields["response_message"] = response.get("message")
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
            clean = ApiActionLogger.c_CleanPath(path)
            return RuntimeLog.s_Write(
                RuntimeLogSeverity.ERROR,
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
