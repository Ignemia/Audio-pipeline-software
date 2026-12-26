"""Parsed, consistent settings of the eq node."""

from typing import Any

from src.dsp_core import NodeConfigMode, ServiceResult, StatusCode
from src.dsp_math import CurveType, DspValueValidator
from src.dsp_nodes.eq.eq_constants import EqConstants
from src.dsp_nodes.eq.eq_param_keys import EqParamKeys
from src.dsp_nodes.eq.eq_settings import EqSettings


class EqParameterConfig:
    """Checks single values and cross-field rules, stores them and builds the design input."""

    def __init__(self) -> None:
        """Start at the flat default."""
        try:
            self.__m_params: dict[str, Any] = {}
            self.m_reset_defaults()
        except Exception as exc:
            raise RuntimeError("EqParameterConfig failed") from exc
        finally:
            pass

    def m_parse(self, key: str, value: object) -> ServiceResult[object]:
        """Return the canonical value for key; unknown keys pass."""
        try:
            if key not in EqParamKeys.ALL_KEYS:
                return ServiceResult.s_Ok(value)
            canonical = self.c_Canonical(key, value)
            if canonical is None:
                message = EqConstants.MSG_BAD_VALUE.format(key=key)
                return ServiceResult.s_Err(message, StatusCode.INVALID_PARAMETER)
            return ServiceResult.s_Ok(canonical)
        except Exception as exc:
            return ServiceResult.s_Err(f"EQ validation error: {exc}", StatusCode.INVALID_PARAMETER)
        finally:
            pass

    @classmethod
    def c_Canonical(cls, key: str, value: object) -> object:
        """Canonical form of value, or None."""
        try:
            if key == EqParamKeys.BAND_COUNT:
                whole = isinstance(value, int) and not isinstance(value, bool)
                in_range = whole and EqConstants.MIN_BANDS <= value <= EqConstants.MAX_BANDS
                return value if in_range else None
            if key == EqParamKeys.CURVE_TYPE:
                return value if value in [member.value for member in CurveType] else None
            if key in (EqParamKeys.LOCK_HORIZONTAL, EqParamKeys.LOCK_VERTICAL):
                return value if isinstance(value, bool) else None
            if key == EqParamKeys.OUT_GAIN:
                return cls.c_Number(value, EqConstants.MIN_GAIN_DB, EqConstants.MAX_GAIN_DB)
            if not isinstance(value, (list, tuple)):
                return None
            if not EqConstants.MIN_BANDS <= len(value) <= EqConstants.MAX_BANDS:
                return None
            if key == EqParamKeys.SLOPE_MANUAL:
                valid = all(flag in (0, 1) for flag in value)
                return [int(flag) for flag in value] if valid else None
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
            numbers = [cls.c_Number(item, low, high) for item in value]
            return None if any(number is None for number in numbers) else numbers
        except Exception:
            return None
        finally:
            pass

    @staticmethod
    def c_Number(value: object, low: float, high: float) -> float | None:
        """A finite number within the limits, or None."""
        try:
            parsed = DspValueValidator.s_ParseFiniteFloat(value, low, high)
            return parsed.m_get_data() if parsed.m_is_ok() else None
        except Exception:
            return None
        finally:
            pass

    def m_store(self, key: str, canonical: object) -> bool:
        """Store a parsed value."""
        try:
            if key not in EqParamKeys.ALL_KEYS:
                return False
            self.__m_params[key] = canonical
            return True
        except Exception:
            return False
        finally:
            pass

    def m_check_consistency(self, params: dict[str, object]) -> ServiceResult[bool]:
        """Check the cross-field rules of the stored values overlaid with params."""
        try:
            merged: dict[str, Any] = {**self.__m_params}
            for key, value in params.items():
                parsed = self.m_parse(key, value)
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

    def m_snapshot_params(self) -> dict[str, object]:
        """Return copies of all parameters."""
        try:
            return {
                key: list(value) if isinstance(value, list) else value
                for key, value in self.__m_params.items()
            }
        except Exception:
            return {}
        finally:
            pass

    def m_reset_defaults(self) -> bool:
        """Restore the flat 10-band default."""
        try:
            count = EqConstants.DEFAULT_BANDS
            self.__m_params = {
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
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_settings(self, mode: NodeConfigMode) -> EqSettings:
        """Return the design input; Basic mode always draws the monotone spline."""
        try:
            params = self.__m_params
            advanced = mode == NodeConfigMode.ADVANCED
            return EqSettings(
                tuple(params[EqParamKeys.FREQUENCIES]),
                tuple(params[EqParamKeys.GAINS]),
                CurveType(params[EqParamKeys.CURVE_TYPE]) if advanced else CurveType.PCHIP,
                tuple(params[EqParamKeys.SLOPES]),
                tuple(bool(flag) for flag in params[EqParamKeys.SLOPE_MANUAL]),
                float(params[EqParamKeys.OUT_GAIN]),
            )
        except Exception as exc:
            raise RuntimeError("EqParameterConfig.m_get_settings failed") from exc
        finally:
            pass
