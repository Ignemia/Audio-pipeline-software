"""Measures F1 to F5 of clean speech by linear prediction, offline."""

import numpy as np
from scipy.linalg import solve_toeplitz

from src.dsp_math import WindowFactory
from tools.app_log import AppLog
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K


class LpcFormantTracker:
    """One (F1 .. F5) estimate per 20 ms hop; NaN where no clear resonance fits a range.

    The search ranges follow the speaker's pitch, or F4 is taken for F3 in lower voices.
    """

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

    def m_pitch(self, clean: np.ndarray) -> np.ndarray:
        """Return the pitch in Hz of every voiced 40 ms frame (autocorrelation)."""
        try:
            size = K.PITCH_FRAME_SAMPLES
            shortest = int(K.SAMPLE_RATE / K.PITCH_MAX_HZ)
            longest = int(K.SAMPLE_RATE / K.PITCH_MIN_HZ)
            overlap = size / (size - np.arange(longest + 1))
            found = []
            for start in range(0, clean.shape[0] - size + 1, K.HOP_SAMPLES):
                frame = clean[start : start + size].astype(np.float64)
                frame -= frame.mean()
                power = np.abs(np.fft.rfft(frame, 4 * size)) ** 2
                correlation = np.fft.irfft(power)[: longest + 1]
                if correlation[0] <= 1e-6:
                    continue
                correlation = correlation / correlation[0] * overlap
                # the first strong peak, not a later multiple of the period
                best = correlation[shortest:].max()
                lag = shortest + int(np.argmax(correlation[shortest:] >= 0.9 * best))
                while lag < longest and correlation[lag + 1] > correlation[lag]:
                    lag += 1
                if correlation[lag] > K.PITCH_VOICED_CORRELATION:
                    found.append(K.SAMPLE_RATE / lag)
            return np.asarray(found)
        except Exception as exc:
            return AppLog.s_Handled(exc, np.zeros(0))
        finally:
            pass

    def m_track(self, clean: np.ndarray, high_voice: bool = True) -> np.ndarray:
        """Return (hops, 5) frequencies in Hz for 16 kHz audio."""
        try:
            ranges = K.TRACK_RANGES_HIGH_HZ if high_voice else K.TRACK_RANGES_LOW_HZ
            hops = clean.shape[0] // K.HOP_SAMPLES
            tracks = np.full((hops, len(ranges)), np.nan)
            padded = np.concatenate([np.zeros(K.FRAME_SAMPLES - K.HOP_SAMPLES), clean])
            for hop in range(hops):
                start = hop * K.HOP_SAMPLES
                frame = padded[start : start + K.FRAME_SAMPLES]
                tracks[hop] = self.__m_frame_formants(frame, ranges)
            return tracks
        except Exception as exc:
            return AppLog.s_Handled(exc, np.zeros((0, len(K.TRACK_RANGES_HIGH_HZ))))
        finally:
            pass

    def __m_frame_formants(
        self, frame: np.ndarray, ranges: tuple[tuple[float, float], ...]
    ) -> np.ndarray:
        """Find the resonances of one frame and assign them to the formants in order."""
        try:
            result = np.full(len(ranges), np.nan)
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
                while slot < len(ranges) and frequency > ranges[slot][1]:
                    slot += 1
                if slot >= len(ranges):
                    break
                widest = K.LPC_MAX_BANDWIDTH_HZ
                if slot >= K.HIGH_FORMANT_FIRST:
                    widest = K.LPC_HIGH_BANDWIDTH_HZ
                if bandwidths[index] <= widest and frequency >= ranges[slot][0]:
                    result[slot] = frequency
                    slot += 1
            return result
        except Exception as exc:
            return AppLog.s_Handled(exc, np.full(len(ranges), np.nan))
        finally:
            pass
