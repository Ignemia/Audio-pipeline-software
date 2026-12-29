"""Four-state hysteretic speech decision FSM stepped once per detector hop."""

import math

from src.dsp_core import VoiceActivityState
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants


class SpeechGateStateMachine:
    """SILENT -> ONSET_DEBOUNCE -> ACTIVE -> HANGOVER with min-hold and hangover timers."""

    def __init__(self) -> None:
        """Start SILENT: the default thresholds, all timers zero until m_configure."""
        try:
            self.__m_on_threshold: float = SpeechGateConstants.DEFAULT_ON_THRESH
            self.__m_off_threshold: float = SpeechGateConstants.DEFAULT_OFF_THRESH
            self.__m_onset_ms: float = 0.0
            self.__m_min_hold_ms: float = 0.0
            self.__m_hangover_ms: float = 0.0
            self.__m_state: VoiceActivityState = VoiceActivityState.SILENT
            self.__m_onset_elapsed_ms: float = 0.0
            self.__m_active_elapsed_ms: float = 0.0
            self.__m_hang_elapsed_ms: float = 0.0
        except Exception as exc:
            raise RuntimeError("Failed to initialize SpeechGateStateMachine") from exc
        finally:
            pass

    def m_configure(
        self,
        on_threshold: float,
        off_threshold: float,
        onset_ms: float,
        min_hold_ms: float,
        hangover_ms: float,
    ) -> bool:
        """Set thresholds (off is clamped <= on) and timers; keeps the current state."""
        try:
            self.__m_on_threshold = float(on_threshold)
            self.__m_off_threshold = min(float(off_threshold), self.__m_on_threshold)
            self.__m_onset_ms = max(0.0, float(onset_ms))
            self.__m_min_hold_ms = max(0.0, float(min_hold_ms))
            self.__m_hangover_ms = max(0.0, float(hangover_ms))
            return True
        except Exception:
            return False
        finally:
            pass

    def m_step(self, p_hat: float, hop_ms: float) -> VoiceActivityState:
        """Advance one hop of hop_ms with smoothed probability p_hat (NaN/inf -> 0).

        An open gate closes only on a hop below the off threshold: from there up it is speech.
        """
        try:
            probability = p_hat if math.isfinite(p_hat) and p_hat > 0.0 else 0.0
            state = self.__m_state
            if state == VoiceActivityState.SILENT:
                if probability >= self.__m_on_threshold:
                    self.__m_onset_elapsed_ms = hop_ms
                    self.__m_enter_onset_or_active()
            elif state == VoiceActivityState.ONSET_DEBOUNCE:
                if probability < self.__m_on_threshold:
                    self.__m_state = VoiceActivityState.SILENT
                else:
                    self.__m_onset_elapsed_ms += hop_ms
                    self.__m_enter_onset_or_active()
            elif state == VoiceActivityState.ACTIVE:
                self.__m_active_elapsed_ms += hop_ms
                held = self.__m_active_elapsed_ms >= self.__m_min_hold_ms
                if probability < self.__m_off_threshold and held:
                    self.__m_hang_elapsed_ms = 0.0
                    self.__m_state = VoiceActivityState.HANGOVER
                    self.__m_expire_hangover()
            elif probability >= self.__m_on_threshold:
                self.__m_active_elapsed_ms = 0.0
                self.__m_state = VoiceActivityState.ACTIVE
            else:
                self.__m_hang_elapsed_ms += hop_ms
                if probability < self.__m_off_threshold:
                    self.__m_expire_hangover()
            return self.__m_state
        except Exception as exc:
            raise RuntimeError("Stepping the speech gate state failed") from exc
        finally:
            pass

    def __m_enter_onset_or_active(self) -> bool:
        """Open once the onset debounce has accumulated onsetMs (0 -> immediately)."""
        try:
            if self.__m_onset_elapsed_ms >= self.__m_onset_ms:
                self.__m_active_elapsed_ms = 0.0
                self.__m_state = VoiceActivityState.ACTIVE
            else:
                self.__m_state = VoiceActivityState.ONSET_DEBOUNCE
            return True
        except Exception as exc:
            raise RuntimeError("Entering speech failed") from exc
        finally:
            pass

    def __m_expire_hangover(self) -> bool:
        """Close when the hangover timer reached hangoverMs."""
        try:
            if self.__m_hang_elapsed_ms >= self.__m_hangover_ms:
                self.__m_state = VoiceActivityState.SILENT
            return True
        except Exception as exc:
            raise RuntimeError("Leaving speech failed") from exc
        finally:
            pass

    def m_get_state(self) -> VoiceActivityState:
        """Return the current phase."""
        try:
            return self.__m_state
        except Exception:
            return VoiceActivityState.SILENT
        finally:
            pass

    def m_is_open(self) -> bool:
        """ACTIVE and HANGOVER keep the gate open."""
        try:
            return self.__m_state in (VoiceActivityState.ACTIVE, VoiceActivityState.HANGOVER)
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Return to SILENT and clear every timer."""
        try:
            self.__m_state = VoiceActivityState.SILENT
            self.__m_onset_elapsed_ms = 0.0
            self.__m_active_elapsed_ms = 0.0
            self.__m_hang_elapsed_ms = 0.0
            return True
        except Exception:
            return False
        finally:
            pass
