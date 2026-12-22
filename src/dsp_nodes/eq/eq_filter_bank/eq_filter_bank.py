# ruff: noqa: ARG002, ARG004  (M14 contract skeleton; removed with the implementation)
"""Two filter cascades and the crossfade between them."""

import numpy as np

from src.dsp_nodes.eq.eq_design import EqDesign


class EqFilterBank:
    """Two filter cascades and the crossfade between them."""

    def m_apply(self, design: EqDesign) -> bool:
        """Take over a new design."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    def m_process_into(self, src: np.ndarray, dst: np.ndarray, count: int) -> int:
        """Filter count samples of src into dst."""
        try:
            return 0
        except Exception:
            return 0
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear filter state."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    def m_configure(self, sample_rate: int) -> bool:
        """Adapt to a sample rate."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass
