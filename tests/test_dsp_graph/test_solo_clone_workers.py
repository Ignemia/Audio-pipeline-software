"""Solo clones of a node with a worker thread: the audio thread never does the worker's job."""

import threading
import time
from typing import Any

import numpy as np
import pytest

from src.dsp_core import DspLog, DspLogSeverity, NodeIds, ServiceResult, StatusCode
from src.dsp_graph import (
    AudioGraphService,
    AudioPipelineService,
    AuditionSelection,
    GraphConstants,
    GraphEdge,
)
from src.dsp_nodes.passthrough import PassthroughAudioNode
from src.dsp_nodes.speech_gate import SpeechGateNode
from src.dsp_nodes.speech_gate.vad_inference_worker import VadInferenceWorker
from src.dsp_nodes.speech_gate.vad_runner_factory import VadRunnerFactory
from tests.support.audition_switcher import AuditionSwitcher
from tests.support.recording_dsp_log_sink import RecordingDspLogSink
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.thread_spy import ThreadSpy

RATE = 48000
OTHER_RATE = 44100
BLOCK = 1024
WAIT_S = 10.0


class TestSoloCloneWorkers:
    """input -> speech gate -> output with scripted detectors; the test is the audio thread."""

    @staticmethod
    def c_Rig(monkeypatch: pytest.MonkeyPatch) -> tuple[AudioPipelineService, ThreadSpy]:
        """Return the pipeline and a spy on the thread of every detector run."""
        try:
            monkeypatch.setattr(
                VadRunnerFactory,
                "m_create_with_fallback",
                staticmethod(lambda *_args: ScriptedVadRunner(np.full(1, 0.9))),
            )
            spy = ThreadSpy()
            spy.m_install(monkeypatch, ScriptedVadRunner, "m_infer_into")
            graph = AudioGraphService()
            for node in (
                PassthroughAudioNode(NodeIds.INPUT, "In"),
                SpeechGateNode(sample_rate=RATE),
                PassthroughAudioNode(NodeIds.OUTPUT, "Out"),
            ):
                assert graph.m_register_node(node).m_is_ok()
            assert graph.m_replace_edges(
                [
                    GraphEdge(NodeIds.INPUT, NodeIds.SPEECH_GATE),
                    GraphEdge(NodeIds.SPEECH_GATE, NodeIds.OUTPUT),
                ]
            ).m_is_ok()
            return AudioPipelineService(graph_service=graph, sample_rate=RATE), spy
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Play(pipe: AudioPipelineService, spy: ThreadSpy) -> Any:
        """Play until detectors have run a few times; return the soloed gate."""
        try:
            block = np.full(BLOCK, 0.1, dtype=np.float32)
            deadline = time.monotonic() + WAIT_S
            nodes = pipe.m_process_block(block).m_audition_nodes
            while len(spy.m_thread_names) < 8 and time.monotonic() < deadline:
                nodes = pipe.m_process_block(block).m_audition_nodes
                time.sleep(0.005)
            assert len(spy.m_thread_names) >= 8
            assert nodes[-1].m_get_node_id() == NodeIds.SPEECH_GATE
            return nodes[-1]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("new_rate", [RATE, OTHER_RATE])
    def test_solo_keeps_its_worker_after_an_audio_restart(
        self, monkeypatch: pytest.MonkeyPatch, new_rate: int
    ) -> None:
        """Solo on, audio stops and starts (also at another rate), solo stays on."""
        pipe, detector_runs = self.c_Rig(monkeypatch)
        worker_builds = ThreadSpy()
        worker_builds.m_install(monkeypatch, VadInferenceWorker, "m_configure")
        try:
            assert pipe.m_start_async_workers() == 1
            solo = AuditionSelection.s_FromNodeIds([NodeIds.SPEECH_GATE])
            assert AuditionSwitcher.s_Switch(pipe, solo).m_is_ok()
            clone = self.c_Play(pipe, detector_runs)
            assert clone.m_is_async_worker_running()

            assert pipe.m_stop_async_workers() == 2
            assert not clone.m_is_async_worker_running()
            assert pipe.m_update_sample_rate(new_rate).m_is_ok()
            restarted = pipe.m_start_async_workers()
            detector_runs.m_thread_names.clear()
            worker_builds.m_thread_names.clear()

            assert self.c_Play(pipe, detector_runs) is clone
            assert threading.current_thread().name not in detector_runs.m_thread_names
            assert worker_builds.m_thread_names == []
            assert clone.m_is_async_worker_running() and restarted == 2
            assert clone.m_get_sample_rate() == new_rate
        except Exception:
            raise
        finally:
            pipe.m_stop_async_workers()

    def test_a_worker_that_does_not_start_or_stop_is_logged(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Both the gate in the chain and its clone say why the audio thread does their work."""
        pipe, _ = self.c_Rig(monkeypatch)
        refusal = ServiceResult.s_Err("still busy", StatusCode.ERROR, False)
        sink = RecordingDspLogSink()
        try:
            solo = AuditionSelection.s_FromNodeIds([NodeIds.SPEECH_GATE])
            assert AuditionSwitcher.s_Switch(pipe, solo).m_is_ok()
            assert pipe.m_start_async_workers() == 2
            DspLog.s_InstallSink(sink)
            with monkeypatch.context() as patch:
                patch.setattr(SpeechGateNode, "m_start_async_worker", lambda _node: refusal)
                patch.setattr(SpeechGateNode, "m_stop_async_worker", lambda _node: refusal)
                assert pipe.m_start_async_workers() == 0
                assert pipe.m_stop_async_workers() == 0
            severity = DspLogSeverity.WARNING
            assert [entry[:3] for entry in sink.m_entries] == [
                (severity, NodeIds.SPEECH_GATE, GraphConstants.MSG_WORKER_NOT_STARTED),
                (severity, NodeIds.SPEECH_GATE, GraphConstants.MSG_WORKER_NOT_STARTED),
                (severity, NodeIds.SPEECH_GATE, GraphConstants.MSG_WORKER_NOT_STOPPED),
                (severity, NodeIds.SPEECH_GATE, GraphConstants.MSG_WORKER_NOT_STOPPED),
            ]
            assert {str(fields["reason"]) for _, fields in sink.m_payloads} == {"still busy"}
        except Exception:
            raise
        finally:
            DspLog.s_InstallSink(None)
            pipe.m_stop_async_workers()

    def test_solo_chosen_while_audio_is_stopped_gets_a_worker(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The clone exists before audio runs, for example from the saved selection."""
        pipe, detector_runs = self.c_Rig(monkeypatch)
        try:
            solo = AuditionSelection.s_FromNodeIds([NodeIds.SPEECH_GATE])
            assert AuditionSwitcher.s_Switch(pipe, solo).m_is_ok()
            assert pipe.m_start_async_workers() == 2
            assert self.c_Play(pipe, detector_runs).m_is_async_worker_running()
            assert threading.current_thread().name not in detector_runs.m_thread_names
        except Exception:
            raise
        finally:
            pipe.m_stop_async_workers()
