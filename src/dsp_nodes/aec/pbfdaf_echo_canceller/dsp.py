"""Orthogonal projection and divergence guard helpers for PbfdafEchoCanceller."""

import numpy as np

from src.dsp_math import DspConstants, DspPrimitiveConstants, DspUnitConverter
from src.dsp_nodes.aec.aec_constants import AecConstants


def Aec_Project_Non_Amplifying(
    mic_hop: np.ndarray,
    echo_fg: np.ndarray,
    err_fg: np.ndarray,
    e_err_fg: float,
    e_mic: float,
    err_out: np.ndarray,
    echo_out: np.ndarray,
    blk: int,
) -> bool:
    """Apply non-amplifying orthogonal projection guard onto 128-sample foreground residual."""
    try:
        if e_err_fg <= e_mic:
            np.copyto(err_out[:blk], err_fg, casting="unsafe")
            np.copyto(echo_out[:blk], echo_fg, casting="unsafe")
            return True
        echo_pow = float(np.dot(echo_fg, echo_fg))
        if echo_pow > DspPrimitiveConstants.EPSILON:
            beta = float(np.dot(mic_hop[:blk], echo_fg)) / echo_pow
            beta = DspUnitConverter.s_Clamp(beta, DspConstants.ZERO, DspConstants.UNITY)
        else:
            beta = DspConstants.ZERO
        if beta <= DspConstants.ZERO:
            np.copyto(err_out[:blk], mic_hop[:blk], casting="unsafe")
            echo_out[:blk] = DspConstants.ZERO
        else:
            scaled_echo = (echo_fg * np.float32(beta)).astype(np.float32, copy=False)
            np.subtract(mic_hop[:blk], scaled_echo, out=err_out[:blk])
            np.copyto(echo_out[:blk], scaled_echo, casting="unsafe")
        return True
    except Exception as exc:
        raise RuntimeError(f"Echo subtraction guard failed: {exc}") from exc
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

