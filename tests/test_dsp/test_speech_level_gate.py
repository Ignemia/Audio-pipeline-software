"""Plan 13-001b: SpeechLevelGate envelope, hysteresis and LevelMeter.s_MeanSquare."""

import numpy as np
import pytest

from src.dsp_math import LevelMeter
from src.dsp_nodes.speech_gate import SpeechGateConstants as C
from src.dsp_nodes.speech_gate import SpeechLevelGate
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K


class TestSpeechLevelGateUnit:
    """Envelope, hysteresis and the allocation-free mean square."""

    @staticmethod
    def c_Settle(gate: SpeechLevelGate, amp_rms_db: float) -> float:
        """Feed one second of DC at the given dBFS level in 480-sample blocks."""
        try:
            block = np.full(480, 10.0 ** (amp_rms_db / 20.0), dtype=np.float32)
            level = 0.0
            for _ in range(100):
                level = gate.m_update(block, 480)
            return level
        except Exception:
            raise
        finally:
            pass

    def test_hysteresis_keeps_open_gate_open_between_thresholds(self) -> None:
        """At -53 dBFS: closed gate stays closed, open gate stays open (6 dB hysteresis)."""
        try:
            gate = SpeechLevelGate()
            assert gate.m_configure(K.RATE, -50.0)
            level = self.c_Settle(gate, -53.0)
            assert abs(level - (-53.0)) < 0.1
            assert gate.m_apply(0.9, False) == 0.0
            assert gate.m_apply(0.9, True) == 0.9
            self.c_Settle(gate, -57.0)
            assert gate.m_apply(0.9, True) == 0.0
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("damaged", [np.nan, np.inf])
    def test_one_damaged_sample_leaves_the_level_alone(self, damaged: float) -> None:
        """A NaN or infinity from the node before keeps the last level instead of sticking."""
        try:
            gate = SpeechLevelGate()
            assert gate.m_configure(K.RATE, -50.0)
            level = self.c_Settle(gate, -30.0)
            block = np.zeros(480, dtype=np.float32)
            block[7] = damaged
            assert gate.m_update(block, 480) == level
            assert gate.m_apply(0.9, False) == 0.9
            self.c_Settle(gate, -70.0)
            assert gate.m_apply(0.9, True) == 0.0
        except Exception:
            raise
        finally:
            pass

    def test_disabled_gate_passes_probability_and_reset_silences(self) -> None:
        """Threshold at Off never blocks; m_reset drops the envelope to the floor."""
        try:
            gate = SpeechLevelGate()
            assert gate.m_configure(K.RATE, C.MIN_LEVEL_OFF_DB)
            assert gate.m_is_enabled() is False
            assert gate.m_apply(0.7, False) == 0.7
            self.c_Settle(gate, -30.0)
            assert gate.m_reset()
            assert gate.m_get_level_db() == C.LEVEL_FLOOR_DB
        except Exception:
            raise
        finally:
            pass

    def test_mean_square_matches_numpy_on_prefix(self) -> None:
        """LevelMeter.s_MeanSquare(x, n) equals mean(x[:n]^2)."""
        try:
            x = np.linspace(-1.0, 1.0, 1000, dtype=np.float32)
            expected = float(np.mean(x[:600].astype(np.float64) ** 2))
            assert abs(LevelMeter.s_MeanSquare(x, 600) - expected) < 1e-5
            assert LevelMeter.s_MeanSquare(x, 0) == 0.0
        except Exception:
            raise
        finally:
            pass
