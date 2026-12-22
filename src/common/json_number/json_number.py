"""Numbers from requests and files: True, texts, NaN and infinity are not numbers."""

import math


class JsonNumber:
    """Strict reading; NumericClampHelper is the lenient one that also takes numeric text."""

    @staticmethod
    def s_Float(value: object) -> float | None:
        """Return a finite number as float, or None."""
        try:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                return None
            number = float(value)
            return number if math.isfinite(number) else None
        except Exception:
            return None
        finally:
            pass

    @staticmethod
    def s_Int(value: object) -> int | None:
        """Return a whole number written without a decimal point, or None."""
        try:
            return value if isinstance(value, int) and not isinstance(value, bool) else None
        except Exception:
            return None
        finally:
            pass
