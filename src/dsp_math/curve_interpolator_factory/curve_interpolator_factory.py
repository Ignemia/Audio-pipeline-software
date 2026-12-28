"""Factory of the interpolator that draws a curve type."""

from typing import ClassVar

from src.dsp_math.b_spline_interpolator import BSplineInterpolator
from src.dsp_math.catmull_rom_interpolator import CatmullRomInterpolator
from src.dsp_math.circular_arc_interpolator import CircularArcInterpolator
from src.dsp_math.enums import CurveType
from src.dsp_math.handle_spline_interpolator import HandleSplineInterpolator
from src.dsp_math.i_curve_interpolator import ICurveInterpolator
from src.dsp_math.monotone_spline_interpolator import MonotoneSplineInterpolator
from src.dsp_math.polyline_interpolator import PolylineInterpolator


class CurveInterpolatorFactory:
    """Creates the interpolator of a curve type, the monotone spline for an unknown one."""

    TYPES: ClassVar[dict[CurveType, type[ICurveInterpolator]]] = {
        CurveType.PCHIP: MonotoneSplineInterpolator,
        CurveType.BEZIER: CatmullRomInterpolator,
        CurveType.BSPLINE: BSplineInterpolator,
        CurveType.POLYLINE: PolylineInterpolator,
        CurveType.ARC: CircularArcInterpolator,
        CurveType.HANDLES: HandleSplineInterpolator,
    }

    @staticmethod
    def s_Create(curve_type: CurveType) -> ICurveInterpolator:
        """Return a new interpolator; the monotone spline for anything unknown."""
        try:
            return CurveInterpolatorFactory.TYPES.get(curve_type, MonotoneSplineInterpolator)()
        except Exception as exc:
            raise RuntimeError("CurveInterpolatorFactory.s_Create failed") from exc
        finally:
            pass
