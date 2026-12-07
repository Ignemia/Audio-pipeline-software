"""M10 S1: BiquadSosCascade same-shape coefficient updates are in place and allocation-free."""

import tracemalloc
from typing import Any

import numpy as np
from scipy import signal

from src.dsp_math import BiquadSosCascade
from tests.support.m10_hpf_test_constants import M10HpfTestConstants as K
from tests.support.milestone_plan_loader import MilestonePlanLoader


class TestBiquadSosCascadeInPlace:
    """T-BSC-01..03."""

    @staticmethod
    def c_Sos(fc: float) -> np.ndarray:
        """Return a 4th-order Butterworth HPF SOS (2 sections) at fc."""
        try:
            return signal.butter(4, fc, "high", fs=K.FS, output="sos")
        except Exception:
            raise
        finally:
            pass

    def test_t_bsc_01_section_count_and_output_unchanged(self) -> None:
        """T-BSC-01: m_get_section_count exists; output equals scipy sosfilt with carried state."""
        try:
            MilestonePlanLoader.s_RequireMethod(
                K.MILESTONE, BiquadSosCascade, "m_get_section_count"
            )
            casc: Any = BiquadSosCascade()
            sos = self.c_Sos(K.DEFAULT_CUTOFF_HZ)
            assert casc.m_set_sos(sos)
            assert casc.m_get_section_count() == 2
            x = np.random.default_rng(1).standard_normal(4 * K.BLOCK).astype(np.float32)
            out = np.zeros_like(x)
            for s in range(0, x.shape[0], K.BLOCK):
                casc.m_process_into(x[s : s + K.BLOCK], out[s : s + K.BLOCK])
            ref = signal.sosfilt(sos, x.astype(np.float64)).astype(np.float32)
            assert np.array_equal(out, ref)
        except Exception:
            raise
        finally:
            pass

    def test_t_bsc_02_same_shape_update_preserves_state(self) -> None:
        """T-BSC-02: a same-shape m_set_sos keeps zi (no reset) so output continues from history."""
        try:
            MilestonePlanLoader.s_RequireMethod(
                K.MILESTONE, BiquadSosCascade, "m_get_section_count"
            )
            sos_a = self.c_Sos(K.DEFAULT_CUTOFF_HZ)
            sos_b = self.c_Sos(K.DEFAULT_CUTOFF_HZ + 1.0)
            x = np.random.default_rng(2).standard_normal(2 * K.BLOCK).astype(np.float32)
            casc: Any = BiquadSosCascade()
            casc.m_set_sos(sos_a)
            out = np.zeros_like(x)
            casc.m_process_into(x[: K.BLOCK], out[: K.BLOCK])
            assert casc.m_set_sos(sos_b)
            casc.m_process_into(x[K.BLOCK :], out[K.BLOCK :])
            _, zi = signal.sosfilt(sos_a, x[: K.BLOCK].astype(np.float64), zi=np.zeros((2, 2)))
            tail, _ = signal.sosfilt(sos_b, x[K.BLOCK :].astype(np.float64), zi=zi)
            assert np.array_equal(out[K.BLOCK :], tail.astype(np.float32))
        except Exception:
            raise
        finally:
            pass

    def test_t_bsc_03_same_shape_update_allocation_free(self) -> None:
        """T-BSC-03: repeated same-shape m_set_sos does not grow the heap."""
        try:
            MilestonePlanLoader.s_RequireMethod(
                K.MILESTONE, BiquadSosCascade, "m_get_section_count"
            )
            casc: Any = BiquadSosCascade()
            sos_a = self.c_Sos(K.DEFAULT_CUTOFF_HZ)
            sos_b = self.c_Sos(K.DEFAULT_CUTOFF_HZ * 2.0)
            casc.m_set_sos(sos_a)
            tracemalloc.start()
            before = tracemalloc.take_snapshot()
            for i in range(K.ALLOC_BLOCKS):
                casc.m_set_sos(sos_a if i % 2 == 0 else sos_b)
            after = tracemalloc.take_snapshot()
            tracemalloc.stop()
            grown = sum(
                d.size_diff for d in after.compare_to(before, "filename") if d.size_diff > 0
            )
            assert grown < K.ALLOC_LIMIT_BYTES
        except Exception:
            raise
        finally:
            pass
