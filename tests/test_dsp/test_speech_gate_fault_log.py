"""A broken speech detector leaves a trace in the log, on the lane of the thread it broke on."""

import time

import numpy as np
import pytest

from src.dsp_core import DspEventCode, DspLog, DspLogSeverity, ServiceResult, StatusCode
from src.dsp_nodes.speech_gate import SpeechGateConstants, VadRunnerFactory
from src.dsp_nodes.speech_gate.enums import VadBackendId
from src.dsp_nodes.speech_gate.vad_inference_worker import VadInferenceWorker
from tests.support.recording_dsp_log_sink import RecordingDspLogSink
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_harness import SpeechGateHarness
from tests.support.speech_gate_test_constants import SpeechGateTestConstants

BLOCK = 4800
WAIT_S = 10.0


class TestSpeechGateFaultLog:
    """The reason of a failure is logged once, not once per block."""

    @staticmethod
    def c_FailingWorker() -> VadInferenceWorker:
        """A configured worker whose detector raises at its first hop."""
        try:
            worker = VadInferenceWorker()
            runner = ScriptedVadRunner(SpeechGateHarness.s_Flat(10, 0.9), fail_at_hop=0)
            assert worker.m_configure(SpeechGateTestConstants.RATE, runner).m_is_ok()
            return worker
        except Exception:
            raise
        finally:
            pass

    def test_worker_thread_logs_a_broken_detector_once(self) -> None:
        """The thread may write to the log itself, so the entry is an ERROR with the exception."""
        sink = RecordingDspLogSink()
        worker = self.c_FailingWorker()
        try:
            DspLog.s_InstallSink(sink)
            assert worker.m_start().m_is_ok()
            block = np.zeros(BLOCK, dtype=np.float32)
            for _ in range(3):
                worker.m_push(block, BLOCK)
                deadline = time.monotonic() + WAIT_S
                while not worker.m_has_fault() and time.monotonic() < deadline:
                    time.sleep(0.001)
            assert worker.m_stop().m_is_ok()
            assert [entry[:3] for entry in sink.m_entries] == [
                (
                    DspLogSeverity.ERROR,
                    SpeechGateConstants.LOG_COMPONENT,
                    SpeechGateConstants.MSG_DETECTOR_FAILED,
                )
            ]
            assert "scripted runner fault" in str(sink.m_payloads[0][0])
        except Exception:
            raise
        finally:
            DspLog.s_InstallSink(None)
            worker.m_stop()

    def test_audio_thread_only_pushes_a_real_time_event(self) -> None:
        """Inline detection runs on the audio path: one ring event, no log call."""
        sink = RecordingDspLogSink()
        try:
            DspLog.s_InstallSink(sink)
            worker = self.c_FailingWorker()
            DspLog.s_GetEventRing().m_drain(100_000)
            block = np.zeros(BLOCK, dtype=np.float32)
            for _ in range(3):
                worker.m_step_sync(block, BLOCK)
            events = DspLog.s_GetEventRing().m_drain(100_000)
            assert worker.m_has_fault()
            assert [event.m_code for event in events] == [DspEventCode.NODE_EXCEPTION]
            assert "scripted runner fault" in str(events[0].m_payload)
            assert sink.m_entries == []
        except Exception:
            raise
        finally:
            DspLog.s_InstallSink(None)

    def test_replaced_detector_names_the_reason(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """The stand-in for a model that cannot load says why the chosen one does not run."""
        sink = RecordingDspLogSink()
        try:
            monkeypatch.setattr(
                VadRunnerFactory,
                "s_Create",
                staticmethod(lambda *_args: ServiceResult.s_Err("no such file", StatusCode.ERROR)),
            )
            DspLog.s_InstallSink(sink)
            runner = VadRunnerFactory.s_CreateWithFallback(VadBackendId.SILERO_ONNX, "x.onnx")
            assert runner.m_get_backend_id() == VadBackendId.HEURISTIC
            assert [entry[0] for entry in sink.m_entries] == [DspLogSeverity.WARNING]
            assert sink.m_payloads[0][1]["reason"] == "no such file"
        except Exception:
            raise
        finally:
            DspLog.s_InstallSink(None)
