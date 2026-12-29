"""Numbers from requests and files: True, texts, NaN and infinity are not numbers."""

import json
import math
from functools import partial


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

    @staticmethod
    def c_ReadFinite(raw_token: str, refusal: str) -> float:
        """Read one number of a JSON text; NaN, Infinity and one too large (1e999) are refused."""
        try:
            number = float(raw_token)
            if not math.isfinite(number):
                raise ValueError(f"{refusal}: {raw_token}")
            return number
        except ValueError:
            raise
        finally:
            pass

    @staticmethod
    def s_Decode(text: str, refusal: str) -> object:
        """Return what a JSON text holds; a ValueError starting with refusal for such a number."""
        try:
            read_finite = partial(JsonNumber.c_ReadFinite, refusal=refusal)
            return json.loads(text, parse_constant=read_finite, parse_float=read_finite)
        except (ValueError, RecursionError):
            raise
        finally:
            pass
