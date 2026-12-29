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
from src.diagnostics import RuntimeLog
from src.dsp_core import DspLog, ServiceResult
from src.dsp_graph import AudioGraphService, AudioPipelineService
from src.dsp_nodes.denoise import DenoiseConstants, DenoiseInferenceWorker
from src.dsp_nodes.denoise.denoise_speed_budget import DenoiseSpeedBudget
from src.dsp_nodes.denoise.denoise_speed_check import DenoiseSpeedCheck
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants
from src.dsp_nodes.speech_gate.vad_inference_worker import VadInferenceWorker
from src.visualizer import TelemetryCollectorService
from src.win32 import AudioThreadPriority
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory
from tests.support.mock_loopback_factory import MockLoopbackFactory
from tests.support.recording_dsp_log_sink import RecordingDspLogSink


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
            loopback_service=LoopbackReferenceService(factory=MockLoopbackFactory()),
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
        loopback = LoopbackReferenceService(factory=MockLoopbackFactory())
        try:
            assert loopback.m_start_capture("default").m_is_ok()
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

    @staticmethod
    def c_RefusePriority(monkeypatch: pytest.MonkeyPatch) -> bool:
        """Let every thread hear that Windows refuses, on every system."""
        try:
            refusal = ServiceResult.s_Err(AudioThreadPriority.MSG_REFUSED, data=False)
            monkeypatch.setattr(AudioThreadPriority, "m_raise", lambda _self: refusal)
            return True
        except Exception:
            raise
        finally:
            pass

    def test_a_refused_host_thread_is_logged_once(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """The DSP worker and the speaker capture each leave one line and work on."""
        lines: list[tuple[str, str]] = []
        loopback = LoopbackReferenceService(factory=MockLoopbackFactory())
        engine = AudioEngineService(
            pipeline=AudioPipelineService(graph_service=AudioGraphService()),
            telemetry=TelemetryCollectorService(),
            browser_stream=BrowserAudioStreamService(),
            stream_factory=MockAudioStreamFactory(),
            loopback_service=LoopbackReferenceService(factory=MockLoopbackFactory()),
        )
        try:
            self.c_RefusePriority(monkeypatch)
            monkeypatch.setattr(
                RuntimeLog,
                "s_Warning",
                lambda message, *_args, **_fields: lines.append(
                    (message, threading.current_thread().name)
                ),
            )
            assert loopback.m_start_capture("default").m_is_ok()
            assert engine.m_start().m_is_ok()
            assert engine.m_stop().m_is_ok()
            assert loopback.m_stop()
            refused = [who for text, who in lines if text == AudioThreadPriority.MSG_REFUSED]
            assert sorted(refused) == sorted(
                [AudioEngineConstants.WORKER_THREAD_NAME, WasapiLoopbackConstants.THREAD_NAME]
            )
        except Exception:
            raise
        finally:
            engine.m_stop()
            loopback.m_stop()

    def test_a_refused_library_thread_is_logged_once(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The speech detector, the noise removal and its speed check each leave one line."""
        sink = RecordingDspLogSink()
        detector = VadInferenceWorker()
        denoiser = DenoiseInferenceWorker()
        try:
            self.c_RefusePriority(monkeypatch)
            DspLog.s_InstallSink(sink)
            assert detector.m_start().m_is_ok()
            assert denoiser.m_start().m_is_ok()
            DenoiseSpeedCheck(is_paced=False).m_measure(FakeDenoiseEngine(), DenoiseSpeedBudget())
            refused = [
                (entry[1], entry[4])
                for entry in sink.m_entries
                if entry[2] == AudioThreadPriority.MSG_REFUSED
            ]
            assert sorted(refused) == sorted(
                [
                    (SpeechGateConstants.LOG_COMPONENT, SpeechGateConstants.WORKER_THREAD_NAME),
                    (DenoiseConstants.LOG_COMPONENT, DenoiseConstants.WORKER_THREAD_NAME),
                    (DenoiseConstants.LOG_COMPONENT, threading.current_thread().name),
                ]
            )
        except Exception:
            raise
        finally:
            detector.m_stop()
            denoiser.m_stop()
            DspLog.s_InstallSink(None)

    def test_a_system_without_the_class_is_not_a_refusal(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Linux and macOS have no "Pro Audio" class, so nothing is logged there."""
        try:
            monkeypatch.setattr("sys.platform", "linux")
            result = AudioThreadPriority().m_raise()
            assert result.m_is_ok() and result.m_get_data() is False
        except Exception:
            raise
        finally:
            pass
