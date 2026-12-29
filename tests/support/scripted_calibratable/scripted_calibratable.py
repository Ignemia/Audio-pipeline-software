"""A calibratable node whose measurement a test drives."""

from src.dsp_core import CalibrationResult, ICalibratable, ServiceResult


class ScriptedCalibratable(ICalibratable):
    """Measures until the test says otherwise and hands out the result it was given."""

    def __init__(self) -> None:
        """Start measuring, without a result."""
        try:
            self.m_is_measuring: bool = True
            self.m_result: CalibrationResult | None = None
        except Exception:
            raise
        finally:
            pass

    def m_get_default_calibration_ms(self) -> float:
        """Return a length nobody waits for."""
        try:
            return 100.0
        except Exception:
            raise
        finally:
            pass

    def m_start_calibration(self, duration_ms: float) -> ServiceResult[bool]:
        """Measure again."""
        try:
            self.m_is_measuring = duration_ms > 0.0
            return ServiceResult.s_Ok(True, "")
        except Exception:
            raise
        finally:
            pass

    def m_is_calibrating(self) -> bool:
        """Return what the test set."""
        try:
            return self.m_is_measuring
        except Exception:
            raise
        finally:
            pass

    def m_consume_calibration_result(self) -> CalibrationResult | None:
        """Return the result once."""
        try:
            result, self.m_result = self.m_result, None
            return result
        except Exception:
            raise
        finally:
            pass
