"""Log-domain Smooth Decoupled Peak Detector with charge-form PDR & upward safety ballistics.

References:
- [CL-1] Giannoulis, Massberg & Reiss (2012 JAES), Smooth Decoupled Peak Detector
- docs/dsp_research/compressor_node_validation.md (§3.1 charge-form PDR correction)
"""

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math import DspConstants, DspUnitConverter
from src.dsp_nodes.compressor.constants import CompressorConstants


class CompressorBallisticsSmoother:
    """Dual-stage charge-form PDR downward smoother paired with 80/10 ms upward safety smoother."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        attack_ms: float = CompressorConstants.DEFAULT_ATTACK_MS,
        release_ms: float = CompressorConstants.DEFAULT_RELEASE_MS,
        auto_release: bool = CompressorConstants.DEFAULT_AUTO_RELEASE,
    ) -> None:
        self._sample_rate: int = sample_rate
        self._auto_release: bool = auto_release
        self._a_att: float = DspConstants.ZERO
        self._a_rel_fast: float = DspConstants.ZERO
        self._a_rel_slow: float = DspConstants.ZERO
        self._a_charge: float = DspConstants.ZERO
        self._a_up_in: float = DspConstants.ZERO
        self._a_up_out: float = DspConstants.ZERO
        self._y1_fast: float = DspConstants.ZERO
        self._y1_slow: float = DspConstants.ZERO
        self._y_l: float = DspConstants.ZERO
        self._up_smooth: float = DspConstants.ZERO
        self.configure(
            sample_rate=sample_rate,
            attack_ms=attack_ms,
            release_ms=release_ms,
            auto_release=auto_release,
        )

    def configure(
        self,
        sample_rate: int,
        attack_ms: float,
        release_ms: float,
        auto_release: bool,
    ) -> bool:
        """Compute one-pole attack, fast/slow PDR, charge, and upward safety coefficients."""
        if sample_rate <= 0:
            return False
        self._sample_rate = sample_rate
        self._auto_release = auto_release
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
        self._a_att = DspUnitConverter.time_ms_to_coeff(att, sample_rate)
        self._a_rel_fast = DspUnitConverter.time_ms_to_coeff(rel, sample_rate)
        self._a_rel_slow = DspUnitConverter.time_ms_to_coeff(slow_ms, sample_rate)
        self._a_charge = DspUnitConverter.time_ms_to_coeff(charge_ms, sample_rate)
        self._a_up_in = DspUnitConverter.time_ms_to_coeff(
            CompressorConstants.UPWARD_ATTACK_IN_MS, sample_rate
        )
        self._a_up_out = DspUnitConverter.time_ms_to_coeff(
            CompressorConstants.UPWARD_RELEASE_OUT_MS, sample_rate
        )
        return True

    def smooth_into(
        self,
        gr_target: np.ndarray,
        up_target: np.ndarray,
        out_gr: np.ndarray,
        out_up: np.ndarray,
        n: int,
    ) -> bool:
        """Smooth downward GR (>= 0) and upward boost (>= 0) into out_gr[:n] and out_up[:n]."""
        if n <= 0:
            return True
        gr_list = gr_target[:n].tolist()
        up_list = up_target[:n].tolist()

        y1_fast = self._y1_fast
        y1_slow = self._y1_slow
        y_l = self._y_l
        up_s = self._up_smooth

        a_att = self._a_att
        om_att = DspConstants.UNITY - a_att
        a_rf = self._a_rel_fast
        om_rf = DspConstants.UNITY - a_rf
        a_rs = self._a_rel_slow
        om_rs = DspConstants.UNITY - a_rs
        a_ch = self._a_charge
        om_ch = DspConstants.UNITY - a_ch
        a_ui = self._a_up_in
        om_ui = DspConstants.UNITY - a_ui
        a_uo = self._a_up_out
        om_uo = DspConstants.UNITY - a_uo

        if self._auto_release:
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

        self._y1_fast = y1_fast
        self._y1_slow = y1_slow
        self._y_l = y_l
        self._up_smooth = up_s
        return True

    def reset(self) -> bool:
        """Zero out fast/slow release, attack, and upward boost envelope states."""
        self._y1_fast = DspConstants.ZERO
        self._y1_slow = DspConstants.ZERO
        self._y_l = DspConstants.ZERO
        self._up_smooth = DspConstants.ZERO
        return True
