"""M14: designs at the edges: slopes on a flat curve and removals at low sample rates."""

import numpy as np
import pytest

from src.dsp_math import BlendedBandAnalyzer, CurveType, EqSectionDesigner, SosResponseEvaluator
from src.dsp_nodes.eq.eq_constants import EqConstants
from src.dsp_nodes.eq.eq_design import EqDesign
from src.dsp_nodes.eq.eq_designer import EqDesigner
from src.dsp_nodes.eq.eq_parameter_rules import EqParameterRules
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

    def test_above_nyquist_removed_band_never_emits_inverted_range(self) -> None:
        """Removing the 16 kHz band at 16 kHz SR drops the above-Nyquist removed range."""
        try:
            gains = [0.0] * 9 + [-18.0]
            design = self.c_Design(gains, rate=16000)
            for low_hz, high_hz in design.m_removed_hz:
                assert low_hz < high_hz <= 8000.0
        except Exception:
            raise
        finally:
            pass

    def test_extreme_slopes_are_rejected_and_nonfinite_sections_fail(self) -> None:
        """SLOPES are bounded to MAX_SLOPE_DB_PER_OCT and EqSectionDesigner rejects NaN."""
        try:
            too_steep = [EqConstants.MAX_SLOPE_DB_PER_OCT + 1.0] * 10
            assert EqParameterRules.s_Parse("slopes", too_steep).m_is_err()
            row = np.zeros(6, dtype=np.float64)
            assert not EqSectionDesigner.s_WriteMatchedBell(1000.0, float("nan"), 1.0, 48000, row)
            assert not EqSectionDesigner.s_WriteLowShelf(1000.0, float("inf"), 0.707, 48000, row)
        except Exception:
            raise
        finally:
            pass

    def test_a_refused_value_says_what_was_expected(self) -> None:
        """The message names the allowed range or choices, not only the parameter."""
        try:
            for key, value, expected in (
                ("gains", [99.0] * 10, "from -18.0 to 18.0"),
                ("frequencies", "high", "a list of 3 to 32 entries"),
                ("bandCount", 2, "a whole number from 3 to 32"),
                ("curveType", "round", "pchip"),
                ("lockVertical", 1, "true or false"),
                ("slopeManual", [2] * 10, "0 or 1"),
                ("outGain", True, "a number from -18.0 to 18.0"),
            ):
                refused = EqParameterRules.s_Parse(key, value)
                assert refused.m_is_err(), key
                assert key in refused.m_get_message() and expected in refused.m_get_message()
        except Exception:
            raise
        finally:
            pass

    def test_blended_band_analyzer_handles_low_rate_without_short_bands(self) -> None:
        """Below 2262 Hz SR, short bands are empty but long bands still analyze cleanly."""
        try:
            analyzer = BlendedBandAnalyzer(2000)
            samples = np.zeros(analyzer.m_get_history_length(), dtype=np.float32)
            levels = np.zeros(analyzer.m_get_centers_hz().shape[0], dtype=np.float64)
            assert analyzer.m_analyze_into(samples, levels) == levels.shape[0]
            assert np.all(np.isfinite(levels))
        except Exception:
            raise
        finally:
            pass
