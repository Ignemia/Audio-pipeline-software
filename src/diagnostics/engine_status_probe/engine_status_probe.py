"""Runs the watchers every ENGINE_PROBE_INTERVAL_S, so faults of the audio side are logged."""

import time
from collections.abc import Callable, Sequence

from src.common import WorkerThread
from src.diagnostics.diagnostics_constants import DiagnosticsConstants
from src.diagnostics.dsp_event_drain import DspEventDrain
from src.diagnostics.enums import RuntimeEventCategory, RuntimeLogSeverity
from src.diagnostics.i_probe_watcher import IProbeWatcher
from src.diagnostics.runtime_log import RuntimeLog


class EngineStatusProbe:
    """Gives audio-thread visibility without any logging code on the audio thread.

    Each watcher looks at one source. New DSP errors, the engine status ERROR or INPUT_LOST, a
    failed output and a failed poll are logged as ERROR (always written); the rest is
    INFO/WARNING (only with --dev): engine status, configuration, ring and loopback changes,
    output-sink underruns/overruns/state, DSP deadline misses and changes of the audio devices.
    """

    THREAD_NAME: str = "EngineStatusProbe"
    JOIN_TIMEOUT_S: float = 1.0

    def __init__(
        self,
        watchers: Sequence[IProbeWatcher],
        interval_s: float = DiagnosticsConstants.ENGINE_PROBE_INTERVAL_S,
        drain: DspEventDrain | None = None,
        read_clock_s: Callable[[], float] = time.monotonic,
    ) -> None:
        """Bind the watchers; the first poll of each only records (and logs) its baseline."""
        try:
            self.__m_watchers: list[IProbeWatcher] = list(watchers)
            self.__m_drain: DspEventDrain | None = drain
            self.__m_interval_s: float = max(0.005, interval_s)
            self.__m_worker: WorkerThread = WorkerThread(self.THREAD_NAME, self.__m_run)
            self.__m_read_clock_s: Callable[[], float] = read_clock_s
            # per failing watcher: when it may be reported again, and the failures since then
            self.__m_failures: dict[IProbeWatcher, tuple[float, int]] = {}
        except Exception:
            raise
        finally:
            pass

    def m_add_watcher(self, watcher: IProbeWatcher) -> bool:
        """Add a source that exists only after the probe was built."""
        try:
            self.__m_watchers.append(watcher)
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_report_failure(self, watcher: IProbeWatcher, exc: Exception) -> bool:
        """Write a watcher's failure, at most once per PROBE_REPEAT_INTERVAL_S while it lasts."""
        try:
            now_s = self.__m_read_clock_s()
            next_s, unreported = self.__m_failures.get(watcher, (0.0, 0))
            if now_s < next_s:
                self.__m_failures[watcher] = (next_s, unreported + 1)
                return False
            next_s = now_s + DiagnosticsConstants.PROBE_REPEAT_INTERVAL_S
            self.__m_failures[watcher] = (next_s, 0)
            return RuntimeLog.s_Write(
                RuntimeLogSeverity.ERROR,
                "Engine status probe poll failed",
                RuntimeEventCategory.PROBE,
                {"unreported_since_last": unreported},
                exc,
                location=DiagnosticsConstants.PROBE_LOCATION,
            )
        except Exception:
            return False
        finally:
            pass

    def m_poll_once(self) -> int:
        """Run every watcher once; return how many entries were logged.

        A watcher that fails is reported and does not keep the others from looking.
        """
        try:
            if self.__m_drain is not None:
                self.__m_drain.m_drain_once()
            logged = 0
            for watcher in self.__m_watchers:
                try:
                    logged += watcher.m_poll()
                except Exception as exc:
                    self.__m_report_failure(watcher, exc)
            return logged
        except Exception as exc:
            RuntimeLog.s_Error(
                "Engine status probe poll failed", RuntimeEventCategory.PROBE, exc=exc
            )
            return 0
        finally:
            pass

    def __m_run(self) -> bool:
        """Thread body: poll until stopped."""
        try:
            while not self.__m_worker.m_wait_for_stop(self.__m_interval_s):
                self.m_poll_once()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_start(self) -> bool:
        """Start the probe thread (idempotent)."""
        try:
            return self.__m_worker.m_start().m_is_ok()
        except Exception:
            return False
        finally:
            pass

    def m_stop(self) -> bool:
        """Stop the probe thread and wait for it."""
        try:
            return self.__m_worker.m_stop(self.JOIN_TIMEOUT_S).m_is_ok()
        except Exception:
            return False
        finally:
            pass
