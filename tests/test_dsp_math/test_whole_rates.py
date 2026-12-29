"""The rate converters refuse a fractional sample rate."""

from typing import Any

from src.dsp_core import StatusCode
from src.dsp_math import ClockDriftController, StreamingResampler, VariableRateResampler


class TestWholeRates:
    """A fractional rate is an invalid parameter, not a filter design."""

    FRACTION: Any = 44100.5

    def test_resamplers_and_drift_controller_refuse_it(self) -> None:
        """All three answer with INVALID_PARAMETER."""
        try:
            results = (
                StreamingResampler().m_configure(self.FRACTION, 48000),
                VariableRateResampler().m_configure(self.FRACTION, 48000),
                ClockDriftController().m_configure(self.FRACTION, 48000, 480, 480),
            )
            for result in results:
                assert result.m_is_err()
                assert result.m_get_code() == StatusCode.INVALID_PARAMETER
        except Exception:
            raise
        finally:
            pass
