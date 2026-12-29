"""Rules for equalizer values, without any stored state."""

from typing import Any

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_math import CurveType, DspValueValidator
from src.dsp_nodes.eq.eq_constants import EqConstants
from src.dsp_nodes.eq.eq_param_keys import EqParamKeys


class EqParameterRules:
    """Checks single values and the rules across several of them."""

    @classmethod
    def c_Parse(cls, key: str, value: object) -> ServiceResult[object]:
        """Return the canonical value for key, or what was expected; unknown keys pass."""
        try:
            if key not in EqParamKeys.ALL_KEYS:
                return ServiceResult.s_Ok(value)
            parsed: ServiceResult
            if key == EqParamKeys.BAND_COUNT:
                parsed = cls.s_ParseBandCount(value)
            elif key == EqParamKeys.CURVE_TYPE:
                parsed = cls.s_ParseCurveType(value)
            elif key in (EqParamKeys.LOCK_HORIZONTAL, EqParamKeys.LOCK_VERTICAL):
                parsed = cls.s_ParseSwitch(value)
            elif key == EqParamKeys.OUT_GAIN:
                parsed = cls.s_ParseNumber(value, EqConstants.MIN_GAIN_DB, EqConstants.MAX_GAIN_DB)
            else:
                parsed = cls.c_ParseBandList(key, value)
            if parsed.m_is_err():
                message = EqConstants.MSG_BAD_VALUE.format(
                    key=key, expected=parsed.m_get_message()
                )
                return ServiceResult.s_Err(message, StatusCode.INVALID_PARAMETER)
            return ServiceResult.s_Ok(parsed.m_get_data())
        except Exception as exc:
            return ServiceResult.s_Err(f"EQ validation error: {exc}", StatusCode.INVALID_PARAMETER)
        finally:
            pass

    @staticmethod
    def s_ParseBandCount(value: object) -> ServiceResult[object]:
        """A whole number of bands within the limits."""
        try:
            whole = isinstance(value, int) and not isinstance(value, bool)
            if whole and EqConstants.MIN_BANDS <= value <= EqConstants.MAX_BANDS:
                return ServiceResult.s_Ok(value)
            return ServiceResult.s_Err(EqConstants.EXPECTED_BAND_COUNT)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def s_ParseCurveType(value: object) -> ServiceResult[object]:
        """The name of a way to draw the curve."""
        try:
            curve_type = DspValueValidator.s_ParseEnum(value, CurveType).m_get_data()
            if curve_type is not None:
                return ServiceResult.s_Ok(curve_type.value)
            names = ", ".join(member.value for member in CurveType)
            return ServiceResult.s_Err(EqConstants.EXPECTED_CURVE_TYPE.format(names=names))
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def s_ParseSwitch(value: object) -> ServiceResult[object]:
        """A boolean, nothing that merely looks like one."""
        try:
            if isinstance(value, bool):
                return ServiceResult.s_Ok(value)
            return ServiceResult.s_Err(EqConstants.EXPECTED_SWITCH)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def s_ParseNumber(value: object, low: float, high: float) -> ServiceResult[float]:
        """A finite number within the limits."""
        try:
            expected = EqConstants.EXPECTED_NUMBER.format(low=low, high=high)
            return DspValueValidator.s_ParseFiniteFloat(value, low, high, expected)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    @classmethod
    def c_ParseBandList(cls, key: str, value: object) -> ServiceResult[object]:
        """One entry per band: frequencies, gains, slopes or slope flags."""
        try:
            if not (
                isinstance(value, (list, tuple))
                and EqConstants.MIN_BANDS <= len(value) <= EqConstants.MAX_BANDS
            ):
                return ServiceResult.s_Err(EqConstants.EXPECTED_LIST)
            if key == EqParamKeys.SLOPE_MANUAL:
                if all(flag in (0, 1) for flag in value):
                    return ServiceResult.s_Ok([int(flag) for flag in value])
                return ServiceResult.s_Err(EqConstants.EXPECTED_FLAGS)
            limits = {
                EqParamKeys.FREQUENCIES: (
                    EqConstants.MIN_FREQUENCY_HZ,
                    EqConstants.MAX_FREQUENCY_HZ,
                ),
                EqParamKeys.GAINS: (EqConstants.MIN_GAIN_DB, EqConstants.MAX_GAIN_DB),
                EqParamKeys.SLOPES: (
                    -EqConstants.MAX_SLOPE_DB_PER_OCT,
                    EqConstants.MAX_SLOPE_DB_PER_OCT,
                ),
            }
            low, high = limits[key]
            parsed = [cls.s_ParseNumber(item, low, high) for item in value]
            if any(result.m_is_err() for result in parsed):
                return ServiceResult.s_Err(
                    EqConstants.EXPECTED_NUMBERS.format(low=low, high=high)
                )
            return ServiceResult.s_Ok([result.m_get_data() for result in parsed])
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def s_Defaults() -> dict[str, Any]:
        """Return a new copy of the flat 10-band default."""
        try:
            count = EqConstants.DEFAULT_BANDS
            return {
                EqParamKeys.BAND_COUNT: count,
                EqParamKeys.FREQUENCIES: list(EqConstants.DEFAULT_FREQUENCIES),
                EqParamKeys.GAINS: [0.0] * count,
                EqParamKeys.CURVE_TYPE: CurveType.PCHIP.value,
                EqParamKeys.SLOPES: [0.0] * count,
                EqParamKeys.SLOPE_MANUAL: [0] * count,
                EqParamKeys.LOCK_HORIZONTAL: True,
                EqParamKeys.LOCK_VERTICAL: False,
                EqParamKeys.OUT_GAIN: 0.0,
            }
        except Exception as exc:
            raise RuntimeError("EqParameterRules.s_Defaults failed") from exc
        finally:
            pass

    @classmethod
    def c_CheckConsistency(
        cls, params: dict[str, object], stored: dict[str, Any] | None = None
    ) -> ServiceResult[bool]:
        """Check the cross-field rules of stored (the default if None) overlaid with params."""
        try:
            merged: dict[str, Any] = cls.s_Defaults() if stored is None else {**stored}
            for key, value in params.items():
                parsed = cls.c_Parse(key, value)
                if parsed.m_is_err():
                    return ServiceResult.s_Err(parsed.m_get_message(), parsed.m_get_code(), False)
                merged[key] = parsed.m_get_data()
            count = merged[EqParamKeys.BAND_COUNT]
            lists = (
                EqParamKeys.FREQUENCIES,
                EqParamKeys.GAINS,
                EqParamKeys.SLOPES,
                EqParamKeys.SLOPE_MANUAL,
            )
            if any(len(merged[key]) != count for key in lists):
                return ServiceResult.s_Err(
                    EqConstants.MSG_LENGTHS, StatusCode.INVALID_PARAMETER, False
                )
            frequencies = merged[EqParamKeys.FREQUENCIES]
            steps = zip(frequencies, frequencies[1:], strict=False)
            if any(high - low < EqConstants.MIN_SPACING_HZ for low, high in steps):
                return ServiceResult.s_Err(
                    EqConstants.MSG_SPACING, StatusCode.INVALID_PARAMETER, False
                )
            return ServiceResult.s_Ok(True)
        except Exception as exc:
            return ServiceResult.s_Err(f"EQ check error: {exc}", StatusCode.ERROR, False)
        finally:
            pass
