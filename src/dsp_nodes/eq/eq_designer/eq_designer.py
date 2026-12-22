# ruff: noqa: ARG002, ARG004  (M14 contract skeleton; removed with the implementation)
"""Turns settings into coefficients and curves."""

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.eq.eq_design import EqDesign
from src.dsp_nodes.eq.eq_settings import EqSettings


class EqDesigner:
    """Turns settings into coefficients and curves."""

    @staticmethod
    def s_Design(settings: EqSettings, sample_rate: int) -> ServiceResult[EqDesign]:
        """Design the filters for settings."""
        try:
            return ServiceResult.s_Err("EQ design is not built", StatusCode.ERROR)
        except Exception:
            return ServiceResult.s_Err("EQ design is not built", StatusCode.ERROR)
        finally:
            pass
