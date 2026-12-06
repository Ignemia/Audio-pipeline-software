"""Gate-open segments vs labels with an ORACLE detector: validates timing of the whole gate."""

import numpy as np
import pytest

from tests.support.gate_segment_validator import GateSegmentValidator
from tests.support.labeled_speech_segment import LabeledSpeechSegment
from tests.support.oracle_probability_builder import OracleProbabilityBuilder
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_harness import SpeechGateHarness as H
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K

pytestmark = pytest.mark.validation

SECONDS = 6.0
LABELS = [
    LabeledSpeechSegment(0.80, 1.55),
    LabeledSpeechSegment(2.30, 2.62),
    LabeledSpeechSegment(3.40, 4.90),
    LabeledSpeechSegment(5.40, 5.75),
]


class TestGateOracleValidation:
    """Oracle probabilities isolate the node's timing (delay alignment, FSM, fades) from model."""

    @staticmethod
    def c_Detect(
        lookahead_ms: int, hangover_ms: float, latency_hops: int, release_ms: float = 5.0
    ) -> list[LabeledSpeechSegment]:
        """Run the node and return gate-open segments mapped to INPUT time (output time - L)."""
        try:
            n = int(SECONDS * K.RATE)
            probs = OracleProbabilityBuilder.s_Build(LABELS, n, K.RATE, K.HOP_20MS, latency_hops)
            params = {
                K.KEY_PRESET: K.PRESET_CUSTOM,
                K.KEY_ONSET: 0.0,
                K.KEY_HANGOVER: hangover_ms,
                K.KEY_MIN_HOLD: 0.0,
                K.KEY_SMOOTH: 0.0,
                K.KEY_LOOKAHEAD: lookahead_ms,
                K.KEY_ATTACK: 1.0,
                K.KEY_RELEASE: release_ms,
            }
            node = H.s_Make(ScriptedVadRunner(probs, K.HOP_20MS), params)
            sig = H.s_Tone(SECONDS)
            out = H.s_Run(node, sig)
            lag = int(lookahead_ms * K.RATE / 1000)
            delayed_ref = np.concatenate((np.zeros(lag, np.float32), sig))[: sig.shape[0]]
            mask = GateSegmentValidator.s_MaskFromAudio(out, delayed_ref, K.RATE)
            mask[: int(0.3 * K.RATE)] = False
            segs = GateSegmentValidator.s_MaskToSegments(mask, K.RATE)
            return GateSegmentValidator.s_Shift(segs, -lag / K.RATE)
        except Exception:
            raise
        finally:
            pass

    def test_strict_plus_minus_20ms_when_lookahead_matches_detector_latency(self) -> None:
        """L = 20 ms (= one 20 ms hop), no hangover: every boundary within +-20 ms (+ one block."""
        try:
            det = self.c_Detect(lookahead_ms=20, hangover_ms=0.0, latency_hops=0)
            rep = GateSegmentValidator.s_Compare(det, LABELS, tol_s=K.TOL_S + K.BLOCK_SLACK_S)
            assert rep.m_is_pass(), rep.m_summary()
        except Exception:
            raise
        finally:
            pass

    def test_product_defaults_never_clip_onsets_and_keep_bounded_tails(self) -> None:
        """L = 150 ms, hangover 300 ms, 2 latency hops: late onset <= 20 ms, pre-roll <= L."""
        try:
            det = self.c_Detect(
                lookahead_ms=150, hangover_ms=300.0, latency_hops=2, release_ms=40.0
            )
            rep = GateSegmentValidator.s_Compare(
                det,
                LABELS,
                tol_s=K.TOL_S + K.BLOCK_SLACK_S,
                onset_early_allow_s=0.150,
                offset_late_allow_s=0.300 + 0.040 + 0.040,
            )
            assert rep.m_missed == 0 and rep.m_spurious == 0, rep.m_summary()
            assert rep.m_is_pass(), rep.m_summary()
        except Exception:
            raise
        finally:
            pass

    def test_hangover_bridges_short_gaps_into_one_segment(self) -> None:
        """Two words 200 ms apart merge into a single open segment with a 300 ms hangover."""
        try:
            n = int(3.0 * K.RATE)
            segs = [LabeledSpeechSegment(0.8, 1.2), LabeledSpeechSegment(1.4, 1.8)]
            probs = OracleProbabilityBuilder.s_Build(segs, n, K.RATE, K.HOP_20MS, 0)
            params = {
                K.KEY_PRESET: K.PRESET_CUSTOM,
                K.KEY_ONSET: 0.0,
                K.KEY_HANGOVER: 300.0,
                K.KEY_MIN_HOLD: 0.0,
                K.KEY_SMOOTH: 0.0,
                K.KEY_LOOKAHEAD: 40,
            }
            node = H.s_Make(ScriptedVadRunner(probs, K.HOP_20MS), params)
            sig = H.s_Tone(3.0)
            out = H.s_Run(node, sig)
            lag = int(0.040 * K.RATE)
            ref = np.concatenate((np.zeros(lag, np.float32), sig))[: sig.shape[0]]
            mask = GateSegmentValidator.s_MaskFromAudio(out, ref, K.RATE)
            mask[: int(0.3 * K.RATE)] = False
            assert len(GateSegmentValidator.s_MaskToSegments(mask, K.RATE)) == 1
        except Exception:
            raise
        finally:
            pass

    def test_keyboard_click_script_does_not_open_gate(self) -> None:
        """Single-hop probability spikes (click-like) with onsetMs = 40 never open the gate."""
        try:
            probs = np.full(300, 0.02, dtype=np.float32)
            probs[50::25] = 0.95
            params = {
                K.KEY_PRESET: K.PRESET_CUSTOM,
                K.KEY_ONSET: 40.0,
                K.KEY_HANGOVER: 0.0,
                K.KEY_MIN_HOLD: 0.0,
                K.KEY_SMOOTH: 0.0,
                K.KEY_LOOKAHEAD: 40,
            }
            node = H.s_Make(ScriptedVadRunner(probs, K.HOP_20MS), params)
            out = H.s_Run(node, H.s_Tone(6.0))
            assert float(np.max(np.abs(out[int(0.5 * K.RATE) :]))) < 1e-2
        except Exception:
            raise
        finally:
            pass
