"""Static logging facade for every DSP library (control threads; audio-thread ring)."""

import threading
import time
from collections.abc import Mapping

from src.dsp_core.dsp_component_registry import DspComponentRegistry
from src.dsp_core.dsp_deferred_log_queue import DspDeferredLogQueue
from src.dsp_core.dsp_event_ring import DspEventRing
from src.dsp_core.dsp_log_entry import DspLogEntry
from src.dsp_core.dsp_object_ring import DspObjectRing
from src.dsp_core.enums import DspEventCode, DspLogSeverity
from src.dsp_core.i_dsp_log_sink import IDspLogSink


class DspLog:
    """Forwards DSP-library log entries to the host-installed sink; silent without a sink.

    s_Debug..s_Critical are for control threads only. Calls arriving on the thread marked as
    real-time are parked and delivered later from a drain thread, without a stack.
    """

    DEFERRED_CAPACITY: int = DspDeferredLogQueue.DEFAULT_CAPACITY
    STACK_SKIP_PUBLIC: int = 2

    __c_sink: IDspLogSink | None = None
    __c_rt_ident: int = 0
    __c_deferred: DspDeferredLogQueue = DspDeferredLogQueue(DEFERRED_CAPACITY)
    __c_components: DspComponentRegistry = DspComponentRegistry()
    __c_events: DspEventRing = DspEventRing()
    __c_objects: DspObjectRing = DspObjectRing()

    @staticmethod
    def s_InstallSink(sink: IDspLogSink | None) -> bool:
        """Install (or with None remove) the host sink; stale parked entries and events go."""
        try:
            DspLog.__c_sink = sink
            DspLog.__c_deferred.m_clear()
            DspLog.__c_events.m_clear()
            DspLog.__c_objects.m_clear()
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_IsEnabled(severity: DspLogSeverity) -> bool:
        """Return True when a sink is installed and keeps this severity."""
        try:
            sink = DspLog.__c_sink
            return sink is not None and sink.m_is_enabled(severity)
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_RegisterComponent(name: str) -> int:
        """Return the real-time event slot of a component name."""
        try:
            return DspLog.__c_components.m_register(name)
        except Exception:
            return -1
        finally:
            pass

    @staticmethod
    def s_GetComponents() -> DspComponentRegistry:
        """Return the registry mapping slots back to component names."""
        try:
            return DspLog.__c_components
        except Exception:
            return DspComponentRegistry()
        finally:
            pass

    @staticmethod
    def s_MarkRealtimeThread() -> bool:
        """Mark the calling thread as the real-time DSP thread."""
        try:
            DspLog.__c_rt_ident = threading.get_ident()
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_UnmarkRealtimeThread() -> bool:
        """Remove the real-time mark if the calling thread holds it."""
        try:
            if DspLog.__c_rt_ident == threading.get_ident():
                DspLog.__c_rt_ident = 0
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_Emit(
        severity: DspLogSeverity,
        message: str,
        component: str,
        exc: BaseException | None,
        fields: Mapping[str, object],
    ) -> bool:
        """Deliver to the sink now, or park the entry when called on the real-time thread."""
        try:
            sink = DspLog.__c_sink
            if sink is None or not sink.m_is_enabled(severity):
                return False
            if threading.get_ident() == DspLog.__c_rt_ident:
                entry = DspLogEntry(severity, component, message, exc, fields)
                return DspLog.__c_deferred.m_park(entry)
            return sink.m_write(severity, component, message, exc, fields, DspLog.STACK_SKIP_PUBLIC)
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_DrainDeferred() -> int:
        """Deliver parked real-time entries to the sink (call from a non-real-time thread)."""
        try:
            sink = DspLog.__c_sink
            if sink is None:
                return 0
            return DspLog.__c_deferred.m_deliver(sink)
        except Exception:
            return 0
        finally:
            pass

    @staticmethod
    def s_GetDeferredDropped() -> int:
        """Return parked entries lost to the bounded queue (part of the drain's loss report)."""
        try:
            return DspLog.__c_deferred.m_get_dropped()
        except Exception:
            return 0
        finally:
            pass

    @staticmethod
    def s_RtEvent(
        code: DspEventCode, slot: int, first_value: float = 0.0, second_value: float = 0.0
    ) -> bool:
        """Audio thread: one numeric record into the ring; never locks or formats."""
        try:
            return DspLog.__c_events.m_push(
                code, slot, first_value, second_value, time.perf_counter_ns()
            )
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_RtException(slot: int, exc: BaseException, count: float = 0.0) -> bool:
        """Audio thread: park the caught exception and push a NODE_EXCEPTION event."""
        try:
            index = DspLog.__c_objects.m_put(exc)
            pushed = DspLog.__c_events.m_push(
                DspEventCode.NODE_EXCEPTION, slot, count, float(index), time.perf_counter_ns()
            )
            if not pushed and index >= 0:
                DspLog.__c_objects.m_take(index)
            return pushed
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_GetEventRing() -> DspEventRing:
        """Consumer access for the host drain and the offline CLI sink."""
        try:
            return DspLog.__c_events
        except Exception:
            return DspEventRing()
        finally:
            pass

    @staticmethod
    def s_GetObjectRing() -> DspObjectRing:
        """Consumer access to parked exceptions."""
        try:
            return DspLog.__c_objects
        except Exception:
            return DspObjectRing()
        finally:
            pass

    @staticmethod
    def s_Debug(message: str, component: str = "", /, **fields: object) -> bool:
        """Log a DEBUG entry (control paths only)."""
        try:
            return DspLog.c_Emit(DspLogSeverity.DEBUG, message, component, None, fields)
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Info(message: str, component: str = "", /, **fields: object) -> bool:
        """Log an INFO entry (control paths only)."""
        try:
            return DspLog.c_Emit(DspLogSeverity.INFO, message, component, None, fields)
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Warning(message: str, component: str = "", /, **fields: object) -> bool:
        """Log a WARNING entry (control paths only)."""
        try:
            return DspLog.c_Emit(DspLogSeverity.WARNING, message, component, None, fields)
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Error(
        message: str, component: str = "", /, exc: BaseException | None = None, **fields: object
    ) -> bool:
        """Log an ERROR entry with an optional exception (control paths only)."""
        try:
            return DspLog.c_Emit(DspLogSeverity.ERROR, message, component, exc, fields)
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Critical(
        message: str, component: str = "", /, exc: BaseException | None = None, **fields: object
    ) -> bool:
        """Log a CRITICAL entry with an optional exception (control paths only)."""
        try:
            return DspLog.c_Emit(DspLogSeverity.CRITICAL, message, component, exc, fields)
        except Exception:
            return False
        finally:
            pass
