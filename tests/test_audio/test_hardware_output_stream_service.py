"""HardwareOutputStreamService: priming, mono->stereo, xruns (21-002A)."""

import tracemalloc
from pathlib import Path
from unittest.mock import Mock

import numpy as np
import pytest

from src.audio import (
    HardwareOutputStreamService,
    MasterOutputConstants,
    OutputSinkJsonKeys,
    OutputSinkState,
)
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory
from tests.support.virtual_clock import VirtualClock

CLOCK = VirtualClock()
RATE = 48000
BLOCK = 128
# enough to start playing
START_BLOCKS = round(RATE * MasterOutputConstants.TARGET_FILL_MS / 1000.0) // BLOCK + 4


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
        """m_open asks the factory for OUTPUT_CHANNELS at the engine rate and the host period."""
        try:
            fac = MockAudioStreamFactory()
            svc = HardwareOutputStreamService(fac, clock=CLOCK.m_now)
            assert svc.m_open(7, "CABLE Input (VB-Audio Virtual Cable)", RATE, BLOCK).m_is_ok()
            k = MasterOutputConstants
            assert fac.m_output_opens == [(7, RATE, k.HOST_PERIOD_FRAMES, k.OUTPUT_CHANNELS)]
            status = svc.m_get_status_dict()
            assert status[OutputSinkJsonKeys.STATE] == OutputSinkState.STREAMING.value
            assert status[OutputSinkJsonKeys.DEVICE_INDEX] == 7
            assert svc.m_is_active()
        except Exception:
            raise
        finally:
            pass

    def test_callback_silent_until_primed_then_duplicates_mono(self) -> None:
        """Before the target fill silence is written; then mono fades in on every channel."""
        try:
            fac = MockAudioStreamFactory()
            svc = HardwareOutputStreamService(fac, clock=CLOCK.m_now)
            svc.m_open(3, "Dev", RATE, BLOCK)
            out = np.ones((BLOCK, 2), dtype=np.float32)
            assert svc.m_audio_callback(out, BLOCK, None, None) is False
            assert not out.any()
            self.s_Push(svc, START_BLOCKS, 0.5)
            assert svc.m_audio_callback(out, BLOCK, None, None) is True
            assert out[0, 0] == pytest.approx(0.0, abs=1e-3)
            np.testing.assert_array_equal(out[:, 0], out[:, 1])
            for _ in range(2):  # CUT_FADE_MS is less than two of these blocks
                assert svc.m_audio_callback(out, BLOCK, None, None) is True
            np.testing.assert_allclose(out, 0.5, atol=1e-3)
        except Exception:
            raise
        finally:
            pass

    def test_underrun_counts_and_reprimes(self) -> None:
        """Draining past the queue counts an underrun and returns to silent priming."""
        try:
            svc = HardwareOutputStreamService(MockAudioStreamFactory(), clock=CLOCK.m_now)
            svc.m_open(3, "Dev", RATE, BLOCK)
            self.s_Push(svc, START_BLOCKS, 0.25)
            out = np.zeros((BLOCK, 2), dtype=np.float32)
            for _ in range(START_BLOCKS + 1):
                svc.m_audio_callback(out, BLOCK, None, None)
            assert svc.m_get_status_dict()[OutputSinkJsonKeys.UNDERRUNS] >= 1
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
            svc = HardwareOutputStreamService(fac, clock=CLOCK.m_now)
            assert svc.m_open(9, "Broken", RATE, BLOCK).m_is_err()
            assert svc.m_get_status_dict()[OutputSinkJsonKeys.STATE] == (
                OutputSinkState.ERROR.value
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
            svc = HardwareOutputStreamService(fac, clock=CLOCK.m_now)
            svc.m_open(3, "Dev", RATE, BLOCK)
            assert svc.m_close()
            assert fac.m_last_output_stream is not None and fac.m_last_output_stream.m_closed
            assert svc.m_get_status_dict()[OutputSinkJsonKeys.STATE] == (
                OutputSinkState.NONE.value
            )
            assert svc.m_set_missing("Gone")
            status = svc.m_get_status_dict()
            assert status[OutputSinkJsonKeys.STATE] == OutputSinkState.MISSING.value
            assert status[OutputSinkJsonKeys.DEVICE] == "Gone"
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_MeasureCallback(svc: HardwareOutputStreamService, out: np.ndarray) -> tuple[bool, int]:
        """Run one callback under tracemalloc; return (played, peak bytes it allocated)."""
        try:
            tracemalloc.reset_peak()
            before = tracemalloc.get_traced_memory()[0]
            played = svc.m_audio_callback(out, out.shape[0], None, None)
            return played, tracemalloc.get_traced_memory()[1] - before
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_SourceBytes() -> int:
        """Return the traced bytes that code under src/ holds now."""
        try:
            own = tracemalloc.Filter(True, str(Path("*") / "src" / "*"))
            snapshot = tracemalloc.take_snapshot().filter_traces([own])
            return sum(line.size for line in snapshot.statistics("filename"))
        except Exception:
            raise
        finally:
            pass

    def test_callback_allocates_no_audio_buffers(self) -> None:
        """T-HOS-05: 200 playing callbacks and one trim allocate less than one frame buffer."""
        try:
            svc = HardwareOutputStreamService(MockAudioStreamFactory(), clock=CLOCK.m_now)
            svc.m_open(3, "Dev", RATE, BLOCK)
            out = np.zeros((1024, 2), dtype=np.float32)
            CLOCK.m_set(0.0)
            self.s_Push(svc, 80, 0.1)
            svc.m_audio_callback(out, 1024, None, None)
            tracemalloc.start()
            try:
                peaks: list[int] = []
                held = 0
                for index in range(1, 202):
                    CLOCK.m_set(index * 1024 / RATE)  # the loop holds the fill on a running clock
                    self.s_Push(svc, 1024 // BLOCK, 0.1)
                    played, peak = self.s_MeasureCallback(svc, out)
                    assert played
                    peaks.append(peak)
                    if index == 1:  # everything that is made once exists now
                        held = self.s_SourceBytes()
                assert held > 0  # the service keeps its read time, so the filter sees it
                grown = self.s_SourceBytes() - held
                skips = svc.m_get_status_dict()[OutputSinkJsonKeys.HARD_SKIPS]
                self.s_Push(svc, 80, 0.1)
                played, trim_peak = self.s_MeasureCallback(svc, out)
                assert played
                assert svc.m_get_status_dict()[OutputSinkJsonKeys.HARD_SKIPS] == skips + 1
            finally:
                tracemalloc.stop()
            assert max(peaks) < 1024 * 4, f"callback allocated {max(peaks)} bytes"
            assert grown < 1024 * 4, f"callbacks kept {grown} bytes"
            assert trim_peak < 1024 * 4, f"trim allocated {trim_peak} bytes"
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Simulate(
        svc: HardwareOutputStreamService, push_len: int, dev_frames: int, ppm: float, seconds: float
    ) -> int:
        """Interleave DSP pushes (engine clock) with skewed-clock device callbacks; return calls."""
        try:
            out = np.zeros((dev_frames, 2), dtype=np.float32)
            t_push, t_cb, pos, calls = 0.0, 0.0, 0, 0
            dev_rate = RATE * (1.0 + ppm * 1e-6)
            while t_push < seconds:
                if t_push <= t_cb:
                    CLOCK.m_set(t_push)
                    idx = np.arange(pos, pos + push_len)
                    tone = 0.5 * np.sin(2.0 * np.pi * 440.0 * idx / RATE)
                    svc.m_push_block(tone.astype(np.float32))
                    pos += push_len
                    t_push += push_len / RATE
                else:
                    CLOCK.m_set(t_cb)
                    svc.m_audio_callback(out, dev_frames, None, None)
                    t_cb += dev_frames / dev_rate
                    calls += 1
            return calls
        except Exception:
            raise
        finally:
            pass

    def test_long_blocks_from_low_rate_mic_stream_without_xruns(self) -> None:
        """A 16 kHz mic upsampled to 48 kHz gives 384/768-sample blocks: no xruns, fill held."""
        try:
            for push_len, open_block in ((384, 128), (768, 256), (384, 64)):
                svc = HardwareOutputStreamService(MockAudioStreamFactory(), clock=CLOCK.m_now)
                svc.m_open(3, "Dev", RATE, open_block)
                assert self.s_Simulate(svc, push_len, 480, 0.0, 8.0) > 0
                status = svc.m_get_status_dict()
                assert status[OutputSinkJsonKeys.UNDERRUNS] == 0, (push_len, status)
                assert status[OutputSinkJsonKeys.OVERRUNS] == 0, (push_len, status)
                fill = float(status[OutputSinkJsonKeys.FILL_MS])
                assert abs(fill - MasterOutputConstants.TARGET_FILL_MS) < 5.0, (push_len, status)
        except Exception:
            raise
        finally:
            pass

    def test_tracks_device_clock_skew(self) -> None:
        """T-HOS-03: a device clock +/-200 ppm off the engine keeps the fill on target, no xruns."""
        try:
            for ppm in (200.0, -200.0):
                svc = HardwareOutputStreamService(MockAudioStreamFactory(), clock=CLOCK.m_now)
                svc.m_open(3, "Dev", RATE, BLOCK)
                self.s_Simulate(svc, BLOCK, 480, ppm, 30.0)
                status = svc.m_get_status_dict()
                assert status[OutputSinkJsonKeys.UNDERRUNS] == 0, (ppm, status)
                assert status[OutputSinkJsonKeys.OVERRUNS] == 0, (ppm, status)
                fill = float(status[OutputSinkJsonKeys.FILL_MS])
                assert abs(fill - MasterOutputConstants.TARGET_FILL_MS) < 5.0, (ppm, status)
                assert abs(float(status[OutputSinkJsonKeys.DRIFT_PPM]) + ppm) < 60.0
        except Exception:
            raise
        finally:
            pass

    def test_is_open_on_tracks_device_and_rate(self) -> None:
        """m_is_open_on is True only for the open device index at the open sample rate."""
        try:
            svc = HardwareOutputStreamService(MockAudioStreamFactory(), clock=CLOCK.m_now)
            assert not svc.m_is_open_on(3, RATE, BLOCK)
            svc.m_open(3, "Dev", RATE, BLOCK)
            assert svc.m_is_open_on(3, RATE, BLOCK)
            assert not svc.m_is_open_on(4, RATE, BLOCK)
            assert not svc.m_is_open_on(3, 44100, BLOCK)
            svc.m_close()
            assert not svc.m_is_open_on(3, RATE, BLOCK)
        except Exception:
            raise
        finally:
            pass

    def test_stopped_device_stream_reports_error(self) -> None:
        """A stream the device stopped (unplugged/disabled) reports error and is not 'open'."""
        try:
            fac = MockAudioStreamFactory()
            svc = HardwareOutputStreamService(fac, clock=CLOCK.m_now)
            svc.m_open(3, "Dev", RATE, BLOCK)
            assert fac.m_last_output_stream is not None
            fac.m_last_output_stream.m_stop()
            status = svc.m_get_status_dict()
            assert status[OutputSinkJsonKeys.STATE] == OutputSinkState.ERROR.value
            assert status[OutputSinkJsonKeys.MESSAGE] == (
                MasterOutputConstants.MSG_STREAM_STOPPED
            )
            assert not svc.m_is_open_on(3, RATE, BLOCK)
        except Exception:
            raise
        finally:
            pass

    def test_set_error_closes_and_reports_reason(self) -> None:
        """m_set_error closes the stream and reports the device and the reason."""
        try:
            fac = MockAudioStreamFactory()
            svc = HardwareOutputStreamService(fac, clock=CLOCK.m_now)
            svc.m_open(3, "Dev", RATE, BLOCK)
            assert svc.m_set_error("Mic (USB)", "Recording device")
            assert fac.m_last_output_stream is not None and fac.m_last_output_stream.m_closed
            status = svc.m_get_status_dict()
            assert status[OutputSinkJsonKeys.STATE] == OutputSinkState.ERROR.value
            assert status[OutputSinkJsonKeys.DEVICE] == "Mic (USB)"
            assert status[OutputSinkJsonKeys.MESSAGE] == "Recording device"
            assert not svc.m_is_active()
        except Exception:
            raise
        finally:
            pass

    def test_reopen_that_raises_is_an_error_that_gets_retried(self) -> None:
        """The old stream is already closed then, so the sink must not stay 'streaming'."""
        try:
            fac = MockAudioStreamFactory()
            svc = HardwareOutputStreamService(fac, clock=CLOCK.m_now)
            assert svc.m_open(3, "Dev", RATE, BLOCK).m_is_ok()
            with pytest.MonkeyPatch.context() as patch:
                patch.setattr(fac, "m_open_output_stream", Mock(side_effect=OSError("gone")))
                assert svc.m_open(3, "Dev", RATE, BLOCK).m_is_err()
            status = svc.m_get_status_dict()
            assert status[OutputSinkJsonKeys.STATE] == OutputSinkState.ERROR.value
            assert svc.m_is_retryable()
            assert not svc.m_is_active()
            assert self.s_Push(svc, 1, 0.5) == 0
        except Exception:
            raise
        finally:
            pass
