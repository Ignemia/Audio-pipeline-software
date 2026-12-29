"""KD-070 and KD-074: an empty queue and skipped sound give a soft dip or blend, not a click."""

import numpy as np
import pytest

from src.audio import HardwareOutputStreamService, MasterOutputConstants, OutputCutFader
from src.dsp_math import SpscRingBuffer
from tests.support.allocation_meter import AllocationMeter
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory
from tests.support.virtual_clock import VirtualClock

RATE = 48000
BLOCK = 256
TONE_HZ = 440.0
LEVEL = 0.5
FADE = round(RATE * MasterOutputConstants.CUT_FADE_MS / 1000.0)
# The steepest a blend of two such tones can be; a hard cut is up to LEVEL or twice that.
TONE_STEP = LEVEL * 2.0 * np.pi * TONE_HZ / RATE
SMOOTH_STEP = 1.05 * (TONE_STEP + 2.0 * LEVEL * np.pi / (2.0 * FADE))


class TestOutputCuts:
    """A tone goes through the real sink into a stand-in device; the two sides stall in turn."""

    @staticmethod
    def c_Play(
        period: int, stall: tuple[float, float], is_device_stalled: bool, seconds: float = 0.6
    ) -> tuple[np.ndarray, HardwareOutputStreamService]:
        """Return what the device plays when one side does nothing during stall (start, length).

        A stalled engine catches up at once afterwards, as the DSP thread does.
        """
        try:
            clock = VirtualClock()
            sink = HardwareOutputStreamService(MockAudioStreamFactory(), clock=clock.m_now)
            assert sink.m_open(3, "Cable", RATE, BLOCK).m_is_ok()
            tone = LEVEL * np.sin(2.0 * np.pi * TONE_HZ * np.arange(round(RATE * seconds)) / RATE)
            blocks = tone.astype(np.float32)[: tone.shape[0] // BLOCK * BLOCK].reshape(-1, BLOCK)
            pushed = 0
            heard: list[np.ndarray] = []
            for call in range(round(RATE * seconds) // period):
                now = call * period / RATE
                is_stalled = stall[0] <= now < stall[0] + stall[1]
                clock.m_set(now)
                while (
                    (is_device_stalled or not is_stalled)
                    and pushed < blocks.shape[0]
                    and pushed * BLOCK / RATE <= now
                ):
                    sink.m_push_block(blocks[pushed])
                    pushed += 1
                if is_device_stalled and is_stalled:
                    continue
                out = np.zeros((period, 2), dtype=np.float32)
                sink.m_audio_callback(out, period, None, None)
                np.testing.assert_array_equal(out[:, 0], out[:, 1])
                heard.append(out[:, 0])
            return np.concatenate(heard), sink
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("period", [480, 441, 128, 64])
    @pytest.mark.parametrize("stall_ms", [60, 83, 117])
    def test_an_empty_queue_fades_out_and_in_again(self, period: int, stall_ms: int) -> None:
        """Start, break and return have no step, also when a fade lasts over several callbacks."""
        try:
            heard, sink = self.c_Play(period, (0.3, stall_ms / 1000.0), is_device_stalled=False)
            assert sink.m_get_status().m_underruns == 1
            assert np.abs(np.diff(heard)).max() < SMOOTH_STEP
            silent = np.flatnonzero(heard == 0.0)
            hole = silent[silent > np.flatnonzero(heard)[0] + FADE]
            assert hole.size > 0  # it is a real hole: the fade ends in silence
            assert np.abs(heard[hole[-1] + 1 + FADE :]).max() == pytest.approx(LEVEL, rel=0.01)
            assert np.abs(heard[: hole[0] - FADE]).max() == pytest.approx(LEVEL, rel=0.01)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("period", [480, 441, 128, 64])
    @pytest.mark.parametrize("stall_ms", [140, 151, 163])
    def test_skipped_sound_is_blended(self, period: int, stall_ms: int) -> None:
        """The queue is cut to its start level once, without a step and without a dip."""
        try:
            heard, sink = self.c_Play(period, (0.3, stall_ms / 1000.0), is_device_stalled=True)
            status = sink.m_get_status()
            assert (status.m_hard_skips, status.m_underruns) == (1, 0)
            assert np.abs(np.diff(heard)).max() < SMOOTH_STEP
        except Exception:
            raise
        finally:
            pass

    def test_sound_that_returns_during_the_fade_out_joins_it(self) -> None:
        """A burst right after the break is played at once; the fade-out ends below it."""
        try:
            clock = VirtualClock()
            sink = HardwareOutputStreamService(MockAudioStreamFactory(), clock=clock.m_now)
            assert sink.m_open(3, "Cable", RATE, BLOCK).m_is_ok()
            burst = np.full(BLOCK * 24, LEVEL, dtype=np.float32)
            out = np.zeros((64, 2), dtype=np.float32)
            heard: list[np.ndarray] = []
            sink.m_push_block(burst)
            while sink.m_get_status().m_underruns == 0:
                sink.m_audio_callback(out, 64, None, None)
                heard.append(out[:, 0].copy())
            sink.m_push_block(burst)
            for _ in range(8):
                assert sink.m_audio_callback(out, 64, None, None) is True
                heard.append(out[:, 0].copy())
            played = np.concatenate(heard)
            assert np.abs(np.diff(played)).max() < SMOOTH_STEP
            assert played[-1] == pytest.approx(LEVEL, abs=1e-3)
        except Exception:
            raise
        finally:
            pass

    def test_no_cut_allocates(self) -> None:
        """Begin, skip and break run in the callback: together they hold less than one blend."""
        try:
            frames = 4096  # one copy of a blend this long stands out
            fader = OutputCutFader(round(frames * 1000 / MasterOutputConstants.CUT_FADE_MS))
            ring = SpscRingBuffer(4 * frames)
            queued = np.full(2 * frames, LEVEL, dtype=np.float32)
            sound = np.full(frames, LEVEL, dtype=np.float32)
            assert ring.m_write(queued) == queued.shape[0]

            def play_every_cut() -> bool:
                """Go through all three cuts, each in the middle of the blend before it."""
                try:
                    fader.m_begin()
                    assert fader.m_play(sound[: frames // 2])
                    fader.m_break_off(sound, frames // 4)
                    fader.m_begin()
                    fader.m_play(sound)
                    return fader.m_skip(ring, 0) and not fader.m_play(sound)
                except Exception:
                    raise
                finally:
                    pass

            assert AllocationMeter.s_PeakBytes(play_every_cut, 1) < frames * sound.itemsize // 2
        except Exception:
            raise
        finally:
            pass
