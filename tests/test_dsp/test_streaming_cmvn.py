"""StreamingCmvn: convergence, reset and absence of peak normalisation (T-13002-03)."""

import numpy as np

from src.dsp_nodes.speech_gate import StreamingCmvn


class TestStreamingCmvn:
    """Running statistics behave like a short-memory mean/variance normaliser."""

    def test_running_stats_converge_and_reset(self) -> None:
        """Stationary input converges to ~zero mean / unit variance; reset starts anew."""
        try:
            cmvn = StreamingCmvn(4)
            rng = np.random.default_rng(3)
            out = np.zeros(4, dtype=np.float32)
            tail = []
            for i in range(3000):
                x = (rng.standard_normal(4) * 2.0 + 5.0).astype(np.float32)
                assert cmvn.m_normalize_into(x, out) is True
                if i >= 2000:
                    tail.append(out.copy())
            arr = np.array(tail)
            assert abs(float(arr.mean())) < 0.15
            assert 0.8 < float(arr.std()) < 1.2
            assert cmvn.m_reset() is True
            cmvn.m_normalize_into(np.full(4, 9.0, dtype=np.float32), out)
            assert np.allclose(out, 0.0)
        except Exception:
            raise
        finally:
            pass

    def test_no_peak_normalisation_keeps_loudness_contrast(self) -> None:
        """A step up in level stays large after normalisation (no per-frame peak scaling)."""
        try:
            cmvn = StreamingCmvn(2)
            out = np.zeros(2, dtype=np.float32)
            for _ in range(500):
                cmvn.m_normalize_into(np.array([-8.0, -8.0], dtype=np.float32), out)
            cmvn.m_normalize_into(np.array([2.0, 2.0], dtype=np.float32), out)
            assert float(out[0]) > 3.0
        except Exception:
            raise
        finally:
            pass

    def test_bad_geometry_and_short_input(self) -> None:
        """Invalid construction raises; too-short vectors are rejected without side effects."""
        try:
            raised = False
            try:
                StreamingCmvn(0)
            except RuntimeError:
                raised = True
            assert raised
            cmvn = StreamingCmvn(4)
            short = np.zeros(2, dtype=np.float32)
            assert cmvn.m_normalize_into(short, np.zeros(4, dtype=np.float32)) is False
            first = np.zeros(4, dtype=np.float32)
            assert cmvn.m_normalize_into(np.full(4, 9.0, dtype=np.float32), first) is True
            assert np.allclose(first, 0.0)  # still the first frame of the statistics
        except Exception:
            raise
        finally:
            pass
