"""Unit tests for OnePoleSmoother scalar and array blending."""

import numpy as np

from src.dsp_math import OnePoleSmoother


class TestOnePoleSmoother:
    """Stateless blend equals the legacy inline expression."""

    def test_scalar_and_array_blend(self) -> None:
        """Verify scalar and ndarray one-pole blend formulas."""
        try:
            assert OnePoleSmoother.s_Blend(1.0, 0.0, 0.75) == 0.75
            prev = np.array([1.0, 2.0], dtype=np.float32)
            new = np.array([0.0, 4.0], dtype=np.float32)
            np.testing.assert_allclose(OnePoleSmoother.s_Blend(prev, new, 0.5), [0.5, 3.0])
        except Exception:
            raise
        finally:
            pass

    def test_converges_to_target(self) -> None:
        """Verify repeated blending converges toward steady target."""
        try:
            y = 0.0
            for _ in range(200):
                y = OnePoleSmoother.s_Blend(y, 1.0, 0.9)
            assert abs(y - 1.0) < 1e-6
        except Exception:
            raise
        finally:
            pass
