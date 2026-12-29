"""Which sample rates are supported."""

import numpy as np
import pytest

from src.dsp_core import SampleRateRange


class TestSampleRateRange:
    """The bounds, and the whole-number rule."""

    @pytest.mark.parametrize(
        "rate,expected",
        [(7999, False), (8000, True), (48000.5, True), (192000, True), (192001, False)],
    )
    def test_contains_checks_the_bounds(self, rate: float, expected: bool) -> None:
        """The lowest and the highest rate are inside."""
        try:
            assert SampleRateRange.s_Contains(rate) is expected
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        "rate,expected",
        [
            (48000, True),
            (np.int64(48000), True),
            (48000.0, False),
            (48000.5, False),
            (True, False),
            (float("nan"), False),
            (None, False),
        ],
    )
    def test_contains_whole_takes_integers_only(self, rate: object, expected: bool) -> None:
        """Floats, booleans and non-numbers are refused."""
        try:
            assert SampleRateRange.s_ContainsWhole(rate) is expected
        except Exception:
            raise
        finally:
            pass
