"""Compare gate-open segments with labelled speech segments within a timing tolerance."""

import numpy as np

from tests.support.gate_segment_report import GateSegmentReport
from tests.support.labeled_speech_segment import LabeledSpeechSegment


class GateSegmentValidator:
    """Mask -> segments -> boundary-error report. Errors are detected minus labelled."""

    @staticmethod
    def s_MaskToSegments(
        mask: np.ndarray, sample_rate: int, merge_gap_s: float = 0.0
    ) -> list[LabeledSpeechSegment]:
        """Convert a boolean open-mask into segments, merging gaps shorter than merge_gap_s."""
        try:
            if mask.size == 0:
                return []
            padded = np.concatenate(([False], mask.astype(bool), [False]))
            edges = np.flatnonzero(np.diff(padded.astype(np.int8)))
            starts, ends = edges[0::2], edges[1::2]
            segs: list[LabeledSpeechSegment] = []
            for s, e in zip(starts, ends, strict=True):
                seg = LabeledSpeechSegment(s / sample_rate, e / sample_rate)
                if segs and seg.m_start_s - segs[-1].m_end_s < merge_gap_s:
                    segs[-1] = LabeledSpeechSegment(segs[-1].m_start_s, seg.m_end_s)
                else:
                    segs.append(seg)
            return segs
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_MaskFromAudio(
        out: np.ndarray,
        ref: np.ndarray,
        sample_rate: int,
        window_ms: float = 2.0,
        threshold: float = 0.5,
    ) -> np.ndarray:
        """Estimate per-sample openness as windowed RMS(out) / RMS(ref) >= threshold."""
        try:
            n = min(out.shape[0], ref.shape[0])
            win = max(1, int(sample_rate * window_ms / 1000.0))
            kernel = np.ones(win, dtype=np.float64) / win
            p_out = np.convolve(out[:n].astype(np.float64) ** 2, kernel, mode="same")
            p_ref = np.convolve(ref[:n].astype(np.float64) ** 2, kernel, mode="same")
            ratio = np.sqrt(p_out / np.maximum(p_ref, 1e-12))
            return ratio >= threshold
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Shift(segs: list[LabeledSpeechSegment], shift_s: float) -> list[LabeledSpeechSegment]:
        """Move every segment by shift_s (use -lookahead to map output time to input time)."""
        try:
            return [s.m_shifted(shift_s) for s in segs]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Compare(
        detected: list[LabeledSpeechSegment],
        labelled: list[LabeledSpeechSegment],
        tol_s: float = 0.020,
        onset_early_allow_s: float = 0.0,
        offset_late_allow_s: float = 0.0,
        min_spurious_s: float = 0.010,
    ) -> GateSegmentReport:
        """Match each labelled segment to its best-overlapping detection and check boundaries.

        Onset error must lie in [-(tol + onset_early_allow), +tol]; offset error in
        [-tol, +(tol + offset_late_allow)]. Strict symmetric checking uses both allowances 0.
        """
        try:
            used: set[int] = set()
            on_errs: list[float] = []
            off_errs: list[float] = []
            failures: list[str] = []
            missed = 0
            for ref in labelled:
                best, best_ov = -1, 0.0
                for i, det in enumerate(detected):
                    ov = ref.m_overlap_s(det)
                    if ov > best_ov:
                        best, best_ov = i, ov
                if best < 0:
                    missed += 1
                    continue
                used.add(best)
                det = detected[best]
                d_on = det.m_start_s - ref.m_start_s
                d_off = det.m_end_s - ref.m_end_s
                on_errs.append(d_on)
                off_errs.append(d_off)
                if d_on > tol_s or d_on < -(tol_s + onset_early_allow_s):
                    failures.append(f"onset {ref.m_start_s:.3f}s err {d_on * 1000.0:+.1f} ms")
                if d_off < -tol_s or d_off > tol_s + offset_late_allow_s:
                    failures.append(f"offset {ref.m_end_s:.3f}s err {d_off * 1000.0:+.1f} ms")
            spurious = sum(
                1
                for i, det in enumerate(detected)
                if i not in used and det.m_duration_s() >= min_spurious_s
            )
            return GateSegmentReport(on_errs, off_errs, missed, spurious, failures)
        except Exception:
            raise
        finally:
            pass
