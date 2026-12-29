"""One NaN or Inf must not stay in a recursive filter or in the loudness window."""

import numpy as np
import pytest

from src.dsp_math import (
    BiquadDesigner,
    BiquadSosCascade,
    FilterKind,
    KWeightingLoudnessMeter,
)


class TestFilterRecovery:
    """A broken block is followed by a clean one."""

    @staticmethod
    def c_Tone() -> np.ndarray:
        """One second of a quiet 997 Hz tone at 48 kHz."""
        try:
            turns = 2.0 * np.pi * 997.0 * np.arange(48000) / 48000.0
            return (0.1 * np.sin(turns)).astype(np.float32)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("broken", [float("nan"), float("inf")])
    def test_cascade_starts_clean_after_a_broken_block(self, broken: float) -> None:
        """The block after the broken one sounds as from a fresh cascade."""
        try:
            tone = self.c_Tone()[:480]
            bad = tone.copy()
            bad[100] = broken
            sos = BiquadDesigner.s_ButterSos(FilterKind.HIGHPASS, 2, 0.01)
            hit, fresh = BiquadSosCascade(), BiquadSosCascade()
            out, expected = np.zeros(480, np.float32), np.zeros(480, np.float32)
            assert hit.m_set_sos(sos) and fresh.m_set_sos(sos)
            assert hit.m_process_into(bad, out) == 480
            assert hit.m_process_into(tone, out) == 480
            assert fresh.m_process_into(tone, expected) == 480
            np.testing.assert_array_equal(out, expected)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("broken", [float("nan"), float("inf")])
    def test_meter_reads_true_again_after_a_broken_block(self, broken: float) -> None:
        """A window of clean tone after the broken block reads as before it."""
        try:
            tone = self.c_Tone()
            bad = tone[:480].copy()
            bad[100] = broken
            meter = KWeightingLoudnessMeter(48000)
            steady = meter.m_process_block(tone, tone.shape[0])
            meter.m_process_block(bad, bad.shape[0])
            assert meter.m_process_block(tone, tone.shape[0]) == pytest.approx(steady, abs=0.05)
        except Exception:
            raise
        finally:
            pass
