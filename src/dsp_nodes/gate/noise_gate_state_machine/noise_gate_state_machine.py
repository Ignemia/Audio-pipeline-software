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
            self.__m_alpha_atk: float = DspConstants.ZERO
            self.__m_alpha_rel: float = DspConstants.ZERO
            self.__m_hold_samples: int = 0
            self.__m_floor_linear: float = DspConstants.ZERO
            self.__m_state: GateState = GateState.CLOSED
            self.__m_gain: float = DspConstants.ZERO
            self.__m_hold_remaining: int = 0
            self.__m_has_run: bool = False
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
        """Update attack/release coefficients, hold sample count, and attenuation floor.

        Once sound has run, the gain of a shut gate glides to a new floor with the release time.
        """
        try:
            rate_hz = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
            self.__m_alpha_atk = DspUnitConverter.s_TimeMsToCoeff(float(attack_ms), rate_hz)
            self.__m_alpha_rel = DspUnitConverter.s_TimeMsToCoeff(float(release_ms), rate_hz)
            self.__m_hold_samples = DspUnitConverter.s_MsToSamples(hold_ms, rate_hz)
            if float(floor_db) <= GateConstants.MUTE_SNAP_DB:
                self.__m_floor_linear = DspConstants.ZERO
            else:
                self.__m_floor_linear = DspUnitConverter.s_DbToLinear(float(floor_db))
            if not self.__m_has_run:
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
        """Generate per-sample linear gain envelope into out_gain[:count] and return end state.

        close_db is at most open_db, as AmbientNoiseFloorTracker gives it.
        """
        try:
            if count <= 0:
                return self.__m_state

            env_view = env_db[:count]
            out_view = out_gain[:count]
            floor_lin = self.__m_floor_linear
            self.__m_has_run = True
            if self.__m_state == GateState.CLOSED and self.__m_gain != floor_lin:
                self.__m_state = GateState.RELEASE  # the floor was moved: glide to it

            if self.__m_state == GateState.CLOSED and float(np.max(env_view)) < open_db:
                out_view.fill(np.float32(floor_lin))
                return GateState.CLOSED

            if self.__m_state == GateState.OPEN and float(np.min(env_view)) >= close_db:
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
            open_snap = GateConstants.OPEN_SNAP_GAIN
            close_eps = GateConstants.CLOSE_SNAP_EPSILON
            unity = DspConstants.UNITY
            closed, attacking = GateState.CLOSED, GateState.ATTACK
            opened, holding = GateState.OPEN, GateState.HOLD
            releasing = GateState.RELEASE

            for idx, lvl in enumerate(env_view.tolist()):
                # First the state for this sample, then one ballistics step in that state.
                if state is opened:
                    if lvl < close_db:
                        if hold_total > 0:
                            state = holding
                            hold_rem = hold_total - 1
                        else:
                            state = releasing
                elif state is holding:
                    if lvl >= open_db or (lvl >= close_db and hold_rem >= hold_total - 1):
                        state = opened
                        hold_rem = 0
                    elif lvl >= close_db:  # the sound goes on: give back the time it was away
                        hold_rem += 1
                    elif hold_rem > 0:
                        hold_rem -= 1
                    else:
                        state = releasing
                elif state is attacking:
                    if lvl < close_db:
                        state = releasing
                elif lvl >= open_db:  # closed or releasing
                    state = attacking

                if state is attacking:
                    gain = alpha_atk * gain + one_minus_atk * unity
                    if gain >= open_snap:
                        gain = unity
                        state = opened
                elif state is releasing:
                    gain = alpha_rel * gain + one_minus_rel * floor_lin
                    if abs(gain - floor_lin) <= close_eps:
                        gain = floor_lin
                        state = closed
                elif state is closed:
                    gain = floor_lin
                else:  # open or hold
                    gain = unity
                out_view[idx] = gain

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
        """Reset state machine to CLOSED at configured floor."""
        try:
            self.__m_state = GateState.CLOSED
            self.__m_gain = self.__m_floor_linear
            self.__m_hold_remaining = 0
            self.__m_has_run = False
            return True
        except Exception:
            return False
        finally:
            pass

