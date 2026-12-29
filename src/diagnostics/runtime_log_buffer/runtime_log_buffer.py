"""RAM log storage with a staging list so writes never block or reorder new entries."""

import threading
import time
from collections import deque
from collections.abc import Callable
from typing import Any

from src.diagnostics.diagnostics_constants import DiagnosticsConstants
from src.diagnostics.enums import RuntimeEventCategory
from src.diagnostics.runtime_log_record import RuntimeLogRecord
from src.dsp_core import DspLogSeverity


class RuntimeLogBuffer:
    """Main list plus a temporary staging list behind one short lock.

    While a batch is being written (m_begin_drain .. m_end_drain) new records go to staging. On
    success the written records are cleared and staging becomes the main list; on failure the
    records that did not reach the file are kept in front of staging for the next sync. Batches are
    sorted by time added.
    """

    __KEEP_AT_CAPACITY: frozenset[DspLogSeverity] = frozenset(
        {DspLogSeverity.ERROR, DspLogSeverity.CRITICAL}
    )

    def __init__(
        self,
        capacity: int = DiagnosticsConstants.BUFFER_CAPACITY,
        early_threshold: int = DiagnosticsConstants.EARLY_FLUSH_THRESHOLD,
        error_reserve: int = DiagnosticsConstants.BUFFER_ERROR_RESERVE,
        wall_clock_ns: Callable[[], int] = time.time_ns,
        mono_clock_ns: Callable[[], int] = time.perf_counter_ns,
    ) -> None:
        """Create an empty buffer with a record capacity and an early-sync threshold.

        error_reserve is how many ERROR/CRITICAL records more than capacity fit.
        """
        try:
            self.__m_capacity: int = max(1, capacity)
            self.__m_hard_capacity: int = self.__m_capacity + max(0, error_reserve)
            self.__m_early_threshold: int = max(1, early_threshold)
            self.__m_wall_clock_ns: Callable[[], int] = wall_clock_ns
            self.__m_mono_clock_ns: Callable[[], int] = mono_clock_ns
            self.__m_lock: threading.Lock = threading.Lock()
            self.__m_main: deque[RuntimeLogRecord] = deque()
            self.__m_staging: deque[RuntimeLogRecord] = deque()
            self.__m_batch: list[RuntimeLogRecord] = []  # what is being written, in order
            self.__m_writing: bool = False
            self.__m_seq: int = 0
            self.__m_dropped: int = 0
            self.__m_unreported_drops: int = 0
            self.__m_has_write_failed: bool = False
        except Exception:
            raise
        finally:
            pass

    def m_append(
        self,
        severity: DspLogSeverity,
        category: RuntimeEventCategory,
        thread_name: str,
        location: str,
        message: str,
        fields: dict[str, Any],
        stack: tuple[str, ...],
        event_mono_ns: int = 0,
    ) -> bool:
        """Stamp and store one record; at capacity only ERROR/CRITICAL are still accepted.

        When their reserve is full too, the oldest record makes room.
        event_mono_ns (a perf_counter_ns value) back-dates the record to when the event really
        happened (audio-thread events are drained later); 0 means now.
        """
        try:
            with self.__m_lock:
                total = len(self.__m_main) + len(self.__m_staging)
                if total >= self.__m_capacity and severity not in self.__KEEP_AT_CAPACITY:
                    self.__m_count_drop_locked()
                    return False
                self.__m_seq += 1
                mono_now = self.__m_mono_clock_ns()
                mono = event_mono_ns if 0 < event_mono_ns <= mono_now else mono_now
                record = RuntimeLogRecord(
                    self.__m_seq,
                    self.__m_wall_clock_ns() - (mono_now - mono),
                    mono,
                    severity,
                    category,
                    thread_name,
                    location,
                    message,
                    fields,
                    stack,
                )
                target = self.__m_staging if self.__m_writing else self.__m_main
                target.append(record)
                self.__m_trim_locked(target)
                return True
        except Exception:
            return False
        finally:
            pass

    def __m_count_drop_locked(self) -> int:
        """Count one lost record; return how many no log entry told of yet."""
        try:
            self.__m_dropped += 1
            self.__m_unreported_drops += 1
            return self.__m_unreported_drops
        except Exception:
            return 0
        finally:
            pass

    def __m_trim_locked(self, records: deque[RuntimeLogRecord]) -> bool:
        """Drop the oldest records above the hard capacity; True when one had to go."""
        try:
            is_too_long = len(records) > self.__m_hard_capacity
            while len(records) > self.__m_hard_capacity:
                records.popleft()
                self.__m_count_drop_locked()
            return is_too_long
        except Exception:
            return False
        finally:
            pass

    def m_take_unreported_drops(self) -> int:
        """Return how many records were lost since the last call."""
        try:
            with self.__m_lock:
                drops, self.__m_unreported_drops = self.__m_unreported_drops, 0
                return drops
        except Exception:
            return 0
        finally:
            pass

    def m_is_flush_due(self) -> bool:
        """Return True when enough records are buffered to justify syncing before the interval.

        Never after a failed write: each new record would then start the whole failing write again.
        """
        try:
            with self.__m_lock:
                if self.__m_has_write_failed:
                    return False
                return len(self.__m_main) + len(self.__m_staging) >= self.__m_early_threshold
        except Exception:
            return False
        finally:
            pass

    def m_begin_drain(self) -> list[RuntimeLogRecord]:
        """Start a write: new records go to staging; return the main list sorted by time added."""
        try:
            with self.__m_lock:
                self.__m_writing = True
                self.__m_batch = sorted(self.__m_main, key=lambda record: record.m_sort_key())
                return list(self.__m_batch)
        except Exception:
            return []
        finally:
            pass

    def m_end_drain(self, written_ok: bool, written_count: int = 0) -> int:
        """Finish a write and clear what reached the file; return how many records that were.

        After a failed write ``written_count`` says how many leading records of the batch are
        on disk already; the rest stays.
        """
        try:
            with self.__m_lock:
                cleared = 0
                if written_ok:
                    cleared = len(self.__m_main)
                    self.__m_main = self.__m_staging
                else:
                    cleared = min(max(0, written_count), len(self.__m_batch))
                    self.__m_main = deque(self.__m_batch[cleared:])
                    self.__m_main.extend(self.__m_staging)
                    self.__m_trim_locked(self.__m_main)
                self.__m_batch = []
                self.__m_staging = deque()
                self.__m_writing = False
                self.__m_has_write_failed = not written_ok
                return cleared
        except Exception:
            return 0
        finally:
            pass

    def m_get_counts(self) -> tuple[int, int, int]:
        """Return (buffered, staged, dropped) record counts."""
        try:
            with self.__m_lock:
                return (len(self.__m_main), len(self.__m_staging), self.__m_dropped)
        except Exception:
            return (0, 0, 0)
        finally:
            pass
