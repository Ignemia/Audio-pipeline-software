"""M14 T04: the measured response follows the drawn curve (EQ-R2, R3, R4, R6, R11)."""

import numpy as np
import pytest

from src.dsp_core import NodeConfigMode
from tests.support.eq_probe import EqProbe as P


class TestEqResponseSpec:
    """What comes out of the node compared with what was drawn."""

    @staticmethod
    def c_Gains(shape: str, count: int) -> list[float]:
        """Gains of a named test curve on count bands."""
        try:
            x = np.linspace(0.0, 1.0, count)
            if shape == "gentle":
                return [float(g) for g in 4.0 * np.sin(np.pi * x)]
            if shape == "old_default":
                query = np.log2(P.c_Bands(count))
                return [
                    float(g) for g in np.interp(query, np.log2(P.BANDS_10), P.OLD_DEFAULT_GAINS)
                ]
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
            if count < 7 and shape == "old_default":
                pytest.skip("EQ-R3 limits for few bands were set on smooth and single curves")
            bands, gains = P.c_Bands(count), self.c_Gains(shape, count)
            freqs, measured = P.c_Response(P.c_Configured(bands, gains))
            audible = (freqs >= 20.0) & (freqs <= 20000.0)
            error = np.abs(measured[audible] - P.s_Drawn(bands, gains, freqs[audible]))
            limit = 2.0 if count < 7 else 0.75 if shape == "gentle" else 1.2
            assert np.max(error) <= limit
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("index", range(2, 10))
    def test_r4_single_point_reads_its_gain(self, index: int) -> None:
        """EQ-R4: +12 dB from 125 Hz to 16 kHz."""
        try:
            gains = [12.0 if i == index else 0.0 for i in range(10)]
            freqs, measured = P.c_Response(P.c_Configured(list(P.BANDS_10), gains))
            assert abs(np.interp(P.BANDS_10[index], freqs, measured) - 12.0) <= 1.0
        except Exception:
            raise
        finally:
            pass

    def test_r6_full_boost_removes_nothing(self) -> None:
        """EQ-R6: +18 dB is a boost."""
        try:
            gains = [18.0 if i == 5 else 0.0 for i in range(10)]
            node = P.c_Configured(list(P.BANDS_10), gains)
            report = node.m_get_response_curve()
            assert report.m_is_ok()
            assert report.m_get_data()["removed"] == []
            freqs, measured = P.c_Response(node)
            assert np.interp(1000.0, freqs, measured) >= 15.0
        except Exception:
            raise
        finally:
            pass

    def test_r2_reported_response_is_the_measured_one(self) -> None:
        """EQ-R2: within 0.1 dB above -40 dB, on a curve with a removal."""
        try:
            gains = [-18.0, -6.0, 4.0, 9.0, -18.0, 2.0, 12.0, -3.0, 6.0, 0.0]
            node = P.c_Configured(list(P.BANDS_10), gains, outGain=-3.0)
            report = node.m_get_response_curve()
            assert report.m_is_ok(), report.m_get_message()
            data = report.m_get_data()
            grid = np.asarray(data["freqs_hz"], dtype=np.float64)
            reported = np.asarray(data["response_db"], dtype=np.float64)
            assert len(grid) >= 100 and grid[0] <= 20.5 and grid[-1] >= 19500.0
            assert len(reported) == len(grid) == len(data["target_db"])
            freqs, measured = P.c_Response(node)
            audible = reported > -40.0
            assert np.max(np.abs(np.interp(grid, freqs, measured) - reported)[audible]) <= 0.1
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("mode", [NodeConfigMode.BASIC, NodeConfigMode.ADVANCED])
    def test_r11_basic_mode_draws_the_monotone_spline(self, mode: NodeConfigMode) -> None:
        """EQ-R11: Basic ignores the stored curve type; Advanced uses it."""
        try:
            gains = [0.0, 8.0, -8.0, 8.0, -8.0, 8.0, 0.0, 6.0, -6.0, 0.0]
            node = P.c_Configured(list(P.BANDS_10), gains, mode=mode, curveType="polyline")
            report = node.m_get_response_curve()
            assert report.m_is_ok(), report.m_get_message()
            data = report.m_get_data()
            grid = np.asarray(data["freqs_hz"], dtype=np.float64)
            smooth = P.s_Drawn(list(P.BANDS_10), gains, grid)
            straight = np.interp(np.log2(grid), np.log2(P.BANDS_10), gains)
            expected = smooth if mode == NodeConfigMode.BASIC else straight
            assert np.max(np.abs(np.asarray(data["target_db"]) - expected)) <= 0.05
        except Exception:
            raise
        finally:
            pass
