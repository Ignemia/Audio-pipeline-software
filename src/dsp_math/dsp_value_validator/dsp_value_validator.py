"""Strict parameter value parsing and validation."""

import math
from enum import Enum
from typing import TypeVar

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_math.dsp_primitive_constants import DspPrimitiveConstants

E = TypeVar("E", bound=Enum)


class DspValueValidator:
    """Strict type-safe parameter validators rejecting booleans as numbers and NaN/Inf."""

    @staticmethod
    def s_ParseFiniteFloat(
        val: object,
        lo: float,
        hi: float,
        err_msg: str = DspPrimitiveConstants.MSG_INVALID_FLOAT,
    ) -> ServiceResult[float]:
        """Validate numeric (non-bool), finite float within [lo, hi]."""
        try:
            if isinstance(val, bool) or not isinstance(val, (int, float)):
                return ServiceResult.s_Err(err_msg, code=StatusCode.INVALID_PARAMETER)
            numeric = float(val)
            if not math.isfinite(numeric) or numeric < lo or numeric > hi:
                return ServiceResult.s_Err(err_msg, code=StatusCode.INVALID_PARAMETER)
            return ServiceResult.s_Ok(numeric)
        except OverflowError:  # a whole number too large for a float is out of range too
            return ServiceResult.s_Err(err_msg, code=StatusCode.INVALID_PARAMETER)
        except Exception as exc:
            return ServiceResult.s_Err(f"{err_msg}: {exc}", code=StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def s_ParseBool(
        val: object,
        err_msg: str = DspPrimitiveConstants.MSG_INVALID_BOOL,
    ) -> ServiceResult[bool]:
        """Validate strict Python boolean parameter."""
        try:
            if not isinstance(val, bool):
                return ServiceResult.s_Err(err_msg, code=StatusCode.INVALID_PARAMETER)
            return ServiceResult.s_Ok(val)
        except Exception as exc:
            return ServiceResult.s_Err(f"{err_msg}: {exc}", code=StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def s_ParseStrChoice(
        val: object,
        allowed: tuple[str, ...],
        err_msg: str = DspPrimitiveConstants.MSG_INVALID_CHOICE,
    ) -> ServiceResult[str]:
        """Validate normalized string choice from allowed options."""
        try:
            if not isinstance(val, str):
                return ServiceResult.s_Err(err_msg, code=StatusCode.INVALID_PARAMETER)
            stripped = val.strip()
            if stripped not in allowed:
                return ServiceResult.s_Err(err_msg, code=StatusCode.INVALID_PARAMETER)
            return ServiceResult.s_Ok(stripped)
        except Exception as exc:
            return ServiceResult.s_Err(f"{err_msg}: {exc}", code=StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def s_ParseEnum(
        val: object,
        enum_type: type[E],
        err_msg: str = DspPrimitiveConstants.MSG_INVALID_CHOICE,
    ) -> ServiceResult[E]:
        """Return the member of enum_type whose text value is val, spaces around it ignored."""
        try:
            if not isinstance(val, str):
                return ServiceResult.s_Err(err_msg, code=StatusCode.INVALID_PARAMETER)
            stripped = val.strip()
            for member in enum_type:
                if member.value == stripped:
                    return ServiceResult.s_Ok(member)
            return ServiceResult.s_Err(err_msg, code=StatusCode.INVALID_PARAMETER)
        except Exception as exc:
            return ServiceResult.s_Err(f"{err_msg}: {exc}", code=StatusCode.ERROR)
        finally:
            pass
