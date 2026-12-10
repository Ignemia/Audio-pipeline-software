"""Process CPU share and garbage-collector pauses (hidden causes of DSP deadline misses)."""

import gc
import threading
import time
from typing import Any

from src.diagnostics.diagnostics_constants import DiagnosticsConstants


class ProcessLoadProbe:
    """Samples what the OS and the interpreter do to the audio threads.

    The gc callback runs in whichever thread triggers a collection (possibly the audio thread): it
    only reads the clock and updates integers, never logs or allocates arrays.
    """

    NS_PER_MS: float = 1_000_000.0
    NS_PER_S: float = 1_000_000_000.0

    def __init__(
        self,
        gc_warn_ms: float = DiagnosticsConstants.GC_PAUSE_WARN_MS,
        cpu_warn_pct: float = DiagnosticsConstants.CPU_WARN_PCT,
    ) -> None:
        """Set the thresholds the status probe uses to decide what is worth a warning."""
        try:
            self.__m_gc_warn_ms: float = gc_warn_ms
            self.__m_cpu_warn_pct: float = cpu_warn_pct
            self.__m_hooked: bool = False
            self.__m_gc_t0: int = 0
            self.__m_pauses: int = 0
            self.__m_max_pause_ns: int = 0
            self.__m_worst_gen: int = 0
            self.__m_prev_wall_ns: int = 0
            self.__m_prev_cpu_s: float = 0.0
            self.__m_last: dict[str, Any] = {}
        except Exception:
            raise
        finally:
            pass

    def m_get_gc_warn_ms(self) -> float:
        """Return the GC pause length (ms) from which a warning is logged."""
        try:
            return self.__m_gc_warn_ms
        except Exception:
            return DiagnosticsConstants.GC_PAUSE_WARN_MS
        finally:
            pass

    def m_get_cpu_warn_pct(self) -> float:
        """Return the process CPU share (percent of one core) from which a warning is logged."""
        try:
            return self.__m_cpu_warn_pct
        except Exception:
            return DiagnosticsConstants.CPU_WARN_PCT
        finally:
            pass

    def __m_on_gc(self, phase: str, info: dict[str, int]) -> bool:
        """gc callback: time one collection (no logging, no allocation of arrays)."""
        try:
            if phase == "start":
                self.__m_gc_t0 = time.perf_counter_ns()
                return True
            pause = time.perf_counter_ns() - self.__m_gc_t0
            self.__m_pauses += 1
            if pause > self.__m_max_pause_ns:
                self.__m_max_pause_ns = pause
                self.__m_worst_gen = info.get("generation", 0)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_start(self) -> bool:
        """Install the gc callback (idempotent)."""
        try:
            if not self.__m_hooked:
                gc.callbacks.append(self.__m_on_gc)
                self.__m_hooked = True
            return True
        except Exception:
            return False
        finally:
            pass

    def m_stop(self) -> bool:
        """Remove the gc callback."""
        try:
            if self.__m_hooked and self.__m_on_gc in gc.callbacks:
                gc.callbacks.remove(self.__m_on_gc)
            self.__m_hooked = False
            return True
        except Exception:
            return False
        finally:
            pass

    def m_sample(self, now_ns: int | None = None) -> dict[str, Any]:
        """Return the load since the previous sample (cpu %, threads, gc counters and pauses)."""
        try:
            wall = time.perf_counter_ns() if now_ns is None else now_ns
            cpu = time.process_time()
            span_s = (
                (wall - self.__m_prev_wall_ns) / self.NS_PER_S if self.__m_prev_wall_ns else 0.0
            )
            cpu_pct = 100.0 * (cpu - self.__m_prev_cpu_s) / span_s if span_s > 0.0 else 0.0
            sample: dict[str, Any] = {
                "cpu_pct": round(max(0.0, cpu_pct), 1),
                "threads": threading.active_count(),
                "gc_collections": [g["collections"] for g in gc.get_stats()],
                "gc_pauses": self.__m_pauses,
                "gc_max_pause_ms": round(self.__m_max_pause_ns / self.NS_PER_MS, 3),
                "gc_worst_gen": self.__m_worst_gen,
            }
            self.__m_prev_wall_ns, self.__m_prev_cpu_s = wall, cpu
            self.__m_pauses, self.__m_max_pause_ns, self.__m_worst_gen = 0, 0, 0
            self.__m_last = sample
            return sample
        except Exception:
            return {}
        finally:
            pass

    def m_get_last(self) -> dict[str, Any]:
        """Return the most recent sample without taking a new one (used by the trace)."""
        try:
            return dict(self.__m_last)
        except Exception:
            return {}
        finally:
            pass
