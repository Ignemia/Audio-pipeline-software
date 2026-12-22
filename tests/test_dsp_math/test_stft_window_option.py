"""StftFrameProcessor window option (M16): the default stays bit-identical."""

from typing import Any

import numpy as np

from src.dsp_math import StftFrameProcessor, WindowFactory
from tests.support.denoise_harness import DenoiseHarness as H
from tests.support.milestone_plan_loader import MilestonePlanLoader


class TestStftWindowOption:
    """Default sqrt-Hann against an explicit copy of it, and the Vorbis window."""

    @staticmethod
    def c_Stft(fft_size: int, hop: int) -> Any:
        """Build a processor; Any because the window argument is not there yet."""
        try:
            return StftFrameProcessor(fft_size, hop)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Windows() -> Any:
        """Return WindowFactory once it has the Vorbis window, else skip."""
        try:
            MilestonePlanLoader.s_RequireMethod("M16", WindowFactory, "s_VorbisPower")
            return WindowFactory
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_RoundTrip(stft: Any, signal: np.ndarray, hop: int) -> np.ndarray:
        """Analyze and synthesize the whole signal."""
        try:
            out = np.zeros_like(signal)
            for start in range(0, signal.size - hop + 1, hop):
                stft.m_synthesize_block(
                    stft.m_analyze_block(signal[start : start + hop]), out[start : start + hop]
                )
            return out
        except Exception:
            raise
        finally:
            pass

    def test_default_window_bit_identical(self) -> None:
        """No window, None and an explicit sqrt-Hann give the same bits."""
        try:
            windows = self.c_Windows()
            noise = np.random.default_rng(3).standard_normal(4096).astype(np.float32) * 0.2
            plain = self.c_Stft(512, 128)
            expected = self.c_RoundTrip(plain, noise, 128)
            hann = np.sqrt(np.maximum(0.0, windows.s_HannPeriodic(512)))
            for window in (None, hann):
                stft = self.c_Stft(512, 128)
                assert stft.m_configure(512, 128, window)
                assert np.array_equal(self.c_RoundTrip(stft, noise, 128), expected)
        except Exception:
            raise
        finally:
            pass

    def test_vorbis_window_reconstructs(self) -> None:
        """Vorbis 960/480 is power complementary and returns the input one hop later."""
        try:
            window = self.c_Windows().s_VorbisPower(960)
            assert window.shape == (960,)
            assert np.max(np.abs(window[:480] ** 2 + window[480:] ** 2 - 1.0)) < 1e-9
            ramp = np.sin(np.pi * (np.arange(960) + 0.5) / 960.0)
            assert np.allclose(window, np.sin(0.5 * np.pi * ramp**2), atol=1e-12)
            stft = self.c_Stft(960, 480)
            assert stft.m_configure(960, 480, window)
            noise = np.random.default_rng(4).standard_normal(48000).astype(np.float32) * 0.2
            out = self.c_RoundTrip(stft, noise, 480)
            assert H.s_ErrorDb(out[480:], noise[:-480]) < -120.0
        except Exception:
            raise
        finally:
            pass
