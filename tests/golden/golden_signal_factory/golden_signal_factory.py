"""Seeded deterministic input signals shared by golden-vector cases."""

import math

import numpy as np

from src.dsp_math import DspUnitConverter
from tests.golden.golden_constants import GoldenConstants


class GoldenSignalFactory:
    """Seeded input signals shared by every golden case."""

    @staticmethod
    def s_VocalLike(length: int, seed: int = GoldenConstants.SEED) -> np.ndarray:
        """Modulated harmonic + noise excitation resembling voiced speech with silent gaps."""
        try:
            rng = np.random.default_rng(seed)
            t = np.arange(length, dtype=np.float64) / float(GoldenConstants.SAMPLE_RATE)
            env = np.clip(np.sin(2.0 * math.pi * 1.7 * t), 0.0, 1.0)
            harm = 0.25 * np.sin(2.0 * math.pi * 180.0 * t) + 0.12 * np.sin(
                2.0 * math.pi * 540.0 * t
            )
            noise = rng.normal(0.0, 0.01, size=length)
            return (harm * env + noise).astype(np.float32)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_DcOffsetNoise(length: int, seed: int = GoldenConstants.SEED + 1) -> np.ndarray:
        """White noise with a DC offset, for DC-blocker and clip paths."""
        try:
            rng = np.random.default_rng(seed)
            return (0.05 + rng.normal(0.0, 0.3, size=length)).astype(np.float32)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_DynamicsBursts(
        length: int,
        seed: int = GoldenConstants.SEED + GoldenConstants.BURST_SEED_OFFSET,
    ) -> np.ndarray:
        """Alternating loud/quiet harmonic bursts with full-scale transients."""
        try:
            rng = np.random.default_rng(seed)
            sr = float(GoldenConstants.SAMPLE_RATE)
            t = np.arange(length, dtype=np.float64) / sr
            weights = GoldenConstants.BURST_HARMONIC_WEIGHTS
            tone = np.zeros(length, dtype=np.float64)
            for index, weight in enumerate(weights):
                tone += weight * np.sin(
                    2.0 * math.pi * GoldenConstants.BURST_TONE_HZ * (index + 1) * t
                )
            tone /= float(sum(weights))

            segment = GoldenConstants.BURST_SEGMENT_SAMPLES
            loud = np.zeros(length, dtype=np.float64)
            for start in range(0, length, 2 * segment):
                loud[start : min(start + segment, length)] = 1.0
            loud_lin = DspUnitConverter.s_DbToLinear(GoldenConstants.BURST_LOUD_DBFS)
            quiet_lin = DspUnitConverter.s_DbToLinear(GoldenConstants.BURST_QUIET_DBFS)
            signal = tone * (loud * loud_lin + (1.0 - loud) * quiet_lin)
            signal += rng.normal(0.0, GoldenConstants.BURST_NOISE_SIGMA, size=length)

            transient = DspUnitConverter.s_DbToLinear(GoldenConstants.BURST_TRANSIENT_DBFS)
            span = GoldenConstants.BURST_TRANSIENT_SAMPLES
            for start in range(0, length, 2 * segment):
                stop = min(start + span, length)
                signal[start:stop] = transient * np.sign(tone[start:stop])
            return signal.astype(np.float32)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_EchoOf(ref: np.ndarray) -> np.ndarray:
        """Delayed, attenuated copy of ref plus a near-end vocal-like signal."""
        try:
            out = np.zeros_like(ref)
            d = GoldenConstants.ECHO_DELAY_SAMPLES
            out[d:] = GoldenConstants.ECHO_GAIN * ref[:-d]
            return (
                out + 0.3 * GoldenSignalFactory.s_VocalLike(len(ref), seed=GoldenConstants.SEED + 2)
            ).astype(np.float32)
        except Exception:
            raise
        finally:
            pass
