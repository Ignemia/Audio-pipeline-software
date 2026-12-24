"""M14 T05: a point at -18 dB removes its band (EQ-R7, R8, R9)."""

from typing import Any

import numpy as np
import pytest

from tests.support.eq_probe import EqProbe


class TestEqRemovalSpec:
    """Removed regions are measured on the node's output."""

    @staticmethod
    def c_Region(bands: list[float], first: int, last: int) -> tuple[float, float]:
        """Edges of the region removed by points first..last (EQ 8.3)."""
        try:
            low = 0.0 if first == 0 else float(np.sqrt(bands[first - 1] * bands[first]))
            top = EqProbe.RATE / 2.0
            high = top if last == len(bands) - 1 else float(np.sqrt(bands[last] * bands[last + 1]))
            return low, high
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Inside(freqs: np.ndarray, region: tuple[float, float]) -> Any:
        """Mask of measured bins inside region."""
        try:
            return (freqs >= region[0]) & (freqs <= region[1])
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("neighbour_db", [0.0, 18.0])
    @pytest.mark.parametrize(
        ("count", "index"),
        [(10, 0), (10, 4), (10, 9), (7, 3), (15, 7), (32, 1), (32, 16), (3, 1)],
    )
    def test_r7_removed_band_is_48_db_down(
        self, count: int, index: int, neighbour_db: float
    ) -> None:
        """EQ-R7: every frequency of the region, whatever the neighbours."""
        try:
            bands = EqProbe.c_Bands(count)
            gains = [neighbour_db] * count
            gains[index] = -18.0
            freqs, measured = EqProbe.c_Response(EqProbe.c_Configured(bands, gains))
            region = self.c_Region(bands, index, index)
            assert np.max(measured[self.c_Inside(freqs, region)]) <= -48.0
        except Exception:
            raise
        finally:
            pass

    def test_r7_sixth_octave_spacing(self) -> None:
        """EQ-R7: still 48 dB with bands 1/6 octave apart."""
        try:
            bands = [float(1000.0 * 2.0 ** (k / 6.0)) for k in range(5)]
            node = EqProbe.c_Configured(bands, [0.0, 0.0, -18.0, 0.0, 0.0])
            freqs, measured = EqProbe.c_Response(node)
            assert np.max(measured[self.c_Inside(freqs, self.c_Region(bands, 2, 2))]) <= -48.0
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("kept_db", [0.0, 6.0])
    @pytest.mark.parametrize("index", [0, 4, 9])
    def test_r8_neighbours_keep_their_gain(self, index: int, kept_db: float) -> None:
        """EQ-R8: kept points within 1.2 dB of their gain."""
        try:
            gains = [kept_db] * 10
            gains[index] = -18.0
            node = EqProbe.c_Configured(list(EqProbe.BANDS_10), gains)
            freqs, measured = EqProbe.c_Response(node)
            kept = [f for i, f in enumerate(EqProbe.BANDS_10) if i != index]
            assert np.max(np.abs(np.interp(kept, freqs, measured) - kept_db)) <= 1.2
        except Exception:
            raise
        finally:
            pass

    def test_r9_neighbouring_removals_leave_no_gap(self) -> None:
        """EQ-R9: one region, reported once."""
        try:
            bands = list(EqProbe.BANDS_10)
            gains = [-18.0 if i in (3, 4, 5) else 0.0 for i in range(10)]
            node = EqProbe.c_Configured(bands, gains)
            report = node.m_get_response_curve()
            assert report.m_is_ok(), report.m_get_message()
            removed = report.m_get_data()["removed"]
            region = self.c_Region(bands, 3, 5)
            assert len(removed) == 1
            assert removed[0]["low_hz"] == pytest.approx(region[0], rel=0.01)
            assert removed[0]["high_hz"] == pytest.approx(region[1], rel=0.01)
            freqs, measured = EqProbe.c_Response(node)
            assert np.max(measured[self.c_Inside(freqs, region)]) <= -48.0
        except Exception:
            raise
        finally:
            pass

    def test_r9_all_points_removed_is_silence(self) -> None:
        """EQ-R9: nothing gets through."""
        try:
            node = EqProbe.c_Configured(list(EqProbe.BANDS_10), [-18.0] * 10)
            noise = np.random.default_rng(7).uniform(-0.5, 0.5, 9600).astype(np.float32)
            assert np.max(np.abs(EqProbe.c_Run(node, noise))) <= 1e-4
        except Exception:
            raise
        finally:
            pass
