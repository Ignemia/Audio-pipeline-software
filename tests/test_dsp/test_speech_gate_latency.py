"""Lookahead vs detection latency: no clipped onsets, onset_clip_risk diagnostics (plan G1)."""

from typing import Any

import numpy as np

from tests.support.labeled_speech_segment import LabeledSpeechSegment
from tests.support.oracle_probability_builder import OracleProbabilityBuilder
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_harness import SpeechGateHarness as H
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K

ONSET_S = 1.0


class TestSpeechGateLatency:
    """ScriptedVadRunner with known detector latency."""

    @staticmethod
    def c_FirstWindowRetention(lookahead_ms: int, latency_hops: int) -> tuple[float, Any]:
        """Return (energy ratio of the first 20 ms of the word, node) for the given lookahead."""
        try:
            segs = [LabeledSpeechSegment(ONSET_S, 1.6)]
            n = int(2.0 * K.RATE)
            probs = OracleProbabilityBuilder.s_Build(segs, n, K.RATE, K.HOP_20MS, latency_hops)
            params = {
                K.KEY_PRESET: K.PRESET_CUSTOM,
                K.KEY_ONSET: 0.0,
                K.KEY_HANGOVER: 0.0,
                K.KEY_MIN_HOLD: 0.0,
                K.KEY_SMOOTH: 0.0,
                K.KEY_LOOKAHEAD: lookahead_ms,
            }
            node = H.s_Make(ScriptedVadRunner(probs, K.HOP_20MS), params)
            sig = H.s_Tone(2.0)
            out = H.s_Run(node, sig)
            lag = int(lookahead_ms * K.RATE / 1000)
            a = int(ONSET_S * K.RATE)
            w = int(0.020 * K.RATE)
            e_in = float(np.sum(sig[a : a + w].astype(np.float64) ** 2))
            e_out = float(np.sum(out[a + lag : a + lag + w].astype(np.float64) ** 2))
            return e_out / e_in, node
        except Exception:
            raise
        finally:
            pass

    def test_long_lookahead_keeps_first_20ms_of_word(self) -> None:
        """L = 150 ms covers T_det = 20 ms hop + 2 latency hops: >= 95 % of first-20 ms energy."""
        try:
            ratio, node = self.c_FirstWindowRetention(150, 2)
            assert ratio >= 0.95
            assert H.s_Metric(node, K.TEL_CLIP_RISK) in (False, 0)
        except Exception:
            raise
        finally:
            pass

    def test_short_lookahead_clips_and_flags_onset_clip_risk(self) -> None:
        """L = 20 ms with 3 latency hops clips the onset and raises onset_clip_risk."""
        try:
            ratio, node = self.c_FirstWindowRetention(20, 3)
            assert ratio < 0.95
            assert H.s_Metric(node, K.TEL_CLIP_RISK) in (True, 1)
        except Exception:
            raise
        finally:
            pass

    def test_default_lookahead_is_150_and_budget_formula_inside_250(self) -> None:
        """Default L = 150 ms; worst Silero case (k = 4 hops) stays within the 250 ms ceiling."""
        try:
            node = H.s_Make(ScriptedVadRunner(H.s_Flat(10, 0.9)))
            assert node.m_get_parameter(K.KEY_LOOKAHEAD).m_get_data() == K.DEFAULT_LOOKAHEAD_MS
            worst_ms = 32.0 + 3 * 32.0 + 0.32 + 3.0 + 2.0 + 2.7
            assert worst_ms + 5.0 <= K.DEFAULT_LOOKAHEAD_MS < 250
        except Exception:
            raise
        finally:
            pass
