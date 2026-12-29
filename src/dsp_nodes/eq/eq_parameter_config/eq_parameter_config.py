"""Parsed, consistent settings of the eq node."""

from typing import Any

from src.dsp_core import NodeConfigMode, ServiceResult, StatusCode
from src.dsp_math import CurveType
from src.dsp_nodes.eq.eq_param_keys import EqParamKeys
from src.dsp_nodes.eq.eq_parameter_rules import EqParameterRules
from src.dsp_nodes.eq.eq_settings import EqSettings


class EqParameterConfig:
    """Stores the accepted values of one node and builds the design input."""

    def __init__(self) -> None:
        """Start at the flat default."""
        try:
            self.__m_params: dict[str, Any] = {}
            self.m_reset_defaults()
        except Exception as exc:
            raise RuntimeError("EqParameterConfig failed") from exc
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
            return EqParameterRules.s_CheckConsistency(params, self.__m_params)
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
            self.__m_params = EqParameterRules.s_Defaults()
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
