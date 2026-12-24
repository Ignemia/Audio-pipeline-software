"""M14: designs at the edges: slopes on a flat curve and removals at low sample rates."""

import numpy as np
import pytest

from src.dsp_math import CurveType, SosResponseEvaluator
from src.dsp_nodes.eq.eq_design import EqDesign
from src.dsp_nodes.eq.eq_designer import EqDesigner
from src.dsp_nodes.eq.eq_settings import EqSettings
from tests.support.eq_probe import EqProbe


class TestEqDesignEdges:
    """Direct checks of EqDesigner."""

    @staticmethod
    def c_Design(
        gains: list[float],
        rate: int = EqProbe.RATE,
        curve: CurveType = CurveType.PCHIP,
        slope_1k: float = 0.0,
    ) -> EqDesign:
        """Design ten bands, with a hand-set slope at 1 kHz when it is not zero."""
        try:
            slopes = tuple(slope_1k if i == 5 else 0.0 for i in range(10))
            manual = tuple(slope != 0.0 for slope in slopes)
            settings = EqSettings(EqProbe.BANDS_10, tuple(gains), curve, slopes, manual, 0.0)
            result = EqDesigner.s_Design(settings, rate)
            design = result.m_get_data()
            assert result.m_is_ok() and design is not None, result.m_get_message()
            return design
        except Exception:
            raise
        finally:
            pass

    def test_a_handle_on_a_flat_curve_is_heard(self) -> None:
        """EQ-R10: the sound follows the drawn slope although every point is at 0 dB."""
        try:
            design = self.c_Design([0.0] * 10, curve=CurveType.HANDLES, slope_1k=24.0)
            peak = int(np.argmax(design.m_target_db))
            assert design.m_target_db[peak] >= 3.0
            assert design.m_response_db[peak] >= 0.5 * design.m_target_db[peak]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("curve", list(CurveType))
    def test_a_flat_curve_stays_untouched(self, curve: CurveType) -> None:
        """EQ-R1: no filter at all."""
        try:
            assert len(self.c_Design([0.0] * 10, curve=curve).m_sos) == 0
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("rate", [8000, 11025, 16000, 22050, 32000])
    @pytest.mark.parametrize("removed", range(1, 10))
    def test_low_rates_still_remove_the_low_bands(self, rate: int, removed: int) -> None:
        """EQ-R7: the bottom bands are 48 dB down and the filters are stable."""
        try:
            gains = [-18.0] * removed + [0.0] * (10 - removed)
            design = self.c_Design(gains, rate=rate)
            edge = float(np.sqrt(EqProbe.BANDS_10[removed - 1] * EqProbe.BANDS_10[removed]))
            inside = design.m_freqs_hz <= edge
            assert np.max(design.m_response_db[inside]) <= -48.0
            poles = [np.roots(section[3:]) for section in design.m_sos]
            assert all(np.max(np.abs(pair), initial=0.0) < 1.0 for pair in poles)
        except Exception:
            raise
        finally:
            pass

    def test_the_kept_top_band_of_a_low_rate_is_still_heard(self) -> None:
        """At 8 kHz, keeping the 4 kHz band keeps the sound at the top of the file."""
        try:
            design = self.c_Design([-18.0] * 7 + [0.0] * 3, rate=8000)
            top = np.array([3959.0])
            assert SosResponseEvaluator.s_MagnitudeDb(design.m_sos, top, 8000)[0] >= -1.2
        except Exception:
            raise
        finally:
            pass
