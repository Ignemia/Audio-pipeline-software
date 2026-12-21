"""Measures F1, F2 and F3 of clean speech by linear prediction, offline."""

import numpy as np
from scipy.linalg import solve_toeplitz

from src.dsp_math import WindowFactory
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K


class LpcFormantTracker:
    """One (F1, F2, F3) estimate per 20 ms hop; NaN where no clear resonance fits a range."""

    def __init__(self) -> None:
        """Pre-compute the analysis window."""
        try:
            self.__m_window: np.ndarray = WindowFactory.s_HannPeriodic(K.FRAME_SAMPLES).astype(
                np.float64
            )
        except Exception as exc:
            raise RuntimeError("Failed to initialize LpcFormantTracker") from exc
        finally:
            pass

    def m_track(self, clean: np.ndarray) -> np.ndarray:
        """Return (hops, 3) frequencies in Hz for 16 kHz audio."""
        try:
            hops = clean.shape[0] // K.HOP_SAMPLES
            tracks = np.full((hops, len(K.TRACK_RANGES_HZ)), np.nan)
            padded = np.concatenate([np.zeros(K.FRAME_SAMPLES - K.HOP_SAMPLES), clean])
            for hop in range(hops):
                start = hop * K.HOP_SAMPLES
                tracks[hop] = self.__m_frame_formants(padded[start : start + K.FRAME_SAMPLES])
            return tracks
        except Exception:
            return np.zeros((0, len(K.TRACK_RANGES_HZ)))
        finally:
            pass

    def __m_frame_formants(self, frame: np.ndarray) -> np.ndarray:
        """Find the resonances of one frame and assign them to F1, F2 and F3 in order."""
        try:
            result = np.full(len(K.TRACK_RANGES_HZ), np.nan)
            emphasised = frame.copy()
            emphasised[1:] -= K.LPC_PREEMPHASIS * frame[:-1]
            emphasised *= self.__m_window
            order = K.LPC_ORDER
            autocorrelation = np.correlate(emphasised, emphasised, "full")[
                emphasised.shape[0] - 1 : emphasised.shape[0] + order
            ]
            if autocorrelation[0] <= 1e-9:
                return result
            autocorrelation[0] *= 1.0001
            coefficients = solve_toeplitz(autocorrelation[:-1], -autocorrelation[1:])
            roots = np.roots(np.concatenate([[1.0], coefficients]))
            roots = roots[roots.imag > 0.0]
            frequencies = np.angle(roots) * K.SAMPLE_RATE / (2.0 * np.pi)
            bandwidths = -np.log(np.abs(roots)) * K.SAMPLE_RATE / np.pi
            slot = 0
            for index in np.argsort(frequencies):
                frequency = frequencies[index]
                if bandwidths[index] > K.LPC_MAX_BANDWIDTH_HZ:
                    continue
                while slot < len(K.TRACK_RANGES_HZ) and frequency > K.TRACK_RANGES_HZ[slot][1]:
                    slot += 1
                if slot < len(K.TRACK_RANGES_HZ) and frequency >= K.TRACK_RANGES_HZ[slot][0]:
                    result[slot] = frequency
                    slot += 1
            return result
        except Exception:
            return np.full(len(K.TRACK_RANGES_HZ), np.nan)
        finally:
            pass
