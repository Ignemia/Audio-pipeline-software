"""EqGainFitter: reaches a target made by known filters, no bands, refused sections."""

from typing import Any

import numpy as np
import pytest

from src.dsp_math import (
    EqGainFitter,
    EqSectionDesigner,
    EqSectionKind,
    SosResponseEvaluator,
)

RATE = 48000
KINDS = (
    EqSectionKind.LOW_SHELF,
    EqSectionKind.BELL,
    EqSectionKind.BELL,
    EqSectionKind.HIGH_SHELF,
)
CENTERS = np.array([100.0, 500.0, 2000.0, 8000.0])
QUALITIES = np.array([0.707, 1.0, 1.0, 0.707])
GAINS = np.array([3.0, -4.0, 5.0, -2.0])
GRID = np.geomspace(20.0, 20000.0, 256)


class TestEqGainFitter:
    """The cascade built from the fitted gains follows the target."""

    @staticmethod
    def c_ResponseDb(gains: np.ndarray) -> np.ndarray:
        """Return the response of the four sections with these gains."""
        try:
            sos = np.zeros((len(KINDS), 6), dtype=np.float64)
            for i, kind in enumerate(KINDS):
                assert EqSectionDesigner.s_WriteSection(
                    kind, CENTERS[i], gains[i], QUALITIES[i], RATE, sos[i]
                )
            return SosResponseEvaluator.s_MagnitudeDb(sos, GRID, RATE)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Fit(target_db: np.ndarray, kinds: tuple[Any, ...] = KINDS) -> np.ndarray:
        """Fit the gains of the four bands to target_db with even weights."""
        try:
            count = len(kinds)
            return EqGainFitter.s_Fit(
                kinds,
                CENTERS[:count],
                QUALITIES[:count],
                GRID,
                target_db,
                np.ones_like(GRID),
                RATE,
            )
        except Exception:
            raise
        finally:
            pass

    def test_reaches_a_target_despite_band_overlap(self) -> None:
        """The response of known gains is fitted back to them."""
        try:
            target = self.c_ResponseDb(GAINS)
            fitted = self.c_Fit(target)
            np.testing.assert_allclose(fitted, GAINS, atol=0.01)
            assert float(np.max(np.abs(self.c_ResponseDb(fitted) - target))) < 0.01
        except Exception:
            raise
        finally:
            pass

    def test_gains_stop_at_the_limit(self) -> None:
        """An unreachable target is answered with the largest allowed gain."""
        try:
            fitted = self.c_Fit(np.full(GRID.shape, 60.0))
            np.testing.assert_array_equal(fitted, EqGainFitter.MAX_GAIN_DB)
        except Exception:
            raise
        finally:
            pass

    def test_no_bands_give_no_gains(self) -> None:
        """An empty band list is an empty result."""
        try:
            assert self.c_Fit(np.zeros(GRID.shape), ()).shape == (0,)
        except Exception:
            raise
        finally:
            pass

    def test_a_refused_section_is_an_error(self) -> None:
        """A section that cannot be written stops the fit instead of guessing."""
        try:
            row = np.zeros(6, dtype=np.float64)
            unknown: Any = None
            assert not EqSectionDesigner.s_WriteSection(unknown, 100.0, 1.0, 1.0, RATE, row)
            with pytest.raises(RuntimeError, match="s_Fit failed"):
                self.c_Fit(np.zeros(GRID.shape), (unknown,))
        except Exception:
            raise
        finally:
            pass
