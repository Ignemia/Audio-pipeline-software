"""Zero-overshoot 4-stage lookahead True-Peak brickwall SafetyLimiter."""

import numpy as np

from src.dsp_core import DspBaseConstants, SampleRateRange, ServiceResult
from src.dsp_math import (
    DspConstants,
    DspPrimitiveConstants,
    DspUnitConverter,
    DspValueValidator,
    ProgramReleaseEnvelope,
    SampleSanitizer,
    TruePeakOversampler,
)
from src.dsp_output_controls.i_level_stage import ILevelStage
from src.dsp_output_controls.level_stage_constants import LevelStageConstants
from src.dsp_output_controls.limiter_geometry_coordinator import LimiterGeometryCoordinator
from src.dsp_output_controls.limiter_scratch_bank import LimiterScratchBank
from src.dsp_output_controls.safety_limiter.utils import Limiter_Release_Coeffs
from src.dsp_output_controls.safety_limiter_constants import SafetyLimiterConstants
from src.dsp_output_controls.smoothed_level_target import SmoothedLevelTarget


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
    ) -> None:
        """Initialize lookahead brickwall limiter and pre-allocated state."""
        try:
            self.__m_sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE
            self.__m_ceiling_db: float = SafetyLimiterConstants.DEFAULT_CEILING_DB
            self.__m_release_ms: float = SafetyLimiterConstants.DEFAULT_RELEASE_MS
            self.__m_auto_release: bool = auto_release
            self.__m_release: ProgramReleaseEnvelope = ProgramReleaseEnvelope()
            self.__m_last_gain_reduction_db: float = DspConstants.ZERO
            self.__m_last_input_tp_dbtp: float = DspBaseConstants.SILENCE_DBFS
            self.__m_last_output_tp_dbtp: float = DspBaseConstants.SILENCE_DBFS
            self.__m_ceiling_level: SmoothedLevelTarget = SmoothedLevelTarget(
                self.__m_sample_rate,
                self.__m_ceiling_db,
                SafetyLimiterConstants.DEFAULT_SMOOTH_MS,
            )
            capacity = LevelStageConstants.INITIAL_RAMP_CAPACITY
            self.__m_geom: LimiterGeometryCoordinator = LimiterGeometryCoordinator(
                self.__m_sample_rate,
                SafetyLimiterConstants.DEFAULT_LOOKAHEAD_MS,
                SafetyLimiterConstants.DEFAULT_HOLD_MS,
                true_peak,
                capacity,
            )
            self.__m_bank: LimiterScratchBank = LimiterScratchBank(capacity)
            for result in (
                self.m_set_ceiling_db(ceiling_db),
                self.m_set_release_ms(release_ms),
                self.m_set_lookahead_ms(lookahead_ms),
                self.m_set_hold_ms(hold_ms),
            ):
                if result.m_is_err():
                    raise ValueError(result.m_get_message())
            if not self.m_configure(sample_rate):
                raise ValueError(SafetyLimiterConstants.MSG_CONFIGURE_REFUSED)
        except Exception as exc:
            raise RuntimeError("Failed to initialize SafetyLimiter") from exc
        finally:
            pass

    @staticmethod
    def s_ParseCeilingDb(value: object) -> ServiceResult[float]:
        """Validate ceiling_db within the allowed range."""
        try:
            return DspValueValidator.s_ParseFiniteFloat(
                value,
                SafetyLimiterConstants.MIN_CEILING_DB,
                SafetyLimiterConstants.MAX_CEILING_DB,
                SafetyLimiterConstants.MSG_INVALID_CEILING,
            )
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    @staticmethod
    def s_ParseReleaseMs(value: object) -> ServiceResult[float]:
        """Validate release_ms within the allowed range."""
        try:
            return DspValueValidator.s_ParseFiniteFloat(
                value,
                SafetyLimiterConstants.MIN_RELEASE_MS,
                SafetyLimiterConstants.MAX_RELEASE_MS,
                SafetyLimiterConstants.MSG_INVALID_RELEASE,
            )
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    @staticmethod
    def s_ParseLookaheadMs(value: object) -> ServiceResult[float]:
        """Validate lookahead_ms within the allowed range."""
        try:
            return DspValueValidator.s_ParseFiniteFloat(
                value,
                SafetyLimiterConstants.MIN_LOOKAHEAD_MS,
                SafetyLimiterConstants.MAX_LOOKAHEAD_MS,
                SafetyLimiterConstants.MSG_INVALID_LOOKAHEAD,
            )
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    @staticmethod
    def s_ParseHoldMs(value: object) -> ServiceResult[float]:
        """Validate hold_ms within the allowed range."""
        try:
            return DspValueValidator.s_ParseFiniteFloat(
                value,
                SafetyLimiterConstants.MIN_HOLD_MS,
                SafetyLimiterConstants.MAX_HOLD_MS,
                SafetyLimiterConstants.MSG_INVALID_HOLD,
            )
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    def __m_update_release_coeffs(self) -> bool:
        """Recompute PDR release and charge coefficients."""
        try:
            fast_coeff, slow_decay_coeff, slow_charge_coeff = Limiter_Release_Coeffs(
                self.__m_release_ms, self.__m_sample_rate
            )
            return self.__m_release.m_configure(
                fast_coeff=fast_coeff,
                slow_decay_coeff=slow_decay_coeff,
                slow_charge_coeff=slow_charge_coeff,
            )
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
            if not self.__m_ceiling_level.m_set_target(ceiling_db):
                return ServiceResult.s_Err(SafetyLimiterConstants.MSG_APPLY_FAILED)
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
            if not self.__m_update_release_coeffs():
                return ServiceResult.s_Err(SafetyLimiterConstants.MSG_APPLY_FAILED)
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
            if not self.__m_geom.m_stage_lookahead_ms(lookahead_ms):
                return ServiceResult.s_Err(SafetyLimiterConstants.MSG_APPLY_FAILED)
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
            if not self.__m_geom.m_stage_hold_ms(hold_ms):
                return ServiceResult.s_Err(SafetyLimiterConstants.MSG_APPLY_FAILED)
            return ServiceResult.s_Ok(hold_ms)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    def m_set_true_peak(self, flag: object) -> ServiceResult[bool]:
        """Enable or disable 4x True-Peak detection."""
        try:
            parsed = DspValueValidator.s_ParseBool(
                flag, SafetyLimiterConstants.MSG_INVALID_TRUE_PEAK
            )
            enabled = parsed.m_get_data()
            if parsed.m_is_err() or enabled is None:
                return ServiceResult.s_Err(parsed.m_get_message(), code=parsed.m_get_code())
            if not self.__m_geom.m_stage_true_peak(enabled):
                return ServiceResult.s_Err(SafetyLimiterConstants.MSG_APPLY_FAILED)
            return ServiceResult.s_Ok(enabled)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    def m_set_auto_release(self, flag: object) -> ServiceResult[bool]:
        """Enable or disable dual-stage Program-Dependent Release."""
        try:
            parsed = DspValueValidator.s_ParseBool(
                flag, SafetyLimiterConstants.MSG_INVALID_AUTO_RELEASE
            )
            enabled = parsed.m_get_data()
            if parsed.m_is_err() or enabled is None:
                return ServiceResult.s_Err(parsed.m_get_message(), code=parsed.m_get_code())
            self.__m_auto_release = enabled
            return ServiceResult.s_Ok(enabled)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    def m_configure(self, sample_rate: int) -> bool:
        """Reconfigure sample-rate dependent windows, coefficients, and reset."""
        try:
            if not SampleRateRange.s_ContainsWhole(sample_rate):
                return False
            self.__m_sample_rate = sample_rate
            results = (
                self.__m_ceiling_level.m_configure(sample_rate, self.__m_ceiling_db),
                self.__m_update_release_coeffs(),
                self.__m_geom.m_configure(sample_rate),
                self.m_reset(),
            )
            return all(results)
        except Exception:
            return False
        finally:
            pass

    def m_process_inplace(self, audio_buffer: np.ndarray, sample_count: int) -> bool:
        """Run 4-stage zero-overshoot brickwall limiting over audio_buffer[:sample_count]."""
        try:
            if sample_count == 0:
                return True
            if audio_buffer is None or sample_count < 0 or audio_buffer.shape[0] < sample_count:
                return False
            self.__m_bank.m_ensure(sample_count)
            offset = 0
            while offset < sample_count:
                count = self.__m_geom.m_get_block_length(sample_count - offset)
                if count > 0 and not self.__m_process_block(
                    audio_buffer[offset : offset + count], count
                ):
                    return False
                offset += count
                if self.__m_geom.m_is_phase_complete():
                    if self.__m_geom.m_is_faded_out() and not self.__m_release.m_reset():
                        return False
                    # Without a new phase count stays 0 and this loop would never end.
                    if not self.__m_geom.m_advance_phase():
                        return False
            return True
        except Exception as exc:
            raise RuntimeError("SafetyLimiter could not process the block") from exc
        finally:
            pass

    def __m_process_block(self, audio_buffer: np.ndarray, sample_count: int) -> bool:
        """Limit one contiguous block and publish its peaks and gain reduction."""
        try:
            sanitized = self.__m_bank.m_sanitized_buf[:sample_count]
            SampleSanitizer.s_SanitizeInto(audio_buffer[:sample_count], sanitized)
            in_peak = self.__m_measure_peak(
                self.__m_geom.m_in_tp, sanitized, self.__m_bank.m_peak_buf, sample_count
            )
            if not self.__m_compute_gain(sample_count):
                return False
            delayed = self.__m_bank.m_delayed_buf[:sample_count]
            self.__m_geom.m_delay.m_write_and_read(
                sanitized, delayed, self.__m_geom.m_get_latency_samples()
            )
            np.multiply(
                delayed,
                self.__m_bank.m_gain_lin_buf[:sample_count],
                out=audio_buffer[:sample_count],
                casting="unsafe",
            )
            if not self.__m_geom.m_apply_fade_into(audio_buffer, sample_count):
                return False
            out_peak = self.__m_measure_peak(
                self.__m_geom.m_out_tp, audio_buffer, self.__m_bank.m_out_peak_buf, sample_count
            )
            self.__m_last_gain_reduction_db = float(
                np.min(self.__m_bank.m_gain_db_buf[:sample_count])
            )
            self.__m_last_input_tp_dbtp = DspUnitConverter.s_LinearToDb(
                in_peak, floor_db=DspBaseConstants.SILENCE_DBFS
            )
            self.__m_last_output_tp_dbtp = DspUnitConverter.s_LinearToDb(
                out_peak, floor_db=DspBaseConstants.SILENCE_DBFS
            )
            return True
        except Exception as exc:
            raise RuntimeError("A limiting step failed") from exc
        finally:
            pass

    def __m_measure_peak(
        self,
        detector: TruePeakOversampler,
        samples: np.ndarray,
        out_peaks: np.ndarray,
        sample_count: int,
    ) -> float:
        """Write the level of each sample into out_peaks and return the highest one."""
        try:
            if self.__m_geom.m_active_true_peak:
                return detector.m_detect_peaks_into(samples, out_peaks, sample_count)
            np.abs(samples[:sample_count], out=out_peaks[:sample_count])
            return float(np.max(out_peaks[:sample_count]))
        except Exception as exc:
            raise RuntimeError("The peak of the block could not be measured") from exc
        finally:
            pass

    def __m_compute_gain(self, sample_count: int) -> bool:
        """Turn the measured input peaks into the smoothed gain of each sample."""
        try:
            bank = self.__m_bank
            ceiling_db = bank.m_ceil_db_buf[:sample_count]
            required_db = bank.m_req_db_buf[:sample_count]
            peak_db = bank.m_peak_db_buf[:sample_count]
            DspUnitConverter.s_AmpToDbInto(
                bank.m_peak_buf[:sample_count],
                peak_db,
                DspPrimitiveConstants.EPSILON,
                DspBaseConstants.SILENCE_DBFS,
                SafetyLimiterConstants.PEAK_CEIL_DB,
            )
            self.__m_ceiling_level.m_fill_ramp(ceiling_db, sample_count)
            np.subtract(ceiling_db, peak_db, out=required_db)
            np.minimum(required_db, DspConstants.ZERO, out=required_db)
            self.__m_geom.m_min_win.m_process_block_into(
                bank.m_req_db_buf, bank.m_min_db_buf, sample_count
            )
            if not self.__m_release.m_process_into(
                bank.m_min_db_buf, bank.m_rel_db_buf, sample_count, self.__m_auto_release
            ):
                return False
            self.__m_geom.m_box_smooth.m_process_block_into(
                bank.m_rel_db_buf, bank.m_gain_db_buf, sample_count
            )
            DspUnitConverter.s_DbToLinearInto(
                bank.m_gain_db_buf[:sample_count], bank.m_gain_lin_buf[:sample_count]
            )
            return True
        except Exception as exc:
            raise RuntimeError("The gain of the block could not be computed") from exc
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

    def m_get_true_peak(self) -> bool:
        """Return whether 4x True-Peak detection is enabled."""
        try:
            return self.__m_geom.m_true_peak
        except Exception:
            return True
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
            self.__m_last_gain_reduction_db = DspConstants.ZERO
            self.__m_last_input_tp_dbtp = DspBaseConstants.SILENCE_DBFS
            self.__m_last_output_tp_dbtp = DspBaseConstants.SILENCE_DBFS
            results = (
                self.__m_ceiling_level.m_reset(self.__m_ceiling_db),
                self.__m_release.m_reset(),
                self.__m_geom.m_reset(),
            )
            return all(results)
        except Exception:
            return False
        finally:
            pass
