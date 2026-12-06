"""Async worker lifecycle: engine start/stop, thread hygiene, shadow-pool stop (plan G4)."""

import threading
import time
from typing import Any

import numpy as np

from src.app import DefaultPipelineCatalog
from src.dsp_graph import AudioPipelineService, AuditionShadowPool
from tests.support.m13_plan_loader import M13PlanLoader
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_harness import SpeechGateHarness as H
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K

BASE = {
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
            M13PlanLoader.s_Require(K.MODULE_NODES, "SpeechGateNode")
            graph = DefaultPipelineCatalog.s_BuildDefaultGraph()
            node = graph.m_get_node("speech_gate").m_get_data()
            assert node is not None
            pipe = AudioPipelineService(graph_service=graph)
            if not hasattr(pipe, "m_start_async_workers"):
                M13PlanLoader.s_Require("src.dsp_graph", "m_start_async_workers")
            return pipe, node
        except Exception:
            raise
        finally:
            pass

    def test_pipeline_starts_and_stops_workers_without_thread_leak(self) -> None:
        """m_start_async_workers starts every IAsyncWorkerNode; m_stop_async_workers joins them."""
        try:
            pipe, node = self.c_Pipeline()
            baseline = threading.active_count()
            assert pipe.m_start_async_workers() >= 1
            assert node.m_is_async_worker_running() is True
            assert threading.active_count() > baseline
            assert pipe.m_stop_async_workers() >= 1
            deadline = time.time() + 2.0
            while threading.active_count() > baseline and time.time() < deadline:
                time.sleep(0.01)
            assert node.m_is_async_worker_running() is False
            assert threading.active_count() == baseline
        except Exception:
            raise
        finally:
            pass

    def test_async_worker_opens_gate_when_fed_in_real_time(self) -> None:
        """ASYNC_WORKER mode: with speech probabilities scripted high the gate opens within 3 s."""
        try:
            node_cls = H.s_NodeClass()
            mode = M13PlanLoader.s_Require(K.MODULE_NODES, "VadExecutionMode")
            node = node_cls(
                sample_rate=K.RATE,
                runner=ScriptedVadRunner(H.s_Flat(5000, 0.95), K.HOP_20MS),
                execution_mode=mode.ASYNC_WORKER,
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
