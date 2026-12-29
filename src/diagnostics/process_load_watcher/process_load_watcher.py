"""Watches the process load for long garbage-collector pauses and a saturated processor."""

from src.diagnostics.enums import RuntimeEventCategory
from src.diagnostics.i_probe_watcher import IProbeWatcher
from src.diagnostics.process_load_probe import ProcessLoadProbe
from src.diagnostics.runtime_log import RuntimeLog


class ProcessLoadWatcher(IProbeWatcher):
    """Warns about long GC pauses and (once per episode) a saturated process."""

    def __init__(self, probe: ProcessLoadProbe) -> None:
        """Bind the load probe; its thresholds decide what is worth a warning."""
        try:
            self.__m_probe: ProcessLoadProbe = probe
            self.__m_baseline: bool = False
            self.__m_cpu_high: bool = False
        except Exception:
            raise
        finally:
            pass

    def m_poll(self) -> int:
        """Log what the load did since the previous sample."""
        try:
            if not self.__m_baseline:
                self.__m_baseline = True
                return 0
            sample = self.__m_probe.m_sample()
            if sample is None:
                return 0
            logged = 0
            engine = RuntimeEventCategory.ENGINE
            pause_ms = sample.m_gc_max_pause_ms
            if sample.m_gc_pauses > 0 and pause_ms >= self.__m_probe.m_get_gc_warn_ms():
                RuntimeLog.s_Warning(
                    f"garbage collector paused all Python threads for {pause_ms:.2f} ms",
                    engine,
                    generation=sample.m_gc_worst_gen,
                    collections=sample.m_gc_pauses,
                    deadline_note="a pause longer than the block deadline causes a deadline miss",
                )
                logged += 1
            high = sample.m_cpu_pct >= self.__m_probe.m_get_cpu_warn_pct()
            if high != self.__m_cpu_high:
                self.__m_cpu_high = high
                text = "process CPU high" if high else "process CPU back to normal"
                log = RuntimeLog.s_Warning if high else RuntimeLog.s_Info
                log(f"{text}: {sample.m_cpu_pct} % of one core", engine, threads=sample.m_threads)
                logged += 1
            return logged
        except Exception as exc:
            raise RuntimeError(f"Process load could not be watched: {exc}") from exc
        finally:
            pass
