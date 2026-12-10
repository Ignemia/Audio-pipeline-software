"""Polls public engine getters every 250 ms and logs transitions, device facts and audio faults."""

import threading
from collections.abc import Callable
from typing import Any

from src.diagnostics.diagnostics_constants import DiagnosticsConstants
from src.diagnostics.dsp_event_drain import DspEventDrain
from src.diagnostics.enums import RuntimeEventCategory
from src.diagnostics.i_engine_status_view import IEngineStatusView
from src.diagnostics.process_load_probe import ProcessLoadProbe
from src.diagnostics.runtime_log import RuntimeLog
from src.visualizer import ITelemetryPacketSource


class EngineStatusProbe:
    """Gives audio-thread visibility without any logging code on the audio thread.

    New DSP errors are logged as ERROR (always written); everything else is INFO/WARNING (written
    only with --dev): engine status, configuration, ring and loopback changes, output-sink
    underruns/overruns/state, DSP deadline misses and changes of the audio devices.
    """

    THREAD_NAME: str = "EngineStatusProbe"
    JOIN_TIMEOUT_S: float = 1.0
    STATUS_ERROR: str = "ERROR"
    OUT_STATE_ERROR: str = "error"
    OUT_COUNTERS: tuple[str, ...] = ("underruns", "overruns", "hard_skips")
    OUT_DETAIL_KEYS: tuple[str, ...] = ("device", "fill_ms", "drift_ppm")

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
            self.__m_stop: threading.Event = threading.Event()
            self.__m_thread: threading.Thread | None = None
            self.__m_baseline: bool = False
            self.__m_status: str = ""
            self.__m_config: dict[str, Any] = {}
            self.__m_errors: int = 0
            self.__m_loopback: bool = False
            self.__m_rings: dict[str, tuple[int, int]] = {}
            self.__m_output_status: Callable[[], dict[str, Any]] | None = None
            self.__m_outputs: dict[str, dict[str, Any]] = {}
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

    def m_set_output_status(self, provider: Callable[[], dict[str, Any]] | None) -> bool:
        """Install the output-sink status source (HardwareOutputBus.m_get_status_dict)."""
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

    def __m_read_outputs(self) -> dict[str, dict[str, Any]]:
        """Return the current per-sink status dictionaries (empty without a provider)."""
        try:
            if self.__m_output_status is None:
                return {}
            raw = self.__m_output_status()
            return {k: dict(v) for k, v in raw.items() if isinstance(v, dict)}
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
        self, status: str, config: dict[str, Any], outputs: dict[str, dict[str, Any]]
    ) -> bool:
        """Log what the engine, the output sinks and the audio devices looked like at start."""
        try:
            engine = RuntimeEventCategory.ENGINE
            RuntimeLog.s_Info("engine baseline", engine, status=status, config=config)
            if self.__m_facts:
                RuntimeLog.s_Info("audio devices", RuntimeEventCategory.DEVICE, **self.__m_facts)
            for name, sink in outputs.items():
                details = {k: sink.get(k) for k in ("device", "state", "fill_ms")}
                details["reason"] = sink.get("message")
                RuntimeLog.s_Info(f"output sink {name}", RuntimeEventCategory.DEVICE, **details)
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_poll_outputs(self, outputs: dict[str, dict[str, Any]]) -> int:
        """Log new underruns/overruns/hard skips and state changes of each output sink."""
        try:
            logged = 0
            device = RuntimeEventCategory.DEVICE
            for name, cur in outputs.items():
                prev = self.__m_outputs.get(name, {})
                detail = {k: cur.get(k) for k in self.OUT_DETAIL_KEYS}
                detail["reason"] = cur.get("message")
                for counter in self.OUT_COUNTERS:
                    delta = int(cur.get(counter, 0)) - int(prev.get(counter, 0))
                    if prev and delta > 0:
                        RuntimeLog.s_Warning(
                            f"output {name} {counter} +{delta}",
                            device,
                            sink=name,
                            total=cur.get(counter),
                            **detail,
                        )
                        logged += 1
                state, old_state = cur.get("state"), prev.get("state")
                if prev and state != old_state:
                    if state == self.OUT_STATE_ERROR:
                        RuntimeLog.s_Error(
                            f"output {name} error: {cur.get('message')}", device, **detail
                        )
                    else:
                        RuntimeLog.s_Info(
                            f"output {name} state {old_state} -> {state}", device, **detail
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

    def __m_poll_facts(self) -> int:
        """Log a change of the audio device facts."""
        try:
            facts = self.__m_read_facts()
            if facts == self.__m_facts:
                return 0
            changed = {
                k: [self.__m_facts.get(k), facts.get(k)]
                for k in facts
                if facts.get(k) != self.__m_facts.get(k)
            }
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
            loopback = view.m_is_loopback_armed()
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
                changed = {
                    k: [self.__m_config.get(k), config.get(k)]
                    for k in config
                    if config.get(k) != self.__m_config.get(k)
                }
                RuntimeLog.s_Info("engine configuration changed", engine, changed=changed)
                logged += 1
            if loopback != self.__m_loopback:
                RuntimeLog.s_Info(f"speaker loopback armed={loopback}", engine)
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
            while not self.__m_stop.wait(self.__m_interval_s):
                self.m_poll_once()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_start(self) -> bool:
        """Start the probe thread (idempotent)."""
        try:
            if self.__m_thread is not None and self.__m_thread.is_alive():
                return True
            self.__m_stop.clear()
            self.__m_thread = threading.Thread(
                target=self.__m_run, name=EngineStatusProbe.THREAD_NAME, daemon=True
            )
            self.__m_thread.start()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_stop(self) -> bool:
        """Stop and join the probe thread."""
        try:
            self.__m_stop.set()
            thread = self.__m_thread
            if thread is not None:
                thread.join(EngineStatusProbe.JOIN_TIMEOUT_S)
            alive = thread is not None and thread.is_alive()
            self.__m_thread = None
            return not alive
        except Exception:
            return False
        finally:
            pass
