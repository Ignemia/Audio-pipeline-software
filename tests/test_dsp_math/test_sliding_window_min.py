"""Unit tests for SlidingWindowMin (van Herk block fast path & Lemire O(1) deque)."""

import numpy as np

from src.dsp_math import SlidingWindowMin


class TestSlidingWindowMin:
    """Exact causal sliding minimum verification across even/odd windows and chunkings."""

    WINDOWS: tuple[int, ...] = (1, 4, 5, 72, 73, 96, 97)
    BLOCK_SIZES: tuple[int, ...] = (1, 7, 64, 128, 513)

    @staticmethod
    def c_BruteCausalMin(x: np.ndarray, window_len: int) -> np.ndarray:
        """Compute reference exact causal sliding minimum by brute force."""
        try:
            n = int(x.shape[0])
            out = np.empty(n, dtype=np.float64)
            for i in range(n):
                start = max(0, i - window_len + 1)
                out[i] = float(np.min(x[start : i + 1]))
            return out
        except Exception:
            raise
        finally:
            pass

    def test_block_matches_bruteforce_across_even_odd_windows(self) -> None:
        """Verify block processing matches reference across windows and block splits."""
        try:
            rng = np.random.default_rng(42)
            x = rng.uniform(-24.0, 6.0, size=600).astype(np.float64)
            for win in self.WINDOWS:
                expected = self.c_BruteCausalMin(x, win)
                for blk in self.BLOCK_SIZES:
                    sw = SlidingWindowMin(window_len=win)
                    got = np.zeros_like(x)
                    pos = 0
                    while pos < x.shape[0]:
                        cnt = min(blk, x.shape[0] - pos)
                        written = sw.m_process_block_into(
                            x[pos : pos + cnt], got[pos : pos + cnt], cnt
                        )
                        assert written == cnt
                        pos += cnt
                    np.testing.assert_array_equal(got, expected)
        except Exception:
            raise
        finally:
            pass

    def test_scalar_deque_matches_bruteforce_and_hybrid_handoff(self) -> None:
        """Verify scalar deque and mixed scalar/block handoff match exact minimum."""
        try:
            rng = np.random.default_rng(7)
            x = rng.normal(loc=-4.0, scale=5.0, size=320).astype(np.float64)
            for win in (4, 5, 73, 96):
                expected = self.c_BruteCausalMin(x, win)
                sw_scalar = SlidingWindowMin(window_len=win)
                got_scalar = np.array(
                    [sw_scalar.m_push_and_min(float(v)) for v in x], dtype=np.float64
                )
                np.testing.assert_array_equal(got_scalar, expected)

                sw_hybrid = SlidingWindowMin(window_len=win)
                got_hybrid = np.zeros_like(x)
                for i in range(85):
                    got_hybrid[i] = sw_hybrid.m_push_and_min(float(x[i]))
                assert sw_hybrid.m_process_block_into(x[85:213], got_hybrid[85:213], 128) == 128
                for i in range(213, x.shape[0]):
                    got_hybrid[i] = sw_hybrid.m_push_and_min(float(x[i]))
                np.testing.assert_array_equal(got_hybrid, expected)
        except Exception:
            raise
        finally:
            pass

    def test_configure_reset_and_zero_count_edge_cases(self) -> None:
        """Verify reset, minimum window clamping, and zero-count processing guard."""
        try:
            sw = SlidingWindowMin(window_len=12)
            assert sw.m_get_window_len() == 12
            assert sw.m_push_and_min(-10.0) == -10.0
            assert sw.m_push_and_min(0.0) == -10.0
            assert sw.m_reset() is True
            assert sw.m_push_and_min(0.0) == 0.0
            assert sw.m_configure(0) is True
            assert sw.m_get_window_len() == 1
            assert sw.m_process_block_into(np.zeros(4), np.zeros(4), 0) == 0
        except Exception:
            raise
        finally:
            pass
