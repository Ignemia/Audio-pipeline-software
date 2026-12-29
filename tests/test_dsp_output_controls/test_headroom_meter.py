"""Unit tests for HeadroomMeter peak headroom computation."""

import numpy as np

from src.dsp_output_controls import HeadroomMeter
from tests.support.stage_test_constants import StageTestConstants


class TestHeadroomMeter:
    """Headroom math."""

    def test_headroom_values(self) -> None:
        """Verify headroom in dB for half-scale, full-scale, and silence blocks."""
        try:
            half = np.full(StageTestConstants.BLOCK, 0.5, dtype=np.float32)
            assert (
                abs(
                    HeadroomMeter.s_HeadroomDb(half, StageTestConstants.BLOCK)
                    - StageTestConstants.HALF_PEAK_HEADROOM_DB
                )
                < 1e-3
            )
            full = np.ones(StageTestConstants.BLOCK, dtype=np.float32)
            assert abs(HeadroomMeter.s_HeadroomDb(full, StageTestConstants.BLOCK)) < 1e-9
            silence = np.zeros(StageTestConstants.BLOCK, dtype=np.float32)
            assert (
                abs(
                    HeadroomMeter.s_HeadroomDb(silence, StageTestConstants.BLOCK)
                    - StageTestConstants.SILENCE_HEADROOM_DB
                )
                < 1e-9
            )
        except Exception:
            raise
        finally:
            pass
