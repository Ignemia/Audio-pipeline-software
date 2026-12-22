# ruff: noqa: ARG002, ARG004  (M14 contract skeleton; removed with the implementation)
"""Parsed, consistent settings of the eq node."""

from src.dsp_core import NodeConfigMode, ServiceResult, StatusCode
from src.dsp_math import CurveType
from src.dsp_nodes.eq.eq_settings import EqSettings


class EqParameterConfig:
    """Parsed, consistent settings of the eq node."""

    def m_parse(self, key: str, value: object) -> ServiceResult[object]:
        """Return the canonical value for key."""
        try:
            return ServiceResult.s_Err("EQ parsing is not built", StatusCode.ERROR)
        except Exception:
            return ServiceResult.s_Err("EQ parsing is not built", StatusCode.ERROR)
        finally:
            pass

    def m_store(self, key: str, canonical: object) -> bool:
        """Store a parsed value."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    def m_check_consistency(self, params: dict[str, object]) -> ServiceResult[bool]:
        """Check the cross-field rules of an update."""
        try:
            return ServiceResult.s_Err("EQ checks are not built", StatusCode.ERROR, False)
        except Exception:
            return ServiceResult.s_Err("EQ checks are not built", StatusCode.ERROR, False)
        finally:
            pass

    def m_snapshot_params(self) -> dict[str, object]:
        """Return all parameters."""
        try:
            return {}
        except Exception:
            return {}
        finally:
            pass

    def m_reset_defaults(self) -> bool:
        """Restore the defaults."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    def m_get_settings(self, mode: NodeConfigMode) -> EqSettings:
        """Return the design input for the mode."""
        try:
            return EqSettings((), (), CurveType.PCHIP, (), (), 0.0)
        except Exception:
            return EqSettings((), (), CurveType.PCHIP, (), (), 0.0)
        finally:
            pass
