"""DSP processing helpers scoped to SafetyLimiter."""

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math import (
    CascadedBoxSmoother,
    CircularDelayLine,
    DspConstants,
    DspPrimitiveConstants,
    DspUnitConverter,
    ParameterSmoother,
    SlidingWindowMin,
    TruePeakOversampler,
)
from src.dsp_output_controls.geometry_fade_sequencer import GeometryFadeSequencer
from src.dsp_output_controls.level_stage_constants import LevelStageConstants
from src.dsp_output_controls.limiter_scratch_bank import LimiterScratchBank


def Limiter_Apply_Release(
    min_db_buf: np.ndarray,
    rel_db_buf: np.ndarray,
    n: int,
    rf: float,
    rs: float,
    a_fast: float,
    auto_release: bool,
    a_slow_decay: float,
    a_slow_charge: float,
) -> tuple[float, float]:
    """Run single- or dual-stage PDR release envelope over min_db_buf[:n]."""
    try:
        if min_db_buf is None or rel_db_buf is None or n <= 0:
            return (rf, rs)
        min_list = min_db_buf[:n].tolist()
        if auto_release:
            one_minus_decay = DspConstants.UNITY - a_slow_decay
            one_minus_charge = DspConstants.UNITY - a_slow_charge
            for idx, m_val in enumerate(min_list):
                decayed_fast = a_fast * rf
                rf = m_val if m_val < decayed_fast else decayed_fast
                if rf < rs:
                    rs_cand = a_slow_charge * rs + one_minus_charge * rf
                else:
                    rs_cand = a_slow_decay * rs + one_minus_decay * rf
                rs = m_val if m_val < rs_cand else rs_cand
                rel_db_buf[idx] = rf if rf < rs else rs
            return (rf, rs)
        for idx, m_val in enumerate(min_list):
            decayed_fast = a_fast * rf
            rf = m_val if m_val < decayed_fast else decayed_fast
            rel_db_buf[idx] = rf
        return (rf, rf)
    except Exception as exc:
        raise RuntimeError("Limiter_Apply_Release failed") from exc
    finally:
        pass


def Limiter_Run_Block(
    buf: np.ndarray,
    n: int,
    bank: LimiterScratchBank,
    in_tp: TruePeakOversampler,
    out_tp: TruePeakOversampler,
    ceiling_smoother: ParameterSmoother,
    min_win: SlidingWindowMin,
    box_smooth: CascadedBoxSmoother,
    delay: CircularDelayLine,
    fade: GeometryFadeSequencer,
    active_true_peak: bool,
    auto_release: bool,
    rf: float,
    rs: float,
    a_fast: float,
    a_slow: float,
    a_charge: float,
    latency: int,
) -> tuple[bool, float, float, float, float, float]:
    """Execute 4-stage brickwall limiting on buf[:n] and return updated state/metrics."""
    try:
        sanitized = bank.m_sanitized_buf[:n]
        DspUnitConverter.s_SanitizeInto(buf[:n], sanitized)
        if active_true_peak:
            in_peak = in_tp.m_detect_peaks_into(sanitized, bank.m_peak_buf, n)
        else:
            np.abs(sanitized, out=bank.m_peak_buf[:n])
            in_peak = float(np.max(bank.m_peak_buf[:n]))
        DspUnitConverter.s_AmpToDbInto(
            bank.m_peak_buf[:n],
            bank.m_peak_db_buf[:n],
            DspPrimitiveConstants.EPSILON,
            DspBaseConstants.SILENCE_DBFS,
            LevelStageConstants.LIMITER_PEAK_CEIL_DB,
        )
        ceiling_smoother.m_fill_ramp(bank.m_ceil_db_buf[:n], n)
        np.subtract(bank.m_ceil_db_buf[:n], bank.m_peak_db_buf[:n], out=bank.m_req_db_buf[:n])
        np.minimum(bank.m_req_db_buf[:n], DspConstants.ZERO, out=bank.m_req_db_buf[:n])
        min_win.m_process_block_into(bank.m_req_db_buf, bank.m_min_db_buf, n)
        rf, rs = Limiter_Apply_Release(
            bank.m_min_db_buf,
            bank.m_rel_db_buf,
            n,
            rf,
            rs,
            a_fast,
            auto_release,
            a_slow,
            a_charge,
        )
        box_smooth.m_process_block_into(bank.m_rel_db_buf, bank.m_gain_db_buf, n)
        DspUnitConverter.s_DbToLinearInto(bank.m_gain_db_buf[:n], bank.m_gain_lin_buf[:n])
        delay.m_write_and_read(sanitized, bank.m_delayed_buf[:n], latency)
        np.multiply(
            bank.m_delayed_buf[:n], bank.m_gain_lin_buf[:n], out=buf[:n], casting="unsafe"
        )
        if not fade.m_is_idle() and not fade.m_apply_ramp_into(buf, n):
            return (
                False,
                rf,
                rs,
                DspConstants.ZERO,
                DspBaseConstants.SILENCE_DBFS,
                DspBaseConstants.SILENCE_DBFS,
            )
        if active_true_peak:
            out_peak = out_tp.m_detect_peaks_into(buf, bank.m_out_peak_buf, n)
        else:
            np.abs(buf[:n], out=bank.m_out_peak_buf[:n])
            out_peak = float(np.max(bank.m_out_peak_buf[:n]))
        gr_db = float(np.min(bank.m_gain_db_buf[:n]))
        in_db = DspUnitConverter.s_LinearToDb(in_peak, floor_db=DspBaseConstants.SILENCE_DBFS)
        out_db = DspUnitConverter.s_LinearToDb(out_peak, floor_db=DspBaseConstants.SILENCE_DBFS)
        return (True, rf, rs, gr_db, in_db, out_db)
    except Exception:
        return (
            False,
            rf,
            rs,
            DspConstants.ZERO,
            DspBaseConstants.SILENCE_DBFS,
            DspBaseConstants.SILENCE_DBFS,
        )
    finally:
        pass
