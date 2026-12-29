"""Async worker lifecycle: engine start/stop, thread hygiene, shadow-pool stop (plan G4)."""

import threading
import time
from typing import Any
from unittest.mock import Mock

import numpy as np
import pytest

from src.app import DefaultPipelineCatalog
from src.dsp_core import DspLog, ServiceResult
from src.dsp_graph import AudioPipelineService
from src.dsp_nodes.denoise import DenoiseConstants
from src.dsp_nodes.speech_gate import (
    SpeechGateConstants,
    SpeechGateNode,
    VadRunnerFactory,
)
from src.dsp_nodes.speech_gate.vad_inference_worker import VadInferenceWorker
from tests.support.blocking_vad_runner import BlockingVadRunner
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_harness import SpeechGateHarness as H
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K
from tests.support.thread_spy import ThreadSpy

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

    def test_async_worker_opens_gate_when_fed_in_real_time(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """On its own thread a gate that starts shut opens on what its worker has heard.

        With the policy FAIL_CLOSED nothing but a decision of the worker can open it.
        """
        try:
            node = SpeechGateNode(
                sample_rate=K.RATE, runner=ScriptedVadRunner(H.s_Flat(5000, 0.95), K.HOP_20MS)
            )
            closed = {**BASE, K.KEY_FAIL_POLICY: K.POLICY_CLOSED}
            assert node.m_apply_parameter_batch(closed).m_is_ok()
            H.s_UseWorkerWithoutThread(monkeypatch, node)
            sig = H.s_Tone(0.05)
            H.s_Run(node, np.tile(sig, 10))  # half a second without a worker
            assert H.s_Metric(node, K.TEL_GAIN) < 1e-3
            assert node.m_start_async_worker().m_is_ok()
            try:
                deadline, gain = time.monotonic() + 20.0, 0.0
                while time.monotonic() < deadline and gain < 0.99:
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

    @staticmethod
    def c_BusyNode(
        monkeypatch: pytest.MonkeyPatch, runners: list[BlockingVadRunner], is_pinned: bool
    ) -> SpeechGateNode:
        """A running node whose first detector hangs in a hop; builds take the next runner."""
        try:
            monkeypatch.setattr(SpeechGateConstants, "WORKER_JOIN_TIMEOUT_S", 0.05)
            waiting = iter(runners)
            monkeypatch.setattr(
                VadRunnerFactory,
                "m_create_with_fallback",
                staticmethod(lambda *_args: next(waiting)),
            )
            node = SpeechGateNode(sample_rate=K.RATE, runner=runners[0] if is_pinned else None)
            assert node.m_start_async_worker().m_is_ok()
            H.s_Run(node, H.s_Tone(0.1))
            assert runners[0].m_entered.wait(10.0)
            return node
        except Exception:
            raise
        finally:
            pass

    def test_a_new_rate_leaves_a_busy_detector_behind(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The hanging thread keeps its own objects; a second detector runs at the new rate."""
        busy, fresh = BlockingVadRunner(), BlockingVadRunner()
        node = self.c_BusyNode(monkeypatch, [busy, fresh], is_pinned=False)
        try:
            fresh.m_open.set()
            assert node.m_set_sample_rate(44100).m_is_ok()
            assert node.m_is_async_worker_running()
            busy.m_open.set()
            deadline = time.monotonic() + 10.0
            while fresh.m_hops < 5 and time.monotonic() < deadline:
                H.s_Run(node, H.s_Tone(0.05, rate=44100))
                time.sleep(0.005)
            assert fresh.m_hops >= 5
            assert busy.m_hops <= 3  # the 0.1 s it was given before the change, nothing later
        except Exception:
            raise
        finally:
            busy.m_open.set()
            assert node.m_stop_async_worker().m_is_ok()

    def test_a_new_rate_without_a_detector_thread_is_an_error(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A thread that does not start again fails the change; the log says why."""
        node = H.s_Make(ScriptedVadRunner(H.s_Flat(10, 0.95), K.HOP_20MS))
        try:
            logged = Mock(return_value=True)
            assert node.m_start_async_worker().m_is_ok()
            monkeypatch.setattr(DspLog, "s_Warning", logged)
            refused = ServiceResult.s_Err("no more threads", data=False)
            monkeypatch.setattr(VadInferenceWorker, "m_start", lambda _worker: refused)
            assert node.m_set_sample_rate(44100).m_is_err()
            assert logged.call_args is not None
            assert logged.call_args.kwargs["reason"] == "no more threads"
        except Exception:
            raise
        finally:
            assert node.m_stop_async_worker().m_is_ok()

    def test_a_busy_thread_keeps_its_detector_after_a_failed_stop(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Neither a reset nor a stop hands its objects to the audio thread."""
        runner = BlockingVadRunner()
        resets = ThreadSpy()
        node = self.c_BusyNode(monkeypatch, [runner], is_pinned=True)
        try:
            resets.m_install(monkeypatch, BlockingVadRunner, "m_reset")
            assert node.m_reset()  # only asked for: the thread does it after its hop
            assert resets.m_thread_names == []
            assert node.m_stop_async_worker().m_is_err()
            started = time.monotonic()
            H.s_Run(node, H.s_Tone(0.1))  # inline detection would wait for the hanging hop
            assert time.monotonic() - started < 15.0 and runner.m_hops == 0
            runner.m_open.set()
            assert node.m_start_async_worker().m_is_ok()
            deadline = time.monotonic() + 10.0
            while not resets.m_thread_names and time.monotonic() < deadline:
                time.sleep(0.005)
            assert resets.m_thread_names[0] == SpeechGateConstants.WORKER_THREAD_NAME
        except Exception:
            raise
        finally:
            runner.m_open.set()
            monkeypatch.setattr(SpeechGateConstants, "WORKER_JOIN_TIMEOUT_S", 10.0)
            assert node.m_stop_async_worker().m_is_ok()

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
