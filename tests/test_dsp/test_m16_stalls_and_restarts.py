"""After a stall, a crash or a busy stop the voice comes back on time and noise removal goes on."""

import os
import threading
import time

import numpy as np
import pytest

from src.dsp_core import ServiceResult
from src.dsp_inference import (
    GpuSchedulingLevel,
    GpuSchedulingPriority,
    HopChannelChild,
    HopChannelParent,
    HopChannelStatus,
    InferenceConstants,
    InworldChildProcess,
    MlxHopHandler,
)
from src.dsp_nodes.denoise import (
    DenoiseConstants,
    DenoiseEngineLoader,
    DenoiseHealth,
    DenoiseInferenceWorker,
    DenoisePriorityController,
    DenoiseSpeedCheck,
    InworldEngine,
    MlxInworldEngine,
)
from src.win32 import ProcessHandle
from tests.support.denoise_harness import DenoiseHarness
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.fake_denoise_engine_factory import FakeDenoiseEngineFactory
from tests.support.fake_gpu_priority_api import FakeGpuPriorityApi
from tests.support.fake_mlx_model import FakeMlxModel
from tests.support.stub_mlx_runtime_locator import StubMlxRuntimeLocator


class TestStallsAndRestarts:
    """Scripted models; no graphics card needed."""

    @staticmethod
    def c_WaitForHops(engine: FakeDenoiseEngine, count: int) -> bool:
        """Wait until the worker thread has given the engine this many hops."""
        try:
            deadline = time.perf_counter() + 5.0
            while engine.m_hops < count and time.perf_counter() < deadline:
                time.sleep(0.001)
            assert engine.m_hops >= count
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_WaitUntilIdle(engine: FakeDenoiseEngine) -> bool:
        """Wait until the worker thread has worked off everything that was queued."""
        try:
            deadline = time.perf_counter() + 5.0
            seen = -1
            while engine.m_hops != seen and time.perf_counter() < deadline:
                seen = engine.m_hops
                time.sleep(0.1)
            assert engine.m_hops == seen
            return True
        except Exception:
            raise
        finally:
            pass

    def test_a_fresh_stream_forgets_the_last_late_hop(self) -> None:
        """A late hop just before a rest does not report "can't keep up" for the whole rest."""
        engine = FakeDenoiseEngine()
        worker = DenoiseInferenceWorker()
        try:
            assert engine.m_start().m_is_ok()
            assert worker.m_configure(DenoiseHarness.RATE, engine).m_is_ok()
            engine.m_late = True
            assert worker.m_step_sync(DenoiseHarness.s_Tone(0.01), DenoiseHarness.HOP) == 1
            assert worker.m_get_health() == DenoiseHealth.DRY
            assert worker.m_restart_stream()
            assert worker.m_get_health() == DenoiseHealth.RUNNING
        except Exception:
            raise
        finally:
            worker.m_close_engine()

    @pytest.mark.skipif(not HopChannelParent.s_IsSupported(), reason="named events need Windows")
    def test_child_keeps_its_delay_after_a_stall(self) -> None:
        """Blocks lost in a stall do not shift the voice: it is on time once they have passed."""
        model = FakeMlxModel()
        handler = MlxHopHandler(StubMlxRuntimeLocator(), lambda _: model.m_as_module())
        size = InferenceConstants.INWORLD_BLOCK_SAMPLES
        parent, child = HopChannelParent(size), HopChannelChild(size)
        server: threading.Thread | None = None
        app = ProcessHandle(os.getpid(), ProcessHandle.ACCESS_SYNCHRONIZE)
        try:
            assert handler.m_warm_up().m_is_ok()
            assert child.m_attach(str(parent.m_create().m_get_data())).m_is_ok()
            child.m_set_status(HopChannelStatus.READY, 0)
            server = threading.Thread(target=child.m_serve, args=(handler, app))
            server.start()
            noise = np.random.default_rng(1).standard_normal(30 * size).astype(np.float32)
            out = np.zeros_like(noise)
            for index in range(30):
                if index == 10:
                    model.m_gate.clear()
                if index == 14:
                    model.m_gate.set()
                part = slice(index * size, (index + 1) * size)
                is_stalled = 10 <= index < 14
                limit_ms = 30.0 if is_stalled else 5000.0  # a block that must arrive may be slow
                assert parent.m_exchange(noise[part], out[part], limit_ms) is not is_stalled
            delay = handler.m_get_delay_samples()
            settled = 18 * size
            assert np.array_equal(out[settled:], noise[settled - delay : -delay])
        except Exception:
            raise
        finally:
            model.m_gate.set()
            parent.m_request_stop()
            if server is not None:
                server.join(5.0)
            app.m_close()
            child.m_close()
            parent.m_close()

    def test_mac_engine_keeps_its_delay_after_a_stall(self) -> None:
        """Blocks dropped while the model is busy do not shift the voice after them."""
        model = FakeMlxModel()
        handler = MlxHopHandler(StubMlxRuntimeLocator(), lambda _: model.m_as_module())
        engine = MlxInworldEngine(handler, 1000.0)
        try:
            assert engine.m_start().m_is_ok()
            noise = (
                np.random.default_rng(7).standard_normal(60 * DenoiseHarness.HOP).astype(np.float32)
                * 0.1
            )
            out = np.zeros_like(noise)
            for index in range(60):
                if index == 11:
                    model.m_gate.clear()
                if index == 16:
                    model.m_gate.set()
                    blocked = vars(engine)["_MlxInworldEngine__m_pending"]
                    assert blocked.result(timeout=10.0) is not None  # it has ended
                part = slice(index * DenoiseHarness.HOP, (index + 1) * DenoiseHarness.HOP)
                engine.m_process_hop(noise[part], out[part])
            delay = engine.m_get_core_latency_samples()
            settled = 30 * DenoiseHarness.HOP
            assert np.array_equal(out[settled:], noise[settled - delay : -delay])
        except Exception:
            raise
        finally:
            model.m_gate.set()
            engine.m_close()

    def test_worker_that_was_too_busy_to_stop_goes_on(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Audio restarts while the engine still works on something: the thread must survive."""
        monkeypatch.setattr(DenoiseConstants, "WORKER_JOIN_S", 0.05)
        engine = FakeDenoiseEngine()
        node = DenoiseHarness.s_Make(FakeDenoiseEngineFactory(engine))
        try:
            assert node.m_start_async_worker().m_is_ok()
            tone = DenoiseHarness.s_Tone(0.01)
            engine.m_open.clear()
            node.m_process(tone.copy())
            node.m_process(tone.copy())
            assert engine.m_entered.wait(5.0)
            assert node.m_stop_async_worker().m_is_err()
            assert node.m_set_sample_rate(44100).m_is_err()  # refused, not half done
            assert node.m_get_sample_rate() == DenoiseHarness.RATE
            assert node.m_start_async_worker().m_is_ok()
            engine.m_open.set()
            deadline = time.perf_counter() + 5.0
            before = engine.m_hops
            while engine.m_hops < before + 5 and time.perf_counter() < deadline:
                node.m_process(tone.copy())
                time.sleep(0.01)
            assert engine.m_hops >= before + 5
        except Exception:
            raise
        finally:
            engine.m_open.set()
            node.m_stop_async_worker()

    def test_rate_refused_by_a_busy_worker_is_used_from_the_next_start_on(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """44.1 kHz sound must never go through the model as if it were 48 kHz."""
        rate = 44100
        engine = FakeDenoiseEngine(gain=0.25)
        node = DenoiseHarness.s_Make(FakeDenoiseEngineFactory(engine))
        fresh = DenoiseHarness.s_Make(FakeDenoiseEngineFactory(FakeDenoiseEngine()), rate=rate)
        try:
            monkeypatch.setattr(DenoiseConstants, "WORKER_JOIN_S", 0.05)
            assert node.m_start_async_worker().m_is_ok()
            tone = DenoiseHarness.s_Tone(0.01, rate=rate)
            engine.m_open.clear()
            node.m_process(DenoiseHarness.s_Tone(0.01))
            node.m_process(DenoiseHarness.s_Tone(0.01))
            assert engine.m_entered.wait(5.0)
            assert node.m_stop_async_worker().m_is_err()
            assert node.m_set_sample_rate(rate).m_is_err()
            assert node.m_start_async_worker().m_is_ok()
            assert node.m_get_sample_rate() == rate
            assert np.array_equal(node.m_process(tone.copy()), tone)  # nothing is cleaned yet
            assert node.m_get_latency_samples() == 0
            engine.m_open.set()
            deadline = time.perf_counter() + 5.0
            while node.m_get_latency_samples() == 0 and time.perf_counter() < deadline:
                time.sleep(0.01)
            before = engine.m_hops
            while engine.m_hops < before + 5 and time.perf_counter() < deadline:
                node.m_process(tone.copy())
                time.sleep(0.01)
            assert engine.m_hops >= before + 5 and engine.m_starts == 1
            fresh.m_process(tone.copy())
            assert node.m_get_latency_samples() == fresh.m_get_latency_samples()
        except Exception:
            raise
        finally:
            engine.m_open.set()
            node.m_stop_async_worker()

    def test_new_stream_keeps_the_blocks_that_arrive_while_the_engine_resets(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Switched on again in the middle of a word: nothing of the voice may be missing."""
        hop = DenoiseHarness.HOP
        engine = FakeDenoiseEngine()
        worker = DenoiseInferenceWorker()
        is_released = threading.Event()
        reset_engine = engine.m_reset

        def reset_slowly() -> bool:
            """Keep the worker thread busy, as Inworld does with its silent blocks."""
            is_released.wait(5.0)
            return reset_engine()

        try:
            assert engine.m_start().m_is_ok()
            assert worker.m_configure(DenoiseHarness.RATE, engine).m_is_ok()
            lag = worker.m_get_lag(hop, 0.0)
            noise = np.random.default_rng(3).standard_normal(40 * hop).astype(np.float32)
            out = np.zeros_like(noise)
            old = np.ones(hop, np.float32)
            assert worker.m_start().m_is_ok()
            for _ in range(5):
                worker.m_push(old, hop)
            self.c_WaitForHops(engine, 5)
            monkeypatch.setattr(engine, "m_reset", reset_slowly)
            worker.m_restart_stream()
            for index in range(40):
                part = slice(index * hop, (index + 1) * hop)
                if index == 4:
                    is_released.set()
                assert worker.m_push(noise[part], hop) == hop
                if index >= 4:
                    self.c_WaitForHops(engine, 5 + index + 1)
                worker.m_pull(out[part], hop, lag)
            delay = lag + engine.m_get_core_latency_samples()
            assert np.array_equal(out[delay:], noise[:-delay])
        except Exception:
            raise
        finally:
            is_released.set()
            worker.m_stop()

    def test_the_voice_is_back_at_its_place_after_a_full_input_buffer(self) -> None:
        """The engine stands still for longer than the buffer holds: the old sound is dropped.

        Then the clean voice comes with the delay the node reports, and the model has not
        forgotten what it knew.
        """
        hop, gain = DenoiseHarness.HOP, 0.25
        engine = FakeDenoiseEngine(gain=gain)
        node = DenoiseHarness.s_Make(FakeDenoiseEngineFactory(engine))
        try:
            assert node.m_start_async_worker().m_is_ok()
            frozen_from, frozen_to = 50, 50 + 2 * DenoiseConstants.RING_CAPACITY // hop
            blocks = frozen_to + 100
            noise = 0.1 * np.random.default_rng(3).standard_normal(blocks * hop)
            sound = noise.astype(np.float32)
            out = np.zeros_like(sound)
            resets = 0
            for index in range(blocks):
                part = slice(index * hop, (index + 1) * hop)
                if index == frozen_from:
                    resets = engine.m_resets
                    engine.m_open.clear()
                if index == frozen_to:
                    engine.m_open.set()
                    self.c_WaitUntilIdle(engine)
                hops = engine.m_hops
                out[part] = node.m_process(sound[part].copy())
                if not frozen_from <= index < frozen_to:
                    self.c_WaitForHops(engine, hops + 1)
            delay = node.m_get_latency_samples()
            for last in (frozen_from, blocks):  # a word before the standstill and one after it
                heard = slice((last - 20) * hop, last * hop)
                wanted = gain * sound[heard.start - delay : heard.stop - delay]
                np.testing.assert_allclose(out[heard], wanted, atol=1e-3)
            assert engine.m_resets == resets
            levels = np.sqrt(np.mean(np.square(out.reshape(blocks, hop)[frozen_from:]), axis=1))
            assert np.min(levels) > 0.5 * gain * np.sqrt(np.mean(np.square(sound))), "a gap"
        except Exception:
            raise
        finally:
            engine.m_open.set()
            node.m_stop_async_worker()

    def test_restarted_engine_gets_its_priority_back(self) -> None:
        """A new child process starts with the normal priority."""
        try:
            engine = FakeDenoiseEngine()
            factory = FakeDenoiseEngineFactory(engine, place=FakeDenoiseEngineFactory.GAME_CARD)
            worker = DenoiseInferenceWorker()
            api = FakeGpuPriorityApi()
            loader = DenoiseEngineLoader(
                factory, factory, worker, DenoiseSpeedCheck(is_paced=False)
            )
            boost = DenoisePriorityController(
                worker, GpuSchedulingPriority(api.m_set, api.m_get), loader.m_get_choice
            )
            assert loader.m_load("inworld", "auto", DenoiseHarness.RATE).m_is_ok()
            assert boost.m_apply("on") and len(api.m_requested) == 1
            engine.m_alive = False
            for _ in range(2):
                worker.m_step_sync(DenoiseHarness.s_Tone(0.01), DenoiseHarness.HOP)
            assert engine.m_starts == 2
            assert api.m_requested == [GpuSchedulingLevel.HIGH] * 2
        except Exception:
            raise
        finally:
            pass

    def test_another_device_gives_the_priority_back(self) -> None:
        """QUALITY-R5-51: an engine inside the app leaves the app at the normal priority."""
        try:
            factory = FakeDenoiseEngineFactory(
                FakeDenoiseEngine(), place=FakeDenoiseEngineFactory.GAME_CARD
            )
            worker = DenoiseInferenceWorker()
            api = FakeGpuPriorityApi()
            loader = DenoiseEngineLoader(
                factory, factory, worker, DenoiseSpeedCheck(is_paced=False)
            )
            boost = DenoisePriorityController(
                worker, GpuSchedulingPriority(api.m_set, api.m_get), loader.m_get_choice
            )
            assert loader.m_load("dpdfnet8", "auto", DenoiseHarness.RATE).m_is_ok()
            assert boost.m_apply("on") and boost.m_is_on()
            assert api.m_levels == {GpuSchedulingPriority.THIS_PROCESS: GpuSchedulingLevel.HIGH}
            assert loader.m_load("dpdfnet8", "cpu", DenoiseHarness.RATE).m_is_ok()
            assert not boost.m_apply("on")
            assert api.m_levels == {GpuSchedulingPriority.THIS_PROCESS: GpuSchedulingLevel.NORMAL}
            assert not boost.m_is_on() and boost.m_get_message() == ""
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("child", [ServiceResult.s_Ok(4711, ""), ServiceResult.s_Err("away")])
    def test_an_engine_with_its_own_process_gives_the_priority_of_the_app_back(
        self, monkeypatch: pytest.MonkeyPatch, child: ServiceResult[int]
    ) -> None:
        """NEW-84: on the same card only the new engine's process stays first."""
        try:
            engine = FakeDenoiseEngine()
            factory = FakeDenoiseEngineFactory(engine, place=FakeDenoiseEngineFactory.GAME_CARD)
            worker = DenoiseInferenceWorker()
            api = FakeGpuPriorityApi()
            loader = DenoiseEngineLoader(
                factory, factory, worker, DenoiseSpeedCheck(is_paced=False)
            )
            boost = DenoisePriorityController(
                worker, GpuSchedulingPriority(api.m_set, api.m_get), loader.m_get_choice
            )
            assert loader.m_load("dpdfnet8", "auto", DenoiseHarness.RATE).m_is_ok()
            assert boost.m_apply("on")
            monkeypatch.setattr(engine, "m_get_process_handle", lambda: child)
            assert loader.m_load("inworld", "auto", DenoiseHarness.RATE).m_is_ok()
            assert boost.m_apply("on") == child.m_is_ok()
            app = api.m_levels.pop(GpuSchedulingPriority.THIS_PROCESS)
            assert app == GpuSchedulingLevel.NORMAL
            wanted = {4711: GpuSchedulingLevel.HIGH} if child.m_is_ok() else {}
            assert api.m_levels == wanted
        except Exception:
            raise
        finally:
            pass

    def test_the_app_never_gets_the_priority_of_a_missing_process(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """While Inworld's process is away the switch reports an error and changes nothing."""
        try:
            engine = FakeDenoiseEngine()
            away = InworldEngine(InworldChildProcess())
            monkeypatch.setattr(engine, "m_get_process_handle", away.m_get_process_handle)
            factory = FakeDenoiseEngineFactory(engine, place=FakeDenoiseEngineFactory.GAME_CARD)
            worker = DenoiseInferenceWorker()
            api = FakeGpuPriorityApi()
            loader = DenoiseEngineLoader(
                factory, factory, worker, DenoiseSpeedCheck(is_paced=False)
            )
            boost = DenoisePriorityController(
                worker, GpuSchedulingPriority(api.m_set, api.m_get), loader.m_get_choice
            )
            assert loader.m_load("inworld", "auto", DenoiseHarness.RATE).m_is_ok()
            assert not boost.m_apply("on") and not boost.m_is_on()
            assert boost.m_get_message() == InferenceConstants.MSG_PRIORITY_REFUSED
            assert api.m_requested == []
        except Exception:
            raise
        finally:
            pass
