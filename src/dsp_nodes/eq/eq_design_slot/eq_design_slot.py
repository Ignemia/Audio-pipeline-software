# ruff: noqa: ARG002, ARG004  (M14 contract skeleton; removed with the implementation)
"""Newest design, shared with audition copies."""

from src.dsp_nodes.eq.eq_design import EqDesign


class EqDesignSlot:
    """Newest design, shared with audition copies."""

    def m_publish(self, design: EqDesign) -> bool:
        """Store the newest design."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    def m_read(self) -> EqDesign | None:
        """Return the newest design."""
        try:
            return None
        except Exception:
            return None
        finally:
            pass
