"""GATE noise gate state machine."""

import numpy as np

from src.dsp_math import DspConstants
from src.dsp_core import (
    DspBaseConstants,
)
from src.dsp_math import (
    DspUnitConverter,
)
from src.dsp_nodes.gate.modes import GateState
from src.dsp_nodes.gate.constants import GateConstants


class NoiseGateStateMachine:
    """Sample-accurate 5-state hysteresis Noise Gate envelope generator."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        attack_ms: float = GateConstants.DEFAULT_ATTACK_MS,
        hold_ms: float = GateConstants.DEFAULT_HOLD_MS,
        release_ms: float = GateConstants.DEFAULT_RELEASE_MS,
        floor_db: float = GateConstants.DEFAULT_FLOOR_DB,
    ) -> None:
        self._sample_rate: int = sample_rate
        self._alpha_atk: float = DspConstants.ZERO
        self._alpha_rel: float = DspConstants.ZERO
        self._hold_samples: int = 0
        self._floor_linear: float = DspConstants.ZERO
        self._state: GateState = GateState.CLOSED
        self._gain: float = DspConstants.ZERO
        self._hold_remaining: int = 0
        self.configure_ballistics(
            sample_rate=sample_rate,
            attack_ms=attack_ms,
            hold_ms=hold_ms,
            release_ms=release_ms,
            floor_db=floor_db,
        )
        self._gain = self._floor_linear

    def configure_ballistics(
        self,
        sample_rate: int,
        attack_ms: float,
        hold_ms: float,
        release_ms: float,
        floor_db: float,
    ) -> bool:
        """Update attack/release coefficients, hold sample count, and linear attenuation floor."""
        sr = max(DspBaseConstants.MIN_SAMPLE_RATE, int(sample_rate))
        self._sample_rate = sr
        self._alpha_atk = DspUnitConverter.time_ms_to_coeff(float(attack_ms), sr)
        self._alpha_rel = DspUnitConverter.time_ms_to_coeff(float(release_ms), sr)
        self._hold_samples = max(
            0,
            int(round(float(hold_ms) * float(sr) / DspConstants.MS_PER_SEC)),
        )
        if float(floor_db) <= GateConstants.MUTE_SNAP_DB:
            self._floor_linear = DspConstants.ZERO
        else:
            self._floor_linear = DspUnitConverter.db_to_linear(float(floor_db))
        if self._state == GateState.CLOSED:
            self._gain = self._floor_linear
        return True

    def compute_gain_envelope(
        self,
        env_db: np.ndarray,
        open_db: float,
        close_db: float,
        out_gain: np.ndarray,
        count: int,
    ) -> GateState:
        """Generate per-sample linear gain envelope into out_gain[:count] and return end state."""
        if count <= 0:
            return self._state

        close_eff = open_db if open_db < close_db else close_db
        env_view = env_db[:count]
        out_view = out_gain[:count]

        if self._state == GateState.CLOSED and float(np.max(env_view)) < open_db:
            self._gain = self._floor_linear
            out_view.fill(np.float32(self._floor_linear))
            return GateState.CLOSED

        if self._state == GateState.OPEN and float(np.min(env_view)) >= close_eff:
            self._gain = DspConstants.UNITY
            out_view.fill(np.float32(DspConstants.UNITY))
            return GateState.OPEN

        state = self._state
        gain = self._gain
        hold_rem = self._hold_remaining
        alpha_atk = self._alpha_atk
        one_minus_atk = DspConstants.UNITY - alpha_atk
        alpha_rel = self._alpha_rel
        one_minus_rel = DspConstants.UNITY - alpha_rel
        hold_total = self._hold_samples
        floor_lin = self._floor_linear
        open_snap = GateConstants.OPEN_SNAP_GAIN
        close_eps = GateConstants.CLOSE_SNAP_EPSILON
        unity = DspConstants.UNITY

        for idx in range(count):
            lvl = float(env_view[idx])
            if state == GateState.CLOSED:
                if lvl >= open_db:
                    state = GateState.ATTACK
                    gain = alpha_atk * gain + one_minus_atk * unity
                    if gain >= open_snap:
                        gain = unity
                        state = GateState.OPEN
                else:
                    gain = floor_lin
            elif state == GateState.ATTACK:
                if lvl < close_eff:
                    state = GateState.RELEASE
                    gain = alpha_rel * gain + one_minus_rel * floor_lin
                    if abs(gain - floor_lin) <= close_eps:
                        gain = floor_lin
                        state = GateState.CLOSED
                else:
                    gain = alpha_atk * gain + one_minus_atk * unity
                    if gain >= open_snap:
                        gain = unity
                        state = GateState.OPEN
            elif state == GateState.OPEN:
                if lvl < close_eff:
                    if hold_total > 0:
                        state = GateState.HOLD
                        hold_rem = hold_total - 1
                        gain = unity
                    else:
                        state = GateState.RELEASE
                        gain = alpha_rel * gain + one_minus_rel * floor_lin
                        if abs(gain - floor_lin) <= close_eps:
                            gain = floor_lin
                            state = GateState.CLOSED
                else:
                    gain = unity
            elif state == GateState.HOLD:
                if lvl >= open_db:
                    state = GateState.OPEN
                    hold_rem = 0
                    gain = unity
                elif hold_rem > 0:
                    hold_rem -= 1
                    gain = unity
                else:
                    state = GateState.RELEASE
                    gain = alpha_rel * gain + one_minus_rel * floor_lin
                    if abs(gain - floor_lin) <= close_eps:
                        gain = floor_lin
                        state = GateState.CLOSED
            else:
                if lvl >= open_db:
                    state = GateState.ATTACK
                    gain = alpha_atk * gain + one_minus_atk * unity
                    if gain >= open_snap:
                        gain = unity
                        state = GateState.OPEN
                else:
                    gain = alpha_rel * gain + one_minus_rel * floor_lin
                    if abs(gain - floor_lin) <= close_eps:
                        gain = floor_lin
                        state = GateState.CLOSED

            out_view[idx] = np.float32(gain)

        self._state = state
        self._gain = gain
        self._hold_remaining = hold_rem
        return state

    def get_state(self) -> GateState:
        """Return current gate state."""
        return self._state

    def get_current_gain(self) -> float:
        """Return current linear gain scalar."""
        return self._gain

    def get_floor_linear(self) -> float:
        """Return configured linear attenuation floor."""
        return self._floor_linear

    def get_hold_remaining_samples(self) -> int:
        """Return remaining hold countdown in samples."""
        return self._hold_remaining

    def is_open(self) -> bool:
        """Return True when gate is in ATTACK, OPEN, or HOLD."""
        return self._state in (GateState.ATTACK, GateState.OPEN, GateState.HOLD)

    def reset(self) -> bool:
        """Reset state machine cleanly to CLOSED at configured floor."""
        self._state = GateState.CLOSED
        self._gain = self._floor_linear
        self._hold_remaining = 0
        return True
