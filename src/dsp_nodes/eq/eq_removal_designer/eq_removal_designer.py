"""Filters that take whole regions out of the sound."""

import numpy as np

from src.dsp_math import BiquadDesigner, FilterKind, SosResponseEvaluator
from src.dsp_nodes.eq.eq_constants import EqConstants


class EqRemovalDesigner:
    """Pure design of the elliptic filters for the bands at the lowest gain."""

    @staticmethod
    def s_Silence() -> np.ndarray:
        """One section that lets nothing through."""
        try:
            return np.array([[0.0, 0.0, 0.0, 1.0, 0.0, 0.0]])
        except Exception as exc:
            raise RuntimeError("EqRemovalDesigner.s_Silence failed") from exc
        finally:
            pass

    @staticmethod
    def s_Append(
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
                    return EqRemovalDesigner.s_Silence()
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
                        tuple(float(freq_hz) for freq_hz in passed),
                        tuple(float(freq_hz) for freq_hz in stopped),
                        EqConstants.REMOVAL_RIPPLE_DB,
                        depth,
                        sample_rate,
                    )
                )
            return np.concatenate(stages)
        except Exception as exc:
            raise RuntimeError("EqRemovalDesigner.s_Append failed") from exc
        finally:
            pass
