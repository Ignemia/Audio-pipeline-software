"""The values of the shared DSP scalar constants.

That no other file defines them again is checked by tests/architecture/test_dsp_constants_unique.
"""

from src.dsp_math import DspConstants
from tests.support.constants_guard_config import ConstantsGuardConfig


class TestDspConstantsValues:
    """The canonical scalar constants have their expected values."""

    def test_values_are_canonical(self) -> None:
        """Verify canonical scalar constant values match DspConstants."""
        try:
            assert DspConstants.UNITY == ConstantsGuardConfig.UNITY_VALUE
            assert DspConstants.DB_AMP_FACTOR == ConstantsGuardConfig.DB_AMP
            assert DspConstants.DB_POWER_FACTOR == ConstantsGuardConfig.DB_POW
        except Exception:
            raise
        finally:
            pass
