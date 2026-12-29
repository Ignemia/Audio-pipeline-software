"""SwitchableSosFilter: switched off it copies, switched on it filters."""

import numpy as np

from src.dsp_math import BiquadDesigner, BiquadSosCascade, FilterKind, SwitchableSosFilter


class TestSwitchableSosFilter:
    """Compared with a plain cascade."""

    def test_switching(self) -> None:
        """New coefficients are kept while off; a wrong shape is refused."""
        try:
            sos = BiquadDesigner.s_ButterSos(FilterKind.HIGHPASS, 2, 0.01)
            sound = np.random.default_rng(3).normal(0.0, 0.1, 256).astype(np.float32)
            plain, expected = BiquadSosCascade(), np.zeros(256, np.float32)
            assert plain.m_set_sos(sos) and plain.m_process_into(sound, expected) == 256
            tested, out = SwitchableSosFilter(), np.zeros(256, np.float32)
            assert tested.m_set_sections(sos) and tested.m_process_into(sound, out, 256) == 256
            assert np.array_equal(out, sound)
            assert tested.m_set_active(True) and tested.m_process_into(sound, out, 256) == 256
            assert np.array_equal(out, expected)
            assert tested.m_reset() and tested.m_process_into(sound, out, 256) == 256
            assert np.array_equal(out, expected)
            assert not tested.m_set_sections(np.zeros((1, 5)))
            assert tested.m_process_into(sound, out, 0) == 0
        except Exception:
            raise
        finally:
            pass

    def test_switching_on_forgets_the_old_sound(self) -> None:
        """After off and on again the filter starts as new; on while on keeps its memory."""
        try:
            sos = BiquadDesigner.s_ButterSos(FilterKind.HIGHPASS, 2, 0.01)
            sound = np.random.default_rng(4).normal(0.0, 0.1, 256).astype(np.float32)
            tested, first = SwitchableSosFilter(), np.zeros(256, np.float32)
            assert tested.m_set_sections(sos) and tested.m_set_active(True)
            assert tested.m_process_into(sound, first, 256) == 256
            out = np.zeros(256, np.float32)
            assert tested.m_set_active(True) and tested.m_process_into(sound, out, 256) == 256
            assert not np.array_equal(out, first)
            assert tested.m_set_active(False) and tested.m_set_active(True)
            assert tested.m_process_into(sound, out, 256) == 256
            assert np.array_equal(out, first)
        except Exception:
            raise
        finally:
            pass
