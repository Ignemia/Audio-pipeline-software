"""M10 S1: BiquadSosCascade same-shape coefficient updates are in place and allocation-free."""

import numpy as np
from scipy import signal

from src.dsp_math import BiquadSosCascade
from tests.support.allocation_meter import AllocationMeter
from tests.support.m10_hpf_test_constants import M10HpfTestConstants as K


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
            casc = BiquadSosCascade()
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
            sos_a = self.c_Sos(K.DEFAULT_CUTOFF_HZ)
            sos_b = self.c_Sos(K.DEFAULT_CUTOFF_HZ + 1.0)
            x = np.random.default_rng(2).standard_normal(2 * K.BLOCK).astype(np.float32)
            casc = BiquadSosCascade()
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
        """T-BSC-03: a same-shape m_set_sos makes no copy of the table, not even for a moment.

        Many sections make the table large enough for one copy to stand out.
        """
        try:
            casc = BiquadSosCascade()
            sos_a = np.tile(self.c_Sos(K.DEFAULT_CUTOFF_HZ), (512, 1))
            sos_b = np.tile(self.c_Sos(K.DEFAULT_CUTOFF_HZ * 2.0), (512, 1))
            assert casc.m_set_sos(sos_a)

            def switch() -> bool:
                """Change the coefficients there and back."""
                return casc.m_set_sos(sos_b) and casc.m_set_sos(sos_a)

            assert switch()
            assert AllocationMeter.s_PeakBytes(switch, repeats=100) < sos_a.nbytes // 8
        except Exception:
            raise
        finally:
            pass
