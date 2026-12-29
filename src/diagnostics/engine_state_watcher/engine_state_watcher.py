"""Watches the engine's status, configuration, DSP errors and speaker capture."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

from src.diagnostics.diagnostics_constants import DiagnosticsConstants
from src.diagnostics.enums import RuntimeEventCategory
from src.diagnostics.i_engine_status_view import IEngineStatusView
from src.diagnostics.i_probe_watcher import IProbeWatcher
from src.diagnostics.runtime_log import RuntimeLog
from src.dsp_core import DspLogSeverity


class EngineStateWatcher(IProbeWatcher):
    """New DSP errors and a failed status are ERROR; the other changes are INFO."""

    def __init__(
        self, view: IEngineStatusView, read_clock_s: Callable[[], float] = time.monotonic
    ) -> None:
        """Bind the engine view; the first poll records the baseline."""
        try:
            self.__m_read_clock_s: Callable[[], float] = read_clock_s
            self.__m_next_error_s: float = 0.0
            self.__m_view: IEngineStatusView = view
            self.__m_baseline: bool = False
            self.__m_status: str = ""
            self.__m_config: dict[str, Any] = {}
            self.__m_errors: int = 0
            self.__m_loopback: bool = False
        except Exception:
            raise
        finally:
            pass

    def __m_log_errors(self, errors: int) -> int:
        """Report DSP errors, at most once per PROBE_REPEAT_INTERVAL_S while they go on.

        ``new`` counts every error since the last entry, so none gets lost.
        """
        try:
            if errors <= self.__m_errors:
                self.__m_errors = errors  # a restarted engine counts from zero again
                return 0
            now_s = self.__m_read_clock_s()
            if now_s < self.__m_next_error_s:
                return 0
            RuntimeLog.s_Write(
                DspLogSeverity.ERROR,
                "New DSP error(s) in the audio engine",
                RuntimeEventCategory.ENGINE,
                {
                    "new": errors - self.__m_errors,
                    "total": errors,
                    "last": self.__m_view.m_get_last_dsp_error(),
                },
                location=DiagnosticsConstants.PROBE_LOCATION,
            )
            self.__m_errors = errors
            self.__m_next_error_s = now_s + DiagnosticsConstants.PROBE_REPEAT_INTERVAL_S
            return 1
        except Exception as exc:
            raise RuntimeError(f"DSP errors could not be reported: {exc}") from exc
        finally:
            pass

    def m_poll(self) -> int:
        """Log what changed in the engine since the last poll."""
        try:
            view = self.__m_view
            state = view.m_get_status()
            status = state.value
            config = dict(view.m_get_config().m_to_dict())
            errors = view.m_get_dsp_error_count()
            loopback = view.m_is_loopback_wanted()
            engine = RuntimeEventCategory.ENGINE
            logged = 0
            if not self.__m_baseline:
                RuntimeLog.s_Info("engine baseline", engine, status=status, config=config)
                self.__m_errors = errors
            else:
                logged += self.__m_log_errors(errors)
                if status != self.__m_status:
                    message = f"engine status {self.__m_status} -> {status}"
                    if state.m_is_failed():
                        RuntimeLog.s_Error(message, engine)
                    else:
                        RuntimeLog.s_Info(message, engine)
                    logged += 1
                if config != self.__m_config:
                    changed = self.s_Changes(self.__m_config, config)
                    RuntimeLog.s_Info("engine configuration changed", engine, changed=changed)
                    logged += 1
                if loopback != self.__m_loopback:
                    RuntimeLog.s_Info(f"speaker loopback wanted={loopback}", engine)
                    logged += 1
            self.__m_baseline = True
            self.__m_status, self.__m_config = status, config
            self.__m_loopback = loopback
            return logged
        except Exception as exc:
            raise RuntimeError(f"Engine state could not be read: {exc}") from exc
        finally:
            pass
