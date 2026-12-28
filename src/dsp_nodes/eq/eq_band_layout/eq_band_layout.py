"""Qualities, section kinds, band edges and removed regions."""

import numpy as np

from src.dsp_math import DspUnitConverter, EqSectionKind
from src.dsp_nodes.eq.eq_constants import EqConstants
from src.dsp_nodes.eq.eq_settings import EqSettings


class EqBandLayout:
    """Qualities, section kinds, band edges and removed regions."""

    @staticmethod
    def s_Qualities(frequencies: np.ndarray) -> np.ndarray:
        """Return one Q per band: bells from the mean octave spacing, shelves fixed."""
        try:
            steps = np.diff(np.log2(np.asarray(frequencies, dtype=np.float64)))
            spacing = 0.5 * (np.r_[steps[:1], steps] + np.r_[steps, steps[-1:]])
            few = len(spacing) < EqConstants.FEW_BANDS_LIMIT
            scale = EqConstants.FEW_BELL_Q_SCALE if few else EqConstants.BELL_Q_SCALE
            qualities = DspUnitConverter.s_OctaveBandwidthToQ(spacing, scale)
            qualities[0] = qualities[-1] = EqConstants.FEW_SHELF_Q if few else EqConstants.SHELF_Q
            return qualities
        except Exception as exc:
            raise RuntimeError("EqBandLayout.s_Qualities failed") from exc
        finally:
            pass

    @staticmethod
    def s_SectionCenters(frequencies: np.ndarray) -> np.ndarray:
        """Bells sit on their band; shelves turn between the end band and its neighbour."""
        try:
            bands_hz = np.asarray(frequencies, dtype=np.float64)
            few = len(bands_hz) < EqConstants.FEW_BANDS_LIMIT
            share = EqConstants.FEW_SHELF_CORNER if few else EqConstants.SHELF_CORNER
            centers = bands_hz.copy()
            centers[0] = bands_hz[0] ** (1.0 - share) * bands_hz[1] ** share
            centers[-1] = bands_hz[-1] ** (1.0 - share) * bands_hz[-2] ** share
            return centers
        except Exception as exc:
            raise RuntimeError("EqBandLayout.s_SectionCenters failed") from exc
        finally:
            pass

    @staticmethod
    def s_HandlePositions(
        frequencies: np.ndarray, kept: np.ndarray, manual: np.ndarray
    ) -> tuple[np.ndarray, np.ndarray]:
        """Filter positions and kept flags with one more halfway to each side of a hand-set slope.

        One filter per band cannot bend the sound between points that keep their gain.
        """
        try:
            beside_manual = manual[:-1] | manual[1:]
            middles = EqBandLayout.c_BandEdges(frequencies)[beside_manual]
            middles_kept = (kept[:-1] & kept[1:])[beside_manual]
            positions = np.concatenate([frequencies, middles])
            order = np.argsort(positions, kind="stable")
            return positions[order], np.concatenate([kept, middles_kept])[order]
        except Exception as exc:
            raise RuntimeError("EqBandLayout.s_HandlePositions failed") from exc
        finally:
            pass

    @staticmethod
    def s_SectionKinds(count: int) -> tuple[EqSectionKind, ...]:
        """Low shelf, bells, high shelf."""
        try:
            bells = (EqSectionKind.BELL,) * max(count - 2, 0)
            return (EqSectionKind.LOW_SHELF, *bells, EqSectionKind.HIGH_SHELF)
        except Exception as exc:
            raise RuntimeError("EqBandLayout.s_SectionKinds failed") from exc
        finally:
            pass

    @staticmethod
    def c_BandEdges(frequencies: np.ndarray) -> np.ndarray:
        """Return the geometric means of neighbouring bands."""
        try:
            bands_hz = np.asarray(frequencies, dtype=np.float64)
            return np.sqrt(bands_hz[:-1] * bands_hz[1:])
        except Exception as exc:
            raise RuntimeError("EqBandLayout.c_BandEdges failed") from exc
        finally:
            pass

    @staticmethod
    def s_RemovedRanges(settings: EqSettings) -> np.ndarray:
        """Return merged (low, high) Hz rows; 0 and inf stand for the ends of the spectrum."""
        try:
            removed = np.asarray(settings.m_gains_db) <= EqConstants.REMOVE_GAIN_DB
            edges = EqBandLayout.c_BandEdges(np.asarray(settings.m_frequencies))
            lows = np.r_[0.0, edges]
            highs = np.r_[edges, np.inf]
            steps = np.diff(np.r_[False, removed, False].astype(np.int8))
            starts, ends = np.flatnonzero(steps == 1), np.flatnonzero(steps == -1) - 1
            return np.stack([lows[starts], highs[ends]], axis=1)
        except Exception as exc:
            raise RuntimeError("EqBandLayout.s_RemovedRanges failed") from exc
        finally:
            pass
