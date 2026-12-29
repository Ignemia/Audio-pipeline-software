"""PeakLimiterNode fault fail-safe test (never passes NaN or unprotected peaks)."""

import numpy as np
import pytest

from src.dsp_nodes.limiter import PeakLimiterNode
from src.dsp_output_controls import SafetyLimiter
from tests.support.fault_test_constants import FaultTestConstants


class TestLimiterFailSafe:
    """A faulted limiter must clamp, never pass unprotected peaks or NaN."""

    @pytest.mark.expects_node_faults
    def test_faulted_limiter_output_is_finite_and_within_full_scale(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Verify limiter fail-safe sanitizes non-finite samples and clamps to full scale."""
        try:
            node = PeakLimiterNode()

            def Limiter_Explode(_self: object, _buf: np.ndarray, _n: int) -> bool:
                """Simulate runtime fault inside safety limiter stage."""
                try:
                    raise RuntimeError(FaultTestConstants.ERROR_TEXT)
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(SafetyLimiter, "m_process_inplace", Limiter_Explode)
            loud = np.full(
                FaultTestConstants.BLOCK, FaultTestConstants.LOUD, dtype=np.float32
            )
            loud[0] = np.nan
            loud[1] = -np.inf
            for _ in range(FaultTestConstants.LIMITER_BLOCKS):
                out = node.m_process(loud)
                assert out.shape == loud.shape and out.dtype == loud.dtype
                assert bool(np.all(np.isfinite(out)))
                assert float(np.max(np.abs(out))) <= FaultTestConstants.FULL_SCALE
            assert (
                node.m_get_fault_state().m_get_total_failures()
                == FaultTestConstants.LIMITER_BLOCKS
            )
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    def test_reported_safety_failure_engages_fail_safe_and_is_counted(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Verify a False from SafetyLimiter (contained inside it) still clamps and records."""
        try:
            node = PeakLimiterNode()

            def Limiter_Report_Failure(_self: object, _buf: np.ndarray, _n: int) -> bool:
                """Simulate the safety stage swallowing an exception and reporting False."""
                try:
                    return False
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(
                SafetyLimiter, "m_process_inplace", Limiter_Report_Failure
            )
            loud = np.full(
                FaultTestConstants.BLOCK, FaultTestConstants.LOUD, dtype=np.float32
            )
            outputs: list[np.ndarray] = []
            for _ in range(FaultTestConstants.LIMITER_BLOCKS):
                out = node.m_process(loud)
                assert float(np.max(np.abs(out))) <= FaultTestConstants.FULL_SCALE
                outputs.append(out)
            assert (
                node.m_get_fault_state().m_get_total_failures()
                == FaultTestConstants.LIMITER_BLOCKS
            )
            assert np.shares_memory(outputs[0], outputs[-1])
        except Exception:
            raise
        finally:
            pass
