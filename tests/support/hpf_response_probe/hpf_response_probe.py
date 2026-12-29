"""Measured (not analytical) steady-state gain and reference filtering for high-pass tests."""

from collections.abc import Callable

import numpy as np
from scipy import signal

from src.dsp_math import HighPassSosDesigner
from tests.support.hpf_click_meter import HpfClickMeter
from tests.support.m10_review_constants import M10ReviewConstants
from tests.support.tone_generator import ToneGenerator


class HpfResponseProbe:
    """Drives a block processor with sines and filters with HighPassSosDesigner references."""

    @staticmethod
    def s_Tone(freq_hz: float, amp: float, count: int, fs: int) -> np.ndarray:
        """Return count float32 samples of amp * sin(2 pi freq_hz t)."""
        try:
            return ToneGenerator.s_Sine(freq_hz, count, fs, amp).astype(np.float32)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_MeasuredGainDb(
        process: Callable[[np.ndarray], np.ndarray], freq_hz: float, fs: int, block: int
    ) -> float:
        """Feed one second of sine and return output / input RMS of the last half in dB."""
        try:
            x = HpfResponseProbe.s_Tone(freq_hz, M10ReviewConstants.TONE_AMP, fs, fs)
            y = HpfClickMeter.s_RunBlocks(process, x, block)
            half = fs // 2
            rms_in = float(np.sqrt(np.mean(x[half:].astype(np.float64) ** 2)))
            rms_out = float(np.sqrt(np.mean(y[half:] ** 2)))
            return float(20.0 * np.log10(max(rms_out, M10ReviewConstants.RMS_FLOOR) / rms_in))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Reference(
        x: np.ndarray, cutoff_hz: float, order: int, q_eff: float, fs: int
    ) -> np.ndarray:
        """Return x filtered by a static cold-start cascade of the designed sections."""
        try:
            sos = HighPassSosDesigner.s_BuildSosMatrix(cutoff_hz, order, q_eff, fs)
            return np.asarray(signal.sosfilt(sos, np.asarray(x, dtype=np.float64)))
        except Exception:
            raise
        finally:
            pass
