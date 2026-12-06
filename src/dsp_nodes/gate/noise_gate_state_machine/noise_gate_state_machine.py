"""Sample-accurate 5-state hysteresis Noise Gate envelope generator."""

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math import DspConstants, DspUnitConverter
from src.dsp_nodes.gate.enums import GateState
from src.dsp_nodes.gate.gate_constants import GateConstants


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
        """Initialize 5-state hysteresis gate FSM and ballistics."""
        try:
            self.m_sample_rate: int = sample_rate
            self.__m_alpha_atk: float = DspConstants.ZERO
            self.__m_alpha_rel: float = DspConstants.ZERO
            self.__m_hold_samples: int = 0
            self.__m_floor_linear: float = DspConstants.ZERO
            self.__m_state: GateState = GateState.CLOSED
            self.__m_gain: float = DspConstants.ZERO
            self.__m_hold_remaining: int = 0
            if not self.m_configure_ballistics(
                sample_rate=sample_rate,
                attack_ms=attack_ms,
                hold_ms=hold_ms,
                release_ms=release_ms,
                floor_db=floor_db,
            ):
                raise RuntimeError("Failed configuring NoiseGateStateMachine ballistics")
            self.__m_gain = self.__m_floor_linear
        except Exception as exc:
            raise RuntimeError(f"Failed initializing NoiseGateStateMachine: {exc}") from exc
        finally:
            pass

    def m_configure_ballistics(
        self,
        sample_rate: int,
        attack_ms: float,
        hold_ms: float,
        release_ms: float,
        floor_db: float,
    ) -> bool:
        """Update attack/release coefficients, hold sample count, and attenuation floor."""
        try:
            sr = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
            self.m_sample_rate = sr
            self.__m_alpha_atk = DspUnitConverter.s_TimeMsToCoeff(float(attack_ms), sr)
            self.__m_alpha_rel = DspUnitConverter.s_TimeMsToCoeff(float(release_ms), sr)
            self.__m_hold_samples = max(
                0,
                round(float(hold_ms) * float(sr) / DspConstants.MS_PER_SEC),
            )
            if float(floor_db) <= GateConstants.MUTE_SNAP_DB:
                self.__m_floor_linear = DspConstants.ZERO
            else:
                self.__m_floor_linear = DspUnitConverter.s_DbToLinear(float(floor_db))
            if self.__m_state == GateState.CLOSED:
                self.__m_gain = self.__m_floor_linear
            return True
        except Exception:
            return False
        finally:
            pass

    def m_compute_gain_envelope(
        self,
        env_db: np.ndarray,
        open_db: float,
        close_db: float,
        out_gain: np.ndarray,
        count: int,
    ) -> GateState:
        """Generate per-sample linear gain envelope into out_gain[:count] and return end state."""
        try:
            if count <= 0:
                return self.__m_state

            close_eff = open_db if open_db < close_db else close_db
            env_view = env_db[:count]
            out_view = out_gain[:count]

            if self.__m_state == GateState.CLOSED and float(np.max(env_view)) < open_db:
                self.__m_gain = self.__m_floor_linear
                out_view.fill(np.float32(self.__m_floor_linear))
                return GateState.CLOSED

            if self.__m_state == GateState.OPEN and float(np.min(env_view)) >= close_eff:
                self.__m_gain = DspConstants.UNITY
                out_view.fill(np.float32(DspConstants.UNITY))
                return GateState.OPEN

            state = self.__m_state
            gain = self.__m_gain
            hold_rem = self.__m_hold_remaining
            alpha_atk = self.__m_alpha_atk
            one_minus_atk = DspConstants.UNITY - alpha_atk
            alpha_rel = self.__m_alpha_rel
            one_minus_rel = DspConstants.UNITY - alpha_rel
            hold_total = self.__m_hold_samples
            floor_lin = self.__m_floor_linear
            open_snap = GateConstants.OPEN_SNAP_GAIN
            close_eps = GateConstants.CLOSE_SNAP_EPSILON
            unity = DspConstants.UNITY

            for idx in range(count):
                lvl = float(env_view[idx])
                if state in (GateState.CLOSED, GateState.RELEASE) and lvl >= open_db:
                    state = GateState.ATTACK
                    gain = alpha_atk * gain + one_minus_atk * unity
                    if gain >= open_snap:
                        gain = unity
                        state = GateState.OPEN
                elif state == GateState.CLOSED:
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
                    gain = alpha_rel * gain + one_minus_rel * floor_lin
                    if abs(gain - floor_lin) <= close_eps:
                        gain = floor_lin
                        state = GateState.CLOSED
                out_view[idx] = np.float32(gain)

            self.__m_state = state
            self.__m_gain = gain
            self.__m_hold_remaining = hold_rem
            return state
        except Exception as exc:
            raise RuntimeError(f"NoiseGateStateMachine envelope failed: {exc}") from exc
        finally:
            pass

    def m_get_state(self) -> GateState:
        """Return current gate state."""
        try:
            return self.__m_state
        except Exception:
            return GateState.CLOSED
        finally:
            pass

    def m_get_current_gain(self) -> float:
        """Return current linear gain scalar."""
        try:
            return self.__m_gain
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    def m_get_floor_linear(self) -> float:
        """Return configured linear attenuation floor."""
        try:
            return self.__m_floor_linear
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    def m_get_hold_remaining_samples(self) -> int:
        """Return remaining hold countdown in samples."""
        try:
            return self.__m_hold_remaining
        except Exception:
            return 0
        finally:
            pass

    def m_is_open(self) -> bool:
        """Return True when gate is in ATTACK, OPEN, or HOLD."""
        try:
            return self.__m_state in (GateState.ATTACK, GateState.OPEN, GateState.HOLD)
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Reset state machine cleanly to CLOSED at configured floor."""
        try:
            self.__m_state = GateState.CLOSED
            self.__m_gain = self.__m_floor_linear
            self.__m_hold_remaining = 0
            return True
        except Exception:
            return False
        finally:
            pass

