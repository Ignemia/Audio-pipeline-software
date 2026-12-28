"""The engine, speaker loopback and speech detector threads join the audio priority class."""

import threading

import pytest

from src.audio import (
    AudioEngineConstants,
    AudioEngineService,
    BrowserAudioStreamService,
    LoopbackReferenceService,
)
from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.dsp_graph import AudioGraphService, AudioPipelineService
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants
from src.dsp_nodes.speech_gate.vad_inference_worker import VadInferenceWorker
from src.visualizer import TelemetryCollectorService
from src.win32 import AudioThreadPriority
from tests.support.api_mock_loopback_factory import ApiMockLoopbackFactory
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory


class TestWorkerThreadPriority:
    """The Windows calls are replaced, so the result is the same on every system."""

    HANDLE: int = 7

    @staticmethod
    def c_RecordCalls(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str]]:
        """Replace the Windows calls and record (call, thread name) pairs."""
        calls: list[tuple[str, str]] = []
        try:

            def Fake_Set(_task: str) -> int:
                """Note the thread that asked for the priority."""
                try:
                    calls.append(("raise", threading.current_thread().name))
                    return TestWorkerThreadPriority.HANDLE
                except Exception:
                    raise
                finally:
                    pass

            def Fake_Revert(_handle: int) -> bool:
                """Note the thread that gave the priority back."""
                try:
                    calls.append(("restore", threading.current_thread().name))
                    return True
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(AudioThreadPriority, "s_WindowsSet", staticmethod(Fake_Set))
            monkeypatch.setattr(AudioThreadPriority, "s_WindowsRevert", staticmethod(Fake_Revert))
            return calls
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Expected(thread_name: str) -> list[tuple[str, str]]:
        """Return one raise and one restore, both made by the named thread."""
        try:
            return [("raise", thread_name), ("restore", thread_name)]
        except Exception:
            raise
        finally:
            pass

    def test_engine_worker_raises_and_restores(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """The DSP worker holds the priority from its start to its end."""
        calls = self.c_RecordCalls(monkeypatch)
        engine = AudioEngineService(
            pipeline=AudioPipelineService(graph_service=AudioGraphService()),
            telemetry=TelemetryCollectorService(),
            browser_stream=BrowserAudioStreamService(),
            stream_factory=MockAudioStreamFactory(),
            loopback_service=LoopbackReferenceService(factory=ApiMockLoopbackFactory()),
        )
        try:
            assert engine.m_start().m_is_ok()
        except Exception:
            raise
        finally:
            assert engine.m_stop().m_is_ok()
        assert calls == self.c_Expected(AudioEngineConstants.WORKER_THREAD_NAME)

    def test_loopback_capture_raises_and_restores(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """The speaker loopback capture thread does the same."""
        calls = self.c_RecordCalls(monkeypatch)
        loopback = LoopbackReferenceService(factory=ApiMockLoopbackFactory())
        try:
            assert loopback.m_set_target_device("default", True).m_is_ok()
        except Exception:
            raise
        finally:
            assert loopback.m_stop()
        assert calls == self.c_Expected(WasapiLoopbackConstants.THREAD_NAME)

    def test_speech_detector_worker_raises_and_restores(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The speech detector's own thread does the same."""
        calls = self.c_RecordCalls(monkeypatch)
        worker = VadInferenceWorker()
        try:
            assert worker.m_start().m_is_ok()
        except Exception:
            raise
        finally:
            assert worker.m_stop().m_is_ok()
        assert calls == self.c_Expected(SpeechGateConstants.WORKER_THREAD_NAME)
