"""Result of comparing detected gate-open segments against labelled speech segments."""


class GateSegmentReport:
    """Per-boundary errors (detected minus labelled, seconds) plus missed / spurious counts."""

    def __init__(
        self,
        onset_errors_s: list[float],
        offset_errors_s: list[float],
        missed: int,
        spurious: int,
        failures: list[str],
    ) -> None:
        """Store report fields."""
        try:
            self.m_onset_errors_s: list[float] = onset_errors_s
            self.m_offset_errors_s: list[float] = offset_errors_s
            self.m_missed: int = missed
            self.m_spurious: int = spurious
            self.m_failures: list[str] = failures
        except Exception:
            raise
        finally:
            pass

    def m_is_pass(self) -> bool:
        """Return True when nothing was missed, spurious, or out of tolerance."""
        try:
            return not self.m_failures and self.m_missed == 0 and self.m_spurious == 0
        except Exception:
            return False
        finally:
            pass

    def m_summary(self) -> str:
        """Return a compact human-readable summary for assertion messages."""
        try:
            on = ", ".join(f"{e * 1000.0:+.1f}" for e in self.m_onset_errors_s)
            off = ", ".join(f"{e * 1000.0:+.1f}" for e in self.m_offset_errors_s)
            return (
                f"onset_err_ms=[{on}] offset_err_ms=[{off}] missed={self.m_missed} "
                f"spurious={self.m_spurious} failures={self.m_failures}"
            )
        except Exception:
            return "report unavailable"
        finally:
            pass
