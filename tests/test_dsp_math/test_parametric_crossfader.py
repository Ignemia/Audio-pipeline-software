"""M10 S3: ParametricCrossfader equal-gain linear crossfade (dsp_math)."""

from typing import Any

import numpy as np

from tests.support.m10_hpf_test_constants import M10HpfTestConstants as K
from tests.support.milestone_plan_loader import MilestonePlanLoader


class TestParametricCrossfader:
    """T-XF-01..04."""

    @staticmethod
    def c_Make(fs: int) -> Any:
        """Build a crossfader for fs with the M10 slope-fade length, or skip until it exists."""
        try:
            cls = MilestonePlanLoader.s_Require(K.MILESTONE, K.MOD_MATH, "ParametricCrossfader")
            return cls(fs, K.SLOPE_XFADE_MS, K.BLOCK)
        except Exception:
            raise
        finally:
            pass

    def test_t_xf_01_length_per_sample_rate(self) -> None:
        """T-XF-01: fade length is round(fade_ms * fs / 1000) at 44.1 / 48 / 96 kHz."""
        try:
            for fs in K.FS_LIST:
                xf = self.c_Make(fs)
                assert xf.m_get_fade_length() == round(K.SLOPE_XFADE_MS * fs / 1000.0)
            assert self.c_Make(K.FS).m_get_fade_length() == K.SLOPE_XFADE_SAMPLES_48K
        except Exception:
            raise
        finally:
            pass

    def test_t_xf_02_equal_gain_and_endpoints(self) -> None:
        """T-XF-02: old=1,new=0 fades 1 -> 0 linearly; old=new=1 stays 1 (gains sum to 1)."""
        try:
            xf = self.c_Make(K.FS)
            n = xf.m_get_fade_length()
            ones = np.ones(n, dtype=np.float32)
            zeros = np.zeros(n, dtype=np.float32)
            dst = np.zeros(n, dtype=np.float32)
            assert xf.m_start() and xf.m_is_active()
            remaining = xf.m_blend_into(ones, zeros, dst, n)
            assert remaining == 0 and not xf.m_is_active()
            assert dst[0] > dst[n // 2] > dst[-1] >= 0.0
            assert np.all(np.diff(dst) <= 0.0)
            assert abs(float(dst[n // 2]) - 0.5) < 2.0 / n
            xf.m_start()
            xf.m_blend_into(ones, ones, dst, n)
            assert np.allclose(dst, 1.0, atol=1e-6)
        except Exception:
            raise
        finally:
            pass

    def test_t_xf_03_spans_block_boundaries(self) -> None:
        """T-XF-03: blending in 512-sample blocks equals one-shot blending; remaining drops."""
        try:
            one = self.c_Make(K.FS)
            split = self.c_Make(K.FS)
            n = one.m_get_fade_length()
            old = np.ones(n, dtype=np.float32)
            new = np.zeros(n, dtype=np.float32)
            ref = np.zeros(n, dtype=np.float32)
            got = np.zeros(n, dtype=np.float32)
            one.m_start()
            one.m_blend_into(old, new, ref, n)
            split.m_start()
            last = n
            for s in range(0, n, K.BLOCK):
                c = min(K.BLOCK, n - s)
                rem = split.m_blend_into(old[s : s + c], new[s : s + c], got[s : s + c], c)
                assert rem < last
                last = rem
            assert np.allclose(ref, got, atol=1e-7)
        except Exception:
            raise
        finally:
            pass

    def test_t_xf_04_inactive_passes_new_and_reset_cancels(self) -> None:
        """T-XF-04: when inactive the new buffer passes through; m_reset cancels a running fade."""
        try:
            xf = self.c_Make(K.FS)
            new = np.full(K.BLOCK, 0.25, dtype=np.float32)
            old = np.ones(K.BLOCK, dtype=np.float32)
            dst = np.zeros(K.BLOCK, dtype=np.float32)
            assert xf.m_blend_into(old, new, dst, K.BLOCK) == 0
            assert np.array_equal(dst, new)
            xf.m_start()
            assert xf.m_reset() and not xf.m_is_active()
        except Exception:
            raise
        finally:
            pass
