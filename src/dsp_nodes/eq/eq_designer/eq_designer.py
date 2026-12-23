"""Turns settings into coefficients and curves."""

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_math import (
    BiquadDesigner,
    CurveInterpolatorFactory,
    CurveKnots,
    CurveType,
    EqGainFitter,
    FilterKind,
    SosResponseEvaluator,
)
from src.dsp_nodes.eq.eq_band_layout import EqBandLayout
from src.dsp_nodes.eq.eq_constants import EqConstants
from src.dsp_nodes.eq.eq_design import EqDesign
from src.dsp_nodes.eq.eq_settings import EqSettings


class EqDesigner:
    """Pure design: drawn curve, fitted peaking/shelf sections, removal filters, real response."""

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
            sos = np.empty((0, 6), dtype=np.float64)
            drawn_flat = float(np.max(np.abs(target), initial=0.0)) <= EqConstants.FLAT_LIMIT_DB
            if not kept.any():
                sos = EqDesigner.s_Silence()
            elif np.any(gains != 0.0) or not drawn_flat:
                points = frequencies[kept]
                fit_hz = np.concatenate([grid, np.minimum(points, top)])
                order = np.argsort(fit_hz, kind="stable")
                fit_hz = fit_hz[order]
                weights = EqDesigner.s_Weights(fit_hz, points, removed)
                weights[order >= len(grid)] *= EqConstants.POINT_WEIGHT
                goal = curve.m_evaluate(knots, np.log2(fit_hz))
                positions, used = frequencies, kept
                if settings.m_curve_type is CurveType.HANDLES:
                    manual = np.asarray(settings.m_slope_manual, dtype=bool)
                    positions, used = EqBandLayout.s_HandlePositions(frequencies, kept, manual)
                sos = EqDesigner.s_Sections(positions, used, fit_hz, goal, weights, sample_rate)
                sos = EqDesigner.s_AppendRemovals(sos, frequencies[kept], removed, sample_rate)
            response = settings.m_output_gain_db + SosResponseEvaluator.s_MagnitudeDb(
                sos, grid, sample_rate
            )
            removed[:, 1] = np.minimum(removed[:, 1], sample_rate / 2.0)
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
    def s_Silence() -> np.ndarray:
        """One section that lets nothing through."""
        try:
            return np.array([[0.0, 0.0, 0.0, 1.0, 0.0, 0.0]])
        except Exception as exc:
            raise RuntimeError("EqDesigner.s_Silence failed") from exc
        finally:
            pass

    @staticmethod
    def s_Weights(grid: np.ndarray, kept_hz: np.ndarray, removed: np.ndarray) -> np.ndarray:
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
            raise RuntimeError("EqDesigner.s_Weights failed") from exc
        finally:
            pass

    @staticmethod
    def s_Sections(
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
            sos = np.zeros((len(kinds), 6), dtype=np.float64)
            for i, kind in enumerate(kinds):
                EqGainFitter.s_Write(
                    kind, centers[kept][i], gains[i], qualities[kept][i], sample_rate, sos[i]
                )
            return sos
        except Exception as exc:
            raise RuntimeError("EqDesigner.s_Sections failed") from exc
        finally:
            pass

    @staticmethod
    def s_AppendRemovals(
        sos: np.ndarray, kept_hz: np.ndarray, removed: np.ndarray, sample_rate: int
    ) -> np.ndarray:
        """Add one elliptic filter per removed region, deeper by whatever the bells boost there.

        Bands above the usable top of a low sample rate are kept at that top.
        """
        try:
            limit = EqConstants.EDGE_NYQUIST_RATIO * sample_rate
            stages = [sos]
            for low, high in removed:
                if low >= limit:
                    continue
                probe = np.linspace(low, min(high, limit), EqConstants.REMOVAL_PROBE_POINTS)
                boost = np.max(SosResponseEvaluator.s_MagnitudeDb(sos, probe, sample_rate))
                depth = (
                    EqConstants.REMOVAL_ATTENUATION_DB
                    + EqConstants.REMOVAL_MARGIN_DB
                    + max(float(boost), 0.0)
                )
                below, above = kept_hz[kept_hz < low], kept_hz[kept_hz > high]
                if len(above) and above[0] >= limit:
                    reaches_top = high * EqConstants.CLIPPED_EDGE_RATIO > limit
                    above = above[:0] if reaches_top else np.array([limit])
                if not len(below) and not len(above):
                    return EqDesigner.s_Silence()
                if len(below) and len(above):
                    kind, passed = FilterKind.BANDSTOP, (below[-1], above[0])
                    stopped = (low, high)
                elif len(below):
                    kind, passed, stopped = FilterKind.LOWPASS, (below[-1],), (low,)
                else:
                    kind, passed, stopped = FilterKind.HIGHPASS, (above[0],), (high,)
                stages.append(
                    BiquadDesigner.s_EllipticSos(
                        kind,
                        tuple(float(f) for f in passed),
                        tuple(float(f) for f in stopped),
                        EqConstants.REMOVAL_RIPPLE_DB,
                        depth,
                        sample_rate,
                    )
                )
            return np.concatenate(stages)
        except Exception as exc:
            raise RuntimeError("EqDesigner.s_AppendRemovals failed") from exc
        finally:
            pass
