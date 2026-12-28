"""Polls engine getters every ENGINE_PROBE_INTERVAL_S; logs transitions, device facts and faults."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from src.common import WorkerThread
from src.diagnostics.diagnostics_constants import DiagnosticsConstants
from src.diagnostics.dsp_event_drain import DspEventDrain
from src.diagnostics.enums import RuntimeEventCategory
from src.diagnostics.i_engine_status_view import IEngineStatusView
from src.diagnostics.process_load_probe import ProcessLoadProbe
from src.diagnostics.runtime_log import RuntimeLog
from src.visualizer import ITelemetryPacketSource

if TYPE_CHECKING:
    from src.audio import OutputSinkStatus


class EngineStatusProbe:
    """Gives audio-thread visibility without any logging code on the audio thread.

    New DSP errors, the engine status ERROR, a failed output and a failed poll are logged as ERROR
    (always written); everything else is INFO/WARNING (written only with --dev): engine status,
    configuration, ring and loopback changes, output-sink underruns/overruns/state, DSP deadline
    misses and changes of the audio devices.
    """

    THREAD_NAME: str = "EngineStatusProbe"
    JOIN_TIMEOUT_S: float = 1.0
    STATUS_ERROR: str = "ERROR"

    def __init__(
        self,
        view: IEngineStatusView,
        interval_s: float = DiagnosticsConstants.ENGINE_PROBE_INTERVAL_S,
        drain: DspEventDrain | None = None,
    ) -> None:
        """Bind the engine view; the first poll only records (and logs) the baseline."""
        try:
            self.__m_view: IEngineStatusView = view
            self.__m_drain: DspEventDrain | None = drain
            self.__m_interval_s: float = max(0.005, interval_s)
            self.__m_worker: WorkerThread = WorkerThread(self.THREAD_NAME, self.__m_run)
            self.__m_baseline: bool = False
            self.__m_status: str = ""
            self.__m_config: dict[str, Any] = {}
            self.__m_errors: int = 0
            self.__m_loopback: bool = False
            self.__m_rings: dict[str, tuple[int, int]] = {}
            self.__m_output_status: Callable[[], dict[str, OutputSinkStatus]] | None = None
            self.__m_outputs: dict[str, OutputSinkStatus] = {}
            self.__m_telemetry: ITelemetryPacketSource | None = None
            self.__m_misses: int = 0
            self.__m_facts_provider: Callable[[], dict[str, Any]] | None = None
            self.__m_facts: dict[str, Any] = {}
            self.__m_load: ProcessLoadProbe | None = None
            self.__m_cpu_high: bool = False
        except Exception:
            raise
        finally:
            pass

    def m_set_output_status(
        self, provider: Callable[[], dict[str, OutputSinkStatus]] | None
    ) -> bool:
        """Install the output-sink status source (HardwareOutputBus.m_get_statuses)."""
        try:
            self.__m_output_status = provider
            return True
        except Exception:
            return False
        finally:
            pass

    def m_set_telemetry_source(self, source: ITelemetryPacketSource | None) -> bool:
        """Install the telemetry source used to count DSP deadline misses."""
        try:
            self.__m_telemetry = source
            return True
        except Exception:
            return False
        finally:
            pass

    def m_set_facts_provider(self, provider: Callable[[], dict[str, Any]] | None) -> bool:
        """Install the source of audio device facts (input/output device names, host API)."""
        try:
            self.__m_facts_provider = provider
            return True
        except Exception:
            return False
        finally:
            pass

    def m_set_load_probe(self, probe: ProcessLoadProbe | None) -> bool:
        """Install the process load probe (CPU share and garbage-collector pauses)."""
        try:
            self.__m_load = probe
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_poll_load(self) -> int:
        """Warn about long GC pauses and (once per episode) a saturated process."""
        try:
            load = self.__m_load
            if load is None:
                return 0
            sample = load.m_sample()
            if not sample:
                return 0
            logged = 0
            engine = RuntimeEventCategory.ENGINE
            pause_ms = float(sample["gc_max_pause_ms"])
            if sample["gc_pauses"] > 0 and pause_ms >= load.m_get_gc_warn_ms():
                RuntimeLog.s_Warning(
                    f"garbage collector paused all Python threads for {pause_ms:.2f} ms",
                    engine,
                    generation=sample["gc_worst_gen"],
                    collections=sample["gc_pauses"],
                    deadline_note="a pause longer than the block deadline causes a deadline miss",
                )
                logged += 1
            high = float(sample["cpu_pct"]) >= load.m_get_cpu_warn_pct()
            if high != self.__m_cpu_high:
                self.__m_cpu_high = high
                text = "process CPU high" if high else "process CPU back to normal"
                log = RuntimeLog.s_Warning if high else RuntimeLog.s_Info
                log(f"{text}: {sample['cpu_pct']} % of one core", engine, threads=sample["threads"])
                logged += 1
            return logged
        except Exception:
            return 0
        finally:
            pass

    def __m_read_outputs(self) -> dict[str, OutputSinkStatus]:
        """Return the current state of each sink (empty without a provider)."""
        try:
            if self.__m_output_status is None:
                return {}
            return dict(self.__m_output_status())
        except Exception:
            return {}
        finally:
            pass

    def __m_read_facts(self) -> dict[str, Any]:
        """Return the current device facts (empty without a provider)."""
        try:
            return dict(self.__m_facts_provider()) if self.__m_facts_provider is not None else {}
        except Exception:
            return {}
        finally:
            pass

    def __m_log_baseline(
        self, status: str, config: dict[str, Any], outputs: dict[str, OutputSinkStatus]
    ) -> bool:
        """Log what the engine, the output sinks and the audio devices looked like at start."""
        try:
            engine = RuntimeEventCategory.ENGINE
            RuntimeLog.s_Info("engine baseline", engine, status=status, config=config)
            if self.__m_facts:
                RuntimeLog.s_Info("audio devices", RuntimeEventCategory.DEVICE, **self.__m_facts)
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

    def __m_poll_outputs(self, outputs: dict[str, OutputSinkStatus]) -> int:
        """Log new underruns, overruns, hard skips, dropped blocks and state changes per sink."""
        try:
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
            return logged
        except Exception:
            return 0
        finally:
            pass

    def __m_poll_deadlines(self) -> int:
        """Log DSP blocks that exceeded their deadline since the previous poll."""
        try:
            if self.__m_telemetry is None:
                return 0
            res = self.__m_telemetry.m_pop_latest()
            packet = res.m_get_data()
            if res.m_is_err() or packet is None:
                return 0
            misses = packet.m_get_deadline_miss_count()
            delta = misses - self.__m_misses
            self.__m_misses = misses
            if delta <= 0:
                return 0
            RuntimeLog.s_Warning(
                f"DSP deadline missed {delta} time(s)",
                RuntimeEventCategory.ENGINE,
                total=misses,
                worst_block_us=packet.m_get_max_dsp_us(),
                deadline_us=packet.m_get_deadline_us(),
                headroom_pct=packet.m_get_headroom_pct(),
            )
            return 1
        except Exception:
            return 0
        finally:
            pass

    @staticmethod
    def c_Changes(
        old: dict[str, object], new: dict[str, object]
    ) -> dict[str, list[object]]:
        """Return [old, new] for every key of the new values that differs from the old ones."""
        try:
            return {
                key: [old.get(key), new.get(key)] for key in new if new.get(key) != old.get(key)
            }
        except Exception:
            return {}
        finally:
            pass

    def __m_poll_facts(self) -> int:
        """Log a change of the audio device facts."""
        try:
            facts = self.__m_read_facts()
            if facts == self.__m_facts:
                return 0
            changed = self.c_Changes(self.__m_facts, facts)
            self.__m_facts = facts
            RuntimeLog.s_Info("audio devices changed", RuntimeEventCategory.DEVICE, changed=changed)
            return 1
        except Exception:
            return 0
        finally:
            pass

    def m_poll_once(self) -> int:
        """Diff the engine state against the last poll; return how many entries were logged."""
        try:
            view = self.__m_view
            if self.__m_drain is not None:
                self.__m_drain.m_drain_once()
            status = str(getattr(view.m_get_status(), "value", view.m_get_status()))
            config = dict(view.m_get_config().m_to_dict())
            errors = view.m_get_dsp_error_count()
            loopback = view.m_is_loopback_wanted()
            rings = {
                name: (m.m_get_overrun_count(), m.m_get_underrun_count())
                for name, m in view.m_get_ring_metrics().items()
            }
            outputs = self.__m_read_outputs()
            if not self.__m_baseline:
                self.__m_baseline = True
                self.__m_status, self.__m_config = status, config
                self.__m_errors, self.__m_loopback, self.__m_rings = errors, loopback, rings
                self.__m_outputs, self.__m_facts = outputs, self.__m_read_facts()
                self.__m_log_baseline(status, config, outputs)
                self.__m_poll_deadlines()
                return 0
            logged = 0
            engine = RuntimeEventCategory.ENGINE
            if errors > self.__m_errors:
                RuntimeLog.s_Error(
                    "New DSP error(s) in the audio engine",
                    engine,
                    new=errors - self.__m_errors,
                    total=errors,
                    last=view.m_get_last_dsp_error(),
                )
                logged += 1
            if status != self.__m_status:
                message = f"engine status {self.__m_status} -> {status}"
                if status == EngineStatusProbe.STATUS_ERROR:
                    RuntimeLog.s_Error(message, engine)
                else:
                    RuntimeLog.s_Info(message, engine)
                logged += 1
            if config != self.__m_config:
                changed = self.c_Changes(self.__m_config, config)
                RuntimeLog.s_Info("engine configuration changed", engine, changed=changed)
                logged += 1
            if loopback != self.__m_loopback:
                RuntimeLog.s_Info(f"speaker loopback wanted={loopback}", engine)
                logged += 1
            for name, (over, under) in rings.items():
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
            logged += self.__m_poll_outputs(outputs)
            logged += self.__m_poll_deadlines()
            logged += self.__m_poll_facts()
            logged += self.__m_poll_load()
            self.__m_status, self.__m_config = status, config
            self.__m_errors, self.__m_loopback, self.__m_rings = errors, loopback, rings
            self.__m_outputs = outputs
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
