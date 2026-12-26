"""Least-squares filter gains for a target curve (after Valimaki & Liski 2017)."""

import numpy as np

from src.dsp_math.biquad_sos_cascade import BiquadSosCascade
from src.dsp_math.enums import EqSectionKind
from src.dsp_math.eq_section_designer import EqSectionDesigner
from src.dsp_math.sos_response_evaluator import SosResponseEvaluator


class EqGainFitter:
    """Solves the filter gains so that the cascade follows the target despite band overlap."""

    BASIS_GAIN_DB: float = 12.0
    RIDGE: float = 0.02
    PASSES: int = 4
    MAX_GAIN_DB: float = 24.0

    @staticmethod
    def s_Fit(
        kinds: tuple[EqSectionKind, ...],
        centers_hz: np.ndarray,
        qualities: np.ndarray,
        grid_hz: np.ndarray,
        target_db: np.ndarray,
        weights: np.ndarray,
        sample_rate: int,
    ) -> np.ndarray:
        """Return one filter gain in dB per band (ridge least squares, refined in passes)."""
        try:
            count = len(kinds)
            if count == 0:
                return np.empty(0, dtype=np.float64)
            fitter = EqGainFitter
            sos = np.zeros((count, BiquadSosCascade.SOS_COLUMNS), dtype=np.float64)
            basis = np.zeros((len(grid_hz), count), dtype=np.float64)
            for i, kind in enumerate(kinds):
                if not fitter.s_Write(
                    kind, centers_hz[i], fitter.BASIS_GAIN_DB, qualities[i], sample_rate, sos[i]
                ):
                    raise ValueError(f"Failed writing EQ basis section {i}")
                basis[:, i] = SosResponseEvaluator.s_MagnitudeDb(
                    sos[i : i + 1], grid_hz, sample_rate
                )
            basis /= fitter.BASIS_GAIN_DB
            weighted = basis.T * weights
            solve = np.linalg.solve(weighted @ basis + fitter.RIDGE * np.eye(count), weighted)
            gains = np.interp(np.log(centers_hz), np.log(grid_hz), target_db)
            for _ in range(fitter.PASSES):
                for i, kind in enumerate(kinds):
                    if not fitter.s_Write(
                        kind, centers_hz[i], gains[i], qualities[i], sample_rate, sos[i]
                    ):
                        raise ValueError(f"Failed writing EQ fitted section {i}")
                reached = SosResponseEvaluator.s_MagnitudeDb(sos, grid_hz, sample_rate)
                gains = np.clip(
                    gains + solve @ (target_db - reached),
                    -fitter.MAX_GAIN_DB,
                    fitter.MAX_GAIN_DB,
                )
            return gains
        except Exception as exc:
            raise RuntimeError("EqGainFitter.s_Fit failed") from exc
        finally:
            pass

    @staticmethod
    def s_Write(
        kind: EqSectionKind,
        center_hz: float,
        gain_db: float,
        quality: float,
        sample_rate: int,
        row: np.ndarray,
    ) -> bool:
        """Write the section of one kind into row."""
        try:
            writers = {
                EqSectionKind.BELL: EqSectionDesigner.s_WriteMatchedBell,
                EqSectionKind.LOW_SHELF: EqSectionDesigner.s_WriteLowShelf,
                EqSectionKind.HIGH_SHELF: EqSectionDesigner.s_WriteHighShelf,
            }
            return writers[kind](float(center_hz), float(gain_db), float(quality), sample_rate, row)
        except Exception:
            return False
        finally:
            pass
