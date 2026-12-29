"""Async worker lifecycle: engine start/stop, thread hygiene, shadow-pool stop (plan G4)."""

import threading
import time
from typing import Any

import numpy as np
import pytest

from src.app import DefaultPipelineCatalog
from src.dsp_graph import AudioPipelineService, AuditionShadowPool
from src.dsp_nodes.denoise import DenoiseConstants
from src.dsp_nodes.speech_gate import SpeechGateConstants, SpeechGateNode, VadExecutionMode
from src.dsp_nodes.speech_gate.vad_inference_worker import VadInferenceWorker
from tests.support.blocking_vad_runner import BlockingVadRunner
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_harness import SpeechGateHarness as H
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K

BASE: dict[str, object] = {
    K.KEY_PRESET: K.PRESET_CUSTOM,
    K.KEY_ONSET: 0.0,
    K.KEY_HANGOVER: 0.0,
    K.KEY_MIN_HOLD: 0.0,
    K.KEY_SMOOTH: 0.0,
    K.KEY_LOOKAHEAD: 40,
}


class TestSpeechGateLifecycle:
    """Worker threads exist only between engine start and stop."""

    @staticmethod
    def c_Pipeline() -> tuple[Any, Any]:
        """Full default graph (all catalog nodes instantiated) wrapped in a pipeline service."""
        try:
            graph = DefaultPipelineCatalog.s_BuildGraph()
            node = graph.m_get_node("speech_gate").m_get_data()
            assert node is not None
            pipe = AudioPipelineService(graph_service=graph)
            return pipe, node
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Workers() -> set[threading.Thread]:
        """The live worker threads of the app, found by name; other threads do not count."""
        try:
            names = (
                SpeechGateConstants.WORKER_THREAD_NAME,
                DenoiseConstants.WORKER_THREAD_NAME,
                DenoiseConstants.LOADER_THREAD_NAME,
            )
            return {thread for thread in threading.enumerate() if thread.name in names}
        except Exception:
            raise
        finally:
            pass

    def test_pipeline_starts_and_stops_workers_without_thread_leak(self) -> None:
        """m_start_async_workers starts every IAsyncWorkerNode; m_stop_async_workers joins them."""
        try:
            pipe, node = self.c_Pipeline()
            baseline = self.c_Workers()
            assert pipe.m_start_async_workers() >= 1
            assert node.m_is_async_worker_running() is True
            started = self.c_Workers() - baseline
            assert SpeechGateConstants.WORKER_THREAD_NAME in {thread.name for thread in started}
            assert pipe.m_stop_async_workers() >= 1
            for thread in started:
                thread.join(10.0)
            assert node.m_is_async_worker_running() is False
            assert self.c_Workers() - baseline == set()
        except Exception:
            raise
        finally:
            pass

    def test_async_worker_opens_gate_when_fed_in_real_time(self) -> None:
        """ASYNC_WORKER mode: with speech probabilities scripted high the gate opens within 3 s."""
        try:
            node = SpeechGateNode(
                sample_rate=K.RATE,
                runner=ScriptedVadRunner(H.s_Flat(5000, 0.95), K.HOP_20MS),
                execution_mode=VadExecutionMode.ASYNC_WORKER,
            )
            node.m_apply_parameter_batch(BASE)
            assert node.m_start_async_worker().m_is_ok()
            try:
                sig = H.s_Tone(0.05)
                deadline, gain = time.time() + 3.0, 0.0
                while time.time() < deadline and gain < 0.99:
                    for i in range(0, sig.shape[0], K.BLOCK):
                        node.m_process(np.ascontiguousarray(sig[i : i + K.BLOCK]))
                        time.sleep(K.BLOCK / K.RATE)
                    gain = float(H.s_Metric(node, K.TEL_GAIN))
                assert gain >= 0.99
            finally:
                assert node.m_stop_async_worker().m_is_ok()
            assert node.m_is_async_worker_running() is False
        except Exception:
            raise
        finally:
            pass

    def test_ring_holds_two_blocks_of_a_slow_microphone(self) -> None:
        """An 8 kHz microphone with buffer 8192 gives 49152 samples at 48 kHz: none are lost."""
        try:
            worker = VadInferenceWorker()
            assert worker.m_configure(K.RATE, ScriptedVadRunner(np.zeros(1))).m_is_ok()
            block = np.zeros(6 * 8192, dtype=np.float32)
            for _ in range(2):
                assert worker.m_push(block, block.shape[0]) == block.shape[0]
            assert worker.m_get_dropped_samples() == 0
        except Exception:
            raise
        finally:
            pass

    def test_shadow_pool_clear_stops_clone_workers(self) -> None:
        """AuditionShadowPool.m_clear / m_reset_all never leave a running clone worker behind."""
        try:
            pipe, node = self.c_Pipeline()
            pool = AuditionShadowPool()
            clone: Any = pool.m_resolve_shadow_node(node)
            assert clone.m_start_async_worker().m_is_ok()
            assert clone.m_is_async_worker_running() is True
            assert pool.m_clear()
            assert clone.m_is_async_worker_running() is False
        except Exception:
            raise
        finally:
            pass

    def test_worker_that_was_too_busy_to_stop_goes_on(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """KD-065: after a stop that timed out, the next start must keep speech detection alive."""
        monkeypatch.setattr(SpeechGateConstants, "WORKER_JOIN_TIMEOUT_S", 0.05)
        runner = BlockingVadRunner()
        worker = VadInferenceWorker()
        block = np.zeros(4800, np.float32)
        try:
            assert worker.m_configure(K.RATE, runner).m_is_ok() and worker.m_start().m_is_ok()
            worker.m_push(block, block.size)
            assert runner.m_entered.wait(5.0)
            assert worker.m_stop().m_is_err()
            assert worker.m_start().m_is_ok()
            runner.m_open.set()
            deadline = time.perf_counter() + 5.0
            before = runner.m_hops
            while runner.m_hops < before + 20 and time.perf_counter() < deadline:
                worker.m_push(block, block.size)
                time.sleep(0.01)
            assert runner.m_hops >= before + 20
        except Exception:
            raise
        finally:
            runner.m_open.set()
            assert worker.m_stop().m_is_ok()
