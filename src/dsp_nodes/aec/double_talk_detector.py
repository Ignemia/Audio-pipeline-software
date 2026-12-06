"""AEC double talk detector."""

import math

import numpy as np

from src.dsp_math import (
    DspConstants,
    DspPrimitiveConstants,
    OnePoleSmoother,
)
from src.dsp_nodes.aec.constants import AecConstants


class DoubleTalkDetector:
    """Combines Geigel tail-max energy ratio and un-gated echo/ref coherence to protect speech
    cleanly.
    """

    def __init__(self, sensitivity: float = AecConstants.DEFAULT_DTD_SENS) -> None:
        self._sensitivity: float = float(sensitivity)
        self._ref_tail_window: np.ndarray = np.zeros(AecConstants.DTD_TAIL_BLOCKS, dtype=np.float32)
        self._tail_head: int = 0
        self._mic_energy_smooth: float = DspConstants.ZERO
        self._echo_energy_smooth: float = DspConstants.ZERO
        self._corr_smooth: float = DspConstants.UNITY
        self._path_gain_est: float = DspConstants.UNITY
        self._hold_blocks: int = 0
        self._is_dtd: bool = False
        self._alpha_dtd: float = AecConstants.DTD_MAX_ALPHA

    def set_sensitivity(self, sensitivity: float) -> bool:
        """Set double-talk protection sensitivity in [0.10, 0.90]."""
        self._sensitivity = max(
            AecConstants.MIN_DTD_SENS,
            min(AecConstants.MAX_DTD_SENS, float(sensitivity)),
        )
        return True

    def is_double_talk(self) -> bool:
        """Return True when near-end vocal talk was detected over speaker echo."""
        return self._is_dtd

    def get_path_gain_estimate(self) -> float:
        """Return tracked acoustic + input-trim echo-path power gain (>= 1.0)."""
        return self._path_gain_est

    def reset(self) -> bool:
        """Reset energy trackers, adaptive path gain, and hold counter."""
        self._ref_tail_window.fill(DspConstants.ZERO)
        self._tail_head = 0
        self._mic_energy_smooth = DspConstants.ZERO
        self._echo_energy_smooth = DspConstants.ZERO
        self._corr_smooth = DspConstants.UNITY
        self._path_gain_est = DspConstants.UNITY
        self._hold_blocks = 0
        self._is_dtd = False
        self._alpha_dtd = AecConstants.DTD_MAX_ALPHA
        return True

    def evaluate(
        self,
        mic_blk: np.ndarray,
        ref_blk: np.ndarray,
        echo_est_blk: np.ndarray,
        has_ref: bool,
        erle_db: float = DspConstants.ZERO,
    ) -> float:
        """Compute adaptation scaling alpha_dtd in [0.0, 1.0] with gain-invariant echo tracking."""
        n_spl = float(max(1, int(mic_blk.shape[0])))
        e_mic = float(np.mean(np.square(mic_blk, dtype=np.float32)))
        e_ref = float(np.mean(np.square(ref_blk, dtype=np.float32)))
        e_echo = float(np.mean(np.square(echo_est_blk, dtype=np.float32)))

        self._tail_head = (self._tail_head + 1) % int(self._ref_tail_window.shape[0])
        self._ref_tail_window[self._tail_head] = e_ref
        max_ref_tail = float(np.max(self._ref_tail_window))
        e_smooth = AecConstants.DTD_ENERGY_SMOOTH
        self._mic_energy_smooth = OnePoleSmoother.s_Blend(self._mic_energy_smooth, e_mic, e_smooth)
        self._echo_energy_smooth = OnePoleSmoother.s_Blend(
            self._echo_energy_smooth, e_echo, e_smooth
        )

        if not has_ref or max_ref_tail < AecConstants.DTD_MIN_REF_ENERGY:
            self._is_dtd = False
            self._hold_blocks = 0
            self._alpha_dtd = AecConstants.DTD_MIN_ALPHA
            return self._alpha_dtd

        # Stage 1: Gain-adaptive Geigel excess ratio over full 256 ms speaker delay tail.
        # Only during true cold-start (before foreground has any learned echo energy) allow
        # generous acoustic+trim gain headroom so +5..+10 dB mic trim never freezes shadow AEC.
        _ = erle_db
        geigel_gain_cap = (
            AecConstants.DTD_GEIGEL_BASE - AecConstants.DTD_GEIGEL_SLOPE * self._sensitivity
        )
        has_learned_echo = self._echo_energy_smooth > AecConstants.DTD_MIN_ECHO_ENERGY
        effective_geigel_cap = geigel_gain_cap * self._path_gain_est
        if not has_learned_echo:
            effective_geigel_cap = max(effective_geigel_cap, AecConstants.DTD_COLD_START_GAIN_CAP)
        dtd_trigger = e_mic > effective_geigel_cap * max_ref_tail

        # Stage 2: Gain-invariant echo coherence + adaptive acoustic path gain tracking
        if has_learned_echo and e_mic > AecConstants.DTD_MIN_MIC_ENERGY:
            denom = (
                math.sqrt(e_mic * max(e_echo, DspPrimitiveConstants.EPSILON))
                + DspPrimitiveConstants.EPSILON
            )
            inst_corr = abs(float(np.dot(mic_blk, echo_est_blk))) / (denom * n_spl)
            c_smooth = AecConstants.DTD_CORR_SMOOTH
            self._corr_smooth = OnePoleSmoother.s_Blend(
                self._corr_smooth,
                min(DspConstants.UNITY, inst_corr),
                c_smooth,
            )
            min_corr = AecConstants.DTD_CORR_BASE + AecConstants.DTD_CORR_SLOPE * self._sensitivity
            excess_ratio = AecConstants.DTD_EXCESS_BASE - self._sensitivity
            echo_dominated = (
                inst_corr >= min_corr
                and self._mic_energy_smooth <= excess_ratio * self._echo_energy_smooth
            )
            if echo_dominated:
                inst_path_gain = self._echo_energy_smooth / max(
                    max_ref_tail,
                    AecConstants.DTD_MIN_REF_ENERGY,
                )
                clamped_gain = max(
                    DspConstants.UNITY,
                    min(AecConstants.DTD_MAX_PATH_GAIN, inst_path_gain),
                )
                p_s = (
                    AecConstants.DTD_PATH_GAIN_UP_SMOOTH
                    if clamped_gain > self._path_gain_est
                    else AecConstants.DTD_PATH_GAIN_DOWN_SMOOTH
                )
                self._path_gain_est = OnePoleSmoother.s_Blend(
                    self._path_gain_est, clamped_gain, p_s
                )
                # Correlated echo explains mic energy -> do not let raw Geigel cap freeze adaptation
                dtd_trigger = False
            elif (
                not dtd_trigger
                and self._mic_energy_smooth > excess_ratio * self._echo_energy_smooth
                and self._corr_smooth < min_corr
            ):
                dtd_trigger = True

        if dtd_trigger:
            self._hold_blocks = AecConstants.DTD_HOLD_BLOCKS
            self._is_dtd = True
            self._alpha_dtd = AecConstants.DTD_MIN_ALPHA
        elif self._hold_blocks > 0:
            self._hold_blocks -= 1
            self._is_dtd = True
            self._alpha_dtd = AecConstants.DTD_HOLD_ALPHA
        else:
            self._is_dtd = False
            self._alpha_dtd = AecConstants.DTD_MAX_ALPHA

        return self._alpha_dtd
