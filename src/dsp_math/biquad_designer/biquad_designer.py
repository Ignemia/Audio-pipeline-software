"""Butterworth and elliptic filter design to second-order sections."""

from functools import lru_cache

import numpy as np
from scipy import signal

from src.dsp_math.biquad_designer.enums import FilterKind
from src.dsp_math.biquad_sos_cascade import BiquadSosCascade


class BiquadDesigner:
    """Designs Butterworth and elliptic SOS cascades."""

    KEPT_DESIGNS: int = 32

    @staticmethod
    @lru_cache(maxsize=KEPT_DESIGNS)
    def c_DesignButter(kind: FilterKind, order: int, normalized_cutoff: float) -> np.ndarray:
        """Design a Butterworth cascade, or give the kept one; the caller must not change it."""
        try:
            return np.asarray(
                signal.butter(order, normalized_cutoff, btype=kind.value, output="sos"),
                dtype=np.float64,
            )
        except Exception as exc:
            raise RuntimeError("BiquadDesigner.c_DesignButter failed") from exc
        finally:
            pass

    @staticmethod
    def s_ButterSos(kind: FilterKind, order: int, normalized_cutoff: float) -> np.ndarray:
        """Return SOS coefficients for a cutoff normalized to Nyquist (0..1).

        The last designs are kept: the preview copies of a node ask for the filter that the
        node itself has just designed, on the audio thread.
        """
        try:
            if kind is None or order <= 0:
                return np.empty((0, BiquadSosCascade.SOS_COLUMNS), dtype=np.float64)
            return BiquadDesigner.c_DesignButter(kind, order, normalized_cutoff).copy()
        except Exception as exc:
            raise RuntimeError("BiquadDesigner.s_ButterSos failed") from exc
        finally:
            pass

    @staticmethod
    def s_EllipticSos(
        kind: FilterKind,
        pass_hz: tuple[float, ...],
        stop_hz: tuple[float, ...],
        ripple_db: float,
        attenuation_db: float,
        sample_rate: int,
    ) -> np.ndarray:
        """Return the lowest-order elliptic SOS cascade meeting the pass and stop edges."""
        try:
            pass_edges = list(pass_hz) if len(pass_hz) > 1 else pass_hz[0]
            stop_edges = list(stop_hz) if len(stop_hz) > 1 else stop_hz[0]
            order, natural = signal.ellipord(
                pass_edges, stop_edges, ripple_db, attenuation_db, fs=sample_rate
            )
            return np.asarray(
                signal.ellip(
                    order,
                    ripple_db,
                    attenuation_db,
                    natural,
                    btype=kind.value,
                    output="sos",
                    fs=sample_rate,
                ),
                dtype=np.float64,
            )
        except Exception as exc:
            raise RuntimeError("BiquadDesigner.s_EllipticSos failed") from exc
        finally:
            pass
