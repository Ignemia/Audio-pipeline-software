"""M14 T03: the six curve types (EQ-R10, 8.2)."""

from typing import Any

import numpy as np
import pytest
from scipy.interpolate import CubicHermiteSpline, PchipInterpolator

from src.dsp_math import CurveInterpolatorFactory, CurveType
from tests.support.milestone_plan_loader import MilestonePlanLoader

X = np.array([5.0, 6.0, 7.5, 8.0, 10.0, 12.0, 14.0])
Y = np.array([-6.0, 2.0, 2.0, 12.0, -9.0, 0.0, 6.0])
FINE = np.linspace(5.0, 14.0, 9001)
TYPES = ["pchip", "bezier", "bspline", "polyline", "arc", "handles"]


class TestCurveInterpolators:
    """Each type against its definition."""

    @staticmethod
    def c_Curve(
        name: str,
        query: np.ndarray,
        x: np.ndarray = X,
        y: np.ndarray = Y,
        slopes: np.ndarray | None = None,
        manual: np.ndarray | None = None,
    ) -> Any:
        """Evaluate the factory's curve of a type."""
        try:
            req = MilestonePlanLoader.s_Require
            knots_cls = req("M14", "src.dsp_math", "CurveKnots")
            factory = req("M14", "src.dsp_math", "CurveInterpolatorFactory")
            curve_type = req("M14", "src.dsp_math", "CurveType")(name)
            knots = knots_cls(
                x,
                y,
                np.zeros_like(x) if slopes is None else slopes,
                np.zeros(len(x), dtype=bool) if manual is None else manual,
            )
            return factory.s_Create(curve_type).m_evaluate(knots, query)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("name", [t for t in TYPES if t != "bspline"])
    def test_passes_through_its_points(self, name: str) -> None:
        """EQ-R10: all but B-spline interpolate."""
        try:
            np.testing.assert_allclose(self.c_Curve(name, X), Y, atol=1e-9)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("name", TYPES)
    def test_is_flat_beyond_the_end_points(self, name: str) -> None:
        """EQ-R10: constant outside."""
        try:
            low = self.c_Curve(name, np.array([0.0, 4.0, X[0]]))
            high = self.c_Curve(name, np.array([X[-1], 15.0, 20.0]))
            assert np.ptp(low) <= 1e-9 and np.ptp(high) <= 1e-9
        except Exception:
            raise
        finally:
            pass

    def test_monotone_is_pchip(self) -> None:
        """8.2: Fritsch-Carlson as SciPy does it."""
        try:
            np.testing.assert_allclose(
                self.c_Curve("pchip", FINE), PchipInterpolator(X, Y)(FINE), atol=1e-9
            )
        except Exception:
            raise
        finally:
            pass

    def test_monotone_never_overshoots(self) -> None:
        """EQ-R10: each segment stays between its ends."""
        try:
            for i in range(len(X) - 1):
                values = self.c_Curve("pchip", np.linspace(X[i], X[i + 1], 200))
                assert np.min(values) >= min(Y[i], Y[i + 1]) - 1e-9
                assert np.max(values) <= max(Y[i], Y[i + 1]) + 1e-9
        except Exception:
            raise
        finally:
            pass

    def test_catmull_rom_slopes(self) -> None:
        """8.2: inner slope across the neighbours, end slope = end secant."""
        try:
            slopes = np.empty_like(Y)
            slopes[1:-1] = (Y[2:] - Y[:-2]) / (X[2:] - X[:-2])
            slopes[0] = (Y[1] - Y[0]) / (X[1] - X[0])
            slopes[-1] = (Y[-1] - Y[-2]) / (X[-1] - X[-2])
            np.testing.assert_allclose(
                self.c_Curve("bezier", FINE), CubicHermiteSpline(X, Y, slopes)(FINE), atol=1e-9
            )
        except Exception:
            raise
        finally:
            pass

    def test_b_spline_smooths_evenly_spaced_points(self) -> None:
        """8.2: (y[i-1] + 4 y[i] + y[i+1]) / 6 at each x, end gain mirrored."""
        try:
            x = np.arange(5.0, 10.0)
            y = np.array([0.0, 12.0, -6.0, 6.0, 0.0])
            padded = np.concatenate([y[:1], y, y[-1:]])
            expected = (padded[:-2] + 4.0 * padded[1:-1] + padded[2:]) / 6.0
            np.testing.assert_allclose(self.c_Curve("bspline", x, x, y), expected, atol=1e-6)
            dense = self.c_Curve("bspline", np.linspace(5.0, 9.0, 2000), x, y)
            assert np.min(dense) >= -6.0 and np.max(dense) <= 12.0
        except Exception:
            raise
        finally:
            pass

    def test_polyline_is_straight(self) -> None:
        """EQ-R10: straight on the log axis."""
        try:
            np.testing.assert_allclose(
                self.c_Curve("polyline", FINE), np.interp(FINE, X, Y), atol=1e-9
            )
        except Exception:
            raise
        finally:
            pass

    def test_arc_has_no_corner(self) -> None:
        """EQ-R10: same slope on both sides of every point."""
        try:
            step = 1e-6
            for knot in X[1:-1]:
                left, at, right = self.c_Curve("arc", np.array([knot - step, knot, knot + step]))
                assert (at - left) / step == pytest.approx((right - at) / step, abs=0.05)
        except Exception:
            raise
        finally:
            pass

    def test_arc_never_doubles_back_on_steep_segments(self) -> None:
        """EQ-R10: single-valued and continuous at 216 dB per octave."""
        try:
            x = np.array([10.0, 10.0 + 1.0 / 6.0, 10.0 + 2.0 / 6.0])
            y = np.array([0.0, 18.0, -18.0])
            dense = self.c_Curve("arc", np.arange(x[0], x[-1], 1e-4), x, y)
            assert np.all(np.isfinite(dense)) and np.max(np.abs(np.diff(dense))) < 1.0
        except Exception:
            raise
        finally:
            pass

    def test_arc_through_a_straight_line_is_that_line(self) -> None:
        """8.2: collinear points give a line."""
        try:
            line = 2.0 * X - 15.0
            np.testing.assert_allclose(
                self.c_Curve("arc", FINE, X, line), 2.0 * FINE - 15.0, atol=1e-6
            )
        except Exception:
            raise
        finally:
            pass

    def test_handles_set_the_slope(self) -> None:
        """EQ-R10: the chosen slope at a manual point."""
        try:
            slopes = np.array([0.0, 0.0, 0.0, -7.0, 0.0, 0.0, 0.0])
            manual = np.arange(len(X)) == 3
            step = 1e-6
            query = np.array([X[3] - step, X[3] + step])
            left, right = self.c_Curve("handles", query, slopes=slopes, manual=manual)
            assert (right - left) / (2 * step) == pytest.approx(-7.0, abs=0.05)
        except Exception:
            raise
        finally:
            pass

    def test_untouched_handles_follow_the_monotone_spline(self) -> None:
        """8.2: no manual slope means pchip slopes."""
        try:
            np.testing.assert_allclose(
                self.c_Curve("handles", FINE), PchipInterpolator(X, Y)(FINE), atol=1e-9
            )
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("name", TYPES)
    @pytest.mark.parametrize(("points", "level"), [(0, 0.0), (1, -4.5)])
    def test_fewer_than_two_points_give_a_flat_curve(
        self, name: str, points: int, level: float
    ) -> None:
        """No point draws 0 dB, a single point draws its own gain."""
        try:
            x = np.full(points, 9.0)
            y = np.full(points, level)
            query = np.array([5.0, 9.0, 14.0])
            np.testing.assert_array_equal(self.c_Curve(name, query, x, y), np.full(3, level))
        except Exception:
            raise
        finally:
            pass

    def test_every_curve_type_has_an_interpolator(self) -> None:
        """A new CurveType without an entry is found here."""
        try:
            assert set(CurveInterpolatorFactory.TYPES) == set(CurveType)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("unknown", [None, "spiral", "arc"])
    def test_unknown_type_is_refused(self, unknown: Any) -> None:
        """Anything that is not a CurveType member raises instead of drawing another curve."""
        try:
            with pytest.raises(RuntimeError, match="s_Create failed"):
                CurveInterpolatorFactory.s_Create(unknown)
        except Exception:
            raise
        finally:
            pass
