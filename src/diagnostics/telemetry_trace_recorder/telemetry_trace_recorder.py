"""10 Hz JSON-lines telemetry trace plus a recent-packet buffer for capture manifests."""

import json
import threading
import time
from collections import deque
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from src.diagnostics.diagnostics_constants import DiagnosticsConstants
from src.diagnostics.enums import RuntimeEventCategory
from src.diagnostics.runtime_log import RuntimeLog
from src.visualizer import ITelemetryPacketSource


class TelemetryTraceRecorder:
    """EXPERIMENTAL (--telemetry): newest packet, duplicates skipped, one JSON line each."""

    THREAD_NAME: str = "TelemetryTraceRecorder"
    JOIN_TIMEOUT_S: float = 1.0

    def __init__(
        self,
        source: ITelemetryPacketSource,
        trace_dir: Path,
        rate_hz: float = DiagnosticsConstants.TRACE_RATE_HZ,
        max_bytes: int = DiagnosticsConstants.TRACE_MAX_BYTES,
        recent_capacity: int = DiagnosticsConstants.TRACE_RECENT_CAPACITY,
        extra: Callable[[], dict[str, Any]] | None = None,
    ) -> None:
        """Bind the packet source and output directory; no file is created until the first line."""
        try:
            self.__m_source: ITelemetryPacketSource = source
            self.__m_dir: Path = trace_dir
            self.__m_extra: Callable[[], dict[str, Any]] | None = extra
            self.__m_period_s: float = 1.0 / max(0.1, rate_hz)
            self.__m_max_bytes: int = max(1, max_bytes)
            self.__m_recent: deque[dict[str, Any]] = deque(maxlen=max(1, recent_capacity))
            self.__m_lock: threading.Lock = threading.Lock()
            self.__m_path: Path | None = None
            self.__m_size: int = 0
            self.__m_capped: bool = False
            self.__m_last_stamp: int = -1
            self.__m_stop: threading.Event = threading.Event()
            self.__m_thread: threading.Thread | None = None
            self.__m_stamp: str = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
        except Exception:
            raise
        finally:
            pass

    def m_poll_once(self, now_ns: int) -> bool:
        """Record the newest packet when it is new; return True when a packet was recorded."""
        try:
            res = self.__m_source.m_pop_latest()
            packet = res.m_get_data()
            if res.m_is_err() or packet is None:
                return False
            stamp = packet.m_get_timestamp_ns()
            if stamp == self.__m_last_stamp:
                return False
            self.__m_last_stamp = stamp
            record: dict[str, Any] = {
                "t": datetime.now(UTC).isoformat(timespec="milliseconds"),
                "mono_ns": now_ns,
                "data": packet.m_to_dict(),
            }
            extra = self.__m_extra() if self.__m_extra is not None else {}
            if extra:
                record["load"] = extra
            with self.__m_lock:
                self.__m_recent.append(record)
            self.__m_write_line(record)
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_write_line(self, record: dict[str, Any]) -> bool:
        """Append one JSON line until the per-run size cap is reached."""
        try:
            if self.__m_capped:
                return False
            line = json.dumps(record, separators=(",", ":"), default=str) + "\n"
            size = len(line.encode("utf-8"))
            if self.__m_size + size > self.__m_max_bytes:
                self.__m_capped = True
                RuntimeLog.s_Debug(
                    "telemetry trace reached its size cap; further packets are not written",
                    RuntimeEventCategory.PROBE,
                    max_bytes=self.__m_max_bytes,
                )
                return False
            if self.__m_path is None:
                self.__m_dir.mkdir(parents=True, exist_ok=True)
                self.__m_path = self.__m_dir / f"run-{self.__m_stamp}.jsonl"
            with self.__m_path.open("a", encoding="utf-8", newline="\n") as handle:
                handle.write(line)
            self.__m_size += size
            return True
        except OSError as exc:
            self.__m_capped = True
            RuntimeLog.s_Error("telemetry trace write failed", RuntimeEventCategory.PROBE, exc=exc)
            return False
        finally:
            pass

    def m_get_recent_packets(self, since_mono_ns: int) -> list[dict[str, Any]]:
        """Return a copy of the buffered records newer than (or at) the mark."""
        try:
            with self.__m_lock:
                return [r for r in self.__m_recent if r["mono_ns"] >= since_mono_ns]
        except Exception:
            return []
        finally:
            pass

    def m_get_trace_path(self) -> Path | None:
        """Return the trace file (None before the first line)."""
        try:
            return self.__m_path
        except Exception:
            return None
        finally:
            pass

    def m_is_capped(self) -> bool:
        """Return True once the size cap stopped file writes."""
        try:
            return self.__m_capped
        except Exception:
            return False
        finally:
            pass

    def __m_run(self) -> bool:
        """Thread body: poll at the configured rate until stopped."""
        try:
            while not self.__m_stop.wait(self.__m_period_s):
                self.m_poll_once(time.perf_counter_ns())
            return True
        except Exception:
            return False
        finally:
            pass

    def m_start(self) -> bool:
        """Start the recorder thread (idempotent)."""
        try:
            if self.__m_thread is not None and self.__m_thread.is_alive():
                return True
            self.__m_stop.clear()
            self.__m_thread = threading.Thread(
                target=self.__m_run, name=self.THREAD_NAME, daemon=True
            )
            self.__m_thread.start()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_stop(self) -> bool:
        """Stop and join the recorder thread."""
        try:
            self.__m_stop.set()
            thread = self.__m_thread
            if thread is not None:
                thread.join(self.JOIN_TIMEOUT_S)
            alive = thread is not None and thread.is_alive()
            self.__m_thread = None
            return not alive
        except Exception:
            return False
        finally:
            pass
