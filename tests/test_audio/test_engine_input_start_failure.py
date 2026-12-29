"""Engine start must fail when PortAudio refuses to start an opened microphone."""

from pathlib import Path

import pytest

from src.audio import AudioEngineConstants, AudioEngineStatus, WorkerCommandExecutor
from src.audio.audio_engine_service.utils import Audio_Close_Input
from tests.support.engine_stack import EngineStack
from tests.support.mock_managed_stream import MockManagedStream


class TestEngineInputStartFailure:
    """A microphone that opens but does not start is an error, not a silent RUNNING engine."""

    def test_refused_microphone_start_fails_and_closes_everything(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Verify Err, status ERROR, a closed stream and no worker; a later start works."""
        try:
            stack = EngineStack(tmp_path)
            closed: list[MockManagedStream] = []
            real_close = MockManagedStream.m_close

            def spy_close(stream: MockManagedStream) -> bool:
                """Remember each closed stream before really closing it."""
                closed.append(stream)
                return real_close(stream)

            with monkeypatch.context() as patch:
                patch.setattr(MockManagedStream, "m_start", lambda _stream: False)
                patch.setattr(MockManagedStream, "m_close", spy_close)
                res = stack.m_engine.m_start()
            try:
                assert res.m_is_err()
                assert AudioEngineConstants.MSG_INPUT_NOT_STARTED in res.m_get_message()
                assert stack.m_engine.m_get_status() == AudioEngineStatus.ERROR
                assert not stack.m_engine.m_is_running()
                assert len(closed) == 1
                closed[0].m_latency_ms = 5.0  # a stream the engine still held would report it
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
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """ARCH-AUDIO-03: its loop would end at once and leave a silent RUNNING engine."""
        try:
            engine = EngineStack(tmp_path).m_engine
            with monkeypatch.context() as patch:
                patch.setattr(WorkerCommandExecutor, "m_attach_worker", lambda *_args: False)
                res = engine.m_start()
            assert res.m_is_err()
            assert AudioEngineConstants.MSG_WORKER_NOT_ATTACHED in res.m_get_message()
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
            stream = MockManagedStream(lambda *_args: True)
            assert Audio_Close_Input(stream) is True
            stream.m_closed = False
            monkeypatch.setattr(stream, step, lambda: False)
            assert Audio_Close_Input(stream) is False
            assert stream.m_closed is (step == "m_stop")
        except Exception:
            raise
        finally:
            pass
