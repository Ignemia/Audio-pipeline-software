"""The audition endpoint, the command executor and an audio thread around a small graph."""

import threading
import time

import numpy as np
import pytest

from src.api import ApiResponseKeys, AuditionController, SpeakerCaptureSwitch
from src.audio import WorkerCommandExecutor
from src.config import RuntimeEnvironmentPolicy
from src.dsp_core import AudioNode, NodeIds, NodeImplementationStatus, ServiceResult
from src.dsp_graph import AudioGraphService, AudioPipelineService, GraphEdge
from src.dsp_nodes.passthrough import PassthroughAudioNode
from src.dsp_nodes.speech_gate import SpeechGateNode
from src.dsp_nodes.speech_gate.vad_runner_factory import VadRunnerFactory
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.thread_spy import ThreadSpy


class SoloSwitchRig:
    """input -> speech gate -> output; the spies tell which thread did the expensive work."""

    AUDIO_THREAD: str = "rig-audio"
    WAIT_S: float = 20.0
    RATE: int = 48000
    BLOCK: int = 256

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Build the graph, install the spies and let the audio thread play."""
        try:
            self.m_loads: list[str] = []
            self.m_loading: threading.Event = threading.Event()
            self.m_may_load: threading.Event = threading.Event()
            self.m_may_load.set()
            self.m_heard: list[tuple[str, ...]] = []  # soloed node ids of every block
            self.__m_stop: threading.Event = threading.Event()
            monkeypatch.setattr(
                VadRunnerFactory, "s_CreateWithFallback", staticmethod(self.m_load_detector)
            )
            monkeypatch.setattr(
                VadRunnerFactory,
                "s_Create",
                staticmethod(lambda *_args: ServiceResult.s_Ok(self.m_load_detector())),
            )
            self.m_gate: SpeechGateNode = SpeechGateNode(sample_rate=self.RATE)
            graph = AudioGraphService()
            ready = NodeImplementationStatus.IMPLEMENTED  # a stub is locked, the real ends are not
            chain = (
                PassthroughAudioNode(NodeIds.INPUT, "In", implementation_status=ready),
                self.m_gate,
                PassthroughAudioNode(NodeIds.OUTPUT, "Out", implementation_status=ready),
            )
            for node in chain:
                assert graph.m_register_node(node).m_is_ok()
            ids = [node.m_get_node_id() for node in chain]
            edges = [GraphEdge(ids[0], ids[1]), GraphEdge(ids[1], ids[2])]
            assert graph.m_replace_edges(edges).m_is_ok()
            self.m_pipe: AudioPipelineService = AudioPipelineService(graph, self.RATE, self.BLOCK)
            self.m_executor: WorkerCommandExecutor = WorkerCommandExecutor(self.WAIT_S)
            self.__m_controller: AuditionController = AuditionController(
                graph,
                self.m_pipe,
                RuntimeEnvironmentPolicy(),
                self.m_executor,
                SpeakerCaptureSwitch(None, self.m_pipe),
            )
            self.m_pipe.m_start_async_workers()
            self.__m_audio: threading.Thread = threading.Thread(
                target=self.__m_play, name=self.AUDIO_THREAD, daemon=True
            )
            self.m_executor.m_attach_worker(self.__m_audio)
            self.__m_audio.start()
            self.m_builds: ThreadSpy = ThreadSpy()
            self.m_builds.m_install(monkeypatch, AudioNode, "__init__")
            self.m_thread_starts: ThreadSpy = ThreadSpy()
            self.m_thread_starts.m_install(monkeypatch, threading.Thread, "start")
        except Exception:
            raise
        finally:
            pass

    def m_load_detector(self, *_args: object) -> ScriptedVadRunner:
        """Note who loads, and take as long as the test wants."""
        try:
            self.m_loads.append(threading.current_thread().name)
            self.m_loading.set()
            self.m_may_load.wait(self.WAIT_S)
            return ScriptedVadRunner(np.full(1, 0.9))
        except Exception:
            raise
        finally:
            pass

    def __m_play(self) -> int:
        """Audio thread: what the engine does, with a constant instead of a microphone."""
        try:
            block = np.full(self.BLOCK, 0.1, dtype=np.float32)
            while not self.__m_stop.is_set():
                self.m_executor.m_drain()
                nodes = self.m_pipe.m_process_block(block).m_get_audition_nodes()
                self.m_heard.append(tuple(node.m_get_node_id() for node in nodes))
                time.sleep(0.001)
            return len(self.m_heard)
        except Exception:
            raise
        finally:
            pass

    def m_click(self, *node_ids: str) -> bool:
        """Select these nodes as the browser does; True when the request succeeded."""
        try:
            payload: dict[str, object] = {ApiResponseKeys.SELECTED_NODE_IDS: list(node_ids)}
            return self.__m_controller.m_set_audition({}, payload).m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def m_click_later(self, *node_ids: str) -> threading.Thread:
        """Send the same request from another thread, as a second click does."""
        try:
            thread = threading.Thread(target=self.m_click, args=node_ids, daemon=True)
            thread.start()
            return thread
        except Exception:
            raise
        finally:
            pass

    def m_hear(self, count: int) -> list[tuple[str, ...]]:
        """Wait for that many further blocks and return what each of them soloed."""
        try:
            first = len(self.m_heard)
            deadline = time.monotonic() + self.WAIT_S
            while len(self.m_heard) < first + count and time.monotonic() < deadline:
                time.sleep(0.001)
            return self.m_heard[first : first + count]
        except Exception:
            raise
        finally:
            pass

    def m_audio_thread_worked(self) -> list[str]:
        """Return what the audio thread built, loaded or started since the spies were set."""
        try:
            work = {
                "node": self.m_builds.m_thread_names,
                "detector": self.m_loads,
                "thread": self.m_thread_starts.m_thread_names,
            }
            return [what for what, names in work.items() if self.AUDIO_THREAD in names]
        except Exception:
            raise
        finally:
            pass

    def m_close(self) -> bool:
        """End the audio thread and the workers."""
        try:
            self.m_may_load.set()
            self.__m_stop.set()
            self.__m_audio.join(self.WAIT_S)
            self.m_executor.m_detach_worker(self.__m_audio)
            self.m_pipe.m_stop_async_workers()
            return not self.__m_audio.is_alive()
        except Exception:
            raise
        finally:
            pass
