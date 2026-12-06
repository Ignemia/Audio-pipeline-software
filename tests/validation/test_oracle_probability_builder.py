"""Oracle probability script geometry used to drive ScriptedVadRunner."""

from tests.support.labeled_speech_segment import LabeledSpeechSegment
from tests.support.oracle_probability_builder import OracleProbabilityBuilder
from tests.support.scripted_vad_runner import ScriptedVadRunner


class TestOracleProbabilityBuilder:
    """Hop-centre classification, detector latency shift, and runner playback."""

    def test_hops_inside_segment_are_high_and_latency_shifts_script(self) -> None:
        """Hop centres in [1,2) s are speech; latency_hops delays the rise by that many hops."""
        try:
            segs = [LabeledSpeechSegment(1.0, 2.0)]
            hop = 16000 // 50  # 20 ms at the 16 kHz model rate
            base = OracleProbabilityBuilder.s_Build(segs, 48000 * 3, 48000, hop)
            assert base[int(1.0 * 50) - 1] < 0.5 < base[int(1.0 * 50) + 1]
            assert base[int(2.0 * 50) + 1] < 0.5
            late = OracleProbabilityBuilder.s_Build(segs, 48000 * 3, 48000, hop, latency_hops=2)
            first_hi = int((base > 0.5).argmax())
            assert int((late > 0.5).argmax()) == first_hi + 2
        except Exception:
            raise
        finally:
            pass

    def test_scripted_runner_plays_holds_last_and_injects_faults(self) -> None:
        """Runner plays the script, holds the last value, writes NaN for the missing head."""
        try:
            import numpy as np

            r = ScriptedVadRunner(np.array([0.1, 0.9], dtype=np.float32), fail_at_hop=3)
            out = np.zeros(2, dtype=np.float32)
            hop = np.zeros(320, dtype=np.float32)
            r.m_infer_into(hop, out)
            assert abs(out[0] - 0.1) < 1e-6 and np.isnan(out[1])
            r.m_infer_into(hop, out)
            r.m_infer_into(hop, out)
            assert abs(out[0] - 0.9) < 1e-6
            raised = False
            try:
                r.m_infer_into(hop, out)
            except RuntimeError:
                raised = True
            assert raised and r.m_reset() and r.m_index == 0
        except Exception:
            raise
        finally:
            pass
