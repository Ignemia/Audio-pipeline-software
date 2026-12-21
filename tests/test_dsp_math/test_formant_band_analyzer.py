"""FormantBandAnalyzer: band selectivity, loudness independence, causality, bad input."""

import numpy as np

from src.dsp_math import FormantBandAnalyzer, FormantBandConstants

HOP = FormantBandConstants.HOP_SAMPLES
FRAME = FormantBandConstants.FRAME_SAMPLES
RATE = FormantBandConstants.SAMPLE_RATE
BANDS = len(FormantBandConstants.BAND_EDGES_HZ)


class TestFormantBandAnalyzer:
    """FP1-I-06 and FP1-I-07."""

    def __m_run(self, audio: np.ndarray) -> np.ndarray:
        """Return the (hops, 12) output for a whole signal."""
        try:
            analyzer = FormantBandAnalyzer()
            assert analyzer.m_get_band_count() == BANDS
            assert analyzer.m_get_frame_length() == FRAME
            rows = []
            for start in range(0, audio.shape[0] - FRAME + 1, HOP):
                row = np.full(BANDS, np.nan)
                assert analyzer.m_process_into(audio[start : start + FRAME], row)
                rows.append(row)
            return np.array(rows)
        except Exception:
            raise
        finally:
            pass

    def __m_noise(self, seconds: float, level: float) -> np.ndarray:
        """Return seeded white noise."""
        try:
            size = int(seconds * RATE)
            return (level * np.random.default_rng(3).standard_normal(size)).astype(np.float32)
        except Exception:
            raise
        finally:
            pass

    def test_tone_raises_only_its_band(self) -> None:
        """A tone in the middle of a band gives that band by far the largest value."""
        try:
            time_axis = np.arange(RATE) / RATE
            for index, (low, high) in enumerate(FormantBandConstants.BAND_EDGES_HZ):
                audio = self.__m_noise(3.0, 1e-4)
                audio[2 * RATE :] += 0.1 * np.sin(np.pi * (low + high) * time_axis)
                last = self.__m_run(audio)[-5:].mean(axis=0)
                assert int(np.argmax(last)) == index
                assert last[index] - np.sort(last)[-2] > 1.0, (low, high)
        except Exception:
            raise
        finally:
            pass

    def test_level_independent(self) -> None:
        """Twenty dB more input gives the same output."""
        try:
            audio = self.__m_noise(6.0, 1e-3)
            audio[3 * RATE : 4 * RATE] *= 30.0
            assert np.abs(self.__m_run(audio) - self.__m_run(audio * 10.0)).max() < 0.05
        except Exception:
            raise
        finally:
            pass

    def test_causal(self) -> None:
        """Changing later samples never changes earlier output."""
        try:
            audio = self.__m_noise(6.0, 1e-3)
            changed = audio.copy()
            changed[4 * RATE :] = 0.5
            hops = (4 * RATE - FRAME) // HOP
            assert np.array_equal(self.__m_run(audio)[:hops], self.__m_run(changed)[:hops])
        except Exception:
            raise
        finally:
            pass

    def test_floor_is_never_above_the_signal_for_long(self) -> None:
        """Steady noise sits near its floor; the output returns there after a loud passage."""
        try:
            audio = self.__m_noise(12.0, 1e-3)
            audio[2 * RATE : 6 * RATE] *= 30.0
            out = self.__m_run(audio)
            assert out[-100:].mean() < 1.0
            assert out[110:200].mean() > 2.5
        except Exception:
            raise
        finally:
            pass

    def test_silence_and_bad_input(self) -> None:
        """Zeros give zeros and leave the floor alone; NaN and short frames are refused."""
        try:
            analyzer = FormantBandAnalyzer()
            row = np.full(BANDS, np.nan)
            assert analyzer.m_process_into(np.zeros(FRAME, dtype=np.float32), row)
            assert np.array_equal(row, np.zeros(BANDS))
            noise = self.__m_noise(0.1, 1e-3)[:FRAME]
            assert analyzer.m_process_into(noise, row)
            assert np.abs(row).max() < 1e-5, "room noise after zeros must start at its floor"
            bad = noise.copy()
            bad[7] = np.nan
            assert not analyzer.m_process_into(bad, row)
            assert not analyzer.m_process_into(noise[:100], row)
            assert not analyzer.m_process_into(noise, row[:5])
            assert analyzer.m_process_into(noise, row) and np.isfinite(row).all()
        except Exception:
            raise
        finally:
            pass

    def test_reset_repeats_exactly(self) -> None:
        """After a reset the same audio gives the same output."""
        try:
            analyzer = FormantBandAnalyzer()
            audio = self.__m_noise(1.0, 1e-2)
            runs = []
            for _ in range(2):
                rows = np.zeros((40, BANDS))
                for hop in range(40):
                    analyzer.m_process_into(audio[hop * HOP : hop * HOP + FRAME], rows[hop])
                runs.append(rows)
                assert analyzer.m_reset()
            assert np.array_equal(runs[0], runs[1])
        except Exception:
            raise
        finally:
            pass
