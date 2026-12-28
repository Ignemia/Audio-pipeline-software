"""Turns real-time ring events into rate-limited runtime log entries (runs off the audio thread)."""

import threading
import time

from src.diagnostics.diagnostics_constants import DiagnosticsConstants
from src.diagnostics.enums import RuntimeEventCategory, RuntimeLogSeverity
from src.diagnostics.runtime_log import RuntimeLog
from src.dsp_core import DspBaseConstants, DspEventCatalog, DspEventCode, DspLog


class DspEventDrain:
    """Drains DspLog's event ring, formats via DspEventCatalog, limits floods per (code, node)."""

    DRAIN_BATCH: int = 1024
    MAX_BATCHES: int = 16
    WINDOW_START_IDX: int = 0
    WINDOW_EMITTED_IDX: int = 1
    WINDOW_SUPPRESSED_IDX: int = 2
    SUMMARY_TEMPLATE: str = "{name}: suppressed {count} similar {code} events in the last second"

    def __init__(self, max_per_second: int = DiagnosticsConstants.RT_EVENT_MAX_PER_S) -> None:
        """Create the drain with the per-(code, node) rate limit."""
        try:
            self.__m_max: int = max(1, max_per_second)
            self.__m_windows: dict[tuple[int, int], list[int]] = {}
            self.__m_drained: int = 0
            self.__m_suppressed: int = 0
            self.__m_seen_ring_drops: int = 0
            self.__m_lock: threading.Lock = threading.Lock()
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_CodeName(code: int) -> str:
        """Return the event code name (or its number when unknown)."""
        try:
            return DspEventCode(code).name
        except ValueError:
            return str(code)
        finally:
            pass

    def __m_emit(
        self, severity: int, message: str, name: str, exc: BaseException | None, event_ns: int = 0
    ) -> bool:
        """Write one DSP-category entry without a call stack (the audio thread is gone by now)."""
        try:
            return RuntimeLog.s_Write(
                RuntimeLogSeverity(severity),
                message,
                RuntimeEventCategory.DSP,
                {"component": name},
                exc,
                event_mono_ns=event_ns,
                location=RuntimeLog.LOCATION_DEFERRED,
            )
        except Exception:
            return False
        finally:
            pass

    def __m_summary(self, key: tuple[int, int], window: list[int]) -> bool:
        """Write the 'suppressed N similar events' line of a closed window."""
        try:
            code, slot = key
            suppressed_count = window[self.WINDOW_SUPPRESSED_IDX]
            if suppressed_count <= 0:
                return False
            severity, _template = DspEventCatalog.s_Get(code)
            name = DspLog.s_GetComponents().m_get_name(slot)
            text = self.SUMMARY_TEMPLATE.format(
                name=name, count=suppressed_count, code=self.c_CodeName(code)
            )
            return self.__m_emit(int(severity), text, name, None)
        except Exception:
            return False
        finally:
            pass

    def m_drain_once(self, now_ns: int | None = None) -> int:
        """Drain both lanes; return entries written (events plus summaries)."""
        try:
            with self.__m_lock:
                return self.__m_drain_locked(now_ns)
        except Exception:
            return 0
        finally:
            pass

    def __m_drain_locked(self, now_ns: int | None) -> int:
        """Drain while holding the lock (probe thread, flush thread and API threads may race)."""
        try:
            written = DspLog.s_DrainDeferred()
            now = time.perf_counter_ns() if now_ns is None else now_ns
            ring = DspLog.s_GetEventRing()
            events: list[tuple[int, int, float, float, int]] = []
            for _ in range(self.MAX_BATCHES):
                batch = ring.m_drain(self.DRAIN_BATCH)
                if not batch:
                    break
                events.extend(batch)
            for code, slot, first_value, second_value, t_ns in events:
                is_exception = code == DspEventCode.NODE_EXCEPTION and second_value >= 0
                exception_slot = int(second_value) if is_exception else -1
                exc_obj = DspLog.s_GetObjectRing().m_take(exception_slot) if is_exception else None
                exc = exc_obj if isinstance(exc_obj, BaseException) else None
                key = (code, slot)
                window = self.__m_windows.get(key)
                window_ns = DspBaseConstants.NS_PER_SEC
                if window is None or t_ns - window[self.WINDOW_START_IDX] >= window_ns:
                    if window is not None and self.__m_summary(key, window):
                        written += 1
                    window = [t_ns, 0, 0]
                    self.__m_windows[key] = window
                if window[self.WINDOW_EMITTED_IDX] >= self.__m_max:
                    window[self.WINDOW_SUPPRESSED_IDX] += 1
                    self.__m_suppressed += 1
                    continue
                window[self.WINDOW_EMITTED_IDX] += 1
                severity, template = DspEventCatalog.s_Get(code)
                name = DspLog.s_GetComponents().m_get_name(slot)
                text = template.format(
                    first_value=first_value, second_value=second_value, code=code
                )
                if self.__m_emit(int(severity), f"{name}: {text}", name, exc, t_ns):
                    written += 1
                self.__m_drained += 1
            for key, window in list(self.__m_windows.items()):
                if now - window[self.WINDOW_START_IDX] >= DspBaseConstants.NS_PER_SEC:
                    if self.__m_summary(key, window):
                        written += 1
                    del self.__m_windows[key]
            dropped = (
                ring.m_get_dropped()
                + DspLog.s_GetObjectRing().m_get_dropped()
                + DspLog.s_GetDeferredDropped()
            )
            if dropped > self.__m_seen_ring_drops:
                RuntimeLog.s_Warning(
                    f"DSP logging dropped {dropped - self.__m_seen_ring_drops} event(s)",
                    RuntimeEventCategory.DSP,
                    total=dropped,
                )
                self.__m_seen_ring_drops = dropped
            return written
        except Exception:
            return 0
        finally:
            pass

    def m_get_counts(self) -> dict[str, int]:
        """Return drained and suppressed totals for the status endpoint."""
        try:
            return {"drained": self.__m_drained, "suppressed": self.__m_suppressed}
        except Exception:
            return {}
        finally:
            pass
