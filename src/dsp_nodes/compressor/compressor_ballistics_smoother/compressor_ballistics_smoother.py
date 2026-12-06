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
            self.m_sample_rate: int = sample_rate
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
            self.m_sample_rate = sample_rate
            self.__m_auto_release = auto_release
            att = max(
                CompressorConstants.MIN_ATTACK_MS,
                min(CompressorConstants.MAX_ATTACK_MS, float(attack_ms)),
            )
            rel = max(
                CompressorConstants.MIN_RELEASE_MS,
                min(CompressorConstants.MAX_RELEASE_MS, float(release_ms)),
            )
            charge_ms = max(
                CompressorConstants.PDR_CHARGE_MIN_MS,
                CompressorConstants.PDR_CHARGE_RATIO * rel,
            )
            slow_ms = CompressorConstants.PDR_SLOW_RATIO * rel
            self.__m_a_att = DspUnitConverter.s_TimeMsToCoeff(att, sample_rate)
            self.__m_a_rel_fast = DspUnitConverter.s_TimeMsToCoeff(rel, sample_rate)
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
        n: int,
    ) -> bool:
        """Smooth downward GR (>= 0) and upward boost (>= 0) into out_gr[:n] and out_up[:n]."""
        try:
            if n <= 0:
                return True
            gr_list = gr_target[:n].tolist()
            up_list = up_target[:n].tolist()
            y1_fast = self.__m_y1_fast
            y1_slow = self.__m_y1_slow
            y_l = self.__m_y_l
            up_s = self.__m_up_smooth
            a_att = self.__m_a_att
            om_att = DspConstants.UNITY - a_att
            a_rf = self.__m_a_rel_fast
            om_rf = DspConstants.UNITY - a_rf
            a_rs = self.__m_a_rel_slow
            om_rs = DspConstants.UNITY - a_rs
            a_ch = self.__m_a_charge
            om_ch = DspConstants.UNITY - a_ch
            a_ui = self.__m_a_up_in
            om_ui = DspConstants.UNITY - a_ui
            a_uo = self.__m_a_up_out
            om_uo = DspConstants.UNITY - a_uo

            if self.__m_auto_release:
                for idx in range(n):
                    v = gr_list[idx]
                    f = a_rf * y1_fast + om_rf * v
                    y1_fast = v if v > f else f
                    if y1_fast > y1_slow:
                        y1_slow = a_ch * y1_slow + om_ch * y1_fast
                    else:
                        y1_slow = a_rs * y1_slow + om_rs * y1_fast
                    comb = y1_fast if y1_fast > y1_slow else y1_slow
                    y_l = a_att * y_l + om_att * comb
                    out_gr[idx] = y_l
                    u = up_list[idx]
                    up_s = a_ui * up_s + om_ui * u if u > up_s else a_uo * up_s + om_uo * u
                    out_up[idx] = up_s
            else:
                for idx in range(n):
                    v = gr_list[idx]
                    f = a_rf * y1_fast + om_rf * v
                    y1_fast = v if v > f else f
                    y_l = a_att * y_l + om_att * y1_fast
                    out_gr[idx] = y_l
                    u = up_list[idx]
                    up_s = a_ui * up_s + om_ui * u if u > up_s else a_uo * up_s + om_uo * u
                    out_up[idx] = up_s
                y1_slow = y1_fast

            self.__m_y1_fast = y1_fast
            self.__m_y1_slow = y1_slow
            self.__m_y_l = y_l
            self.__m_up_smooth = up_s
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

