"""The restart limit and the aligned output of the denoise worker, and a thread that fails."""

import threading

import numpy as np
import pytest

from src.dsp_core import DspEventCode, DspLog, ServiceResult, StatusCode
from src.dsp_math import MonoHopFramer, SpscRingBuffer
from src.dsp_nodes.denoise import (
    DenoiseConstants,
    DenoiseHealth,
    DenoiseInferenceWorker,
    DpdfNetEngine,
)
from src.dsp_nodes.denoise.aligned_output_ring import AlignedOutputRing
from src.dsp_nodes.denoise.denoise_preview_copies import DenoisePreviewCopies
from src.dsp_nodes.denoise.engine_restart_limiter import EngineRestartLimiter
from tests.support.denoise_harness import DenoiseHarness
from tests.support.dummy_gain_node import DummyGainNode
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.fake_denoise_engine_factory import FakeDenoiseEngineFactory
from tests.support.fake_dpdf_net_session_host import FakeDpdfNetSessionHost
from tests.support.recording_dsp_log_sink import RecordingDspLogSink
from tests.support.thread_spy import ThreadSpy


class TestDenoiseWorkerParts:
    """A scripted clock and plain blocks."""

    def test_too_many_restarts_are_a_fault_until_a_good_hop(self) -> None:
        """The minute starts with the first of the counted restarts."""
        try:
            now = [0.0]
            limiter = EngineRestartLimiter(lambda: now[0])
            for _ in range(DenoiseConstants.MAX_RESTARTS):
                assert limiter.m_begin_restart()
            assert not limiter.m_is_fault()
            assert not limiter.m_begin_restart()
            assert limiter.m_is_fault()
            assert limiter.m_note_good_hop() and not limiter.m_is_fault()
            now[0] = DenoiseConstants.RESTART_WINDOW_S
            assert limiter.m_begin_restart()
        except Exception:
            raise
        finally:
            pass

    def test_a_model_and_a_copy_that_refuse_are_logged(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A model that keeps its state and a preview copy that does not start leave a line."""
        sink = RecordingDspLogSink()
        ring = DspLog.s_GetEventRing()
        engine = FakeDenoiseEngine()
        worker = DenoiseInferenceWorker()
        try:
            DspLog.s_InstallSink(sink)
            ring.m_drain(ring.DEFAULT_CAPACITY)
            assert engine.m_start().m_is_ok()
            assert worker.m_configure(DenoiseHarness.RATE, engine).m_is_ok()
            monkeypatch.setattr(engine, "m_reset", lambda: False)
            assert worker.m_restart_stream(clear_model=True)
            worker.m_step_sync(DenoiseHarness.s_Tone(0.01), DenoiseHarness.HOP)
            copy = DummyGainNode()
            refusal = ServiceResult.s_Err("too fast", data=False)
            monkeypatch.setattr(copy, "m_set_sample_rate", lambda _rate: refusal)
            assert not DenoisePreviewCopies(lambda: copy).m_start(96000)
            assert "too fast" in [entry[2] for entry in sink.m_entries]
            codes = [event[0] for event in ring.m_drain(ring.DEFAULT_CAPACITY)]
            assert DspEventCode.MODEL_RESET_FAILED in codes
        except Exception:
            raise
        finally:
            worker.m_stop()
            DspLog.s_InstallSink(None)

    def test_slow_failing_starts_become_a_fault(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Three starts that take 40 s each never fall into one minute; a rest follows them."""
        now = [0.0]
        engine = FakeDenoiseEngine()
        worker = DenoiseInferenceWorker(lambda: now[0])
        starts: list[float] = []

        def start_slowly() -> ServiceResult[bool]:
            """Fail after 40 s."""
            starts.append(now[0])
            now[0] += 40.0
            return ServiceResult.s_Err("no memory", StatusCode.ERROR, False)

        try:
            assert engine.m_start().m_is_ok()
            assert worker.m_configure(DenoiseHarness.RATE, engine).m_is_ok()
            engine.m_alive = False
            monkeypatch.setattr(engine, "m_start", start_slowly)
            hop = DenoiseHarness.s_Tone(0.01)
            for _ in range(10):
                worker.m_step_sync(hop, DenoiseHarness.HOP)
            assert starts == [0.0, 40.0, 80.0]
            assert worker.m_get_health() == DenoiseHealth.FAULT
            now[0] += DenoiseConstants.RESTART_WINDOW_S
            monkeypatch.undo()
            worker.m_step_sync(hop, DenoiseHarness.HOP)  # starts again
            start_up_hops = engine.m_get_core_latency_samples() // DenoiseHarness.HOP
            for _ in range(start_up_hops + 1):  # the fail policy plays until it is through
                worker.m_step_sync(hop, DenoiseHarness.HOP)
            assert worker.m_get_health() == DenoiseHealth.RUNNING
        except Exception:
            raise
        finally:
            worker.m_close_engine()

    def test_the_thread_survives_its_own_errors(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """TESTS-R4-03: two blocks fail, one log line; the next good hop clears the fault.

        NEW-75: the stream starts afresh twice, and never on the worker thread.
        """
        sink = RecordingDspLogSink()
        restarts = ThreadSpy()
        report = EngineRestartLimiter.m_report_failure
        node = DenoiseHarness.s_Make(FakeDenoiseEngineFactory(FakeDenoiseEngine()))
        push = MonoHopFramer.m_push
        health: list[str] = []  # what the node says when a block reaches the framer
        arrived = threading.Semaphore(0)

        def fail_twice(framer: MonoHopFramer, block: np.ndarray, count: int) -> int:
            """Raise for the first two blocks."""
            try:
                health.append(node.m_get_denoise_status().m_health)
                if len(health) <= 2:
                    raise RuntimeError("scripted framer fault")
                arrived.release()
                return push(framer, block, count)
            except Exception:
                raise
            finally:
                pass

        def report_and_release(limiter: EngineRestartLimiter, exc: Exception) -> bool:
            """A failed block is through once its failure is known."""
            try:
                return report(limiter, exc)
            except Exception:
                raise
            finally:
                arrived.release()

        try:
            monkeypatch.setattr(MonoHopFramer, "m_push", fail_twice)
            monkeypatch.setattr(EngineRestartLimiter, "m_report_failure", report_and_release)
            DspLog.s_InstallSink(sink)
            assert node.m_start_async_worker().m_is_ok()
            node.m_process(DenoiseHarness.s_Tone(0.01))  # the first block sets the geometry
            assert arrived.acquire(timeout=30.0), "the thread is gone"
            restarts.m_install(monkeypatch, DenoiseInferenceWorker, "m_restart_stream")
            for _ in range(3):
                node.m_process(DenoiseHarness.s_Tone(0.01))
                assert arrived.acquire(timeout=30.0), "the thread is gone"
            fault = DenoiseHealth.FAULT.value
            assert [state == fault for state in health] == [False, True, True, False]
            assert node.m_is_async_worker_running()
            messages = [entry[2] for entry in sink.m_entries]
            assert messages.count(DenoiseConstants.MSG_WORKER_FAILED) == 1
            assert restarts.m_thread_names == [threading.current_thread().name] * 2
        except Exception:
            raise
        finally:
            node.m_stop_async_worker()
            DspLog.s_InstallSink(None)

    @pytest.mark.parametrize("failures", [1, 2, 5])
    @pytest.mark.parametrize(
        ("owner", "method"),
        [
            (FakeDenoiseEngine, "m_process_hop"),
            (MonoHopFramer, "m_push"),
            (AlignedOutputRing, "m_write"),
        ],
    )
    def test_the_voice_stays_in_time_after_failed_blocks(
        self, monkeypatch: pytest.MonkeyPatch, owner: type, method: str, failures: int
    ) -> None:
        """NEW-75: every usable sample is the one that belongs there, and the voice comes back."""
        hop, core_delay = DenoiseHarness.HOP, 960
        engine = FakeDenoiseEngine(core_latency=core_delay)
        worker = DenoiseInferenceWorker()
        original = getattr(owner, method)
        left = [failures]

        def fail_first(*args: object) -> object:
            """Raise for the first blocks."""
            try:
                left[0] -= 1
                if left[0] >= 0:
                    raise RuntimeError("scripted fault")
                return original(*args)
            except Exception:
                raise
            finally:
                pass

        try:
            assert engine.m_start().m_is_ok()
            assert worker.m_configure(DenoiseHarness.RATE, engine).m_is_ok()
            lag = worker.m_get_lag(hop, 0.0)
            blocks = 30
            voice = np.arange(1, blocks * hop + 1, dtype=np.float32)  # no two samples alike
            expected = np.concatenate((np.zeros(core_delay + lag, np.float32), voice))
            out = np.zeros(hop, np.float32)
            usable = []
            for index in range(blocks):
                if index == 10:
                    monkeypatch.setattr(owner, method, fail_first)
                place = slice(index * hop, (index + 1) * hop)
                worker.m_step_sync(voice[place], hop)
                valid = worker.m_pull(out, hop, lag)
                usable.append(valid)
                assert np.array_equal(out[:valid], expected[place][:valid]), index
            assert left[0] < 0
            assert failures <= usable[10:].count(0) <= failures + (core_delay + lag) // hop
            assert usable[-10:] == [hop] * 10
            assert worker.m_get_health() == DenoiseHealth.RUNNING
        except Exception:
            raise
        finally:
            worker.m_close_engine()

    def test_a_hop_that_was_half_written_does_not_shift_the_next_stream(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """NEW-75: the marks are in, the audio is not; the ring says so and lines up again."""
        try:
            ring = AlignedOutputRing(10)
            out = np.zeros(10, np.float32)
            assert ring.m_restart(0) and ring.m_begin_stream()
            write = SpscRingBuffer.m_write
            calls: list[int] = []

            def refuse_second(target: SpscRingBuffer, samples: np.ndarray) -> int:
                """Take the marks and refuse the audio."""
                try:
                    calls.append(samples.shape[0])
                    return 0 if len(calls) == 2 else write(target, samples)
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(SpscRingBuffer, "m_write", refuse_second)
            assert not ring.m_write(np.zeros(10, np.float32), False)
            assert ring.m_restart(0) and ring.m_begin_stream()
            assert ring.m_write(np.ones(10, np.float32), True)
            assert ring.m_advance(10) and ring.m_pull(out, 10, 0) == 10
        except Exception:
            raise
        finally:
            pass

    def test_a_restarted_engine_never_plays_its_start_up(self) -> None:
        """The voice goes on: silence of the fresh model is not usable, its first voice is."""
        engine = FakeDenoiseEngine(core_latency=1200)
        worker = DenoiseInferenceWorker()
        try:
            assert engine.m_start().m_is_ok()
            assert worker.m_configure(DenoiseHarness.RATE, engine).m_is_ok()
            assert worker.m_set_on_restart(engine.m_reset)  # as the warm-up of a real start
            hop = DenoiseHarness.HOP
            lag = worker.m_get_lag(hop, 0.0)
            voice, out = np.ones(hop, np.float32), np.zeros(hop, np.float32)
            for _ in range(10):
                worker.m_step_sync(voice, hop)
                worker.m_pull(out, hop, lag)
            engine.m_alive = False
            usable = []
            for _ in range(10):
                worker.m_step_sync(voice, hop)
                usable.append(worker.m_pull(out, hop, lag))
                assert np.all(out[: usable[-1]] == 1.0)
            assert engine.m_starts == 2
            # two hops of lag, the hop that failed, three that hold the start-up
            assert usable == [hop] * 2 + [0] * 4 + [hop] * 4
        except Exception:
            raise
        finally:
            worker.m_close_engine()

    def test_a_model_reset_by_a_bad_frame_never_plays_its_start_up(self) -> None:
        """One frame of NaN: the microphone covers it and the whole delay of the fresh model."""
        host = FakeDpdfNetSessionHost()
        engine = DpdfNetEngine("x.onnx", session_host=host)
        worker = DenoiseInferenceWorker()
        try:
            assert engine.m_start().m_is_ok()
            assert worker.m_configure(DenoiseHarness.RATE, engine).m_is_ok()
            hop = DenoiseHarness.HOP
            lag = worker.m_get_lag(hop, 0.0)
            voice, out = DenoiseHarness.s_Tone(0.01), np.zeros(hop, np.float32)
            for _ in range(10):
                worker.m_step_sync(voice, hop)
                worker.m_pull(out, hop, lag)
            host.m_bad_calls = 1
            usable = []
            for _ in range(10):
                worker.m_step_sync(voice, hop)
                usable.append(worker.m_pull(out, hop, lag) == hop)
            start_up_hops = engine.m_get_core_latency_samples() // hop
            assert usable.index(False) == 2 and usable.count(False) == 1 + start_up_hops
            assert usable[-1]
        except Exception:
            raise
        finally:
            worker.m_close_engine()

    def test_late_and_failed_samples_keep_their_place(self) -> None:
        """A block is as long as what is there and good; the next one is on time again."""
        try:
            ring = AlignedOutputRing(10)
            out = np.zeros(10, np.float32)
            assert ring.m_restart(0) and ring.m_begin_stream()
            assert ring.m_advance(10)
            assert ring.m_pull(out, 10, 0) == 0  # nothing cleaned yet
            assert ring.m_is_missing() and ring.m_has_new_misses()
            assert not ring.m_has_new_misses()
            assert ring.m_write(np.arange(10, dtype=np.float32), True)
            assert ring.m_write(np.arange(10, 20, dtype=np.float32), True)
            assert ring.m_advance(10)
            assert ring.m_pull(out, 10, 0) == 10  # the late block is skipped, not played
            assert np.array_equal(out, np.arange(10, 20, dtype=np.float32))
            assert not ring.m_is_missing()
            assert ring.m_write(np.arange(20, 25, dtype=np.float32), True)
            assert ring.m_write(np.zeros(5, np.float32), False)
            assert ring.m_advance(10)
            assert ring.m_pull(out, 10, 0) == 5
        except Exception:
            raise
        finally:
            pass

    def test_the_start_up_of_the_model_is_not_played(self) -> None:
        """What comes before first_voice stays hidden."""
        try:
            ring = AlignedOutputRing(20)
            out = np.zeros(10, np.float32)
            assert ring.m_restart(10) and ring.m_begin_stream()
            assert ring.m_write(np.arange(20, dtype=np.float32), True)
            assert ring.m_advance(10) and ring.m_pull(out, 10, 0) == 0
            assert ring.m_advance(10) and ring.m_pull(out, 10, 0) == 10
            assert out[0] == 10.0
        except Exception:
            raise
        finally:
            pass

    def test_a_fresh_stream_uses_the_covered_part_of_a_block(self) -> None:
        """Silence stands for the time before the stream; late samples still count as missing."""
        try:
            ring = AlignedOutputRing(20)
            out = np.full(10, 9.0, np.float32)
            assert ring.m_restart(0) and ring.m_begin_stream()
            assert ring.m_advance(10) and ring.m_pull(out, 10, 14) == 0  # all before the stream
            assert ring.m_write(np.arange(1, 7, dtype=np.float32), True)
            assert ring.m_advance(10) and ring.m_pull(out, 10, 14) == 10
            assert np.array_equal(out, [0, 0, 0, 0, 1, 2, 3, 4, 5, 6])
            assert not ring.m_is_missing()
            assert ring.m_restart(0) and ring.m_begin_stream()
            assert ring.m_advance(20) and ring.m_pull(out, 10, 14) == 0  # nothing cleaned yet
            assert ring.m_is_missing()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", [480, 1024, 2048, 4096, 8192])
    @pytest.mark.parametrize("run", ["first", "after a reset"])
    def test_no_raw_microphone_at_the_start_of_a_stream(self, block: int, run: str) -> None:
        """An engine that removes everything leaves silence, whatever the block size."""
        try:
            engine = FakeDenoiseEngine(core_latency=480, gain=0.0)
            node = DenoiseHarness.s_Make(FakeDenoiseEngineFactory(engine))
            noise = np.random.default_rng(9).normal(0.0, 0.1, 5 * block).astype(np.float32)
            if run != "first":
                DenoiseHarness.s_Run(node, noise, block)
                assert node.m_reset()
            assert not np.any(DenoiseHarness.s_Run(node, noise, block))
        except Exception:
            raise
        finally:
            pass
