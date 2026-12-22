"""M14 T01: biquad sections against textbook references (8.5, EQ-R4, R7, R12)."""

from typing import Any

import numpy as np
import pytest
from scipy import signal

from tests.support.milestone_plan_loader import MilestonePlanLoader

RATE = 48000
GRID = np.geomspace(20.0, 20000.0, 400)


class TestEqSectionDesigner:
    """Matched bells, RBJ shelves, elliptic removal filters and state copy."""

    @staticmethod
    def c_Math(name: str) -> Any:
        """A planned dsp_math class."""
        try:
            return MilestonePlanLoader.s_Require("M14", "src.dsp_math", name)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Db(sos: np.ndarray, freqs: np.ndarray) -> np.ndarray:
        """Magnitude in dB, computed by SciPy."""
        try:
            _, h = signal.sosfreqz(sos, worN=freqs, fs=RATE)
            return 20.0 * np.log10(np.maximum(np.abs(h), 1e-12))
        except Exception:
            raise
        finally:
            pass

    def m_section(self, writer: str, center: float, gain: float, q: float) -> np.ndarray:
        """One designed section as an SOS matrix."""
        try:
            row = np.full(6, np.nan)
            write = getattr(self.c_Math("EqSectionDesigner"), writer)
            assert write(center, gain, q, RATE, row) is True
            assert row[3] == pytest.approx(1.0)
            return row[np.newaxis, :]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("gain", [-12.0, 12.0])
    @pytest.mark.parametrize("center", [1000.0, 10000.0, 16000.0, 20000.0])
    def test_matched_bell_follows_the_analog_prototype(self, center: float, gain: float) -> None:
        """8.5: within 1 dB of the analog bell up to 20 kHz."""
        try:
            q = 1.41
            amp = 10.0 ** (gain / 40.0)
            s = 1j * GRID / center
            analog = 20.0 * np.log10(np.abs((s**2 + s * amp / q + 1) / (s**2 + s / (amp * q) + 1)))
            sos = self.m_section("s_WriteMatchedBell", center, gain, q)
            assert np.max(np.abs(self.c_Db(sos, GRID) - analog)) <= 1.0
            assert self.c_Db(sos, np.array([0.001]))[0] == pytest.approx(0.0, abs=0.01)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("high", [False, True])
    def test_shelves_are_the_cookbook_formulas(self, high: bool) -> None:
        """8.5: RBJ shelves with Q 0.707."""
        try:
            center, gain, q = 3000.0, 9.0, 0.707
            amp = 10.0 ** (gain / 40.0)
            w0 = 2.0 * np.pi * center / RATE
            cos, beta = np.cos(w0), 2.0 * np.sqrt(amp) * np.sin(w0) / (2.0 * q)
            sign = -1.0 if high else 1.0
            plus, minus = amp + 1.0, amp - 1.0
            b = amp * np.array(
                [plus - sign * minus * cos + beta, sign * 2.0 * (minus - sign * plus * cos),
                 plus - sign * minus * cos - beta]
            )  # fmt: skip
            a = np.array(
                [plus + sign * minus * cos + beta, -sign * 2.0 * (minus + sign * plus * cos),
                 plus + sign * minus * cos - beta]
            )  # fmt: skip
            expected = np.concatenate([b / a[0], a / a[0]])
            writer = "s_WriteHighShelf" if high else "s_WriteLowShelf"
            np.testing.assert_allclose(
                self.m_section(writer, center, gain, q)[0], expected, atol=1e-9
            )
        except Exception:
            raise
        finally:
            pass

    def test_elliptic_band_stop_meets_its_edges(self) -> None:
        """8.5: 0.1 dB ripple outside, 48 dB inside."""
        try:
            kind = self.c_Math("FilterKind").BANDSTOP
            sos = self.c_Math("BiquadDesigner").s_EllipticSos(
                kind, (500.0, 2000.0), (700.0, 1400.0), 0.1, 48.0, RATE
            )
            assert len(sos) > 0
            stop = np.linspace(700.0, 1400.0, 500)
            passed = np.concatenate(
                [np.linspace(1.0, 500.0, 500), np.linspace(2000.0, 23999.0, 2000)]
            )
            assert np.max(self.c_Db(sos, stop)) <= -47.99
            assert np.max(np.abs(self.c_Db(sos, passed))) <= 0.101
        except Exception:
            raise
        finally:
            pass

    def test_copied_cascade_continues_where_the_source_was(self) -> None:
        """EQ-R12: a new bank can start from the running state."""
        try:
            cascade_cls = self.c_Math("BiquadSosCascade")
            sos = signal.butter(4, 0.1, output="sos")
            source, target = cascade_cls(), cascade_cls()
            assert source.m_set_sos(sos) and target.m_set_sos(sos)
            noise = np.random.default_rng(3).uniform(-1, 1, 512).astype(np.float32)
            head, a, b = (np.zeros(256, dtype=np.float32) for _ in range(3))
            source.m_process_into(noise[:256], head)
            assert target.m_copy_state_from(source) is True
            source.m_process_into(noise[256:], a)
            target.m_process_into(noise[256:], b)
            np.testing.assert_array_equal(a, b)
        except Exception:
            raise
        finally:
            pass
