"""M14 T06: identity, ranges, consistency and audition copy (EQ-R1, R5, R13, R16)."""

import numpy as np
import pytest

from tests.support.eq_probe import EqProbe


class TestEqNodeSpec:
    """Parameter contract of the node, checked through its public interface."""

    @staticmethod
    def c_Noise() -> np.ndarray:
        """Reproducible float32 noise."""
        try:
            return np.random.default_rng(11).uniform(-0.8, 0.8, 4800).astype(np.float32)
        except Exception:
            raise
        finally:
            pass

    def test_r1_flat_is_bit_identical(self) -> None:
        """EQ-R1: all gains and output gain 0."""
        try:
            noise = self.c_Noise()
            node = EqProbe.c_Configured(list(EqProbe.BANDS_10), [0.0] * 10)
            np.testing.assert_array_equal(EqProbe.c_Run(node, noise), noise)
        except Exception:
            raise
        finally:
            pass

    def test_output_gain_scales_a_flat_curve(self) -> None:
        """8.1: outGain in dB."""
        try:
            noise = self.c_Noise()
            node = EqProbe.c_Configured(list(EqProbe.BANDS_10), [0.0] * 10, outGain=-6.0)
            expected = noise * 10 ** (-6.0 / 20.0)
            np.testing.assert_allclose(EqProbe.c_Run(node, noise), expected, atol=1e-4)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("count", [3, 32])
    @pytest.mark.parametrize("gain", [-18.0, 18.0])
    def test_r5_limits_are_accepted(self, count: int, gain: float) -> None:
        """EQ-R5: the range ends are valid."""
        try:
            gains = [gain] + [0.0] * (count - 1)
            node = EqProbe.c_Configured(EqProbe.c_Bands(count), gains, outGain=gain)
            assert node.m_get_all_parameters()["bandCount"] == count
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("count", "gain", "out_gain"),
        [(10, 18.1, 0.0), (10, -18.1, 0.0), (2, 0.0, 0.0), (33, 0.0, 0.0), (10, 0.0, 19.0)],
    )
    def test_r5_out_of_range_is_rejected(self, count: int, gain: float, out_gain: float) -> None:
        """EQ-R5: nothing outside the ranges gets in."""
        try:
            node = EqProbe.c_Configured(list(EqProbe.BANDS_10), [3.0] * 10)
            before = node.m_get_all_parameters()
            bad = EqProbe.s_Params(EqProbe.c_Bands(count), [gain] * count, outGain=out_gain)
            assert node.m_apply_parameter_batch(bad).m_is_err()
            assert node.m_get_all_parameters() == before
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        "bad",
        [
            {"gains": [0.0] * 9},
            {"frequencies": [float(100 * i) for i in range(1, 10)]},
            {"bandCount": 7},
            {"slopes": [0.0] * 9},
            {"slopeManual": [0] * 11},
            {"frequencies": [100, 200, 150, 400, 500, 600, 700, 800, 900, 1000]},
            {"frequencies": [100, 104, 200, 300, 400, 500, 600, 700, 800, 900]},
            {"curveType": "sideways"},
        ],
    )
    def test_r13_inconsistent_update_changes_nothing(self, bad: dict[str, object]) -> None:
        """EQ-R13: rejected as a whole."""
        try:
            node = EqProbe.c_Configured(list(EqProbe.BANDS_10), [3.0] * 10)
            before = node.m_get_all_parameters()
            assert node.m_apply_parameter_batch(bad).m_is_err()
            assert node.m_get_all_parameters() == before
        except Exception:
            raise
        finally:
            pass

    def test_r16_audition_copy_sounds_the_same(self) -> None:
        """EQ-R16: clone output equals the live node's."""
        try:
            gains = [-18.0, -6.0, 4.0, 9.0, -4.0, 2.0, 12.0, -3.0, 6.0, 0.0]
            node = EqProbe.c_Configured(list(EqProbe.BANDS_10), gains)
            noise = self.c_Noise()
            clone = node.m_create_audition_clone()
            wet = EqProbe.c_Run(node, noise)
            assert not np.array_equal(wet, noise)
            np.testing.assert_array_equal(EqProbe.c_Run(clone, noise), wet)
        except Exception:
            raise
        finally:
            pass
