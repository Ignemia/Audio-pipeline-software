"""Watches the dropout counters and states of the hardware output sinks."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from src.diagnostics.enums import RuntimeEventCategory
from src.diagnostics.i_probe_watcher import IProbeWatcher
from src.diagnostics.runtime_log import RuntimeLog

if TYPE_CHECKING:
    from src.audio import OutputSinkStatus


class OutputSinkWatcher(IProbeWatcher):
    """A failed sink is ERROR; new dropouts are warnings."""

    def __init__(self, read_statuses: Callable[[], dict[str, OutputSinkStatus]]) -> None:
        """read_statuses is HardwareOutputBus.m_get_statuses."""
        try:
            self.__m_read_statuses: Callable[[], dict[str, OutputSinkStatus]] = read_statuses
            self.__m_baseline: bool = False
            self.__m_outputs: dict[str, OutputSinkStatus] = {}
        except Exception:
            raise
        finally:
            pass

    def __m_log_baseline(self, outputs: dict[str, OutputSinkStatus]) -> bool:
        """Log what every sink looked like at start."""
        try:
            for name, sink in outputs.items():
                RuntimeLog.s_Info(
                    f"output sink {name}",
                    RuntimeEventCategory.DEVICE,
                    device=sink.m_device,
                    state=sink.m_state.value,
                    fill_ms=sink.m_fill_ms,
                    reason=sink.m_message,
                )
            return True
        except Exception:
            return False
        finally:
            pass

    def m_poll(self) -> int:
        """Log new underruns, overruns, hard skips, dropped blocks and state changes per sink."""
        try:
            outputs = dict(self.__m_read_statuses())
            if not self.__m_baseline:
                self.__m_baseline, self.__m_outputs = True, outputs
                self.__m_log_baseline(outputs)
                return 0
            logged = 0
            device = RuntimeEventCategory.DEVICE
            for name, cur in outputs.items():
                prev = self.__m_outputs.get(name)
                if prev is None:
                    continue
                detail = {
                    "device": cur.m_device,
                    "fill_ms": cur.m_fill_ms,
                    "drift_ppm": cur.m_drift_ppm,
                    "reason": cur.m_message,
                }
                for counter, total, before in (
                    ("underruns", cur.m_underruns, prev.m_underruns),
                    ("overruns", cur.m_overruns, prev.m_overruns),
                    ("hard_skips", cur.m_hard_skips, prev.m_hard_skips),
                    ("dropped_blocks", cur.m_dropped_blocks, prev.m_dropped_blocks),
                ):
                    if total > before:
                        RuntimeLog.s_Warning(
                            f"output {name} {counter} +{total - before}",
                            device,
                            sink=name,
                            total=total,
                            **detail,
                        )
                        logged += 1
                if cur.m_state != prev.m_state:
                    if cur.m_is_failed():
                        RuntimeLog.s_Error(
                            f"output {name} error: {cur.m_message}", device, **detail
                        )
                    else:
                        RuntimeLog.s_Info(
                            f"output {name} state {prev.m_state.value} -> {cur.m_state.value}",
                            device,
                            **detail,
                        )
                    logged += 1
            self.__m_outputs = outputs
            return logged
        except Exception:
            return 0
        finally:
            pass
