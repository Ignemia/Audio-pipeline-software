"""SpeechGateStateMachine: 4-state hysteretic FSM (plan section 5)."""

import math

from src.dsp_core import VoiceActivityState
from src.dsp_nodes.speech_gate import SpeechGateStateMachine

HOP_MS = 32.0


class TestSpeechGateStateMachine:
    """Transitions, hysteresis, min-hold, hangover timing, NaN safety."""

    @staticmethod
    def c_Make(
        on: float = 0.5,
        off: float = 0.35,
        onset: float = 0.0,
        hold: float = 0.0,
        hang: float = 300.0,
    ) -> tuple:
        """Build a configured FSM and return (fsm, VoiceActivityState enum)."""
        try:
            fsm = SpeechGateStateMachine()
            assert fsm.m_configure(on, off, onset, hold, hang)
            return fsm, VoiceActivityState
        except Exception:
            raise
        finally:
            pass

    def test_onset_zero_opens_immediately_on_first_high_hop(self) -> None:
        """With onsetMs = 0 (neural presets) SILENT -> ACTIVE within one hop."""
        try:
            fsm, S = self.c_Make()
            assert fsm.m_step(0.1, HOP_MS) == S.SILENT and not fsm.m_is_open()
            assert fsm.m_step(0.9, HOP_MS) == S.ACTIVE and fsm.m_is_open()
        except Exception:
            raise
        finally:
            pass

    def test_onset_debounce_rejects_short_burst_and_accepts_sustained(self) -> None:
        """onsetMs = 40 (heuristic presets): one 20 ms hop is rejected, three hops open."""
        try:
            fsm, S = self.c_Make(onset=40.0)
            assert fsm.m_step(0.9, 20.0) == S.ONSET_DEBOUNCE
            assert fsm.m_step(0.1, 20.0) == S.SILENT
            fsm.m_step(0.9, 20.0)
            fsm.m_step(0.9, 20.0)
            assert fsm.m_step(0.9, 20.0) == S.ACTIVE
        except Exception:
            raise
        finally:
            pass

    def test_hysteresis_band_holds_state(self) -> None:
        """Between off (0.35) and on (0.50) an ACTIVE gate stays ACTIVE and a SILENT gate stays."""
        try:
            fsm, S = self.c_Make()
            for _ in range(5):
                assert fsm.m_step(0.42, HOP_MS) == S.SILENT
            fsm.m_step(0.9, HOP_MS)
            for _ in range(20):
                assert fsm.m_step(0.42, HOP_MS) == S.ACTIVE
        except Exception:
            raise
        finally:
            pass

    def test_min_hold_blocks_early_release(self) -> None:
        """A drop below off before minHoldMs elapsed does not enter HANGOVER."""
        try:
            fsm, S = self.c_Make(hold=150.0)
            fsm.m_step(0.9, HOP_MS)
            assert fsm.m_step(0.1, HOP_MS) == S.ACTIVE
            for _ in range(5):
                fsm.m_step(0.1, HOP_MS)
            assert fsm.m_step(0.1, HOP_MS) in (S.HANGOVER, S.SILENT)
        except Exception:
            raise
        finally:
            pass

    def test_hangover_duration_within_one_hop(self) -> None:
        """HANGOVER lasts hangoverMs (300) +-1 hop, then SILENT; re-trigger returns to ACTIVE."""
        try:
            fsm, S = self.c_Make(hang=300.0)
            fsm.m_step(0.9, HOP_MS)
            assert fsm.m_step(0.1, HOP_MS) == S.HANGOVER
            hops = 1
            while fsm.m_step(0.1, HOP_MS) == S.HANGOVER:
                hops += 1
                assert hops < 100
            assert abs(hops * HOP_MS - 300.0) <= HOP_MS + 1e-6
            assert fsm.m_step(0.1, HOP_MS) == S.SILENT
            fsm.m_step(0.9, HOP_MS)
            fsm.m_step(0.1, HOP_MS)
            assert fsm.m_step(0.9, HOP_MS) == S.ACTIVE
        except Exception:
            raise
        finally:
            pass

    def test_hangover_never_ends_on_a_hop_that_an_open_gate_counts_as_speech(self) -> None:
        """Silero's values inside one word of clip 2 in its own noise: the gate stays open."""
        try:
            fsm, S = self.c_Make(hold=150.0)
            for probability in (0.612, 0.672, 0.668, 0.669, 0.831, 0.505, 0.408):
                assert fsm.m_step(probability, HOP_MS) == S.ACTIVE
            for probability in (0.249, 0.199, 0.180, 0.218, 0.319):
                assert fsm.m_step(probability, HOP_MS) == S.HANGOVER
            for probability in (0.434, 0.491, 0.478, 0.444, 0.417, 0.389):
                assert fsm.m_step(probability, HOP_MS) == S.HANGOVER, probability
            assert fsm.m_step(0.608, HOP_MS) == S.ACTIVE
        except Exception:
            raise
        finally:
            pass

    def test_an_expired_hangover_ends_on_the_first_hop_below_off(self) -> None:
        """Waiting in the hysteresis band does not start the hangover again."""
        try:
            fsm, S = self.c_Make(hang=300.0)
            fsm.m_step(0.9, HOP_MS)
            assert fsm.m_step(0.1, HOP_MS) == S.HANGOVER
            for _ in range(20):
                assert fsm.m_step(0.35, HOP_MS) == S.HANGOVER
            assert fsm.m_step(0.34, HOP_MS) == S.SILENT
        except Exception:
            raise
        finally:
            pass

    def test_nan_inf_and_out_of_range_probabilities_are_safe(self) -> None:
        """NaN / inf / out-of-range inputs never raise and never open a closed gate."""
        try:
            fsm, S = self.c_Make()
            for bad in (math.nan, math.inf, -math.inf, -5.0):
                assert fsm.m_step(bad, HOP_MS) in (S.SILENT, S.ONSET_DEBOUNCE)
            assert not fsm.m_is_open()
        except Exception:
            raise
        finally:
            pass

    def test_reset_returns_to_silent(self) -> None:
        """m_reset clears state, hold and hangover counters."""
        try:
            fsm, S = self.c_Make()
            fsm.m_step(0.9, HOP_MS)
            assert fsm.m_reset()
            assert not fsm.m_is_open() and fsm.m_step(0.1, HOP_MS) == S.SILENT
        except Exception:
            raise
        finally:
            pass
