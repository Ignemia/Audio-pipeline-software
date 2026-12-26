"""Newest design, shared with audition copies."""

from src.dsp_nodes.eq.eq_design import EqDesign


class EqDesignSlot:
    """Single reference swapped atomically: one writer at a time, any reader."""

    def __init__(self) -> None:
        """Start empty."""
        try:
            self.__m_design: EqDesign | None = None
        except Exception as exc:
            raise RuntimeError("EqDesignSlot failed") from exc
        finally:
            pass

    def m_publish(self, design: EqDesign) -> bool:
        """Store the newest design."""
        try:
            self.__m_design = design
            return True
        except Exception:
            return False
        finally:
            pass

    def m_read(self) -> EqDesign | None:
        """Return the newest design."""
        try:
            return self.__m_design
        except Exception:
            return None
        finally:
            pass
