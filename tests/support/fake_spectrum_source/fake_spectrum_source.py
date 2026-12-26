"""Controllable ISpectrumSource used by the spectrum stream tests."""

import threading

import numpy as np

from src.visualizer import ISpectrumSource, SpectrumFrame


class FakeSpectrumSource(ISpectrumSource):
    """Counts starts and stops, notes unbalanced calls and can fail or hang on demand."""

    def __init__(self, start_ok: bool = True) -> None:
        """Create an idle source that returns inactive two-band pictures."""
        try:
            self.m_start_ok: bool = start_ok
            self.m_start_raises: bool = False
            self.m_frame_raises: bool = False
            self.m_frame_missing: bool = False
            self.m_active: bool = False
            self.m_starts: int = 0
            self.m_stops: int = 0
            self.m_unbalanced: int = 0
            self.m_reads: int = 0
            self.m_running: bool = False
            self.m_hold: threading.Event | None = None
            self.m_entered: threading.Event = threading.Event()
        except Exception:
            raise
        finally:
            pass

    def m_start(self) -> bool:
        """Count one start; a start while running is unbalanced."""
        try:
            if self.m_start_raises:
                raise RuntimeError("source cannot start")
            if not self.m_start_ok:
                return False
            self.m_unbalanced += int(self.m_running)
            self.m_running = True
            self.m_starts += 1
            return True
        except Exception:
            raise
        finally:
            pass

    def m_stop(self) -> bool:
        """Count one stop; a stop while idle is unbalanced."""
        try:
            self.m_unbalanced += int(not self.m_running)
            self.m_running = False
            self.m_stops += 1
            return True
        except Exception:
            return False
        finally:
            pass

    def m_next_frame(self) -> SpectrumFrame | None:
        """Return a fixed picture, None, an error, or wait for m_hold first."""
        try:
            self.m_reads += 1
            self.m_entered.set()
            if self.m_hold is not None:
                self.m_hold.wait(10.0)
            if self.m_frame_raises:
                raise RuntimeError("source cannot measure")
            if self.m_frame_missing:
                return None
            return SpectrumFrame(
                m_active=self.m_active,
                m_freqs_hz=np.array([100.0, 1000.0]),
                m_before_db=np.array([-20.04, -30.06]),
                m_after_db=np.array([-14.0, -120.0]),
            )
        except Exception:
            raise
        finally:
            pass
