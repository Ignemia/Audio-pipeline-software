"""One labelled (or detected) speech segment in seconds."""


class LabeledSpeechSegment:
    """Immutable [start_s, end_s) interval."""

    def __init__(self, start_s: float, end_s: float) -> None:
        """Store interval bounds in seconds."""
        try:
            if end_s < start_s:
                raise ValueError("end_s must be >= start_s")
            self.m_start_s: float = float(start_s)
            self.m_end_s: float = float(end_s)
        except Exception:
            raise
        finally:
            pass

    def m_duration_s(self) -> float:
        """Return segment length in seconds."""
        try:
            return self.m_end_s - self.m_start_s
        except Exception:
            return 0.0
        finally:
            pass

    def m_overlap_s(self, other: "LabeledSpeechSegment") -> float:
        """Return overlap length with other in seconds (0 when disjoint)."""
        try:
            return max(0.0, min(self.m_end_s, other.m_end_s) - max(self.m_start_s, other.m_start_s))
        except Exception:
            return 0.0
        finally:
            pass

    def m_shifted(self, shift_s: float) -> "LabeledSpeechSegment":
        """Return a copy moved by shift_s seconds (clamped at 0)."""
        try:
            return LabeledSpeechSegment(
                max(0.0, self.m_start_s + shift_s), max(0.0, self.m_end_s + shift_s)
            )
        except Exception:
            raise
        finally:
            pass
