"""M14 T04: the measured response follows the drawn curve (EQ-R2, R3, R4, R6, R11)."""

import numpy as np
import pytest

from src.dsp_core import NodeConfigMode, ServiceResult, StatusCode
from src.dsp_nodes.eq import EqConstants
from src.dsp_nodes.eq.eq_designer import EqDesigner
from tests.support.eq_probe import EqProbe


class TestEqResponseSpec:
    """What comes out of the node compared with what was drawn."""

    # Largest allowed distance from the drawn curve (EQ-R3).
    FEW_BANDS_LIMIT_DB: float = 2.0
    GENTLE_LIMIT_DB: float = 0.75
    LIMIT_DB: float = 1.2

    @staticmethod
    def c_Gains(shape: str, count: int) -> list[float]:
        """Gains of a named test curve on count bands."""
        try:
            x = np.linspace(0.0, 1.0, count)
            if shape == "gentle":
                return [float(g) for g in 4.0 * np.sin(np.pi * x)]
            if shape == "old_default":
                query = np.log2(EqProbe.c_Bands(count))
                known = np.log2(EqProbe.BANDS_10)
                return [float(g) for g in np.interp(query, known, EqProbe.OLD_DEFAULT_GAINS)]
            if shape == "all_boost":
                return [12.0] * count
            return [12.0 if i == count // 2 else 0.0 for i in range(count)]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("shape", ["gentle", "old_default", "all_boost", "single"])
    @pytest.mark.parametrize("count", [3, 5, 7, 10, 15, 32])
    def test_r3_follows_the_drawn_curve(self, count: int, shape: str) -> None:
        """EQ-R3: 1.2 dB for 7-32 bands (0.75 gentle), 2 dB for 3-6."""
        try:
            bands, gains = EqProbe.c_Bands(count), self.c_Gains(shape, count)
            freqs, measured = EqProbe.c_Response(EqProbe.c_Configured(bands, gains))
            audible = (freqs >= 20.0) & (freqs <= 20000.0)
            error = np.abs(measured[audible] - EqProbe.s_Drawn(bands, gains, freqs[audible]))
            if count < EqConstants.FEW_BANDS_LIMIT:
                limit_db = self.FEW_BANDS_LIMIT_DB
            elif shape == "gentle":
                limit_db = self.GENTLE_LIMIT_DB
            else:
                limit_db = self.LIMIT_DB
            assert np.max(error) <= limit_db
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("index", range(2, 10))
    def test_r4_single_point_reads_its_gain(self, index: int) -> None:
        """EQ-R4: +12 dB from 125 Hz to 16 kHz."""
        try:
            gains = [12.0 if i == index else 0.0 for i in range(10)]
            node = EqProbe.c_Configured(list(EqProbe.BANDS_10), gains)
            freqs, measured = EqProbe.c_Response(node)
            assert abs(np.interp(EqProbe.BANDS_10[index], freqs, measured) - 12.0) <= 1.0
        except Exception:
            raise
        finally:
            pass

    def test_r6_full_boost_removes_nothing(self) -> None:
        """EQ-R6: +18 dB is a boost."""
        try:
            gains = [18.0 if i == 5 else 0.0 for i in range(10)]
            node = EqProbe.c_Configured(list(EqProbe.BANDS_10), gains)
            report = node.m_get_response_curve()
            assert report.m_is_ok()
            assert report.m_get_data().m_removed_hz == ()
            freqs, measured = EqProbe.c_Response(node)
            assert np.interp(1000.0, freqs, measured) >= 15.0
        except Exception:
            raise
        finally:
            pass

    def test_r2_reported_response_is_the_measured_one(self) -> None:
        """EQ-R2: within 0.1 dB above -40 dB, on a curve with a removal."""
        try:
            gains = [-18.0, -6.0, 4.0, 9.0, -18.0, 2.0, 12.0, -3.0, 6.0, 0.0]
            node = EqProbe.c_Configured(list(EqProbe.BANDS_10), gains, outGain=-3.0)
            report = node.m_get_response_curve()
            assert report.m_is_ok(), report.m_get_message()
            data = report.m_get_data()
            grid = np.asarray(data.m_freqs_hz, dtype=np.float64)
            reported = np.asarray(data.m_response_db, dtype=np.float64)
            assert len(grid) >= 100 and grid[0] <= 20.5 and grid[-1] >= 19500.0
            assert len(reported) == len(grid) == len(data.m_target_db)
            freqs, measured = EqProbe.c_Response(node)
            audible = reported > -40.0
            assert np.max(np.abs(np.interp(grid, freqs, measured) - reported)[audible]) <= 0.1
        except Exception:
            raise
        finally:
            pass

    def test_the_drawn_curve_comes_from_the_published_design(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The settings that are heard are not designed a second time for the drawing."""
        try:
            gains = [0.0, 8.0, -8.0, 8.0, -8.0, 8.0, 0.0, 6.0, -6.0, 0.0]
            node = EqProbe.c_Configured(list(EqProbe.BANDS_10), gains)  # designed on each change
            refused: ServiceResult[None] = ServiceResult.s_Err("designed again", StatusCode.ERROR)
            monkeypatch.setattr(EqDesigner, "s_Design", staticmethod(lambda *_args: refused))
            report = node.m_get_response_curve()
            assert report.m_is_ok(), report.m_get_message()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("mode", [NodeConfigMode.BASIC, NodeConfigMode.ADVANCED])
    def test_r11_basic_mode_draws_the_monotone_spline(self, mode: NodeConfigMode) -> None:
        """EQ-R11: Basic ignores the stored curve type; Advanced uses it."""
        try:
            gains = [0.0, 8.0, -8.0, 8.0, -8.0, 8.0, 0.0, 6.0, -6.0, 0.0]
            node = EqProbe.c_Configured(
                list(EqProbe.BANDS_10), gains, mode=mode, curveType="polyline"
            )
            report = node.m_get_response_curve()
            assert report.m_is_ok(), report.m_get_message()
            data = report.m_get_data()
            grid = np.asarray(data.m_freqs_hz, dtype=np.float64)
            smooth = EqProbe.s_Drawn(list(EqProbe.BANDS_10), gains, grid)
            straight = np.interp(np.log2(grid), np.log2(EqProbe.BANDS_10), gains)
            expected = smooth if mode == NodeConfigMode.BASIC else straight
            assert np.max(np.abs(np.asarray(data.m_target_db) - expected)) <= 0.05
        except Exception:
            raise
        finally:
            pass
