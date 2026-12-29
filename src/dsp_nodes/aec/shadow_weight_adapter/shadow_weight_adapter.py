"""Error-normalised learning step (Valin 2007) for the weights of the shadow filter."""

import numpy as np

from src.dsp_math import (
    DspConstants,
    DspPrimitiveConstants,
    DspUnitConverter,
    FftEngine,
    OnePoleSmoother,
)
from src.dsp_nodes.aec.aec_constants import AecConstants


class ShadowWeightAdapter:
    """Tracks reference, error and echo power per bin and learns no faster than they allow.

    The echo canceller owns the weights; this class changes them in place.
    """

    def __init__(self) -> None:
        """Start without anything measured."""
        try:
            bins = AecConstants.PBFDAF_BINS
            # Smoothed power per bin: of the reference (Sxx), the error (See), the echo (Syy).
            self.__m_ref_power: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_error_power: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_echo_power: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_ref_power_now: np.ndarray = np.zeros(bins, dtype=np.float32)
            history = (AecConstants.MAX_PARTITIONS, bins)
            self.__m_spectra_work: np.ndarray = np.zeros(history, dtype=np.complex64)
            self.__m_error_rows: np.ndarray = np.zeros(history, dtype=np.complex64)
            self.__m_partition_power: np.ndarray = np.zeros(history, dtype=np.float32)
            self.__m_power_work: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_error_power_now: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_step: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_error_spectrum: np.ndarray = np.zeros(bins, dtype=np.complex64)
            impulses = (AecConstants.MAX_PARTITIONS, AecConstants.PBFDAF_FFT_SIZE)
            self.__m_impulse: np.ndarray = np.zeros(impulses, dtype=np.float32)
            # NumPy transforms forward in float64 and would make these two arrays on every hop.
            # The second half of each impulse stays zero: that keeps the filter linear.
            self.__m_impulse_wide: np.ndarray = np.zeros(impulses, dtype=np.float64)
            self.__m_spectra_wide: np.ndarray = np.zeros(history, dtype=np.complex128)
            self.__m_leak_est: float = AecConstants.VALIN_LEAK_INIT
            self.__m_err_padded: np.ndarray = np.zeros(
                AecConstants.PBFDAF_FFT_SIZE, dtype=np.float32
            )
            if not self.m_reset():
                raise RuntimeError("the power estimates were not set")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing ShadowWeightAdapter: {exc}") from exc
        finally:
            pass

    def m_reset(self) -> bool:
        """Forget the measured powers and the leakage estimate."""
        try:
            self.__m_ref_power.fill(AecConstants.NLMS_REG_DELTA)
            self.__m_error_power.fill(AecConstants.VALIN_SPEC_INIT)
            self.__m_echo_power.fill(AecConstants.VALIN_SPEC_INIT)
            self.__m_leak_est = AecConstants.VALIN_LEAK_INIT
            self.__m_err_padded.fill(DspConstants.ZERO)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_track_reference(self, ref_spectra: np.ndarray) -> bool:
        """Take in the reference spectra of this hop, one row per partition; on every hop."""
        try:
            count = ref_spectra.shape[0]
            powers = self.__m_partition_power[:count]
            FftEngine.s_PowerInto(ref_spectra, self.__m_spectra_work[:count], powers)
            np.sum(powers, axis=0, out=self.__m_ref_power_now)
            return OnePoleSmoother.s_BlendInto(
                self.__m_ref_power,
                self.__m_ref_power_now,
                AecConstants.SXX_DECAY,
                self.__m_power_work,
            )
        except Exception as exc:
            raise RuntimeError(f"Reference power failed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_StepLimit(step_size: float) -> float:
        """Return the largest learning rate that the step-size setting allows."""
        try:
            return DspUnitConverter.s_Clamp(
                float(step_size), DspConstants.ZERO, AecConstants.MAX_STEP_SIZE
            )
        except Exception as exc:
            raise RuntimeError(f"Learning rate limit failed: {exc}") from exc
        finally:
            pass

    def __m_update_leakage(self) -> bool:
        """Follow the share of the echo that is still left in the error."""
        try:
            echo_total = float(np.sum(self.__m_echo_power))
            error_total = float(np.sum(self.__m_error_power))
            if echo_total <= AecConstants.VALIN_YY_MIN_SUM:
                return False
            leakage = min(
                AecConstants.VALIN_ETA_MAX,
                max(
                    AecConstants.VALIN_ETA_MIN,
                    error_total / (echo_total + DspPrimitiveConstants.EPSILON),
                ),
            )
            self.__m_leak_est = OnePoleSmoother.s_BlendRiseFall(
                self.__m_leak_est,
                leakage,
                rising=AecConstants.VALIN_ETA_UP_SMOOTH,
                falling=AecConstants.VALIN_ETA_DOWN_SMOOTH,
            )
            return True
        except Exception as exc:
            raise RuntimeError(f"Echo leakage failed: {exc}") from exc
        finally:
            pass

    def __m_smooth_powers(self, echo_spectrum: np.ndarray) -> bool:
        """Follow the power of the error and of the echo in every bin."""
        try:
            work, power = self.__m_spectra_work[0], self.__m_error_power_now
            smoothing = AecConstants.VALIN_SPEC_SMOOTH
            FftEngine.s_PowerInto(echo_spectrum, work, power)
            OnePoleSmoother.s_BlendInto(
                self.__m_echo_power, power, smoothing, self.__m_power_work
            )
            FftEngine.s_PowerInto(self.__m_error_spectrum, work, power)
            return OnePoleSmoother.s_BlendInto(
                self.__m_error_power, power, smoothing, self.__m_power_work
            )
        except Exception as exc:
            raise RuntimeError(f"Error and echo power failed: {exc}") from exc
        finally:
            pass

    def __m_compute_step(self, step_limit: float, path_gain: float, partitions: int) -> bool:
        """Write the learning rate per bin, divided by the reference power."""
        try:
            cold_gain = DspUnitConverter.s_Clamp(
                path_gain, AecConstants.VALIN_COLD_GAIN_MIN, AecConstants.VALIN_COLD_GAIN_MAX
            )
            step, work = self.__m_step, self.__m_power_work
            # Echo still expected: the leaking share of the echo, or of the speaker at first.
            np.divide(self.__m_ref_power_now, float(partitions), out=step)
            np.multiply(step, AecConstants.VALIN_COLD_PROXY_HALF * cold_gain, out=step)
            np.maximum(self.__m_echo_power, step, out=step)
            np.multiply(step, self.__m_leak_est, out=step)
            np.divide(self.__m_ref_power, float(partitions), out=work)
            np.multiply(work, AecConstants.VALIN_COLD_FLOOR_SCALE, out=work)
            np.add(step, work, out=step)
            # Divided by the error, never above the limit.
            np.multiply(step, AecConstants.VALIN_STEP_SCALE, out=step)
            np.maximum(self.__m_error_power_now, self.__m_error_power, out=work)
            np.add(work, AecConstants.VALIN_SEE_EPS, out=work)
            np.divide(step, work, out=step)
            np.minimum(step, step_limit, out=step)
            power_floor = max(
                AecConstants.NLMS_REG_DELTA,
                AecConstants.NLMS_REG_FRACTION * float(np.mean(self.__m_ref_power)),
            )
            np.add(self.__m_ref_power, power_floor, out=work)
            np.divide(step, work, out=step)
            return True
        except Exception as exc:
            raise RuntimeError(f"Learning rate failed: {exc}") from exc
        finally:
            pass

    def __m_add_gradient(self, weights: np.ndarray, ref_spectra: np.ndarray) -> bool:
        """Move the weights towards what the error asks for, as a linear filter."""
        try:
            count = weights.shape[0]
            block, fft_size = AecConstants.PBFDAF_BLOCK_SIZE, AecConstants.PBFDAF_FFT_SIZE
            gradient, error_rows = self.__m_spectra_work[:count], self.__m_error_rows[:count]
            impulse = self.__m_impulse[:count]
            linear, spectra = self.__m_impulse_wide[:count], self.__m_spectra_wide[:count]
            kept = np.float32(DspConstants.UNITY - AecConstants.NLMS_LEAK)
            np.multiply(self.__m_error_spectrum, self.__m_step, out=self.__m_error_spectrum)
            np.copyto(error_rows, self.__m_error_spectrum)  # a row times a table makes a copy
            np.conjugate(ref_spectra, out=gradient)
            np.multiply(gradient, error_rows, out=gradient)
            np.multiply(weights, kept, out=weights)
            np.add(weights, gradient, out=weights)
            FftEngine.s_Irfft(weights, n=fft_size, axis=1, out=impulse)
            np.copyto(linear[:, :block], impulse[:, :block])
            FftEngine.s_Rfft(linear, n=fft_size, axis=1, out=spectra)
            np.copyto(weights, spectra, casting="same_kind")
            return True
        except Exception as exc:
            raise RuntimeError(f"Weight update failed: {exc}") from exc
        finally:
            pass

    def m_adapt(
        self,
        weights: np.ndarray,
        ref_spectra: np.ndarray,
        error_block: np.ndarray,
        echo_spectrum: np.ndarray,
        step_size: float,
        path_gain: float,
    ) -> bool:
        """Change the weights by what this hop teaches; False with a step size of 0."""
        try:
            step_limit = ShadowWeightAdapter.c_StepLimit(step_size)
            if step_limit <= DspConstants.ZERO:
                return False
            block = AecConstants.PBFDAF_BLOCK_SIZE
            self.__m_err_padded[:block] = DspConstants.ZERO
            self.__m_err_padded[block:] = error_block
            FftEngine.s_Rfft(
                self.__m_err_padded, n=AecConstants.PBFDAF_FFT_SIZE, out=self.__m_error_spectrum
            )
            self.__m_smooth_powers(echo_spectrum)
            self.__m_update_leakage()
            self.__m_compute_step(step_limit, path_gain, weights.shape[0])
            return self.__m_add_gradient(weights, ref_spectra)
        except Exception as exc:
            raise RuntimeError(f"PBFDAF adaptation failed: {exc}") from exc
        finally:
            pass
