"""Engine start must fail when PortAudio refuses to start an opened microphone."""

from pathlib import Path

import pytest

from src.audio import AudioEngineConstants, AudioEngineStatus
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
