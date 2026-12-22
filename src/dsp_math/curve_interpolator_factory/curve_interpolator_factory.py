# ruff: noqa: ARG002, ARG004  (M14 contract skeleton; removed with the implementation)
"""Interpolator for a curve type."""

from src.dsp_math.enums import CurveType
from src.dsp_math.i_curve_interpolator import ICurveInterpolator
from src.dsp_math.monotone_spline_interpolator import MonotoneSplineInterpolator


class CurveInterpolatorFactory:
    """Interpolator for a curve type."""

    @staticmethod
    def s_Create(curve_type: CurveType) -> ICurveInterpolator:
        """Return a new interpolator."""
        try:
            return MonotoneSplineInterpolator()
        except Exception:
            return MonotoneSplineInterpolator()
        finally:
            pass
