"""HardwareOutputStreamService stop confirmation and fill re-target (21-002A review, 1 and 3)."""

import numpy as np

from src.audio import (
    HardwareOutputStreamService,
    MasterOutputConstants,
    OutputSinkJsonKeys,
    OutputSinkState,
)
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory
from tests.support.mock_managed_stream import MockManagedStream
from tests.support.virtual_clock import VirtualClock

CLOCK = VirtualClock()
RATE = 48000
BLOCK = 128
K = MasterOutputConstants


class TestHardwareOutputStreamConfirm:
    """A status read never closes a stream; only a confirmed stop does."""

    @staticmethod
    def s_Open() -> tuple[HardwareOutputStreamService, MockManagedStream]:
        """Open a service on a mock stream; return it with the device stream."""
        try:
            fac = MockAudioStreamFactory()
            svc = HardwareOutputStreamService(fac, clock=CLOCK.m_now)
            assert svc.m_open(3, "Dev", RATE, BLOCK).m_is_ok()
            stream = fac.m_last_output_stream
            assert stream is not None
            return svc, stream
        except Exception:
            raise
        finally:
            pass

    def test_status_read_is_read_only(self) -> None:
        """T-HOS-17: an inactive read reports error + retryable but never closes the stream."""
        try:
            svc, stream = self.s_Open()
            assert svc.m_get_status_dict()[OutputSinkJsonKeys.RETRYABLE] is False
            stream.m_stop()
            for _ in range(5):
                status = svc.m_get_status_dict()
                assert status[OutputSinkJsonKeys.STATE] == OutputSinkState.ERROR.value
                assert status[OutputSinkJsonKeys.MESSAGE] == K.MSG_STREAM_STOPPED
                assert status[OutputSinkJsonKeys.RETRYABLE] is True
            assert not stream.m_closed
            assert svc.m_is_active() and not svc.m_is_retryable()
            stream.m_start()
            status = svc.m_get_status_dict()
            assert status[OutputSinkJsonKeys.STATE] == OutputSinkState.STREAMING.value
            assert status[OutputSinkJsonKeys.RETRYABLE] is False
        except Exception:
            raise
        finally:
            pass

    def test_transient_inactive_read_does_not_close(self) -> None:
        """T-HOS-18: inactive reads separated by an active one never reach the confirm count."""
        try:
            svc, stream = self.s_Open()
            for _ in range(4):
                stream.m_stop()
                for _ in range(K.STOPPED_CONFIRM_CHECKS - 1):
                    assert not svc.m_close_if_stopped()
                stream.m_start()
                assert not svc.m_close_if_stopped()
            assert not stream.m_closed and not svc.m_is_retryable()
            assert svc.m_push_block(np.zeros(BLOCK, dtype=np.float32)) > 0
        except Exception:
            raise
        finally:
            pass

    def test_confirmed_stop_closes_once(self) -> None:
        """T-HOS-19: STOPPED_CONFIRM_CHECKS consecutive inactive checks close it, sticky error."""
        try:
            svc, stream = self.s_Open()
            stream.m_stop()
            results = [svc.m_close_if_stopped() for _ in range(K.STOPPED_CONFIRM_CHECKS + 2)]
            assert results.count(True) == 1
            assert results[K.STOPPED_CONFIRM_CHECKS - 1]
            assert stream.m_closed and svc.m_is_retryable()
            status = svc.m_get_status_dict()
            assert status[OutputSinkJsonKeys.STATE] == OutputSinkState.ERROR.value
            assert status[OutputSinkJsonKeys.RETRYABLE] is True
            assert svc.m_push_block(np.zeros(BLOCK, dtype=np.float32)) == 0
        except Exception:
            raise
        finally:
            pass

    def test_is_open_on_tracks_fill_target(self) -> None:
        """T-HOS-20: a block size that changes the fill target is not 'open'; one that keeps it is.

        At 48 kHz the 20 ms target is 960 samples, so blocks 128 and 512 share it; 2048 does not.
        """
        try:
            svc, _stream = self.s_Open()
            assert svc.m_is_open_on(3, RATE, BLOCK)
            assert svc.m_is_open_on(3, RATE, 512)
            assert not svc.m_is_open_on(3, RATE, 2048)
            assert svc.m_open(3, "Dev", RATE, 2048).m_is_ok()
            assert svc.m_is_open_on(3, RATE, 2048)
            assert not svc.m_is_open_on(3, RATE, BLOCK)
        except Exception:
            raise
        finally:
            pass
