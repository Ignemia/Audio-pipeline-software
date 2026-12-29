"""Geigel + echo-coherence double-talk detector for PBFDAF AEC."""

import math

import numpy as np

from src.dsp_math import (
    DspConstants,
    DspPrimitiveConstants,
    DspUnitConverter,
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
            self.__m_squares: np.ndarray = np.zeros(
                AecConstants.PBFDAF_BLOCK_SIZE, dtype=np.float32
            )
            self.__m_tail_head: int = 0
            self.__m_mic_energy_smooth: float = DspConstants.ZERO
            self.__m_echo_energy_smooth: float = DspConstants.ZERO
            self.__m_corr_smooth: float = DspConstants.UNITY
            self.__m_path_gain_est: float = DspConstants.UNITY
            self.__m_hold_blocks: int = 0
            self.__m_is_dtd: bool = False
        except Exception as exc:
            raise RuntimeError(f"Failed initializing DoubleTalkDetector: {exc}") from exc
        finally:
            pass

    def m_set_sensitivity(self, sensitivity: float) -> bool:
        """Set double-talk protection sensitivity in [0.10, 0.90]."""
        try:
            self.__m_sensitivity = DspUnitConverter.s_Clamp(
                float(sensitivity), AecConstants.MIN_DTD_SENS, AecConstants.MAX_DTD_SENS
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
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_track_energies(self, e_mic: float, e_ref: float, e_echo: float) -> float:
        """Smooth the block energies; return the loudest speaker block within the tail."""
        try:
            self.__m_tail_head = (self.__m_tail_head + 1) % int(self.__m_ref_tail_window.shape[0])
            self.__m_ref_tail_window[self.__m_tail_head] = e_ref
            smoothing = AecConstants.DTD_ENERGY_SMOOTH
            self.__m_mic_energy_smooth = OnePoleSmoother.s_Blend(
                self.__m_mic_energy_smooth, e_mic, smoothing
            )
            self.__m_echo_energy_smooth = OnePoleSmoother.s_Blend(
                self.__m_echo_energy_smooth, e_echo, smoothing
            )
            return float(np.max(self.__m_ref_tail_window))
        except Exception as exc:
            raise RuntimeError(f"Double-talk energies failed: {exc}") from exc
        finally:
            pass

    def __m_is_above_echo(self, e_mic: float, max_ref_tail: float, has_learned: bool) -> bool:
        """Geigel test: True when the microphone is louder than the echo can be."""
        try:
            gain_cap = (
                AecConstants.DTD_GEIGEL_BASE - AecConstants.DTD_GEIGEL_SLOPE * self.__m_sensitivity
            ) * self.__m_path_gain_est
            if not has_learned:
                gain_cap = max(gain_cap, AecConstants.DTD_COLD_START_GAIN_CAP)
            return e_mic > gain_cap * max_ref_tail
        except Exception as exc:
            raise RuntimeError(f"Double-talk level test failed: {exc}") from exc
        finally:
            pass

    def __m_check_coherence(
        self,
        mic_blk: np.ndarray,
        echo_est_blk: np.ndarray,
        e_mic: float,
        e_echo: float,
        max_ref_tail: float,
        is_above_echo: bool,
    ) -> bool:
        """Correct the level test by how alike microphone and echo estimate are."""
        try:
            denom = (
                math.sqrt(e_mic * max(e_echo, DspPrimitiveConstants.EPSILON))
                + DspPrimitiveConstants.EPSILON
            )
            count = float(max(1, int(mic_blk.shape[0])))
            likeness = abs(float(np.dot(mic_blk, echo_est_blk))) / (denom * count)
            self.__m_corr_smooth = OnePoleSmoother.s_Blend(
                self.__m_corr_smooth,
                min(DspConstants.UNITY, likeness),
                AecConstants.DTD_CORR_SMOOTH,
            )
            min_corr = (
                AecConstants.DTD_CORR_BASE + AecConstants.DTD_CORR_SLOPE * self.__m_sensitivity
            )
            excess_ratio = AecConstants.DTD_EXCESS_BASE - self.__m_sensitivity
            has_excess = self.__m_mic_energy_smooth > excess_ratio * self.__m_echo_energy_smooth
            if likeness >= min_corr and not has_excess:
                self.__m_learn_path_gain(max_ref_tail)
                return False
            return is_above_echo or (has_excess and self.__m_corr_smooth < min_corr)
        except Exception as exc:
            raise RuntimeError(f"Double-talk coherence failed: {exc}") from exc
        finally:
            pass

    def __m_learn_path_gain(self, max_ref_tail: float) -> bool:
        """Follow how loud the echo of the speaker is while only echo is heard."""
        try:
            path_gain = self.__m_echo_energy_smooth / max(
                max_ref_tail, AecConstants.DTD_MIN_REF_ENERGY
            )
            self.__m_path_gain_est = OnePoleSmoother.s_BlendRiseFall(
                self.__m_path_gain_est,
                DspUnitConverter.s_Clamp(
                    path_gain, DspConstants.UNITY, AecConstants.DTD_MAX_PATH_GAIN
                ),
                rising=AecConstants.DTD_PATH_GAIN_UP_SMOOTH,
                falling=AecConstants.DTD_PATH_GAIN_DOWN_SMOOTH,
            )
            return True
        except Exception as exc:
            raise RuntimeError(f"Echo path gain failed: {exc}") from exc
        finally:
            pass

    def __m_hold_decision(self, is_triggered: bool) -> bool:
        """Keep double talk for DTD_HOLD_BLOCKS after the last block that showed it."""
        try:
            if is_triggered:
                self.__m_hold_blocks = AecConstants.DTD_HOLD_BLOCKS
                return True
            if self.__m_hold_blocks <= 0:
                return False
            self.__m_hold_blocks -= 1
            return True
        except Exception as exc:
            raise RuntimeError(f"Double-talk hold failed: {exc}") from exc
        finally:
            pass

    def m_evaluate(
        self,
        mic_blk: np.ndarray,
        ref_blk: np.ndarray,
        echo_est_blk: np.ndarray,
        has_ref: bool,
    ) -> bool:
        """Return True for double talk on this block, with gain-invariant echo tracking."""
        try:
            e_mic = LevelMeter.s_Power(mic_blk, scratch=self.__m_squares)
            e_ref = LevelMeter.s_Power(ref_blk, scratch=self.__m_squares)
            e_echo = LevelMeter.s_Power(echo_est_blk, scratch=self.__m_squares)
            max_ref_tail = self.__m_track_energies(e_mic, e_ref, e_echo)
            if not has_ref or max_ref_tail < AecConstants.DTD_MIN_REF_ENERGY:
                self.__m_is_dtd = False
                self.__m_hold_blocks = 0
                return False
            has_learned = self.__m_echo_energy_smooth > AecConstants.DTD_MIN_ECHO_ENERGY
            is_triggered = self.__m_is_above_echo(e_mic, max_ref_tail, has_learned)
            if has_learned and e_mic > AecConstants.DTD_MIN_MIC_ENERGY:
                is_triggered = self.__m_check_coherence(
                    mic_blk, echo_est_blk, e_mic, e_echo, max_ref_tail, is_triggered
                )
            self.__m_is_dtd = self.__m_hold_decision(is_triggered)
            return self.__m_is_dtd
        except Exception as exc:
            raise RuntimeError(f"DoubleTalkDetector evaluation failed: {exc}") from exc
        finally:
            pass

