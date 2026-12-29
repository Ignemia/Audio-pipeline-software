"""Safe finite numeric parsing and clamping helpers guarding against bool/NaN/Inf."""

import math

from src.common import JsonNumber


class NumericClampHelper:
    """Safe finite numeric parsing and clamping helpers guarding against bool/NaN/Inf."""

    @staticmethod
    def s_ParseInt(value: object) -> int | None:
        """Parse a finite number or numeric string; a fraction is rounded to the nearest integer.

        bool, NaN and Inf give None.
        """
        try:
            whole = JsonNumber.s_Int(value)
            if whole is not None:
                return whole
            number = NumericClampHelper.s_ParseFloat(value)
            return None if number is None else round(number)
        except Exception:
            return None
        finally:
            pass

    @staticmethod
    def s_ParseFloat(value: object) -> float | None:
        """Parse finite float or numeric string cleanly, rejecting bool/NaN/Inf."""
        try:
            return JsonNumber.s_Float(float(value) if isinstance(value, str) else value)
        except Exception:
            return None
        finally:
            pass

    @staticmethod
    def s_ClampInt(value: int, minimum: int, maximum: int) -> int:
        """Clamp integer into inclusive [minimum, maximum]."""
        try:
            return max(minimum, min(maximum, value))
        except Exception:
            return minimum
        finally:
            pass

    @staticmethod
    def s_ClampFloat(value: float, minimum: float, maximum: float) -> float:
        """Clamp finite float into inclusive [minimum, maximum], falling back to minimum."""
        try:
            if not math.isfinite(value):
                return minimum
            return max(minimum, min(maximum, value))
        except Exception:
            return minimum
        finally:
            pass

