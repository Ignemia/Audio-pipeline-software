"""DenoiseNode under trouble: late engines fade to the chosen policy, audio never waits."""

import inspect
import re
import time
import tracemalloc

import numpy as np
import pytest

from src.dsp_nodes.denoise import (
    DenoiseConstants,
    DenoiseEngineId,
    DenoiseFailPolicy,
    DenoiseHealth,
    DenoiseNode,
    DenoiseParamKeys,
)
from tests.support.denoise_harness import DenoiseHarness
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.fake_denoise_engine_factory import FakeDenoiseEngineFactory

BLOCK = 480
ALLOC_BUDGET_BYTES = 2048
BLOCKED_CALL_S = 1.0  # a call that waits for the frozen engine takes 30 s
LARGE_BLOCKS = (2048, 4096, 8192, 16384)
FORBIDDEN = (
    "np.zeros(",
    "np.empty(",
    "np.concatenate(",
    "np.append(",
    ".copy(",
    ".acquire(",
    ".wait(",
    ".join(",
    "time.sleep(",
    "open(",
    "print(",
)


class TestDenoiseNode:
    """Scripted engine, no model."""

    @pytest.mark.parametrize("policy", [DenoiseFailPolicy.DRY, DenoiseFailPolicy.MUTE])
    def test_late_engine_fades_to_policy(self, policy: DenoiseFailPolicy) -> None:
        """Clean voice, then raw microphone or silence, then clean voice, without a click."""
        try:
            engine = FakeDenoiseEngine(gain=0.25)
            node = DenoiseHarness.s_Make(
                FakeDenoiseEngineFactory(engine), {DenoiseParamKeys.FAIL_POLICY: policy.value}
            )
            signal = DenoiseHarness.s_Tone(3.0)
            out = np.zeros_like(signal)
            for index in range(0, signal.size, BLOCK):
                engine.m_late = 48000 <= index < 96000
                out[index : index + BLOCK] = node.m_process(signal[index : index + BLOCK].copy())
            delay = node.m_get_latency_samples()
            delayed = np.concatenate((np.zeros(delay, np.float32), signal))[: signal.size]
            trouble = 1.0 if policy == DenoiseFailPolicy.DRY else 0.0
            for start, stop, gain in (
                (24000, 48000, 0.25),
                (60000, 96000, trouble),
                (120000, 144000, 0.25),
            ):
                assert np.max(np.abs(out[start:stop] - gain * delayed[start:stop])) < 1e-3
            assert float(np.max(np.abs(np.diff(out[24000:])))) < 0.05
        except Exception:
            raise
        finally:
            pass

    def test_bypassed_status_says_off(self) -> None:
        """A bypassed node must not promise that noise removal is about to start."""
        try:
            parts = DenoiseHarness.s_Parts(FakeDenoiseEngineFactory(FakeDenoiseEngine()))
            node = DenoiseNode(**parts)
            assert node.m_publish_denoise_status().m_message == DenoiseConstants.MSG_WAITING
            assert node.m_set_enabled(False)
            assert node.m_publish_denoise_status().m_message == DenoiseConstants.MSG_OFF
        except Exception:
            raise
        finally:
            pass

    def test_no_allocation_no_wait(self) -> None:
        """A frozen engine never holds up the audio thread, and nothing piles up in memory."""
        engine = FakeDenoiseEngine()
        node = DenoiseHarness.s_Make(FakeDenoiseEngineFactory(engine))
        try:
            assert node.m_start_async_worker().m_is_ok()
            tone = DenoiseHarness.s_Tone(1.0)
            blocks = [tone[i : i + BLOCK].copy() for i in range(0, tone.size, BLOCK)]
            node.m_process(blocks[0])
            assert engine.m_entered.wait(timeout=5.0)
            engine.m_open.clear()
            slowest = 0.0
            for _ in range(3):
                for block in blocks:
                    began = time.perf_counter()
                    node.m_process(block)
                    slowest = max(slowest, time.perf_counter() - began)
            assert slowest < BLOCKED_CALL_S
            tracemalloc.start()
            try:
                for block in blocks:
                    node.m_process(block)
                before = tracemalloc.take_snapshot()
                for _ in range(3):
                    for block in blocks:
                        node.m_process(block)
                after = tracemalloc.take_snapshot()
            finally:
                tracemalloc.stop()
            grown = [
                stat.size_diff
                for stat in after.compare_to(before, "filename")
                if stat.size_diff > 0
                and re.search(r"src[\\/](dsp_nodes[\\/]denoise|dsp_math)", str(stat.traceback))
            ]
            assert sum(grown) < ALLOC_BUDGET_BYTES
            engine.m_open.set()
            assert node.m_stop_async_worker().m_is_ok() and not node.m_is_async_worker_running()
        except Exception:
            raise
        finally:
            engine.m_open.set()
            node.m_stop_async_worker()

    def test_first_large_block_grows_no_array(self) -> None:
        """A host block above every earlier one finds all audio-path arrays already sized."""
        try:
            node = DenoiseHarness.s_Make(FakeDenoiseEngineFactory(FakeDenoiseEngine()))
            node.m_process(np.full(BLOCK, 0.1, np.float32))
            blocks = [np.full(size, 0.1, np.float32) for size in LARGE_BLOCKS]
            tracemalloc.start()
            try:
                before = tracemalloc.take_snapshot()
                for block in blocks:
                    node.m_process(block)
                after = tracemalloc.take_snapshot()
            finally:
                tracemalloc.stop()
            grown = {
                str(stat.traceback): stat.size_diff
                for stat in after.compare_to(before, "filename")
                if stat.size_diff > ALLOC_BUDGET_BYTES
                and re.search(r"src[\\/](dsp_nodes[\\/]denoise|dsp_math)", str(stat.traceback))
            }
            assert grown == {}
        except Exception:
            raise
        finally:
            pass

    def test_preview_runs_the_same_model_on_the_processor(self) -> None:
        """A preview copy must not take the graphics card away from the live voice."""
        try:
            for running, expected in (
                (DenoiseEngineId.DPDFNET_8, DenoiseEngineId.DPDFNET_8),
                (DenoiseEngineId.INWORLD, DenoiseEngineId.DPDFNET_8),
            ):
                factory = FakeDenoiseEngineFactory(
                    FakeDenoiseEngine(), running, FakeDenoiseEngineFactory.GAME_CARD
                )
                node = DenoiseHarness.s_Make(factory)
                assert node.m_create_audition_clone().m_load_engine().m_is_ok()
                assert factory.m_created == [running, expected]
                assert factory.m_places == ["gpu-game", "cpu"]
        except Exception:
            raise
        finally:
            pass

    def test_preview_never_starts_a_second_inworld(self) -> None:
        """Without a DPDFNet model a preview passes the microphone instead."""
        try:
            factory = FakeDenoiseEngineFactory(FakeDenoiseEngine(), DenoiseEngineId.INWORLD)
            clone = DenoiseHarness.s_Make(factory).m_create_audition_clone()
            factory.m_engine = None
            assert clone.m_load_engine().m_is_err()
            assert factory.m_created == [DenoiseEngineId.INWORLD]
            assert factory.m_planned[-1] == "dpdfnet8@cpu"
        except Exception:
            raise
        finally:
            pass

    def test_process_core_source_has_no_forbidden_calls(self) -> None:
        """Static guard: no allocation helpers, waits, files or prints on the audio thread."""
        try:
            source = inspect.getsource(DenoiseNode.m_process_core)
            assert [call for call in FORBIDDEN if call in source] == []
        except Exception:
            raise
        finally:
            pass

    def test_worker_thread_delivers_the_clean_voice(self) -> None:
        """Paced like a sound card, the threaded path plays the engine's output."""
        node = DenoiseHarness.s_Make(FakeDenoiseEngineFactory(FakeDenoiseEngine(gain=0.25)), {})
        try:
            assert node.m_start_async_worker().m_is_ok()
            tone = DenoiseHarness.s_Tone(1.0)
            out = np.zeros_like(tone)
            began = time.perf_counter()
            for index in range(0, tone.size, BLOCK):
                time.sleep(max(began + index / DenoiseHarness.RATE - time.perf_counter(), 0.0))
                out[index : index + BLOCK] = node.m_process(tone[index : index + BLOCK].copy())
            half = tone.size // 2
            ratio = float(np.sqrt(np.mean(out[half:] ** 2) / np.mean(tone[half:] ** 2)))
            assert ratio == pytest.approx(0.25, abs=0.05)
            assert node.m_publish_denoise_status().m_health == DenoiseHealth.RUNNING.value
            assert node.m_stop_async_worker().m_is_ok()
        except Exception:
            raise
        finally:
            node.m_stop_async_worker()

    def test_bad_microphone_samples_stay_out_of_the_engine(self) -> None:
        """NaN blocks give finite output and the node recovers."""
        try:
            node = DenoiseHarness.s_Make(FakeDenoiseEngineFactory(FakeDenoiseEngine()))
            tone = DenoiseHarness.s_Tone(1.0)
            tone[4800:5280] = np.nan
            out = DenoiseHarness.s_Run(node, tone, BLOCK)
            assert np.all(np.isfinite(out)) and float(np.max(np.abs(out[24000:]))) > 0.4
        except Exception:
            raise
        finally:
            pass

    def test_engine_that_cannot_start_leaves_the_audio_alone(self) -> None:
        """An engine that loads but does not start is reported, and the input passes through."""
        try:
            engine = FakeDenoiseEngine()
            engine.m_can_start = False
            node = DenoiseNode(
                sample_rate=DenoiseHarness.RATE,
                **DenoiseHarness.s_Parts(FakeDenoiseEngineFactory(engine)),
            )
            loaded = node.m_load_engine()
            assert loaded.m_is_err()
            assert "scripted start failure" in loaded.m_get_message()
            assert engine.m_starts == 1 and engine.m_hops == 0
            tone = DenoiseHarness.s_Tone(0.5)
            np.testing.assert_array_equal(DenoiseHarness.s_Run(node, tone, BLOCK), tone)
        except Exception:
            raise
        finally:
            pass
