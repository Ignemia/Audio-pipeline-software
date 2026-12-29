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

    The echo canceller owns the weights; this class only returns the next ones.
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
            self.__m_partition_power: np.ndarray = np.zeros(history, dtype=np.float32)
            self.__m_power_work: np.ndarray = np.zeros(bins, dtype=np.float32)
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

    def __m_compute_step(
        self, error_power_now: np.ndarray, step_limit: float, path_gain: float, partitions: int
    ) -> np.ndarray:
        """Return the learning rate per bin, divided by the reference power."""
        try:
            cold_gain = DspUnitConverter.s_Clamp(
                path_gain, AecConstants.VALIN_COLD_GAIN_MIN, AecConstants.VALIN_COLD_GAIN_MAX
            )
            echo_proxy = np.maximum(
                self.__m_echo_power,
                (self.__m_ref_power_now / float(partitions))
                * (AecConstants.VALIN_COLD_PROXY_HALF * cold_gain),
            )
            residual_echo = (
                self.__m_leak_est * echo_proxy
                + AecConstants.VALIN_COLD_FLOOR_SCALE * (self.__m_ref_power / float(partitions))
            )
            rate = np.minimum(
                step_limit,
                AecConstants.VALIN_STEP_SCALE
                * residual_echo
                / (np.maximum(error_power_now, self.__m_error_power) + AecConstants.VALIN_SEE_EPS),
            ).astype(np.float32, copy=False)
            power_floor = max(
                AecConstants.NLMS_REG_DELTA,
                AecConstants.NLMS_REG_FRACTION * float(np.mean(self.__m_ref_power)),
            )
            return (rate / (self.__m_ref_power + power_floor)).astype(np.float32, copy=False)
        except Exception as exc:
            raise RuntimeError(f"Learning rate failed: {exc}") from exc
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
    ) -> np.ndarray:
        """Return the weights after this hop; a step size of 0 leaves them as they are."""
        try:
            step_limit = ShadowWeightAdapter.c_StepLimit(step_size)
            if step_limit <= DspConstants.ZERO:
                return weights
            block = AecConstants.PBFDAF_BLOCK_SIZE
            fft_size = AecConstants.PBFDAF_FFT_SIZE
            self.__m_err_padded[:block] = DspConstants.ZERO
            self.__m_err_padded[block:] = error_block
            error_spectrum = FftEngine.s_Rfft(self.__m_err_padded, n=fft_size).astype(
                np.complex64, copy=False
            )
            error_power_now = FftEngine.s_Power(error_spectrum)
            self.__m_error_power = OnePoleSmoother.s_Blend(
                self.__m_error_power, error_power_now, AecConstants.VALIN_SPEC_SMOOTH
            )
            self.__m_echo_power = OnePoleSmoother.s_Blend(
                self.__m_echo_power,
                FftEngine.s_Power(echo_spectrum),
                AecConstants.VALIN_SPEC_SMOOTH,
            )
            self.__m_update_leakage()
            step = self.__m_compute_step(
                error_power_now, step_limit, path_gain, weights.shape[0]
            )
            weighted_error = error_spectrum * step
            weights *= np.float32(DspConstants.UNITY - AecConstants.NLMS_LEAK)
            weights += np.conj(ref_spectra) * weighted_error[np.newaxis, :]
            impulse = FftEngine.s_Irfft(weights, n=fft_size, axis=1)
            impulse[:, block:] = DspConstants.ZERO  # keeps the filter linear, not circular
            return FftEngine.s_Rfft(impulse, n=fft_size, axis=1).astype(np.complex64, copy=False)
        except Exception as exc:
            raise RuntimeError(f"PBFDAF adaptation failed: {exc}") from exc
        finally:
            pass
