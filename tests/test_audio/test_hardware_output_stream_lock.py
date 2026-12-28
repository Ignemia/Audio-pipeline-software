"""HardwareOutputStreamService: device questions never cost a block; taken locks are counted."""

import numpy as np
import pytest

from src.audio import (
    HardwareOutputStreamService,
    OutputSinkJsonKeys,
    OutputSinkState,
)
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory
from tests.support.virtual_clock import VirtualClock

CLOCK = VirtualClock()
RATE = 48000
BLOCK = 1024

class TestHardwareOutputStreamLock:
    """The DSP worker drops a block when it meets a taken lock, so nothing slow may hold it."""

    def test_block_pushed_during_the_device_question_is_kept(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """T-HOS-21: the reconnect pass and the status leave the push path free while they ask."""
        try:
            fac = MockAudioStreamFactory()
            svc = HardwareOutputStreamService(fac, clock=CLOCK.m_now)
            assert svc.m_open(3, "Dev", RATE, BLOCK).m_is_ok()
            stream = fac.m_last_output_stream
            assert stream is not None
            queued: list[int] = []

            def push_while_asked() -> bool:
                """Push one block in the middle of the device question; the stream runs."""
                try:
                    queued.append(svc.m_push_block(np.full(BLOCK, 0.1, dtype=np.float32)))
                    return True
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(stream, "m_is_active", push_while_asked)
            assert not svc.m_close_if_stopped()
            state = svc.m_get_status_dict()[OutputSinkJsonKeys.STATE]
            assert state == OutputSinkState.STREAMING.value
            assert len(queued) == 2 and min(queued) > 0, queued
            assert svc.m_get_status_dict()[OutputSinkJsonKeys.DROPPED_BLOCKS] == 0
        except Exception:
            raise
        finally:
            pass

    def test_stream_replaced_during_the_question_is_not_closed(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """T-HOS-22: "stopped" from the old stream does not close the stream opened meanwhile."""
        try:
            fac = MockAudioStreamFactory()
            svc = HardwareOutputStreamService(fac, clock=CLOCK.m_now)
            assert svc.m_open(3, "Dev", RATE, BLOCK).m_is_ok()

            def reopen_while_asked() -> bool:
                """Replace the stream in the middle of the question and answer "stopped"."""
                try:
                    assert svc.m_push_block(np.zeros(BLOCK, dtype=np.float32)) > 0  # lock is free
                    assert svc.m_open(4, "Other", RATE, BLOCK).m_is_ok()
                    return False
                except Exception:
                    raise
                finally:
                    pass

            for ask in (svc.m_close_if_stopped, svc.m_get_status_dict, svc.m_close_if_stopped):
                old_stream = fac.m_last_output_stream
                assert old_stream is not None
                monkeypatch.setattr(old_stream, "m_is_active", reopen_while_asked)
                ask()
                assert old_stream.m_closed
                new_stream = fac.m_last_output_stream
                assert new_stream is not None and not new_stream.m_closed
            assert svc.m_is_active() and not svc.m_is_retryable()
            state = svc.m_get_status_dict()[OutputSinkJsonKeys.STATE]
            assert state == OutputSinkState.STREAMING.value
        except Exception:
            raise
        finally:
            pass

    def test_block_that_meets_a_taken_lock_is_counted(self) -> None:
        """T-HOS-23: a second push inside a running one is dropped and shows in the status."""
        try:
            nested: list[int] = []
            is_armed = False
            block = np.full(BLOCK, 0.1, dtype=np.float32)

            def pushing_clock() -> float:
                """Virtual clock; when armed, push again while the running push holds the lock."""
                nonlocal is_armed
                try:
                    if is_armed:
                        is_armed = False
                        nested.append(svc.m_push_block(block))
                    return CLOCK.m_now()
                except Exception:
                    raise
                finally:
                    pass

            fac = MockAudioStreamFactory()
            svc = HardwareOutputStreamService(fac, clock=pushing_clock)
            assert svc.m_open(3, "Dev", RATE, BLOCK).m_is_ok()
            for _ in range(3):
                assert svc.m_push_block(block) > 0
            assert svc.m_audio_callback(np.zeros((480, 2), dtype=np.float32), 480, None, None)
            assert svc.m_get_status_dict()[OutputSinkJsonKeys.DROPPED_BLOCKS] == 0
            is_armed = True
            assert svc.m_push_block(block) > 0
            assert nested == [0]
            assert svc.m_get_status_dict()[OutputSinkJsonKeys.DROPPED_BLOCKS] == 1
            assert svc.m_open(3, "Dev", RATE, BLOCK).m_is_ok()
            assert svc.m_get_status_dict()[OutputSinkJsonKeys.DROPPED_BLOCKS] == 0
        except Exception:
            raise
        finally:
            pass
