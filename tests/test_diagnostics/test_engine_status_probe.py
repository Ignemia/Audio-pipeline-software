"""Unit tests for EngineStatusProbe (audio-side visibility through public engine getters)."""

import gc
import threading
import time
from dataclasses import replace
from pathlib import Path
from unittest.mock import create_autospec

import pytest

from src.audio import AudioEngineConfig, AudioEngineStatus, OutputSinkState, OutputSinkStatus
from src.diagnostics import (
    DeadlineWatcher,
    DeviceFactsWatcher,
    DiagnosticsConstants,
    EngineStateWatcher,
    EngineStatusProbe,
    IProbeWatcher,
    OutputSinkWatcher,
    ProcessLoadProbe,
    ProcessLoadSample,
    ProcessLoadWatcher,
    RingWatcher,
    RuntimeLog,
)
from tests.support.fake_engine_status_view import FakeEngineStatusView
from tests.support.fake_telemetry_source import FakeTelemetrySource


class TestEngineStatusProbe:
    """T-4003-08: DSP errors are always logged; transitions only with --dev."""

    @staticmethod
    def c_Text(logs: Path) -> str:
        """Return all log text written so far."""
        try:
            return "".join(p.read_text(encoding="utf-8") for p in sorted(logs.glob("run-*.log*")))
        except Exception:
            return ""
        finally:
            pass

    @staticmethod
    def c_Probe(
        view: FakeEngineStatusView, *more: IProbeWatcher, interval_s: float = 1.0
    ) -> EngineStatusProbe:
        """Return a probe watching the engine, its rings and the further sources."""
        try:
            watchers = [EngineStateWatcher(view), RingWatcher(view), *more]
            return EngineStatusProbe(watchers, interval_s=interval_s)
        except Exception:
            raise
        finally:
            pass

    def __m_script(self, view: FakeEngineStatusView) -> bool:
        """Apply +1 DSP error, a status change and +3 overruns."""
        try:
            view.m_errors = 1
            view.m_last_error = "ValueError: gate exploded"
            view.m_status = AudioEngineStatus.RECONFIGURING
            view.m_overruns = 3
            return True
        except Exception:
            raise
        finally:
            pass

    def test_errors_always_transitions_only_with_dev(self, tmp_path: Path) -> None:
        """Without dev only the DSP error is kept; with dev the transitions and overruns too."""
        try:
            for dev, folder in ((False, "a"), (True, "b")):
                logs = tmp_path / folder
                RuntimeLog.s_Configure(dev, logs, flush_interval_s=300.0)
                view = FakeEngineStatusView()
                probe = self.c_Probe(view)
                assert probe.m_poll_once() == 0
                self.__m_script(view)
                probe.m_poll_once()
                assert probe.m_poll_once() == 0
                RuntimeLog.s_Flush()
                text = self.c_Text(logs)
                assert "gate exploded" in text and "ERROR" in text
                if dev:
                    assert "engine status RUNNING -> RECONFIGURING" in text
                    assert "overrun" in text
                else:
                    assert "RECONFIGURING" not in text
                    assert "overrun" not in text
                RuntimeLog.s_Shutdown()
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_a_lost_microphone_is_logged_without_dev(self, tmp_path: Path) -> None:
        """INPUT_LOST leaves an ERROR entry even when only errors are written."""
        try:
            logs = tmp_path / "logs"
            RuntimeLog.s_Configure(False, logs, flush_interval_s=300.0)
            view = FakeEngineStatusView()
            probe = self.c_Probe(view)
            assert probe.m_poll_once() == 0
            view.m_status = AudioEngineStatus.INPUT_LOST
            assert probe.m_poll_once() == 1
            RuntimeLog.s_Flush()
            text = self.c_Text(logs)
            assert "engine status RUNNING -> INPUT_LOST" in text and "ERROR" in text
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_errors_that_go_on_are_not_written_at_every_poll(self, tmp_path: Path) -> None:
        """One entry per interval, without the probe's stack; the count covers the whole gap."""
        try:
            logs = tmp_path / "logs"
            RuntimeLog.s_Configure(False, logs, flush_interval_s=300.0)
            view = FakeEngineStatusView()
            clock_s = [100.0]
            broken = create_autospec(IProbeWatcher, instance=True)
            broken.m_poll.side_effect = ValueError("source broke")
            probe = EngineStatusProbe(
                [EngineStateWatcher(view, lambda: clock_s[0]), broken],
                read_clock_s=lambda: clock_s[0],
            )
            probe.m_poll_once()
            for _ in range(8):
                view.m_errors += 1
                clock_s[0] += 0.25
                probe.m_poll_once()
            clock_s[0] += DiagnosticsConstants.PROBE_REPEAT_INTERVAL_S
            assert probe.m_poll_once() == 1
            RuntimeLog.s_Flush()
            text = self.c_Text(logs)
            assert text.count("New DSP error(s)") == 2
            assert "new=1" in text and "new=7" in text
            assert text.count("Engine status probe poll failed") == 2
            assert "test_engine_status_probe" not in text  # no call stack of the caller
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_a_failing_source_does_not_hide_the_others(self, tmp_path: Path) -> None:
        """Output sinks that cannot be read leave the engine's changes visible, once each."""

        def read_broken_facts() -> int:
            """Fail like a source with a defect."""
            try:
                raise ValueError("source broke")
            finally:
                pass

        try:
            logs = tmp_path / "logs"
            RuntimeLog.s_Configure(True, logs, flush_interval_s=300.0)
            view = FakeEngineStatusView()
            broken = create_autospec(IProbeWatcher, instance=True)
            broken.m_poll.side_effect = read_broken_facts
            probe = EngineStatusProbe(
                [broken, EngineStateWatcher(view), RingWatcher(view)],
            )
            assert probe.m_poll_once() == 0
            view.m_overruns = 3
            assert probe.m_poll_once() == 1
            assert probe.m_poll_once() == 0
            RuntimeLog.s_Flush()
            text = self.c_Text(logs)
            assert "Engine status probe poll failed" in text and "source broke" in text
            assert text.count("overrun +3") == 1  # reported once, not at every poll
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_only_the_error_state_of_an_output_counts_as_failed(self) -> None:
        """The probe asks the status itself, so that it holds no copy of a state value."""
        try:
            for state in OutputSinkState:
                assert OutputSinkStatus(state).m_is_failed() == (state == OutputSinkState.ERROR)
        except Exception:
            raise
        finally:
            pass

    def test_a_high_processor_load_is_named_once_and_so_is_its_end(self, tmp_path: Path) -> None:
        """Polls in an unchanged state add nothing."""
        try:
            RuntimeLog.s_Configure(True, tmp_path / "logs", flush_interval_s=300.0)
            load = create_autospec(ProcessLoadProbe, instance=True)
            load.m_get_cpu_warn_pct.return_value = 80.0
            samples = [
                ProcessLoadSample(percent, 3, (0, 0, 0), 0, 0.0, 0)
                for percent in (95.0, 95.0, 20.0, 20.0)
            ]
            load.m_sample.side_effect = samples
            probe = EngineStatusProbe([ProcessLoadWatcher(load)])
            assert [probe.m_poll_once() for _ in range(5)] == [0, 1, 0, 1, 0]
            RuntimeLog.s_Flush()
            text = self.c_Text(tmp_path / "logs")
            assert text.count("process CPU high") == 1
            assert text.count("process CPU back to normal") == 1
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    @pytest.mark.parametrize("dev", [False, True])
    @pytest.mark.parametrize(
        ("attribute", "value", "expected", "always_logged"),
        [
            ("m_status", AudioEngineStatus.ERROR, "engine status RUNNING -> ERROR", True),
            (
                "m_config",
                AudioEngineConfig(m_monitor_enabled=True),
                "engine configuration changed",
                False,
            ),
            ("m_loopback", True, "speaker loopback wanted=True", False),
            ("m_underruns", 2, "ring input_ring underrun +2", False),
        ],
    )
    def test_each_change_is_logged_once(
        self,
        tmp_path: Path,
        dev: bool,
        attribute: str,
        value: object,
        expected: str,
        always_logged: bool,
    ) -> None:
        """A failed engine is written in every run, the other changes only with --dev."""
        try:
            RuntimeLog.s_Configure(dev, tmp_path / "logs", flush_interval_s=300.0)
            view = FakeEngineStatusView()
            probe = self.c_Probe(view)
            assert probe.m_poll_once() == 0
            setattr(view, attribute, value)
            assert probe.m_poll_once() == 1
            assert probe.m_poll_once() == 0
            RuntimeLog.s_Flush()
            assert self.c_Text(tmp_path / "logs").count(expected) == int(dev or always_logged)
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_thread_start_and_stop_are_clean(self, tmp_path: Path) -> None:
        """One probe thread starts, polls on its own and is gone after the stop."""
        probe = self.c_Probe(FakeEngineStatusView(), interval_s=0.02)
        try:
            logs = tmp_path / "logs"
            RuntimeLog.s_Configure(True, logs, flush_interval_s=300.0)
            assert probe.m_start()
            assert probe.m_start()
            deadline = time.monotonic() + 10.0
            while "engine baseline" not in self.c_Text(logs) and time.monotonic() < deadline:
                time.sleep(0.01)
                RuntimeLog.s_Flush()
            assert "engine baseline" in self.c_Text(logs)
            names = [thread.name for thread in threading.enumerate()]
            assert names.count(EngineStatusProbe.THREAD_NAME) == 1
            assert probe.m_stop()
            names = [thread.name for thread in threading.enumerate()]
            assert EngineStatusProbe.THREAD_NAME not in names
        except Exception:
            raise
        finally:
            probe.m_stop()
            RuntimeLog.s_Shutdown()

    def test_output_sink_underruns_deadline_misses_and_device_changes_are_logged(
        self, tmp_path: Path
    ) -> None:
        """Output-bus counters, DSP deadline misses and device-fact changes reach the log."""
        try:
            logs = tmp_path / "logs"
            RuntimeLog.s_Configure(True, logs, flush_interval_s=300.0)
            sinks = {
                "master": OutputSinkStatus(
                    OutputSinkState.STREAMING,
                    m_device="CABLE Input",
                    m_fill_ms=20.0,
                    m_drift_ppm=1.5,
                )
            }
            facts: dict[str, object] = {"input_device_name": "Mic A", "buffer_size": 256}
            telemetry = FakeTelemetrySource(fresh=True)
            probe = self.c_Probe(
                FakeEngineStatusView(),
                OutputSinkWatcher(lambda: dict(sinks)),
                DeviceFactsWatcher(lambda: dict(facts)),
            )
            assert probe.m_add_watcher(DeadlineWatcher(telemetry))
            assert probe.m_poll_once() == 0
            sinks["master"] = replace(
                sinks["master"],
                m_underruns=3,
                m_dropped_blocks=2,
                m_state=OutputSinkState.ERROR,
                m_message="stream stopped",
            )
            facts["input_device_name"] = "Mic B"
            telemetry.m_misses = 4
            assert probe.m_poll_once() == 5
            RuntimeLog.s_Flush()
            text = self.c_Text(logs)
            assert "engine baseline" in text and "audio devices" in text
            assert "output sink master" in text and "CABLE Input" in text
            assert "output master underruns +3" in text and "fill_ms=20.0" in text
            assert "output master dropped_blocks +2" in text
            assert "output master error: stream stopped" in text
            assert "DSP deadline missed 4 time(s)" in text and "worst_block_us=6400.0" in text
            assert "audio devices changed" in text and "Mic B" in text
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_failed_output_blocks_are_logged_once_per_interval(self, tmp_path: Path) -> None:
        """Failed blocks reach the log as one error with the reason, not one per poll."""
        try:
            logs = tmp_path / "logs"
            RuntimeLog.s_Configure(True, logs, flush_interval_s=300.0)
            sinks = {"master": OutputSinkStatus(OutputSinkState.STREAMING, m_device="CABLE Input")}
            watcher = OutputSinkWatcher(lambda: dict(sinks))
            assert watcher.m_poll() == 0
            sinks["master"] = replace(
                sinks["master"], m_failed_blocks=2, m_failed_callbacks=1, m_last_error="E: broken"
            )
            assert watcher.m_poll() == 1
            sinks["master"] = replace(sinks["master"], m_failed_blocks=9)
            assert watcher.m_poll() == 0
            RuntimeLog.s_Flush()
            text = self.c_Text(logs)
            assert "output master could not pass on its sound" in text
            assert "new=3" in text and "E: broken" in text
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_gc_pause_and_cpu_saturation_are_logged(self, tmp_path: Path) -> None:
        """A GC pause above the threshold and a saturated process produce warnings once."""
        try:
            logs = tmp_path / "logs"
            RuntimeLog.s_Configure(True, logs, flush_interval_s=300.0)
            load = ProcessLoadProbe(gc_warn_ms=0.0, cpu_warn_pct=0.0)
            assert load.m_start()
            probe = self.c_Probe(FakeEngineStatusView(), ProcessLoadWatcher(load))
            assert probe.m_poll_once() == 0
            gc.collect()
            assert probe.m_poll_once() >= 2
            RuntimeLog.s_Flush()
            text = self.c_Text(logs)
            assert "garbage collector paused all Python threads" in text
            assert "generation=" in text and "process CPU high" in text
            assert text.count("process CPU high") == 1
            load.m_stop()
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()
