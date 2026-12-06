"""Safe finite numeric parsing and clamping helpers guarding against bool/NaN/Inf."""

import math


class NumericClampHelper:
    """Safe finite numeric parsing and clamping helpers guarding against bool/NaN/Inf."""

    @staticmethod
    def s_ParseInt(value: object) -> int | None:
        """Parse finite integer or numeric string cleanly, rejecting bool/NaN/Inf."""
        try:
            if isinstance(value, bool) or value is None:
                return None
            if isinstance(value, int):
                return value
            if isinstance(value, float):
                if not math.isfinite(value):
                    return None
                return round(value)
            if isinstance(value, str):
                stripped = value.strip()
                if not stripped:
                    return None
                parsed = float(stripped)
                if not math.isfinite(parsed):
                    return None
                return round(parsed)
            return None
        except Exception:
            return None
        finally:
            pass

    @staticmethod
    def s_ParseFloat(value: object) -> float | None:
        """Parse finite float or numeric string cleanly, rejecting bool/NaN/Inf."""
        try:
            if isinstance(value, bool) or value is None:
                return None
            if isinstance(value, (int, float)):
                as_float = float(value)
                return as_float if math.isfinite(as_float) else None
            if isinstance(value, str):
                stripped = value.strip()
                if not stripped:
                    return None
                as_float = float(stripped)
                return as_float if math.isfinite(as_float) else None
            return None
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

