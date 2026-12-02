"""Strict parameter value parsing and validation."""

import math


from src.dsp_core import ServiceResult, StatusCode
from src.dsp_math.primitive_constants import DspPrimitiveConstants


class DspValueValidator:
    """Strict type-safe parameter validators rejecting booleans passed as numbers and NaN/Inf."""

    @classmethod
    def parse_finite_float(
        cls,
        val: object,
        lo: float,
        hi: float,
        err_msg: str = DspPrimitiveConstants.MSG_INVALID_FLOAT,
    ) -> ServiceResult[float]:
        """Validate numeric (non-bool), finite float within [lo, hi]."""
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            return ServiceResult.err(err_msg, code=StatusCode.INVALID_PARAMETER)
        numeric = float(val)
        if not math.isfinite(numeric) or numeric < lo or numeric > hi:
            return ServiceResult.err(err_msg, code=StatusCode.INVALID_PARAMETER)
        return ServiceResult.ok(numeric)

    @classmethod
    def parse_bool(
        cls,
        val: object,
        err_msg: str = DspPrimitiveConstants.MSG_INVALID_BOOL,
    ) -> ServiceResult[bool]:
        """Validate strict Python boolean parameter."""
        if not isinstance(val, bool):
            return ServiceResult.err(err_msg, code=StatusCode.INVALID_PARAMETER)
        return ServiceResult.ok(val)

    @classmethod
    def parse_str_choice(
        cls,
        val: object,
        allowed: tuple[str, ...],
        err_msg: str = DspPrimitiveConstants.MSG_INVALID_CHOICE,
    ) -> ServiceResult[str]:
        """Validate case-exact/normalized string choice from allowed options."""
        if not isinstance(val, str):
            return ServiceResult.err(err_msg, code=StatusCode.INVALID_PARAMETER)
        stripped = val.strip()
        if stripped not in allowed:
            return ServiceResult.err(err_msg, code=StatusCode.INVALID_PARAMETER)
        return ServiceResult.ok(stripped)
