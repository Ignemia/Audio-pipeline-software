"""Kaiser-windowed low-pass filters split into phases, for both resamplers."""

import math

import numpy as np
from scipy.signal import firwin

from src.dsp_math.clock_drift_constants import ClockDriftConstants
from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.dsp_primitive_constants import DspPrimitiveConstants
from src.dsp_math.resampler_constants import ResamplerConstants
from src.dsp_math.window_factory import WindowFactory


class PolyphaseKernelDesigner:
    """Every phase is one row of taps whose sum is one, so no phase changes the level."""

    @staticmethod
    def s_RationalPhases(up_factor: int, down_factor: int) -> np.ndarray:
        """Return one row per phase for the fixed ratio up_factor / down_factor.

        The taps of a row run backwards in time, ready for a dot product with the input.
        """
        try:
            taps_per_phase = max(
                ResamplerConstants.MIN_TAPS_PER_PHASE,
                math.ceil((2 * ResamplerConstants.FIR_HALF_LEN) / up_factor),
            )
            proto = firwin(
                numtaps=up_factor * taps_per_phase,
                cutoff=ResamplerConstants.NYQUIST_GUARD / float(max(up_factor, down_factor)),
                window=("kaiser", ResamplerConstants.KAISER_BETA),
            ).astype(np.float32)
            proto *= float(up_factor)
            poly = np.zeros((up_factor, taps_per_phase), dtype=np.float32)
            for phase_index in range(up_factor):
                branch = proto[phase_index::up_factor]
                branch_sum = float(np.sum(branch))
                if abs(branch_sum) > ResamplerConstants.MIN_BRANCH_SUM:
                    branch = branch / branch_sum
                poly[phase_index, :] = branch[::-1]
            return poly
        except Exception as exc:
            raise RuntimeError("PolyphaseKernelDesigner.s_RationalPhases failed") from exc
        finally:
            pass

    @staticmethod
    def s_FractionalPhases(src_rate: int, dst_rate: int) -> np.ndarray:
        """Return PHASES + 1 rows of TAPS for reading between two samples at any position.

        Row p reads p / PHASES of a sample later; the last row lets the caller blend neighbours.
        """
        try:
            phases = ClockDriftConstants.PHASES
            half = ClockDriftConstants.TAPS // 2
            cutoff = ClockDriftConstants.CUTOFF_RATIO * min(
                DspConstants.UNITY, float(dst_rate) / float(src_rate)
            )
            tap_offsets = np.arange(ClockDriftConstants.TAPS, dtype=np.float64) - float(half - 1)
            phase_fractions = np.arange(phases + 1, dtype=np.float64) / float(phases)
            tap_times = tap_offsets[None, :] - phase_fractions[:, None]
            win = WindowFactory.s_KaiserAt(
                tap_times, float(half), ClockDriftConstants.KAISER_BETA
            )
            table = cutoff * np.sinc(cutoff * tap_times) * win
            row_sums = np.sum(table, axis=1, keepdims=True)
            row_sums = np.where(
                np.abs(row_sums) > DspPrimitiveConstants.EPSILON, row_sums, DspConstants.UNITY
            )
            table /= row_sums
            return table.astype(np.float32)
        except Exception as exc:
            raise RuntimeError("PolyphaseKernelDesigner.s_FractionalPhases failed") from exc
        finally:
            pass
