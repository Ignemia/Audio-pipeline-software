"""CPU share, threads and garbage-collector pauses of the process over one stretch of time."""

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class ProcessLoadSample:
    """What happened in the process since the sample before this one."""

    m_cpu_pct: float  # percent of one core
    m_threads: int
    m_gc_collections: tuple[int, ...]  # total per generation since the process started
    m_gc_pauses: int
    m_gc_max_pause_ms: float
    m_gc_worst_gen: int

    def m_to_dict(self) -> dict[str, object]:
        """Serialize the sample for the telemetry trace (field names without the prefix)."""
        try:
            return {name.removeprefix("m_"): value for name, value in asdict(self).items()}
        except Exception:
            return {}
        finally:
            pass
