"""The one place that says which sample rates are supported."""

from numbers import Integral

from src.dsp_core.dsp_base_constants import DspBaseConstants


class SampleRateRange:
    """Checks against MIN_SAMPLE_RATE and MAX_SAMPLE_RATE."""

    @staticmethod
    def s_Contains(rate: float) -> bool:
        """Return True when rate lies between the lowest and the highest rate."""
        try:
            return DspBaseConstants.MIN_SAMPLE_RATE <= rate <= DspBaseConstants.MAX_SAMPLE_RATE
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_ContainsWhole(rate: object) -> bool:
        """Return True when rate is a whole number (no bool, no float) in the range."""
        try:
            if isinstance(rate, bool) or not isinstance(rate, Integral):
                return False
            return SampleRateRange.s_Contains(int(rate))
        except Exception:
            return False
        finally:
            pass
