"""PolyphaseKernelDesigner: every filter phase keeps the level."""

import numpy as np
import pytest

from src.dsp_math import PolyphaseKernelDesigner


class TestPolyphaseKernelDesigner:
    """Shape and level of the filters, without streaming sound."""

    @pytest.mark.parametrize("ratio", [(1, 3), (3, 1), (160, 147), (1, 2)])
    def test_rational_phases_keep_the_level(self, ratio: tuple[int, int]) -> None:
        """One row per phase of the upsampling factor, each summing to one."""
        try:
            table = PolyphaseKernelDesigner.s_RationalPhases(*ratio)
            assert table.shape[0] == ratio[0]
            np.testing.assert_allclose(table.sum(axis=1), 1.0, atol=1e-6)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("rates", [(48000, 48000), (44100, 48000), (192000, 48000)])
    def test_fractional_phases_keep_the_level_and_join_up(self, rates: tuple[int, int]) -> None:
        """Each row sums to one; the last row is the first one, shifted by one sample."""
        try:
            table = PolyphaseKernelDesigner.s_FractionalPhases(*rates)
            np.testing.assert_allclose(table.sum(axis=1), 1.0, atol=1e-6)
            np.testing.assert_allclose(table[-1, 1:], table[0, :-1], atol=1e-3)
        except Exception:
            raise
        finally:
            pass
