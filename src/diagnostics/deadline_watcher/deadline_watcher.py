"""Watches the telemetry for DSP blocks that took longer than their deadline."""

from src.diagnostics.enums import RuntimeEventCategory
from src.diagnostics.i_probe_watcher import IProbeWatcher
from src.diagnostics.runtime_log import RuntimeLog
from src.visualizer import ITelemetryPacketSource


class DeadlineWatcher(IProbeWatcher):
    """Warns about the misses since the last poll."""

    def __init__(self, source: ITelemetryPacketSource) -> None:
        """Bind the telemetry source."""
        try:
            self.__m_source: ITelemetryPacketSource = source
            self.__m_misses: int = 0
        except Exception:
            raise
        finally:
            pass

    def m_poll(self) -> int:
        """Log DSP blocks that exceeded their deadline since the previous poll."""
        try:
            res = self.__m_source.m_get_latest()
            packet = res.m_get_data()
            if res.m_is_err() or packet is None:
                return 0
            misses = packet.m_deadline_miss_count
            delta = misses - self.__m_misses
            self.__m_misses = misses
            if delta <= 0:
                return 0
            RuntimeLog.s_Warning(
                f"DSP deadline missed {delta} time(s)",
                RuntimeEventCategory.ENGINE,
                total=misses,
                worst_block_us=packet.m_max_dsp_us,
                deadline_us=packet.m_deadline_us,
                headroom_pct=packet.m_headroom_pct,
            )
            return 1
        except Exception as exc:
            raise RuntimeError(f"Deadline misses could not be read: {exc}") from exc
        finally:
            pass
