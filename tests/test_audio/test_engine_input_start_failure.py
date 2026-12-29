"""Engine start must fail when PortAudio refuses to start an opened microphone."""

from pathlib import Path

import pytest

from src.audio import (
    AudioEngineConfig,
    AudioEngineConstants,
    AudioEngineStatus,
    MicrophoneLink,
    WorkerCommandExecutor,
)
from src.diagnostics import RuntimeLog
from src.dsp_core import ServiceResult
from src.dsp_math import StreamingResampler
from tests.support.engine_stack import EngineStack
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory


class TestEngineInputStartFailure:
    """A microphone that opens but does not start is an error, not a silent RUNNING engine."""

    def test_refused_microphone_start_fails_and_closes_everything(
        self, tmp_path: Path, logged_failures: list[str]
    ) -> None:
        """Verify Err, status ERROR, a closed stream and no worker; a later start works."""
        try:
            stack = EngineStack(tmp_path)
            stack.m_factory.m_refuse_start_indices.add(1)
            res = stack.m_engine.m_start()
            refused = stack.m_stream()
            stack.m_factory.m_refuse_start_indices.clear()
            try:
                assert res.m_is_err()
                assert "microphone" in res.m_get_message()
                reason = AudioEngineConstants.MSG_INPUT_NOT_STARTED
                assert any(reason in entry for entry in logged_failures)
                assert stack.m_engine.m_get_status() == AudioEngineStatus.ERROR
                assert not stack.m_engine.m_is_running()
                assert refused.m_closed
                refused.m_latency_ms = 5.0  # a stream the engine still held would report it
                assert stack.m_engine.m_get_input_latency_ms() == 0.0
                assert stack.m_engine.m_worker_thread is None
                assert stack.m_engine.m_start().m_is_ok()
                assert stack.m_engine.m_is_running()
            finally:
                assert stack.m_engine.m_stop().m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def test_a_worker_that_is_not_attached_fails_the_start(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, logged_failures: list[str]
    ) -> None:
        """ARCH-AUDIO-03: its loop would end at once and leave a silent RUNNING engine."""
        try:
            engine = EngineStack(tmp_path).m_engine
            with monkeypatch.context() as patch:
                patch.setattr(WorkerCommandExecutor, "m_attach_worker", lambda *_args: False)
                res = engine.m_start()
            assert res.m_is_err()
            reason = AudioEngineConstants.MSG_WORKER_NOT_ATTACHED
            assert any(reason in entry for entry in logged_failures)
            assert engine.m_get_status() == AudioEngineStatus.ERROR
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("step", ["m_stop", "m_close"])
    def test_a_microphone_that_stays_open_is_reported(
        self, monkeypatch: pytest.MonkeyPatch, step: str
    ) -> None:
        """A failed stop does not keep the close from being tried, and neither reads as done."""
        try:
            factory = MockAudioStreamFactory()
            config = AudioEngineConfig(m_input_device_index=1)
            microphone = MicrophoneLink(factory, config.m_get_buffer_size_samples())
            assert microphone.m_open(config).m_is_ok()
            assert microphone.m_close() is True
            assert microphone.m_open(config).m_is_ok()
            stream = factory.m_last_stream
            assert stream is not None
            monkeypatch.setattr(stream, step, lambda: False)
            assert microphone.m_close() is False
            assert stream.m_closed is (step == "m_stop")
        except Exception:
            raise
        finally:
            pass

    def test_a_rate_that_cannot_be_converted_fails_the_start(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, logged_failures: list[str]
    ) -> None:
        """QUALITY-AUDIO-13: an error message instead of a microphone at the wrong pitch."""
        stack = EngineStack(tmp_path)
        try:
            refusal = ServiceResult.s_Err("no filter for this rate", data=False)
            with monkeypatch.context() as patch:
                patch.setattr(StreamingResampler, "m_configure", lambda *_args: refusal)
                res = stack.m_engine.m_start()
                slower = AudioEngineConfig(2, m_input_sample_rate=16000)
                staged = stack.m_engine.m_reconfigure(slower)
            assert res.m_get_message().startswith(AudioEngineConstants.MSG_PREPARE_FAILED)
            assert any("no filter for this rate" in entry for entry in logged_failures)
            assert stack.m_factory.m_last_stream is None  # the microphone was not even opened
            assert staged.m_is_err()
            assert stack.m_engine.m_get_config().m_input_device_index == 1
            assert stack.m_engine.m_start().m_is_ok()
        except Exception:
            raise
        finally:
            stack.m_engine.m_stop()

    def test_a_filter_that_refuses_the_rate_does_not_silence_the_microphone(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """It is named in the log; the engine runs."""
        stack = EngineStack(tmp_path)
        try:
            errors: list[str] = []
            monkeypatch.setattr(
                RuntimeLog, "s_Error", lambda message, *_args, **_kwargs: errors.append(message)
            )
            refusal = ServiceResult.s_Err("too fast", data=False)
            monkeypatch.setattr(stack.m_probe, "m_set_sample_rate", lambda _rate: refusal)
            assert stack.m_engine.m_start().m_is_ok()
            assert any(stack.m_probe.m_get_node_id() in message for message in errors)
        except Exception:
            raise
        finally:
            stack.m_engine.m_stop()
