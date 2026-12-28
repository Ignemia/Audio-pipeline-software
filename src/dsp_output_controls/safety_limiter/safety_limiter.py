"""Zero-overshoot 4-stage lookahead True-Peak brickwall SafetyLimiter."""

import numpy as np

from src.dsp_core import DspBaseConstants, ServiceResult
from src.dsp_math import DspConstants, DspValueValidator, ParameterSmoother, TruePeakOversampler
from src.dsp_output_controls.enums import GeometryFadePhase
from src.dsp_output_controls.i_level_stage import ILevelStage
from src.dsp_output_controls.level_stage_constants import LevelStageConstants
from src.dsp_output_controls.limiter_geometry_coordinator import LimiterGeometryCoordinator
from src.dsp_output_controls.limiter_scratch_bank import LimiterScratchBank
from src.dsp_output_controls.safety_limiter.dsp import Limiter_Run_Block
from src.dsp_output_controls.safety_limiter.utils import (
    Limiter_Parse_Ceiling,
    Limiter_Parse_Hold,
    Limiter_Parse_Lookahead,
    Limiter_Parse_Release,
    Limiter_Release_Coeffs,
)
from src.dsp_output_controls.safety_limiter_constants import SafetyLimiterConstants


class SafetyLimiter(ILevelStage):
    """Signalsmith 4-stage lookahead brickwall limiter with optional 4x True-Peak guard."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        ceiling_db: float = SafetyLimiterConstants.DEFAULT_CEILING_DB,
        release_ms: float = SafetyLimiterConstants.DEFAULT_RELEASE_MS,
        lookahead_ms: float = SafetyLimiterConstants.DEFAULT_LOOKAHEAD_MS,
        hold_ms: float = SafetyLimiterConstants.DEFAULT_HOLD_MS,
        true_peak: bool = True,
        auto_release: bool = True,
        smooth_ms: float = SafetyLimiterConstants.DEFAULT_SMOOTH_MS,
        capacity: int = LevelStageConstants.INITIAL_RAMP_CAPACITY,
    ) -> None:
        """Initialize lookahead brickwall limiter and pre-allocated state."""
        try:
            self.__m_sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE
            self.__m_ceiling_db: float = SafetyLimiterConstants.DEFAULT_CEILING_DB
            self.__m_release_ms: float = SafetyLimiterConstants.DEFAULT_RELEASE_MS
            self.__m_auto_release: bool = auto_release
            self.__m_smooth_ms: float = max(DspConstants.ZERO, float(smooth_ms))
            self.__m_capacity: int = max(1, capacity)
            self.__m_has_processed: bool = False
            self.__m_alpha_rel_fast: float = DspConstants.ZERO
            self.__m_alpha_rel_slow: float = DspConstants.ZERO
            self.__m_alpha_charge: float = DspConstants.ZERO
            self.__m_rel_fast_db: float = DspConstants.ZERO
            self.__m_rel_slow_db: float = DspConstants.ZERO
            self.__m_last_gain_reduction_db: float = DspConstants.ZERO
            self.__m_last_input_tp_dbtp: float = DspBaseConstants.SILENCE_DBFS
            self.__m_last_output_tp_dbtp: float = DspBaseConstants.SILENCE_DBFS
            self.__m_ceiling_smoother: ParameterSmoother = ParameterSmoother(
                self.__m_ceiling_db, self.__m_sample_rate, self.__m_smooth_ms
            )
            self.__m_in_tp: TruePeakOversampler = TruePeakOversampler(self.__m_capacity)
            self.__m_out_tp: TruePeakOversampler = TruePeakOversampler(self.__m_capacity)
            self.__m_geom: LimiterGeometryCoordinator = LimiterGeometryCoordinator(
                self.__m_sample_rate, lookahead_ms, hold_ms, true_peak, self.__m_capacity
            )
            self.__m_bank: LimiterScratchBank = LimiterScratchBank(self.__m_capacity)
            self.m_set_ceiling_db(ceiling_db)
            self.m_set_release_ms(release_ms)
            self.m_set_lookahead_ms(lookahead_ms)
            self.m_set_hold_ms(hold_ms)
            self.m_configure(sample_rate)
        except Exception as exc:
            raise RuntimeError("Failed to initialize SafetyLimiter") from exc
        finally:
            pass

    @staticmethod
    def s_ParseCeilingDb(value: object) -> ServiceResult[float]:
        """Validate ceiling_db within the allowed range."""
        try:
            return Limiter_Parse_Ceiling(value)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    @staticmethod
    def s_ParseReleaseMs(value: object) -> ServiceResult[float]:
        """Validate release_ms within the allowed range."""
        try:
            return Limiter_Parse_Release(value)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    @staticmethod
    def s_ParseLookaheadMs(value: object) -> ServiceResult[float]:
        """Validate lookahead_ms within the allowed range."""
        try:
            return Limiter_Parse_Lookahead(value)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    @staticmethod
    def s_ParseHoldMs(value: object) -> ServiceResult[float]:
        """Validate hold_ms within the allowed range."""
        try:
            return Limiter_Parse_Hold(value)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    def __m_update_release_coeffs(self) -> bool:
        """Recompute PDR release and charge coefficients."""
        try:
            alpha_fast, alpha_slow, alpha_charge = Limiter_Release_Coeffs(
                self.__m_release_ms, self.__m_sample_rate
            )
            self.__m_alpha_rel_fast = alpha_fast
            self.__m_alpha_rel_slow = alpha_slow
            self.__m_alpha_charge = alpha_charge
            return True
        except Exception:
            return False
        finally:
            pass

    def m_set_ceiling_db(self, value: object) -> ServiceResult[float]:
        """Validate and set ceiling target in dB within the allowed range."""
        try:
            parsed = self.s_ParseCeilingDb(value)
            ceiling_db = parsed.m_get_data()
            if parsed.m_is_err() or ceiling_db is None:
                return ServiceResult.s_Err(parsed.m_get_message(), code=parsed.m_get_code())
            self.__m_ceiling_db = ceiling_db
            self.__m_ceiling_smoother.m_set_target(
                ceiling_db, immediate=not self.__m_has_processed
            )
            return ServiceResult.s_Ok(ceiling_db)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    def m_set_release_ms(self, value: object) -> ServiceResult[float]:
        """Validate and set primary release time constant in ms."""
        try:
            parsed = self.s_ParseReleaseMs(value)
            release_ms = parsed.m_get_data()
            if parsed.m_is_err() or release_ms is None:
                return ServiceResult.s_Err(parsed.m_get_message(), code=parsed.m_get_code())
            self.__m_release_ms = release_ms
            self.__m_update_release_coeffs()
            return ServiceResult.s_Ok(release_ms)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    def m_set_lookahead_ms(self, value: object) -> ServiceResult[float]:
        """Validate and set lookahead span in ms."""
        try:
            parsed = self.s_ParseLookaheadMs(value)
            lookahead_ms = parsed.m_get_data()
            if parsed.m_is_err() or lookahead_ms is None:
                return ServiceResult.s_Err(parsed.m_get_message(), code=parsed.m_get_code())
            self.__m_geom.m_lookahead_ms = lookahead_ms
            self.__m_geom.m_request_change(self.__m_has_processed, self.__m_in_tp, self.__m_out_tp)
            return ServiceResult.s_Ok(lookahead_ms)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    def m_set_hold_ms(self, value: object) -> ServiceResult[float]:
        """Validate and set hold duration in ms."""
        try:
            parsed = self.s_ParseHoldMs(value)
            hold_ms = parsed.m_get_data()
            if parsed.m_is_err() or hold_ms is None:
                return ServiceResult.s_Err(parsed.m_get_message(), code=parsed.m_get_code())
            self.__m_geom.m_hold_ms = hold_ms
            self.__m_geom.m_request_change(self.__m_has_processed, self.__m_in_tp, self.__m_out_tp)
            return ServiceResult.s_Ok(hold_ms)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    def m_set_true_peak(self, flag: object) -> bool:
        """Enable or disable 4x True-Peak detection."""
        try:
            parsed = DspValueValidator.s_ParseBool(flag)
            enabled = parsed.m_get_data()
            if parsed.m_is_err() or enabled is None:
                return False
            if enabled != self.__m_geom.m_true_peak:
                self.__m_geom.m_true_peak = enabled
                self.__m_geom.m_request_change(
                    self.__m_has_processed, self.__m_in_tp, self.__m_out_tp
                )
            return True
        except Exception:
            return False
        finally:
            pass

    def m_set_auto_release(self, flag: object) -> bool:
        """Enable or disable dual-stage Program-Dependent Release."""
        try:
            parsed = DspValueValidator.s_ParseBool(flag)
            enabled = parsed.m_get_data()
            if parsed.m_is_err() or enabled is None:
                return False
            self.__m_auto_release = enabled
            return True
        except Exception:
            return False
        finally:
            pass

    def m_configure(self, sample_rate: int) -> bool:
        """Reconfigure sample-rate dependent windows, coefficients, and reset."""
        try:
            if (
                isinstance(sample_rate, bool)
                or not isinstance(sample_rate, int)
                or sample_rate < DspBaseConstants.MIN_SAMPLE_RATE
                or sample_rate > DspBaseConstants.MAX_SAMPLE_RATE
            ):
                return False
            self.__m_sample_rate = sample_rate
            self.__m_ceiling_smoother.m_configure(sample_rate, self.__m_smooth_ms)
            self.__m_update_release_coeffs()
            self.__m_geom.m_configure(sample_rate)
            return self.m_reset()
        except Exception:
            return False
        finally:
            pass

    def m_process_inplace(self, buf: np.ndarray, n: int) -> bool:
        """Run 4-stage zero-overshoot brickwall limiting over buf[:n] (ILevelStage override)."""
        try:
            audio_buffer = buf
            sample_count = n
            if sample_count == 0:
                return True
            if audio_buffer is None or sample_count < 0 or audio_buffer.shape[0] < sample_count:
                return False
            self.__m_bank.m_ensure(sample_count)
            if self.__m_geom.m_fade.m_is_idle():
                return self.__m_process_block(audio_buffer[:sample_count], sample_count)
            offset = 0
            while offset < sample_count:
                if self.__m_geom.m_fade.m_is_idle():
                    return self.__m_process_block(
                        audio_buffer[offset:sample_count], sample_count - offset
                    )
                count = min(
                    sample_count - offset, self.__m_geom.m_fade.m_get_samples_remaining()
                )
                if count > 0 and not self.__m_process_block(
                    audio_buffer[offset : offset + count], count
                ):
                    return False
                offset += count
                if self.__m_geom.m_fade.m_is_phase_complete():
                    if self.__m_geom.m_fade.m_get_phase() is GeometryFadePhase.FADE_OUT:
                        self.__m_rel_fast_db = DspConstants.ZERO
                        self.__m_rel_slow_db = DspConstants.ZERO
                    self.__m_geom.m_advance_phase(self.__m_in_tp, self.__m_out_tp)
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_process_block(self, audio_buffer: np.ndarray, sample_count: int) -> bool:
        """Run one contiguous block through Limiter_Run_Block."""
        try:
            (
                block_ok,
                rel_fast_db,
                rel_slow_db,
                gain_reduction_db,
                input_tp_dbtp,
                output_tp_dbtp,
            ) = Limiter_Run_Block(
                audio_buffer,
                sample_count,
                self.__m_bank,
                self.__m_in_tp,
                self.__m_out_tp,
                self.__m_ceiling_smoother,
                self.__m_geom.m_min_win,
                self.__m_geom.m_box_smooth,
                self.__m_geom.m_delay,
                self.__m_geom.m_fade,
                self.__m_geom.m_active_true_peak,
                self.__m_auto_release,
                self.__m_rel_fast_db,
                self.__m_rel_slow_db,
                self.__m_alpha_rel_fast,
                self.__m_alpha_rel_slow,
                self.__m_alpha_charge,
                self.__m_geom.m_get_latency_samples(),
            )
            if not block_ok:
                return False
            self.__m_rel_fast_db, self.__m_rel_slow_db = rel_fast_db, rel_slow_db
            self.__m_last_gain_reduction_db = gain_reduction_db
            self.__m_last_input_tp_dbtp = input_tp_dbtp
            self.__m_last_output_tp_dbtp = output_tp_dbtp
            self.__m_has_processed = True
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_geometry_coordinator(self) -> LimiterGeometryCoordinator:
        """Return geometry transition coordinator (read-only/test inspection)."""
        try:
            return self.__m_geom
        except Exception as exc:
            raise RuntimeError("Geometry coordinator unavailable") from exc
        finally:
            pass

    def m_get_latency_samples(self) -> int:
        """Return exact integer audio delay alignment in samples."""
        try:
            return self.__m_geom.m_get_latency_samples()
        except Exception:
            return 0
        finally:
            pass

    def m_get_ceiling_db(self) -> float:
        """Return configured ceiling in dBFS / dBTP."""
        try:
            return self.__m_ceiling_db
        except Exception:
            return SafetyLimiterConstants.DEFAULT_CEILING_DB
        finally:
            pass

    def m_get_release_ms(self) -> float:
        """Return configured release time constant in ms."""
        try:
            return self.__m_release_ms
        except Exception:
            return SafetyLimiterConstants.DEFAULT_RELEASE_MS
        finally:
            pass

    def m_get_lookahead_ms(self) -> float:
        """Return configured lookahead duration in ms."""
        try:
            return self.__m_geom.m_lookahead_ms
        except Exception:
            return SafetyLimiterConstants.DEFAULT_LOOKAHEAD_MS
        finally:
            pass

    def m_get_hold_ms(self) -> float:
        """Return configured hold duration in ms."""
        try:
            return self.__m_geom.m_hold_ms
        except Exception:
            return SafetyLimiterConstants.DEFAULT_HOLD_MS
        finally:
            pass

    def m_get_true_peak(self) -> bool:
        """Return whether 4x True-Peak detection is enabled."""
        try:
            return self.__m_geom.m_true_peak
        except Exception:
            return True
        finally:
            pass

    def m_get_active_true_peak(self) -> bool:
        """Return True-Peak flag used by active geometry."""
        try:
            return self.__m_geom.m_active_true_peak
        except Exception:
            return True
        finally:
            pass

    def m_get_geometry_fade_phase(self) -> GeometryFadePhase:
        """Return live geometry transition phase."""
        try:
            return self.__m_geom.m_fade.m_get_phase()
        except Exception:
            return GeometryFadePhase.IDLE
        finally:
            pass

    def m_get_geometry_fade_ms(self) -> float:
        """Return fade ramp length applied to live geometry changes."""
        try:
            return self.__m_geom.m_fade.m_get_fade_ms()
        except Exception:
            return SafetyLimiterConstants.GEOMETRY_FADE_MS
        finally:
            pass

    def m_is_geometry_transition_active(self) -> bool:
        """Return True while staged geometry change is transitioning."""
        try:
            return (
                self.__m_geom.m_geometry_pending
                or self.__m_geom.m_fade.m_get_phase().m_is_active()
            )
        except Exception:
            return False
        finally:
            pass

    def m_get_auto_release(self) -> bool:
        """Return whether dual-stage Program-Dependent Release is enabled."""
        try:
            return self.__m_auto_release
        except Exception:
            return True
        finally:
            pass

    def m_get_last_gain_reduction_db(self) -> float:
        """Return deepest gain reduction (<= 0.0 dB) from most recent block."""
        try:
            return self.__m_last_gain_reduction_db
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    def m_get_last_input_true_peak_dbtp(self) -> float:
        """Return input peak level in dBTP/dBFS of latest block."""
        try:
            return self.__m_last_input_tp_dbtp
        except Exception:
            return DspBaseConstants.SILENCE_DBFS
        finally:
            pass

    def m_get_last_output_true_peak_dbtp(self) -> float:
        """Return output peak level in dBTP/dBFS of latest block."""
        try:
            return self.__m_last_output_tp_dbtp
        except Exception:
            return DspBaseConstants.SILENCE_DBFS
        finally:
            pass

    def m_is_limiting(self) -> bool:
        """Return True when gain reduction exceeds active limiting threshold."""
        try:
            return (
                self.__m_last_gain_reduction_db
                < SafetyLimiterConstants.ACTIVE_GR_THRESHOLD_DB
            )
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear all detector, delay, release, smoother, transition, and telemetry states."""
        try:
            self.__m_has_processed = False
            self.__m_rel_fast_db = DspConstants.ZERO
            self.__m_rel_slow_db = DspConstants.ZERO
            self.__m_last_gain_reduction_db = DspConstants.ZERO
            self.__m_last_input_tp_dbtp = DspBaseConstants.SILENCE_DBFS
            self.__m_last_output_tp_dbtp = DspBaseConstants.SILENCE_DBFS
            self.__m_ceiling_smoother.m_reset(self.__m_ceiling_db)
            self.__m_in_tp.m_reset()
            self.__m_out_tp.m_reset()
            self.__m_geom.m_reset()
            return True
        except Exception:
            return False
        finally:
            pass
