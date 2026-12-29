"""Spectral post-filter DSP helpers for RES Wiener gain computation."""

import numpy as np

from src.dsp_math import DspConstants, DspPrimitiveConstants, DspUnitConverter
from src.dsp_nodes.aec.aec_constants import AecConstants


def Aec_Apply_Res_Spectral_Gain(
    psd_err_smooth: np.ndarray,
    psd_echo_smooth: np.ndarray,
    psd_ref_hold: np.ndarray,
    sub_erle: np.ndarray,
    r_linear_buf: np.ndarray,
    r_eff_buf: np.ndarray,
    g_term: np.ndarray,
    g_total: np.ndarray,
    res_depth_db: float,
    gain_floor: float,
    use_linear: bool,
    use_fallback: bool,
    dtd_active: bool,
) -> bool:
    """Compute subtractive/fallback WebRTC RES gain and multiply into g_total."""
    try:
        if not (use_linear or use_fallback):
            return False
        beta_res = (
            AecConstants.POST_RES_BETA_BASE
            + (res_depth_db / AecConstants.MAX_RES_DEPTH_DB) * AecConstants.POST_RES_BETA_SPAN
        )
        res_floor = max(gain_floor, DspUnitConverter.s_DbToLinear(-res_depth_db))
        if use_linear:
            np.divide(
                psd_echo_smooth,
                np.maximum(np.float32(AecConstants.RES_SUB_ERLE_FLOOR), sub_erle),
                out=r_linear_buf,
            )
        else:
            r_linear_buf.fill(DspConstants.ZERO)

        if use_fallback and use_linear:
            np.maximum(
                r_linear_buf,
                np.float32(AecConstants.RES_FALLBACK_PATH_GAIN) * psd_ref_hold,
                out=r_eff_buf,
            )
            eff_floor = res_floor
        elif use_fallback:
            np.multiply(
                psd_ref_hold,
                np.float32(AecConstants.RES_FALLBACK_PATH_GAIN),
                out=r_eff_buf,
            )
            eff_floor = (
                max(
                    res_floor,
                    DspUnitConverter.s_DbToLinear(AecConstants.RES_FALLBACK_DTD_GAIN_FLOOR_DB),
                )
                if dtd_active
                else res_floor
            )
        else:
            np.copyto(r_eff_buf, r_linear_buf, casting="unsafe")
            eff_floor = res_floor

        np.divide(
            psd_err_smooth - beta_res * r_eff_buf,
            psd_err_smooth + DspPrimitiveConstants.EPSILON,
            out=g_term,
        )
        np.clip(g_term, eff_floor, DspConstants.UNITY, out=g_term)
        g_total *= g_term
        return True
    except Exception as exc:
        raise RuntimeError(f"Residual echo gain failed: {exc}") from exc
    finally:
        pass

