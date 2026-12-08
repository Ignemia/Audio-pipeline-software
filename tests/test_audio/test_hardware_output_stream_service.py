"""HardwareOutputStreamService: priming, mono->stereo, xruns (21-002A)."""

import tracemalloc

import numpy as np

from src.audio import HardwareOutputStreamService, MasterOutputConstants
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory

RATE = 48000
BLOCK = 128


class TestHardwareOutputStreamService:
    """Open/close lifecycle, callback behaviour and status reporting."""

    @staticmethod
    def s_Push(svc: HardwareOutputStreamService, blocks: int, value: float) -> int:
        """Push constant-valued blocks; return the number of samples queued."""
        try:
            queued = 0
            for _ in range(blocks):
                queued += svc.m_push_block(np.full(BLOCK, value, dtype=np.float32))
            return queued
        except Exception:
            raise
        finally:
            pass

    def test_open_requests_stereo_at_engine_rate(self) -> None:
        """m_open asks the factory for OUTPUT_CHANNELS at the engine rate and block."""
        try:
            fac = MockAudioStreamFactory()
            svc = HardwareOutputStreamService(fac)
            assert svc.m_open(7, "CABLE Input (VB-Audio Virtual Cable)", RATE, BLOCK).m_is_ok()
            assert fac.m_output_opens == [(7, RATE, BLOCK, MasterOutputConstants.OUTPUT_CHANNELS)]
            status = svc.m_get_status_dict()
            assert status[MasterOutputConstants.KEY_STATE] == MasterOutputConstants.STATE_STREAMING
            assert status[MasterOutputConstants.KEY_DEVICE_INDEX] == 7
            assert svc.m_is_active()
        except Exception:
            raise
        finally:
            pass

    def test_callback_silent_until_primed_then_duplicates_mono(self) -> None:
        """Before the target fill the callback writes silence; then mono fills every channel."""
        try:
            fac = MockAudioStreamFactory()
            svc = HardwareOutputStreamService(fac)
            svc.m_open(3, "Dev", RATE, BLOCK)
            out = np.ones((BLOCK, 2), dtype=np.float32)
            assert svc.m_audio_callback(out, BLOCK, None, None) is False
            assert not out.any()
            self.s_Push(svc, 12, 0.5)
            assert svc.m_audio_callback(out, BLOCK, None, None) is True
            np.testing.assert_allclose(out[BLOCK // 2 :, 0], 0.5, atol=1e-3)
            np.testing.assert_array_equal(out[:, 0], out[:, 1])
        except Exception:
            raise
        finally:
            pass

    def test_underrun_counts_and_reprimes(self) -> None:
        """Draining past the queue counts an underrun and returns to silent priming."""
        try:
            svc = HardwareOutputStreamService(MockAudioStreamFactory())
            svc.m_open(3, "Dev", RATE, BLOCK)
            self.s_Push(svc, 9, 0.25)
            out = np.zeros((BLOCK, 2), dtype=np.float32)
            for _ in range(12):
                svc.m_audio_callback(out, BLOCK, None, None)
            assert svc.m_get_status_dict()[MasterOutputConstants.KEY_UNDERRUNS] >= 1
            assert svc.m_audio_callback(out, BLOCK, None, None) is False
        except Exception:
            raise
        finally:
            pass

    def test_failed_open_reports_error_and_ignores_pushes(self) -> None:
        """A device that will not open leaves the sink in the error state and inactive."""
        try:
            fac = MockAudioStreamFactory()
            fac.m_fail_device_indices.add(9)
            svc = HardwareOutputStreamService(fac)
            assert svc.m_open(9, "Broken", RATE, BLOCK).m_is_err()
            assert svc.m_get_status_dict()[MasterOutputConstants.KEY_STATE] == (
                MasterOutputConstants.STATE_ERROR
            )
            assert self.s_Push(svc, 4, 0.5) == 0
        except Exception:
            raise
        finally:
            pass

    def test_close_and_missing_states(self) -> None:
        """m_close returns to none and closes the stream; m_set_missing reports missing."""
        try:
            fac = MockAudioStreamFactory()
            svc = HardwareOutputStreamService(fac)
            svc.m_open(3, "Dev", RATE, BLOCK)
            assert svc.m_close()
            assert fac.m_last_output_stream is not None and fac.m_last_output_stream.m_closed
            assert svc.m_get_status_dict()[MasterOutputConstants.KEY_STATE] == (
                MasterOutputConstants.STATE_NONE
            )
            assert svc.m_set_missing("Gone")
            status = svc.m_get_status_dict()
            assert status[MasterOutputConstants.KEY_STATE] == MasterOutputConstants.STATE_MISSING
            assert status[MasterOutputConstants.KEY_DEVICE] == "Gone"
        except Exception:
            raise
        finally:
            pass

    def test_callback_allocates_no_audio_buffers(self) -> None:
        """T-HOS-05: after warm-up, 200 x 1024-frame callbacks allocate < 1 frame buffer total."""
        try:
            svc = HardwareOutputStreamService(MockAudioStreamFactory())
            svc.m_open(3, "Dev", RATE, BLOCK)
            out = np.zeros((1024, 2), dtype=np.float32)
            self.s_Push(svc, 80, 0.1)
            svc.m_audio_callback(out, 1024, None, None)
            tracemalloc.start()
            try:
                base = tracemalloc.get_traced_memory()[0]
                tracemalloc.reset_peak()
                for _ in range(200):
                    svc.m_audio_callback(out, 1024, None, None)
                peak = tracemalloc.get_traced_memory()[1] - base
            finally:
                tracemalloc.stop()
            assert peak < 1024 * 4, f"callback allocated {peak} bytes"
        except Exception:
            raise
        finally:
            pass
