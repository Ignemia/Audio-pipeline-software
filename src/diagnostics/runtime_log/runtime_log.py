"""Static runtime log: public static severity methods, RAM buffer, sync every FLUSH_INTERVAL_S."""

import atexit
import sys
import threading
import time
import traceback
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from pathlib import Path
from types import FrameType

from src.common import UtcClock
from src.diagnostics.diagnostics_constants import DiagnosticsConstants
from src.diagnostics.enums import RuntimeEventCategory
from src.diagnostics.runtime_log_buffer import RuntimeLogBuffer
from src.diagnostics.runtime_log_file_writer import RuntimeLogFileWriter
from src.diagnostics.runtime_log_flush_worker import RuntimeLogFlushWorker
from src.diagnostics.runtime_log_formatter import RuntimeLogFormatter
from src.diagnostics.unhandled_exception_hooks import UnhandledExceptionHooks
from src.dsp_core import DspLog, DspLogSeverity, ServiceResult


class RuntimeLog:
    """Single static logger of the host layer (never call it from audio callbacks).

    Without dev mode only DEBUG, ERROR and CRITICAL are kept (with call stacks); with dev mode every
    severity is kept. Entries live in RAM and a daemon thread writes them in the standard logging
    format every FLUSH_INTERVAL_S seconds; s_Shutdown lets it do the final write at graceful exit.
    """

    ALWAYS_ON: frozenset[DspLogSeverity] = frozenset(
        {DspLogSeverity.DEBUG, DspLogSeverity.ERROR, DspLogSeverity.CRITICAL}
    )
    JOIN_TIMEOUT_S: float = 2.0  # at closing, for a write that runs; the last one comes on top
    LOCATION_UNKNOWN: str = UnhandledExceptionHooks.LOCATION_UNKNOWN
    LOCATION_DEFERRED: str = "dsp:0 audio-thread"

    __c_state_lock: threading.RLock = threading.RLock()
    __c_flush_lock: threading.Lock = threading.Lock()
    __c_buffer: RuntimeLogBuffer | None = None
    __c_writer: RuntimeLogFileWriter | None = None
    __c_dev: bool = False
    __c_interval_s: float = DiagnosticsConstants.FLUSH_INTERVAL_S
    __c_worker: RuntimeLogFlushWorker = RuntimeLogFlushWorker(lambda: RuntimeLog.s_Flush())
    __c_hooks: UnhandledExceptionHooks = UnhandledExceptionHooks(
        lambda message, exc, location, fields: RuntimeLog.c_WriteUnhandled(
            message, exc, location, fields
        ),
        lambda: RuntimeLog.s_Flush(),
    )
    __c_atexit_registered: bool = False
    __c_last_flush_utc: str = ""
    __c_pre_flush: Callable[[], int] | None = None
    __c_generation: int = 0

    @staticmethod
    def s_Configure(
        dev_mode: bool,
        logs_dir: Path,
        flush_interval_s: float = DiagnosticsConstants.FLUSH_INTERVAL_S,
        run_stamp: str | None = None,
    ) -> ServiceResult[Path]:
        """Prepare the buffer and writer (no file is created yet); replaces an earlier setup.

        ``run_stamp`` names the log file; give the one the run's other files use.
        """
        try:
            RuntimeLog.s_Shutdown()
            with RuntimeLog.__c_state_lock:
                stamp = run_stamp or RuntimeLog.s_MakeStamp()
                writer = RuntimeLogFileWriter(logs_dir, stamp)
                RuntimeLog.__c_writer = writer
                RuntimeLog.__c_buffer = RuntimeLogBuffer()
                RuntimeLog.__c_dev = dev_mode
                RuntimeLog.__c_generation += 1
                RuntimeLog.__c_interval_s = max(0.01, flush_interval_s)
                return ServiceResult.s_Ok(writer.m_get_planned_path())
        except Exception as exc:
            return ServiceResult.s_Err(f"Runtime log configure failed: {exc}")
        finally:
            pass

    @staticmethod
    def s_MakeStamp() -> str:
        """Return the UTC time stamp that debug file and capture names start with."""
        try:
            return datetime.now(UTC).strftime(DiagnosticsConstants.RUN_STAMP_FORMAT)
        except Exception as exc:
            raise RuntimeError(f"Failed making a run stamp: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_IsEnabled(severity: DspLogSeverity) -> bool:
        """Return True when an entry of this severity would be kept right now."""
        try:
            if RuntimeLog.__c_buffer is None:
                return False
            return RuntimeLog.__c_dev or severity in RuntimeLog.ALWAYS_ON
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_FrameLocation(frame: FrameType | None) -> str:
        """Return 'module:line function' for a frame."""
        try:
            if frame is None:
                return RuntimeLog.LOCATION_UNKNOWN
            module = str(frame.f_globals.get("__name__", "?"))
            return f"{module}:{frame.f_lineno} {frame.f_code.co_name}"
        except Exception:
            return RuntimeLog.LOCATION_UNKNOWN
        finally:
            pass

    @staticmethod
    def s_Write(
        severity: DspLogSeverity,
        message: str,
        category: RuntimeEventCategory = RuntimeEventCategory.GENERAL,
        fields: Mapping[str, object] | None = None,
        exc: BaseException | None = None,
        stack_skip: int = 0,
        event_mono_ns: int = 0,
        location: str | None = None,
    ) -> bool:
        """Keep one entry when the severity filter allows it.

        ``stack_skip`` counts the logging frames above the caller. A given ``location`` replaces
        the caller's place and no call stack is taken: the entry is about another place.
        event_mono_ns (perf_counter_ns) back-dates an entry to the real time of a drained event.
        """
        try:
            buffer = RuntimeLog.__c_buffer
            if buffer is None or not RuntimeLog.s_IsEnabled(severity):
                return False
            frame: FrameType | None = None
            if location is None:
                try:
                    frame = sys._getframe(1 + stack_skip)  # noqa: SLF001
                except ValueError:
                    frame = None
                location = RuntimeLog.c_FrameLocation(frame)
            stack: tuple[str, ...] = ()
            if exc is not None:
                stack = tuple(traceback.format_exception(type(exc), exc, exc.__traceback__))
            elif frame is not None and severity in RuntimeLog.ALWAYS_ON:
                stack = tuple(
                    traceback.format_stack(frame, limit=DiagnosticsConstants.STACK_MAX_FRAMES)
                )
            accepted = buffer.m_append(
                severity,
                category,
                threading.current_thread().name,
                location,
                message,
                dict(fields) if fields else {},
                stack,
                event_mono_ns,
            )
            if accepted and (severity == DspLogSeverity.CRITICAL or buffer.m_is_flush_due()):
                RuntimeLog.__c_worker.m_wake()
            return accepted
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Debug(
        message: str,
        category: RuntimeEventCategory = RuntimeEventCategory.GENERAL,
        /,
        **fields: object,
    ) -> bool:
        """Log DEBUG (always kept, with call stack)."""
        try:
            return RuntimeLog.s_Write(DspLogSeverity.DEBUG, message, category, fields, None, 1)
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Info(
        message: str,
        category: RuntimeEventCategory = RuntimeEventCategory.GENERAL,
        /,
        **fields: object,
    ) -> bool:
        """Log INFO (kept only with --dev)."""
        try:
            return RuntimeLog.s_Write(DspLogSeverity.INFO, message, category, fields, None, 1)
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Warning(
        message: str,
        category: RuntimeEventCategory = RuntimeEventCategory.GENERAL,
        /,
        **fields: object,
    ) -> bool:
        """Log WARNING (kept only with --dev)."""
        try:
            return RuntimeLog.s_Write(
                DspLogSeverity.WARNING, message, category, fields, None, 1
            )
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Error(
        message: str,
        category: RuntimeEventCategory = RuntimeEventCategory.GENERAL,
        /,
        exc: BaseException | None = None,
        **fields: object,
    ) -> bool:
        """Log ERROR (always kept; traceback of exc, else the call stack)."""
        try:
            return RuntimeLog.s_Write(DspLogSeverity.ERROR, message, category, fields, exc, 1)
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Critical(
        message: str,
        category: RuntimeEventCategory = RuntimeEventCategory.GENERAL,
        /,
        exc: BaseException | None = None,
        **fields: object,
    ) -> bool:
        """Log CRITICAL (always kept; wakes the writer at once)."""
        try:
            return RuntimeLog.s_Write(
                DspLogSeverity.CRITICAL, message, category, fields, exc, 1
            )
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_WriteUnhandled(
        message: str, exc: BaseException, location: str, fields: dict[str, object]
    ) -> bool:
        """Keep the entry of an exception that nobody caught."""
        try:
            return RuntimeLog.s_Write(
                DspLogSeverity.CRITICAL,
                message,
                RuntimeEventCategory.LIFECYCLE,
                fields,
                exc,
                location=location,
            )
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_GetGeneration() -> int:
        """Return a counter bumped by every s_Configure (lets an owner detect a newer setup)."""
        try:
            return RuntimeLog.__c_generation
        except Exception:
            return 0
        finally:
            pass

    @staticmethod
    def s_SetPreFlushHook(hook: Callable[[], int] | None) -> bool:
        """Register a callable run before every sync (the DSP event drain)."""
        try:
            RuntimeLog.__c_pre_flush = hook
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Flush() -> ServiceResult[int]:
        """Write everything buffered now (also used by the tail endpoint and capture manifests).

        An error when another thread is still writing after LOG_WRITE_WAIT_S: a write that hangs
        must not hold up the caller, which may be closing the app. The entries stay buffered.
        """
        is_free = False
        try:
            buffer = RuntimeLog.__c_buffer
            writer = RuntimeLog.__c_writer
            if buffer is None or writer is None:
                return ServiceResult.s_Ok(0, "Runtime log not configured")
            is_free = RuntimeLog.__c_flush_lock.acquire(
                timeout=DiagnosticsConstants.LOG_WRITE_WAIT_S
            )
            if not is_free:
                return ServiceResult.s_Err(DiagnosticsConstants.MSG_LOG_BUSY)
            hook = RuntimeLog.__c_pre_flush
            if hook is not None:
                hook()
            else:
                DspLog.s_DrainDeferred()
            batch = buffer.m_begin_drain()
            if not batch:
                buffer.m_end_drain(True)
                return ServiceResult.s_Ok(0)
            res = writer.m_write_batch(RuntimeLogFormatter.s_FormatBatch(batch))
            buffer.m_end_drain(res.m_is_ok(), res.m_get_data() or 0)
            if res.m_is_err():
                return res.m_as_error()
            drops = buffer.m_take_unreported_drops()
            if drops:
                RuntimeLog.s_Write(
                    DspLogSeverity.ERROR,
                    DiagnosticsConstants.MSG_ENTRIES_DROPPED,
                    fields={"dropped": drops},
                    location=RuntimeLog.LOCATION_UNKNOWN,
                )
            RuntimeLog.__c_last_flush_utc = UtcClock.s_NowIso("seconds")
            return ServiceResult.s_Ok(len(batch))
        except Exception as exc:
            return ServiceResult.s_Err(f"Runtime log flush failed: {exc}")
        finally:
            if is_free:
                RuntimeLog.__c_flush_lock.release()

    @staticmethod
    def s_Start() -> bool:
        """Start the sync thread, install the unhandled-exception hooks, register atexit."""
        try:
            with RuntimeLog.__c_state_lock:
                if RuntimeLog.__c_buffer is None:
                    return False
                is_running = RuntimeLog.__c_worker.m_start(RuntimeLog.__c_interval_s)
                has_hooks = RuntimeLog.__c_hooks.m_install()
                if not RuntimeLog.__c_atexit_registered:
                    atexit.register(RuntimeLog.s_Shutdown)
                    RuntimeLog.__c_atexit_registered = True
                return is_running and has_hooks
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Shutdown() -> ServiceResult[int]:
        """Final push: the thread writes everything and ends; restore hooks, disable the log.

        An error when the write failed or the thread did not end in time. The caller never writes
        itself: a disk that hangs would hold up the closing app.
        """
        try:
            with RuntimeLog.__c_state_lock:
                if RuntimeLog.__c_buffer is None:
                    return ServiceResult.s_Ok(0, "Runtime log not configured")
                worker = RuntimeLog.__c_worker
                worker.m_start(RuntimeLog.__c_interval_s)  # also a log never started has lines
                has_ended = worker.m_stop(
                    RuntimeLog.JOIN_TIMEOUT_S + DiagnosticsConstants.LOG_WRITE_WAIT_S
                )
                result = worker.m_get_last_write()
                RuntimeLog.__c_hooks.m_remove()
                RuntimeLog.__c_buffer = None
                RuntimeLog.__c_writer = None
                if result.m_is_ok() and not has_ended:
                    return ServiceResult.s_Err(DiagnosticsConstants.MSG_LOG_THREAD_STUCK)
                return result
        except Exception as exc:
            return ServiceResult.s_Err(f"Runtime log shutdown failed: {exc}")
        finally:
            pass

    @staticmethod
    def s_GetLogPath() -> Path | None:
        """Return the active log file (None before the first write or when unconfigured)."""
        try:
            writer = RuntimeLog.__c_writer
            return writer.m_get_path() if writer is not None else None
        except Exception:
            return None
        finally:
            pass

    @staticmethod
    def s_GetStatusDict() -> dict[str, object]:
        """Return configuration and buffer counters for the status endpoint."""
        try:
            buffer = RuntimeLog.__c_buffer
            writer = RuntimeLog.__c_writer
            buffered, staged, dropped = buffer.m_get_counts() if buffer is not None else (0, 0, 0)
            planned = writer.m_get_planned_path() if writer is not None else None
            return {
                "configured": buffer is not None,
                "dev_mode": RuntimeLog.__c_dev,
                "log_path": str(planned) if planned is not None else None,
                "buffered": buffered,
                "staged": staged,
                "dropped": dropped,
                "flush_interval_s": RuntimeLog.__c_interval_s,
                "last_flush_utc": RuntimeLog.__c_last_flush_utc or None,
                "monotonic_s": round(time.monotonic(), 3),
            }
        except Exception:
            return {}
        finally:
            pass
