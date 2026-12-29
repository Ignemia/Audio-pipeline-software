"""DSP processing helpers scoped to SafetyLimiter."""

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math import (
    CascadedBoxSmoother,
    CircularDelayLine,
    DspConstants,
    DspPrimitiveConstants,
    DspUnitConverter,
    SampleSanitizer,
    SlidingWindowMin,
    TruePeakOversampler,
)
from src.dsp_output_controls.geometry_fade_sequencer import GeometryFadeSequencer
from src.dsp_output_controls.limiter_scratch_bank import LimiterScratchBank
from src.dsp_output_controls.safety_limiter_constants import SafetyLimiterConstants
from src.dsp_output_controls.smoothed_level_target import SmoothedLevelTarget


def Limiter_Apply_Release(
    min_db_buf: np.ndarray,
    rel_db_buf: np.ndarray,
    num_samples: int,
    fast_env_db: float,
    slow_env_db: float,
    fast_coeff: float,
    auto_release: bool,
    slow_decay_coeff: float,
    slow_charge_coeff: float,
) -> tuple[float, float]:
    """Run single- or dual-stage PDR release envelope over min_db_buf[:num_samples]."""
    try:
        if min_db_buf is None or rel_db_buf is None or num_samples <= 0:
            return (fast_env_db, slow_env_db)
        # The one list per block that AGENTS.md section 3 would forbid: a per-sample loop over
        # an array makes a NumPy scalar for each value and is several times slower.
        min_list = min_db_buf[:num_samples].tolist()
        if auto_release:
            one_minus_decay = DspConstants.UNITY - slow_decay_coeff
            one_minus_charge = DspConstants.UNITY - slow_charge_coeff
            for idx, min_db in enumerate(min_list):
                decayed_fast = fast_coeff * fast_env_db
                fast_env_db = min_db if min_db < decayed_fast else decayed_fast
                if fast_env_db < slow_env_db:
                    slow_candidate_db = (
                        slow_charge_coeff * slow_env_db + one_minus_charge * fast_env_db
                    )
                else:
                    slow_candidate_db = (
                        slow_decay_coeff * slow_env_db + one_minus_decay * fast_env_db
                    )
                slow_env_db = min_db if min_db < slow_candidate_db else slow_candidate_db
                rel_db_buf[idx] = fast_env_db if fast_env_db < slow_env_db else slow_env_db
            return (fast_env_db, slow_env_db)
        for idx, min_db in enumerate(min_list):
            decayed_fast = fast_coeff * fast_env_db
            fast_env_db = min_db if min_db < decayed_fast else decayed_fast
            rel_db_buf[idx] = fast_env_db
        return (fast_env_db, fast_env_db)
    except Exception as exc:
        raise RuntimeError("Limiter_Apply_Release failed") from exc
    finally:
        pass


def Limiter_Run_Block(
    audio_buf: np.ndarray,
    num_samples: int,
    bank: LimiterScratchBank,
    in_tp: TruePeakOversampler,
    out_tp: TruePeakOversampler,
    ceiling_level: SmoothedLevelTarget,
    min_win: SlidingWindowMin,
    box_smooth: CascadedBoxSmoother,
    delay: CircularDelayLine,
    fade: GeometryFadeSequencer,
    active_true_peak: bool,
    auto_release: bool,
    fast_env_db: float,
    slow_env_db: float,
    fast_coeff: float,
    slow_decay_coeff: float,
    slow_charge_coeff: float,
    latency: int,
) -> tuple[bool, float, float, float, float, float]:
    """Execute 4-stage brickwall limiting on audio_buf[:num_samples] and return state/metrics."""
    try:
        sanitized = bank.m_sanitized_buf[:num_samples]
        SampleSanitizer.s_SanitizeInto(audio_buf[:num_samples], sanitized)
        if active_true_peak:
            in_peak = in_tp.m_detect_peaks_into(sanitized, bank.m_peak_buf, num_samples)
        else:
            np.abs(sanitized, out=bank.m_peak_buf[:num_samples])
            in_peak = float(np.max(bank.m_peak_buf[:num_samples]))
        DspUnitConverter.s_AmpToDbInto(
            bank.m_peak_buf[:num_samples],
            bank.m_peak_db_buf[:num_samples],
            DspPrimitiveConstants.EPSILON,
            DspBaseConstants.SILENCE_DBFS,
            SafetyLimiterConstants.PEAK_CEIL_DB,
        )
        ceiling_level.m_fill_ramp(bank.m_ceil_db_buf[:num_samples], num_samples)
        np.subtract(
            bank.m_ceil_db_buf[:num_samples],
            bank.m_peak_db_buf[:num_samples],
            out=bank.m_req_db_buf[:num_samples],
        )
        np.minimum(
            bank.m_req_db_buf[:num_samples],
            DspConstants.ZERO,
            out=bank.m_req_db_buf[:num_samples],
        )
        min_win.m_process_block_into(bank.m_req_db_buf, bank.m_min_db_buf, num_samples)
        fast_env_db, slow_env_db = Limiter_Apply_Release(
            bank.m_min_db_buf,
            bank.m_rel_db_buf,
            num_samples,
            fast_env_db,
            slow_env_db,
            fast_coeff,
            auto_release,
            slow_decay_coeff,
            slow_charge_coeff,
        )
        box_smooth.m_process_block_into(bank.m_rel_db_buf, bank.m_gain_db_buf, num_samples)
        DspUnitConverter.s_DbToLinearInto(
            bank.m_gain_db_buf[:num_samples], bank.m_gain_lin_buf[:num_samples]
        )
        delay.m_write_and_read(sanitized, bank.m_delayed_buf[:num_samples], latency)
        np.multiply(
            bank.m_delayed_buf[:num_samples],
            bank.m_gain_lin_buf[:num_samples],
            out=audio_buf[:num_samples],
            casting="unsafe",
        )
        if not fade.m_is_idle() and not fade.m_apply_ramp_into(audio_buf, num_samples):
            return (
                False,
                fast_env_db,
                slow_env_db,
                DspConstants.ZERO,
                DspBaseConstants.SILENCE_DBFS,
                DspBaseConstants.SILENCE_DBFS,
            )
        if active_true_peak:
            out_peak = out_tp.m_detect_peaks_into(audio_buf, bank.m_out_peak_buf, num_samples)
        else:
            np.abs(audio_buf[:num_samples], out=bank.m_out_peak_buf[:num_samples])
            out_peak = float(np.max(bank.m_out_peak_buf[:num_samples]))
        gr_db = float(np.min(bank.m_gain_db_buf[:num_samples]))
        in_db = DspUnitConverter.s_LinearToDb(in_peak, floor_db=DspBaseConstants.SILENCE_DBFS)
        out_db = DspUnitConverter.s_LinearToDb(out_peak, floor_db=DspBaseConstants.SILENCE_DBFS)
        return (True, fast_env_db, slow_env_db, gr_db, in_db, out_db)
    except Exception as exc:
        raise RuntimeError("Limiter_Run_Block failed") from exc
    finally:
        pass
