"""Plan 13-001b: minimum input level (minLevelDb) with hysteresis and level telemetry."""

from typing import Any

import numpy as np

from src.dsp_nodes.speech_gate import SpeechGateConstants as C
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_harness import SpeechGateHarness as H
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K

HOPS = 400
KEY_MIN_LEVEL = "minLevelDb"
QUIET_AMP = 0.001  # sine RMS ~ -63 dBFS: a voice call heard from another room
LOUD_AMP = 0.3  # sine RMS ~ -13.5 dBFS: close-mic speech


class TestSpeechGateLevel:
    """Confident speech probability, gated only by the input level."""

    @staticmethod
    def c_Node(min_level_db: float | None) -> Any:
        """Scripted runner that always reports speech (p = 0.95)."""
        try:
            params: dict[str, Any] = {
                K.KEY_PRESET: K.PRESET_CUSTOM,
                K.KEY_ONSET: 0.0,
                K.KEY_HANGOVER: 0.0,
                K.KEY_MIN_HOLD: 0.0,
                K.KEY_SMOOTH: 0.0,
                K.KEY_LOOKAHEAD: 40,
            }
            if min_level_db is not None:
                params[KEY_MIN_LEVEL] = min_level_db
            return H.s_Make(ScriptedVadRunner(H.s_Flat(HOPS, 0.95), K.HOP_20MS), params)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_TailRms(out: np.ndarray) -> float:
        """RMS of the last second of output."""
        try:
            return float(np.sqrt(np.mean(out[-K.RATE :].astype(np.float64) ** 2)))
        except Exception:
            raise
        finally:
            pass

    def test_default_is_minus_50_dbfs(self) -> None:
        """minLevelDb defaults to -50 dBFS (user decision 2026-12-08)."""
        try:
            node = self.c_Node(None)
            assert node.m_get_parameter(KEY_MIN_LEVEL).m_get_data() == C.DEFAULT_MIN_LEVEL_DB
            assert C.DEFAULT_MIN_LEVEL_DB == -50.0
        except Exception:
            raise
        finally:
            pass

    def test_quiet_speech_below_min_level_keeps_gate_closed(self) -> None:
        """Speech at ~ -63 dBFS never opens the gate at the -50 dBFS default."""
        try:
            out = H.s_Run(self.c_Node(None), H.s_Tone(2.0, amp=QUIET_AMP))
            assert self.c_TailRms(out) < QUIET_AMP * 1e-3
        except Exception:
            raise
        finally:
            pass

    def test_loud_speech_above_min_level_opens_gate(self) -> None:
        """Close-mic speech level passes the level condition and the gate opens."""
        try:
            node = self.c_Node(None)
            out = H.s_Run(node, H.s_Tone(2.0, amp=LOUD_AMP))
            assert self.c_TailRms(out) > LOUD_AMP * 0.6
            level = float(H.s_Metric(node, "input_level_dbfs"))
            assert abs(level - (-13.5)) < 1.0
            assert H.s_Metric(node, "level_gate_open") is True
        except Exception:
            raise
        finally:
            pass

    def test_off_setting_lets_quiet_speech_through(self) -> None:
        """minLevelDb = -80 (Off) restores the pure detector behaviour."""
        try:
            out = H.s_Run(self.c_Node(C.MIN_LEVEL_OFF_DB), H.s_Tone(2.0, amp=QUIET_AMP))
            assert self.c_TailRms(out) > QUIET_AMP * 0.6
        except Exception:
            raise
        finally:
            pass

    def test_out_of_range_values_are_rejected(self) -> None:
        """Values outside -80 .. -10 dBFS fail validation and keep the previous value."""
        try:
            node = self.c_Node(None)
            for bad in (-5.0, -90.0):
                assert node.m_set_parameter(KEY_MIN_LEVEL, bad).m_is_err()
            assert node.m_get_parameter(KEY_MIN_LEVEL).m_get_data() == C.DEFAULT_MIN_LEVEL_DB
        except Exception:
            raise
        finally:
            pass

