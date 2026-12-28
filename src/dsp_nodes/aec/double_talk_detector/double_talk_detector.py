"""Geigel + echo-coherence double-talk detector for PBFDAF AEC."""

import math

import numpy as np

from src.dsp_math import (
    DspConstants,
    DspPrimitiveConstants,
    LevelMeter,
    OnePoleSmoother,
)
from src.dsp_nodes.aec.aec_constants import AecConstants


class DoubleTalkDetector:
    """Combines Geigel tail-max ratio and echo/ref coherence to protect near-end speech."""

    def __init__(self, sensitivity: float = AecConstants.DEFAULT_DTD_SENS) -> None:
        """Initialize double-talk energy trackers and adaptive path gain estimator."""
        try:
            self.__m_sensitivity: float = float(sensitivity)
            self.__m_ref_tail_window: np.ndarray = np.zeros(
                AecConstants.DTD_TAIL_BLOCKS, dtype=np.float32
            )
            self.__m_tail_head: int = 0
            self.__m_mic_energy_smooth: float = DspConstants.ZERO
            self.__m_echo_energy_smooth: float = DspConstants.ZERO
            self.__m_corr_smooth: float = DspConstants.UNITY
            self.__m_path_gain_est: float = DspConstants.UNITY
            self.__m_hold_blocks: int = 0
            self.__m_is_dtd: bool = False
            self.__m_alpha_dtd: float = AecConstants.DTD_MAX_ALPHA
        except Exception as exc:
            raise RuntimeError(f"Failed initializing DoubleTalkDetector: {exc}") from exc
        finally:
            pass

    def m_set_sensitivity(self, sensitivity: float) -> bool:
        """Set double-talk protection sensitivity in [0.10, 0.90]."""
        try:
            self.__m_sensitivity = max(
                AecConstants.MIN_DTD_SENS,
                min(AecConstants.MAX_DTD_SENS, float(sensitivity)),
            )
            return True
        except Exception:
            return False
        finally:
            pass

    def m_is_double_talk(self) -> bool:
        """Return True when near-end vocal talk was detected over speaker echo."""
        try:
            return self.__m_is_dtd
        except Exception:
            return False
        finally:
            pass

    def m_get_path_gain_estimate(self) -> float:
        """Return tracked acoustic + input-trim echo-path power gain (>= 1.0)."""
        try:
            return self.__m_path_gain_est
        except Exception:
            return DspConstants.UNITY
        finally:
            pass

    def m_reset(self) -> bool:
        """Reset energy trackers, adaptive path gain, and hold counter."""
        try:
            self.__m_path_gain_est = DspConstants.UNITY
            return self.m_clear_history()
        except Exception:
            return False
        finally:
            pass

    def m_clear_history(self) -> bool:
        """Forget block energies and the hold; keep the learned echo path gain."""
        try:
            self.__m_ref_tail_window.fill(DspConstants.ZERO)
            self.__m_tail_head = 0
            self.__m_mic_energy_smooth = DspConstants.ZERO
            self.__m_echo_energy_smooth = DspConstants.ZERO
            self.__m_corr_smooth = DspConstants.UNITY
            self.__m_hold_blocks = 0
            self.__m_is_dtd = False
            self.__m_alpha_dtd = AecConstants.DTD_MAX_ALPHA
            return True
        except Exception:
            return False
        finally:
            pass

    def m_evaluate(
        self,
        mic_blk: np.ndarray,
        ref_blk: np.ndarray,
        echo_est_blk: np.ndarray,
        has_ref: bool,
        erle_db: float = DspConstants.ZERO,
    ) -> float:
        """Compute adaptation scaling alpha_dtd in [0.0, 1.0] with gain-invariant echo tracking."""
        try:
            _ = erle_db
            n_spl = float(max(1, int(mic_blk.shape[0])))
            e_mic = LevelMeter.s_Power(mic_blk)
            e_ref = LevelMeter.s_Power(ref_blk)
            e_echo = LevelMeter.s_Power(echo_est_blk)

            self.__m_tail_head = (self.__m_tail_head + 1) % int(
                self.__m_ref_tail_window.shape[0]
            )
            self.__m_ref_tail_window[self.__m_tail_head] = e_ref
            max_ref_tail = float(np.max(self.__m_ref_tail_window))
            e_smooth = AecConstants.DTD_ENERGY_SMOOTH
            self.__m_mic_energy_smooth = OnePoleSmoother.s_Blend(
                self.__m_mic_energy_smooth, e_mic, e_smooth
            )
            self.__m_echo_energy_smooth = OnePoleSmoother.s_Blend(
                self.__m_echo_energy_smooth, e_echo, e_smooth
            )

            if not has_ref or max_ref_tail < AecConstants.DTD_MIN_REF_ENERGY:
                self.__m_is_dtd = False
                self.__m_hold_blocks = 0
                self.__m_alpha_dtd = AecConstants.DTD_MIN_ALPHA
                return self.__m_alpha_dtd

            geigel_gain_cap = (
                AecConstants.DTD_GEIGEL_BASE - AecConstants.DTD_GEIGEL_SLOPE * self.__m_sensitivity
            )
            has_learned_echo = self.__m_echo_energy_smooth > AecConstants.DTD_MIN_ECHO_ENERGY
            effective_geigel_cap = geigel_gain_cap * self.__m_path_gain_est
            if not has_learned_echo:
                effective_geigel_cap = max(
                    effective_geigel_cap, AecConstants.DTD_COLD_START_GAIN_CAP
                )
            dtd_trigger = e_mic > effective_geigel_cap * max_ref_tail

            if has_learned_echo and e_mic > AecConstants.DTD_MIN_MIC_ENERGY:
                denom = (
                    math.sqrt(e_mic * max(e_echo, DspPrimitiveConstants.EPSILON))
                    + DspPrimitiveConstants.EPSILON
                )
                inst_corr = abs(float(np.dot(mic_blk, echo_est_blk))) / (denom * n_spl)
                self.__m_corr_smooth = OnePoleSmoother.s_Blend(
                    self.__m_corr_smooth,
                    min(DspConstants.UNITY, inst_corr),
                    AecConstants.DTD_CORR_SMOOTH,
                )
                min_corr = (
                    AecConstants.DTD_CORR_BASE
                    + AecConstants.DTD_CORR_SLOPE * self.__m_sensitivity
                )
                excess_ratio = AecConstants.DTD_EXCESS_BASE - self.__m_sensitivity
                echo_dominated = (
                    inst_corr >= min_corr
                    and self.__m_mic_energy_smooth <= excess_ratio * self.__m_echo_energy_smooth
                )
                if echo_dominated:
                    inst_path_gain = self.__m_echo_energy_smooth / max(
                        max_ref_tail,
                        AecConstants.DTD_MIN_REF_ENERGY,
                    )
                    clamped_gain = max(
                        DspConstants.UNITY,
                        min(AecConstants.DTD_MAX_PATH_GAIN, inst_path_gain),
                    )
                    p_s = (
                        AecConstants.DTD_PATH_GAIN_UP_SMOOTH
                        if clamped_gain > self.__m_path_gain_est
                        else AecConstants.DTD_PATH_GAIN_DOWN_SMOOTH
                    )
                    self.__m_path_gain_est = OnePoleSmoother.s_Blend(
                        self.__m_path_gain_est, clamped_gain, p_s
                    )
                    dtd_trigger = False
                elif (
                    not dtd_trigger
                    and self.__m_mic_energy_smooth > excess_ratio * self.__m_echo_energy_smooth
                    and self.__m_corr_smooth < min_corr
                ):
                    dtd_trigger = True

            if dtd_trigger:
                self.__m_hold_blocks = AecConstants.DTD_HOLD_BLOCKS
                self.__m_is_dtd = True
                self.__m_alpha_dtd = AecConstants.DTD_MIN_ALPHA
            elif self.__m_hold_blocks > 0:
                self.__m_hold_blocks -= 1
                self.__m_is_dtd = True
                self.__m_alpha_dtd = AecConstants.DTD_HOLD_ALPHA
            else:
                self.__m_is_dtd = False
                self.__m_alpha_dtd = AecConstants.DTD_MAX_ALPHA
            return self.__m_alpha_dtd
        except Exception as exc:
            raise RuntimeError(f"DoubleTalkDetector evaluation failed: {exc}") from exc
        finally:
            pass

