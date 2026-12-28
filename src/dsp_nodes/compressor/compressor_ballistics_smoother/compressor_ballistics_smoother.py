"""Log-domain Smooth Decoupled Peak Detector with charge-form PDR & upward safety ballistics."""

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math import DspConstants, DspUnitConverter
from src.dsp_nodes.compressor.compressor_constants import CompressorConstants


class CompressorBallisticsSmoother:
    """Dual-stage charge-form PDR downward smoother paired with 80/10 ms upward safety smoother."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        attack_ms: float = CompressorConstants.DEFAULT_ATTACK_MS,
        release_ms: float = CompressorConstants.DEFAULT_RELEASE_MS,
        auto_release: bool = CompressorConstants.DEFAULT_AUTO_RELEASE,
    ) -> None:
        """Initialize dual-stage PDR downward and upward gain smoothers."""
        try:
            self.__m_auto_release: bool = auto_release
            self.__m_a_att: float = DspConstants.ZERO
            self.__m_a_rel_fast: float = DspConstants.ZERO
            self.__m_a_rel_slow: float = DspConstants.ZERO
            self.__m_a_charge: float = DspConstants.ZERO
            self.__m_a_up_in: float = DspConstants.ZERO
            self.__m_a_up_out: float = DspConstants.ZERO
            self.__m_y1_fast: float = DspConstants.ZERO
            self.__m_y1_slow: float = DspConstants.ZERO
            self.__m_y_l: float = DspConstants.ZERO
            self.__m_up_smooth: float = DspConstants.ZERO
            if not self.m_configure(
                sample_rate=sample_rate,
                attack_ms=attack_ms,
                release_ms=release_ms,
                auto_release=auto_release,
            ):
                raise RuntimeError("Failed configuring CompressorBallisticsSmoother")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing CompressorBallisticsSmoother: {exc}") from exc
        finally:
            pass

    def m_configure(
        self,
        sample_rate: int,
        attack_ms: float,
        release_ms: float,
        auto_release: bool,
    ) -> bool:
        """Compute one-pole attack, fast/slow PDR, charge, and upward safety coefficients."""
        try:
            if sample_rate <= 0:
                return False
            self.__m_auto_release = auto_release
            clamped_attack_ms = max(
                CompressorConstants.MIN_ATTACK_MS,
                min(CompressorConstants.MAX_ATTACK_MS, float(attack_ms)),
            )
            clamped_release_ms = max(
                CompressorConstants.MIN_RELEASE_MS,
                min(CompressorConstants.MAX_RELEASE_MS, float(release_ms)),
            )
            charge_ms = max(
                CompressorConstants.PDR_CHARGE_MIN_MS,
                CompressorConstants.PDR_CHARGE_RATIO * clamped_release_ms,
            )
            slow_ms = CompressorConstants.PDR_SLOW_RATIO * clamped_release_ms
            self.__m_a_att = DspUnitConverter.s_TimeMsToCoeff(clamped_attack_ms, sample_rate)
            self.__m_a_rel_fast = DspUnitConverter.s_TimeMsToCoeff(clamped_release_ms, sample_rate)
            self.__m_a_rel_slow = DspUnitConverter.s_TimeMsToCoeff(slow_ms, sample_rate)
            self.__m_a_charge = DspUnitConverter.s_TimeMsToCoeff(charge_ms, sample_rate)
            self.__m_a_up_in = DspUnitConverter.s_TimeMsToCoeff(
                CompressorConstants.UPWARD_ATTACK_IN_MS, sample_rate
            )
            self.__m_a_up_out = DspUnitConverter.s_TimeMsToCoeff(
                CompressorConstants.UPWARD_RELEASE_OUT_MS, sample_rate
            )
            return True
        except Exception:
            return False
        finally:
            pass

    def m_smooth_into(
        self,
        gr_target: np.ndarray,
        up_target: np.ndarray,
        out_gr: np.ndarray,
        out_up: np.ndarray,
        num_samples: int,
    ) -> bool:
        """Smooth downward GR (>= 0) and upward boost (>= 0) into out_gr/out_up[:num_samples]."""
        try:
            if num_samples <= 0:
                return True
            gr_list = gr_target[:num_samples].tolist()
            up_list = up_target[:num_samples].tolist()
            y1_fast = self.__m_y1_fast
            y1_slow = self.__m_y1_slow
            release_state = self.__m_y_l
            up_smooth = self.__m_up_smooth
            att_coeff = self.__m_a_att
            one_minus_att = DspConstants.UNITY - att_coeff
            rel_fast_coeff = self.__m_a_rel_fast
            one_minus_rel_fast = DspConstants.UNITY - rel_fast_coeff
            rel_slow_coeff = self.__m_a_rel_slow
            one_minus_rel_slow = DspConstants.UNITY - rel_slow_coeff
            charge_coeff = self.__m_a_charge
            one_minus_charge = DspConstants.UNITY - charge_coeff
            up_in_coeff = self.__m_a_up_in
            one_minus_up_in = DspConstants.UNITY - up_in_coeff
            up_out_coeff = self.__m_a_up_out
            one_minus_up_out = DspConstants.UNITY - up_out_coeff

            if self.__m_auto_release:
                for idx in range(num_samples):
                    target_gr = gr_list[idx]
                    decayed_fast = rel_fast_coeff * y1_fast + one_minus_rel_fast * target_gr
                    y1_fast = target_gr if target_gr > decayed_fast else decayed_fast
                    if y1_fast > y1_slow:
                        y1_slow = charge_coeff * y1_slow + one_minus_charge * y1_fast
                    else:
                        y1_slow = rel_slow_coeff * y1_slow + one_minus_rel_slow * y1_fast
                    combined_rel = y1_fast if y1_fast > y1_slow else y1_slow
                    release_state = att_coeff * release_state + one_minus_att * combined_rel
                    out_gr[idx] = release_state
                    target_up = up_list[idx]
                    if target_up > up_smooth:
                        up_smooth = up_in_coeff * up_smooth + one_minus_up_in * target_up
                    else:
                        up_smooth = up_out_coeff * up_smooth + one_minus_up_out * target_up
                    out_up[idx] = up_smooth
            else:
                for idx in range(num_samples):
                    target_gr = gr_list[idx]
                    decayed_fast = rel_fast_coeff * y1_fast + one_minus_rel_fast * target_gr
                    y1_fast = target_gr if target_gr > decayed_fast else decayed_fast
                    release_state = att_coeff * release_state + one_minus_att * y1_fast
                    out_gr[idx] = release_state
                    target_up = up_list[idx]
                    if target_up > up_smooth:
                        up_smooth = up_in_coeff * up_smooth + one_minus_up_in * target_up
                    else:
                        up_smooth = up_out_coeff * up_smooth + one_minus_up_out * target_up
                    out_up[idx] = up_smooth
                y1_slow = y1_fast

            self.__m_y1_fast = y1_fast
            self.__m_y1_slow = y1_slow
            self.__m_y_l = release_state
            self.__m_up_smooth = up_smooth
            return True
        except Exception as exc:
            raise RuntimeError(f"CompressorBallisticsSmoother smoothing failed: {exc}") from exc
        finally:
            pass

    def m_reset(self) -> bool:
        """Zero out fast/slow release, attack, and upward boost envelope states."""
        try:
            self.__m_y1_fast = DspConstants.ZERO
            self.__m_y1_slow = DspConstants.ZERO
            self.__m_y_l = DspConstants.ZERO
            self.__m_up_smooth = DspConstants.ZERO
            return True
        except Exception:
            return False
        finally:
            pass

