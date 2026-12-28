"""Turns settings into coefficients and curves."""

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_math import (
    BiquadSosCascade,
    CurveInterpolatorFactory,
    CurveKnots,
    CurveType,
    EqGainFitter,
    SosResponseEvaluator,
)
from src.dsp_nodes.eq.eq_band_layout import EqBandLayout
from src.dsp_nodes.eq.eq_constants import EqConstants
from src.dsp_nodes.eq.eq_design import EqDesign
from src.dsp_nodes.eq.eq_removal_designer import EqRemovalDesigner
from src.dsp_nodes.eq.eq_settings import EqSettings


class EqDesigner:
    """Pure design: drawn curve, fitted peaking/shelf sections and the real response.

    EqRemovalDesigner adds the filters of the removed bands.
    """

    LOW_EDGE_COLUMN: int = 0
    HIGH_EDGE_COLUMN: int = 1  # a removed region is a row (low edge, high edge) in Hz

    @staticmethod
    def s_Design(settings: EqSettings, sample_rate: int) -> ServiceResult[EqDesign]:
        """Design the filters for settings."""
        try:
            top = min(EqConstants.MAX_FREQUENCY_HZ, EqConstants.GRID_NYQUIST_RATIO * sample_rate)
            grid = np.geomspace(EqConstants.MIN_FREQUENCY_HZ, top, EqConstants.GRID_POINTS)
            frequencies = np.asarray(settings.m_frequencies, dtype=np.float64)
            gains = np.asarray(settings.m_gains_db, dtype=np.float64)
            kept = gains > EqConstants.REMOVE_GAIN_DB
            knots = CurveKnots(
                np.log2(frequencies[kept]),
                gains[kept],
                np.asarray(settings.m_slopes, dtype=np.float64)[kept],
                np.asarray(settings.m_slope_manual, dtype=bool)[kept],
            )
            curve = CurveInterpolatorFactory.s_Create(settings.m_curve_type)
            target = curve.m_evaluate(knots, np.log2(grid))
            removed = EqBandLayout.s_RemovedRanges(settings)
            sos = np.empty((0, BiquadSosCascade.SOS_COLUMNS), dtype=np.float64)
            drawn_flat = float(np.max(np.abs(target), initial=0.0)) <= EqConstants.FLAT_LIMIT_DB
            if not kept.any():
                sos = EqRemovalDesigner.s_Silence()
            elif np.any(gains != 0.0) or not drawn_flat:
                points = frequencies[kept]
                fit_hz = np.concatenate([grid, np.minimum(points, top)])
                order = np.argsort(fit_hz, kind="stable")
                fit_hz = fit_hz[order]
                weights = EqDesigner.c_Weights(fit_hz, points, removed)
                weights[order >= len(grid)] *= EqConstants.POINT_WEIGHT
                goal = curve.m_evaluate(knots, np.log2(fit_hz))
                positions, used = frequencies, kept
                if settings.m_curve_type is CurveType.HANDLES:
                    manual = np.asarray(settings.m_slope_manual, dtype=bool)
                    positions, used = EqBandLayout.s_HandlePositions(frequencies, kept, manual)
                sos = EqDesigner.c_Sections(positions, used, fit_hz, goal, weights, sample_rate)
                sos = EqRemovalDesigner.s_AppendOrSilence(
                    sos, frequencies[kept], removed, sample_rate
                )
            if not np.all(np.isfinite(sos)):
                return ServiceResult.s_Err(
                    "EQ design produced non-finite coefficients", StatusCode.ERROR
                )
            response = settings.m_output_gain_db + SosResponseEvaluator.s_MagnitudeDb(
                sos, grid, sample_rate
            )
            nyquist = sample_rate / 2.0
            removed = removed[removed[:, EqDesigner.LOW_EDGE_COLUMN] < nyquist].copy()
            high_edges = removed[:, EqDesigner.HIGH_EDGE_COLUMN]
            np.minimum(high_edges, nyquist, out=high_edges)
            return ServiceResult.s_Ok(
                EqDesign(
                    sample_rate,
                    sos,
                    settings.m_output_gain_db,
                    grid,
                    target,
                    np.maximum(response, EqConstants.RESPONSE_FLOOR_DB),
                    removed,
                )
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"EQ design failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def c_Weights(grid: np.ndarray, kept_hz: np.ndarray, removed: np.ndarray) -> np.ndarray:
        """Zero from the kept point below to the kept point above every removed region."""
        try:
            weights = np.ones_like(grid)
            for low, high in removed:
                below, above = kept_hz[kept_hz < low], kept_hz[kept_hz > high]
                start = below[-1] if len(below) else 0.0
                end = above[0] if len(above) else np.inf
                weights[(grid > start) & (grid < end)] = 0.0
            return weights
        except Exception as exc:
            raise RuntimeError("EqDesigner.c_Weights failed") from exc
        finally:
            pass

    @staticmethod
    def c_Sections(
        frequencies: np.ndarray,
        kept: np.ndarray,
        grid: np.ndarray,
        target: np.ndarray,
        weights: np.ndarray,
        sample_rate: int,
    ) -> np.ndarray:
        """One fitted section per kept band; shelves turn towards their neighbour."""
        try:
            centers = EqBandLayout.s_SectionCenters(frequencies)
            qualities = EqBandLayout.s_Qualities(frequencies)
            all_kinds = EqBandLayout.s_SectionKinds(len(frequencies))
            kinds = tuple(kind for kind, keep in zip(all_kinds, kept, strict=True) if keep)
            gains = EqGainFitter.s_Fit(
                kinds, centers[kept], qualities[kept], grid, target, weights, sample_rate
            )
            sos = np.zeros((len(kinds), BiquadSosCascade.SOS_COLUMNS), dtype=np.float64)
            for index, kind in enumerate(kinds):
                if not EqGainFitter.s_Write(
                    kind,
                    centers[kept][index],
                    gains[index],
                    qualities[kept][index],
                    sample_rate,
                    sos[index],
                ):
                    raise ValueError(f"Failed writing EQ section {index}")
            return sos
        except Exception as exc:
            raise RuntimeError("EqDesigner.c_Sections failed") from exc
        finally:
            pass
