"""Self-tests of the gate-open vs label comparison used by the M13 validation suite."""

import numpy as np

from tests.support.gate_segment_validator import GateSegmentValidator
from tests.support.labeled_speech_segment import LabeledSpeechSegment
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K

RATE = K.RATE


def Seg_Build(a: float, b: float) -> LabeledSpeechSegment:
    """Build a labelled segment."""
    try:
        return LabeledSpeechSegment(a, b)
    except Exception:
        raise
    finally:
        pass


class TestGateSegmentValidator:
    """Mask conversion, tolerance windows, spurious and missed segment accounting."""

    def test_mask_to_segments_and_gap_merge(self) -> None:
        """Mask edges become segments; gaps shorter than merge_gap_s are bridged."""
        try:
            mask = np.zeros(RATE, dtype=bool)
            mask[4800:14400] = True
            mask[15000:24000] = True
            segs = GateSegmentValidator.s_MaskToSegments(mask, RATE)
            assert len(segs) == 2
            assert abs(segs[0].m_start_s - 0.1) < 1e-9 and abs(segs[0].m_end_s - 0.3) < 1e-9
            merged = GateSegmentValidator.s_MaskToSegments(mask, RATE, merge_gap_s=0.05)
            assert len(merged) == 1
            assert GateSegmentValidator.s_MaskToSegments(np.zeros(0, dtype=bool), RATE) == []
        except Exception:
            raise
        finally:
            pass

    def test_exact_and_within_tolerance_pass(self) -> None:
        """Boundaries within +-20 ms pass; the report lists the signed errors."""
        try:
            ref = [Seg_Build(1.0, 2.0), Seg_Build(3.0, 4.0)]
            det = [Seg_Build(1.015, 1.985), Seg_Build(2.985, 4.019)]
            rep = GateSegmentValidator.s_Compare(det, ref, tol_s=K.TOL_S)
            assert rep.m_is_pass(), rep.m_summary()
            assert abs(rep.m_onset_errors_s[0] - 0.015) < 1e-9
            assert abs(rep.m_offset_errors_s[0] + 0.015) < 1e-9
        except Exception:
            raise
        finally:
            pass

    def test_late_onset_and_early_offset_fail(self) -> None:
        """A 25 ms late open (clipped word start) and 25 ms early close both fail."""
        try:
            ref = [Seg_Build(1.0, 2.0)]
            late = GateSegmentValidator.s_Compare([Seg_Build(1.025, 2.0)], ref, tol_s=K.TOL_S)
            early = GateSegmentValidator.s_Compare([Seg_Build(1.0, 1.975)], ref, tol_s=K.TOL_S)
            assert not late.m_is_pass() and "onset" in late.m_failures[0]
            assert not early.m_is_pass() and "offset" in early.m_failures[0]
        except Exception:
            raise
        finally:
            pass

    def test_asymmetric_allowances_model_preroll_and_hangover(self) -> None:
        """Pre-roll (early open) and hangover (late close) pass only with explicit allowances."""
        try:
            ref = [Seg_Build(1.0, 2.0)]
            det = [Seg_Build(0.9, 2.3)]
            strict = GateSegmentValidator.s_Compare(det, ref, tol_s=K.TOL_S)
            relaxed = GateSegmentValidator.s_Compare(
                det, ref, tol_s=K.TOL_S, onset_early_allow_s=0.15, offset_late_allow_s=0.35
            )
            assert not strict.m_is_pass()
            assert relaxed.m_is_pass(), relaxed.m_summary()
        except Exception:
            raise
        finally:
            pass

    def test_missed_and_spurious_segments_are_counted(self) -> None:
        """A label with no detection is missed; a detection with no label is spurious."""
        try:
            ref = [Seg_Build(1.0, 2.0), Seg_Build(5.0, 6.0)]
            det = [Seg_Build(1.0, 2.0), Seg_Build(3.0, 3.5)]
            rep = GateSegmentValidator.s_Compare(det, ref)
            assert rep.m_missed == 1 and rep.m_spurious == 1 and not rep.m_is_pass()
            tiny = GateSegmentValidator.s_Compare(
                [Seg_Build(1.0, 2.0), Seg_Build(3.0, 3.005)], [Seg_Build(1.0, 2.0)]
            )
            assert tiny.m_spurious == 0
        except Exception:
            raise
        finally:
            pass

    def test_mask_from_audio_recovers_gain_gate_within_window(self) -> None:
        """A tone gated by a known 0/1 gain is recovered to within ~2 ms by windowed RMS."""
        try:
            n = 2 * RATE
            t = np.arange(n) / RATE
            ref = (0.3 * np.sin(2.0 * np.pi * 220.0 * t)).astype(np.float32)
            gain = np.zeros(n, dtype=np.float32)
            gain[int(0.5 * RATE) : int(1.25 * RATE)] = 1.0
            mask = GateSegmentValidator.s_MaskFromAudio(ref * gain, ref, RATE)
            segs = GateSegmentValidator.s_MaskToSegments(mask, RATE)
            assert len(segs) == 1
            assert abs(segs[0].m_start_s - 0.5) < 0.003 and abs(segs[0].m_end_s - 1.25) < 0.003
        except Exception:
            raise
        finally:
            pass

    def test_shift_maps_output_time_to_input_time(self) -> None:
        """Shifting by -lookahead moves segments earlier and clamps at zero."""
        try:
            segs = GateSegmentValidator.s_Shift([Seg_Build(0.05, 0.5)], -0.1)
            assert segs[0].m_start_s == 0.0 and abs(segs[0].m_end_s - 0.4) < 1e-9
        except Exception:
            raise
        finally:
            pass
