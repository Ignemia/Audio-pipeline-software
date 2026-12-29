"""Watches the dropout counters and states of the hardware output sinks."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import TYPE_CHECKING

from src.diagnostics.diagnostics_constants import DiagnosticsConstants
from src.diagnostics.enums import RuntimeEventCategory
from src.diagnostics.i_probe_watcher import IProbeWatcher
from src.diagnostics.runtime_log import RuntimeLog

if TYPE_CHECKING:
    from src.audio import OutputSinkStatus


class OutputSinkWatcher(IProbeWatcher):
    """A failed sink and failed blocks or callbacks are ERROR; new dropouts are warnings."""

    def __init__(self, read_statuses: Callable[[], dict[str, OutputSinkStatus]]) -> None:
        """read_statuses is HardwareOutputBus.m_get_statuses."""
        try:
            self.__m_read_statuses: Callable[[], dict[str, OutputSinkStatus]] = read_statuses
            self.__m_baseline: bool = False
            self.__m_outputs: dict[str, OutputSinkStatus] = {}
            self.__m_failures: dict[str, int] = {}
            self.__m_next_failure_s: dict[str, float] = {}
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

    def __m_log_failures(self, name: str, sink: OutputSinkStatus) -> int:
        """Report failed blocks and callbacks, at most once per PROBE_REPEAT_INTERVAL_S per sink.

        ``new`` counts every failure since the last entry, so none gets lost.
        """
        try:
            failures = sink.m_failed_blocks + sink.m_failed_callbacks
            known = self.__m_failures.get(name, 0)
            now_s = time.monotonic()
            if failures <= known:
                self.__m_failures[name] = failures  # a reopened sink counts from zero again
                return 0
            if now_s < self.__m_next_failure_s.get(name, now_s):
                return 0
            RuntimeLog.s_Error(
                f"output {name} could not pass on its sound",
                RuntimeEventCategory.DEVICE,
                device=sink.m_device,
                new=failures - known,
                failed_blocks=sink.m_failed_blocks,
                failed_callbacks=sink.m_failed_callbacks,
                last=sink.m_last_error,
            )
            self.__m_failures[name] = failures
            self.__m_next_failure_s[name] = now_s + DiagnosticsConstants.PROBE_REPEAT_INTERVAL_S
            return 1
        except Exception as exc:
            raise RuntimeError(f"Output failures could not be reported: {exc}") from exc
        finally:
            pass

    def m_poll(self) -> int:
        """Log new dropouts, failures and state changes per sink."""
        try:
            outputs = dict(self.__m_read_statuses())
            logged = sum(self.__m_log_failures(name, sink) for name, sink in outputs.items())
            if not self.__m_baseline:
                self.__m_baseline, self.__m_outputs = True, outputs
                self.__m_log_baseline(outputs)
                return logged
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
                    ("device_holes", cur.m_device_holes, prev.m_device_holes),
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
        except Exception as exc:
            raise RuntimeError(f"Output sinks could not be watched: {exc}") from exc
        finally:
            pass
