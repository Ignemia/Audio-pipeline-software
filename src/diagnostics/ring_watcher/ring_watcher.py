"""Watches the overrun and underrun counters of the engine's ring buffers."""

from src.diagnostics.enums import RuntimeEventCategory
from src.diagnostics.i_engine_status_view import IEngineStatusView
from src.diagnostics.i_probe_watcher import IProbeWatcher
from src.diagnostics.runtime_log import RuntimeLog


class RingWatcher(IProbeWatcher):
    """Warns when a counter grew."""

    def __init__(self, view: IEngineStatusView) -> None:
        """Bind the engine view; the first poll records the counters."""
        try:
            self.__m_view: IEngineStatusView = view
            self.__m_baseline: bool = False
            self.__m_rings: dict[str, tuple[int, int]] = {}
        except Exception:
            raise
        finally:
            pass

    def m_poll(self) -> int:
        """Log new ring overruns and underruns."""
        try:
            rings = {
                name: (metrics.m_get_overrun_count(), metrics.m_get_underrun_count())
                for name, metrics in self.__m_view.m_get_ring_metrics().items()
            }
            engine = RuntimeEventCategory.ENGINE
            logged = 0
            for name, (over, under) in rings.items() if self.__m_baseline else ():
                old_over, old_under = self.__m_rings.get(name, (0, 0))
                if over > old_over:
                    RuntimeLog.s_Warning(
                        f"ring {name} overrun +{over - old_over}", engine, total=over
                    )
                    logged += 1
                if under > old_under:
                    RuntimeLog.s_Warning(
                        f"ring {name} underrun +{under - old_under}", engine, total=under
                    )
                    logged += 1
            self.__m_baseline, self.__m_rings = True, rings
            return logged
        except Exception as exc:
            raise RuntimeError(f"Ring counters could not be read: {exc}") from exc
        finally:
            pass
