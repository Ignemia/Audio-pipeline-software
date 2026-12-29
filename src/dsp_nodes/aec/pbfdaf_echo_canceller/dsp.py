"""Orthogonal projection and divergence guard helpers for PbfdafEchoCanceller."""

import numpy as np

from src.dsp_math import DspConstants, DspPrimitiveConstants, DspUnitConverter, LevelMeter
from src.dsp_nodes.aec.aec_constants import AecConstants


def Aec_Non_Amplifying_Scale(
    mic: np.ndarray, echo: np.ndarray, e_err: float, e_mic: float
) -> float:
    """Return how much of the echo estimate may be subtracted without making the block louder.

    All of it while that leaves less than the microphone, else its projection onto the microphone.
    """
    try:
        if e_err <= e_mic:
            return DspConstants.UNITY
        echo_pow = LevelMeter.s_Energy(echo)
        if echo_pow <= DspPrimitiveConstants.EPSILON:
            return DspConstants.ZERO
        projection = float(np.dot(mic, echo)) / echo_pow
        return DspUnitConverter.s_Clamp(projection, DspConstants.ZERO, DspConstants.UNITY)
    except Exception as exc:
        raise RuntimeError(f"Echo subtraction guard failed: {exc}") from exc
    finally:
        pass


def Aec_Subtract_Blended(
    mic: np.ndarray,
    echo_before: np.ndarray,
    echo_now: np.ndarray,
    fade_in: np.ndarray,
    err_out: np.ndarray,
    echo_out: np.ndarray,
) -> bool:
    """Subtract an echo that goes over from echo_before to echo_now within the block.

    Both are estimates of this block. A jump between two filters is heard as a click (KD-069).
    """
    try:
        np.subtract(echo_now, echo_before, out=echo_out)
        np.multiply(echo_out, fade_in, out=echo_out)
        np.add(echo_out, echo_before, out=echo_out)
        np.subtract(mic, echo_out, out=err_out)
        return True
    except Exception as exc:
        raise RuntimeError(f"Echo subtraction failed: {exc}") from exc
    finally:
        pass


def Aec_Foreground_Diverged(
    e_ref: float,
    e_err_fg: float,
    e_mic: float,
    err_energy_erle: float,
    mic_energy_erle: float,
) -> bool:
    """Return True if foreground filter itself begins injecting energy above raw mic."""
    try:
        return (
            e_ref > AecConstants.DTD_MIN_REF_ENERGY
            and e_mic > AecConstants.ENERGY_ACTIVE_FLOOR
            and (
                e_err_fg > AecConstants.FG_DIV_RATIO * e_mic + AecConstants.DIV_ENERGY_EPS
                or err_energy_erle
                > AecConstants.FG_DIV_RATIO * mic_energy_erle + AecConstants.DIV_ENERGY_EPS
            )
        )
    except Exception as exc:
        raise RuntimeError(f"Echo divergence check failed: {exc}") from exc
    finally:
        pass

