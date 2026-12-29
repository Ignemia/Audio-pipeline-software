"""Signal path of the compressor: side chain, gain, lookahead and makeup of one block."""

import numpy as np

from src.dsp_math import (
    CircularDelayLine,
    DspConstants,
    DspUnitConverter,
    KWeightingLoudnessMeter,
    LevelMeter,
    ParameterSmoother,
    ParametricCrossfader,
    SampleSanitizer,
    SoftKneeCurve,
)
from src.dsp_nodes.compressor.compressor_ballistics_smoother import CompressorBallisticsSmoother
from src.dsp_nodes.compressor.compressor_block_reading import CompressorBlockReading
from src.dsp_nodes.compressor.compressor_constants import CompressorConstants
from src.dsp_nodes.compressor.compressor_level_detector import CompressorLevelDetector
from src.dsp_nodes.compressor.compressor_parameter_config import CompressorParameterConfig
from src.dsp_nodes.compressor.compressor_scratch_bank import CompressorScratchBank
from src.dsp_nodes.compressor.compressor_sidechain_filter import CompressorSidechainFilter
from src.dsp_nodes.compressor.effective_compressor_profile import EffectiveCompressorProfile
from src.dsp_nodes.compressor.soft_knee_gain_computer import SoftKneeGainComputer


class CompressorEngine:
    """Owns the filters, detectors, delay and work arrays of one CompressorNode.

    The node checks and stores the settings; the engine reads them and holds the sound.
    """

    def __init__(self, sample_rate: int, config: CompressorParameterConfig) -> None:
        """Build every part for sample_rate from the settings in config."""
        try:
            self.__m_config: CompressorParameterConfig = config
            self.__m_has_processed: bool = False
            self.__m_sc_filter: CompressorSidechainFilter = CompressorSidechainFilter(
                sample_rate=sample_rate, hpf_hz=config.m_sidechain_hpf_hz
            )
            self.__m_detector: CompressorLevelDetector = CompressorLevelDetector(
                sample_rate=sample_rate,
                mode=config.m_detect_mode,
                rms_window_ms=config.m_rms_window_ms,
            )
            self.__m_ballistics: CompressorBallisticsSmoother = CompressorBallisticsSmoother(
                sample_rate=sample_rate,
                attack_ms=config.m_attack_ms,
                release_ms=config.m_release_ms,
                auto_release=config.m_auto_release,
            )
            self.__m_delay: CircularDelayLine = CircularDelayLine(
                max_delay_samples=CompressorConstants.MAX_DELAY_SAMPLES
            )
            self.__m_makeup: ParameterSmoother = ParameterSmoother(
                initial_value=config.m_makeup_db,
                sample_rate=sample_rate,
                smooth_ms=CompressorConstants.MAKEUP_SMOOTH_MS,
            )
            self.__m_lufs: KWeightingLoudnessMeter = KWeightingLoudnessMeter(sample_rate)
            capacity = CompressorConstants.INITIAL_SCRATCH_CAPACITY
            self.__m_bank: CompressorScratchBank = CompressorScratchBank(capacity)
            self.__m_delay_fade: ParametricCrossfader = ParametricCrossfader(
                sample_rate, CompressorConstants.LOOKAHEAD_FADE_MS, capacity
            )
            self.__m_read_delay: int | None = None  # None: nothing was heard with a delay yet
            self.__m_old_delay: int = 0
        except Exception as exc:
            raise RuntimeError(f"Failed initializing CompressorEngine: {exc}") from exc
        finally:
            pass

    def m_refresh(
        self, sample_rate: int, profile: EffectiveCompressorProfile, snap_makeup: bool = False
    ) -> bool:
        """Take over changed settings; False if a part refused them."""
        try:
            results = [
                self.__m_sc_filter.m_configure(sample_rate, self.__m_config.m_sidechain_hpf_hz),
                self.__m_detector.m_configure(
                    sample_rate, self.__m_config.m_detect_mode, self.__m_config.m_rms_window_ms
                ),
                self.__m_ballistics.m_configure(
                    sample_rate=sample_rate,
                    attack_ms=profile.m_attack_ms,
                    release_ms=profile.m_release_ms,
                    auto_release=self.__m_config.m_auto_release,
                ),
            ]
            if snap_makeup or not self.__m_has_processed:
                results.append(self.__m_makeup.m_snap_to(profile.m_makeup_db))
            else:
                results.append(self.__m_makeup.m_set_target(profile.m_makeup_db))
            return all(results)
        except Exception:
            return False
        finally:
            pass

    def m_configure(self, sample_rate: int, profile: EffectiveCompressorProfile) -> bool:
        """Take over a new sample rate and the settings; False if a part refused them."""
        try:
            results = [
                self.__m_makeup.m_configure(sample_rate, CompressorConstants.MAKEUP_SMOOTH_MS),
                self.__m_lufs.m_configure(sample_rate),
                self.__m_delay_fade.m_configure(
                    sample_rate, CompressorConstants.LOOKAHEAD_FADE_MS
                ),
                self.m_refresh(sample_rate, profile, snap_makeup=True),
            ]
            return all(results)
        except Exception:
            return False
        finally:
            pass

    def m_reset(self, profile: EffectiveCompressorProfile) -> bool:
        """Clear every memory and jump to the makeup gain of profile; False if a part refused."""
        try:
            self.__m_has_processed = False
            results = [
                self.m_reset_history(),
                self.__m_lufs.m_reset(),
                self.__m_makeup.m_snap_to(profile.m_makeup_db),
            ]
            return all(results)
        except Exception:
            return False
        finally:
            pass

    def m_reset_history(self) -> bool:
        """Reset side-chain filter, detector, ballistics and lookahead; False if one refused."""
        try:
            results = [
                self.__m_sc_filter.m_reset(),
                self.__m_detector.m_reset(),
                self.__m_ballistics.m_reset(),
                self.__m_clear_lookahead(),
            ]
            return all(results)
        except Exception:
            return False
        finally:
            pass

    def __m_clear_lookahead(self) -> bool:
        """Empty the delay line; the next block takes over the set lookahead without a blend."""
        try:
            self.__m_read_delay = None
            return self.__m_delay.m_reset() and self.__m_delay_fade.m_reset()
        except Exception:
            return False
        finally:
            pass

    def m_get_momentary_lufs(self) -> float:
        """Return the momentary loudness of the output."""
        try:
            return self.__m_lufs.m_get_momentary_lufs()
        except Exception as exc:
            raise RuntimeError(f"Compressor loudness reading failed: {exc}") from exc
        finally:
            pass

    def m_process(
        self, audio_buffer: np.ndarray, profile: EffectiveCompressorProfile, lookahead: int
    ) -> np.ndarray:
        """Compress one block; lookahead is in samples. Return a view of the output array."""
        try:
            block_length = int(audio_buffer.shape[0])
            bank = self.__m_bank
            if block_length <= 0:
                return audio_buffer
            if not bank.m_ensure(block_length):
                raise RuntimeError("scratch buffers cannot be grown")
            sanitized = bank.m_sanitized_buf[:block_length]
            SampleSanitizer.s_SanitizeInto(audio_buffer, sanitized)
            self.__m_delay_sound(sanitized, block_length, lookahead)
            self.__m_sc_filter.m_process_into(sanitized, bank.m_sc_buf, block_length)
            self.__m_compute_gain_changes(profile, block_length)
            self.__m_apply_gain(block_length)
            self.__m_lufs.m_process_block(bank.m_out_buf, block_length)
            self.__m_has_processed = True
            return bank.m_out_buf[:block_length]
        except Exception as exc:
            raise RuntimeError(f"Compressor block failed: {exc}") from exc
        finally:
            pass

    def m_get_reading(self, block_length: int) -> CompressorBlockReading:
        """Return the meters of the block that m_process has just worked on."""
        try:
            bank = self.__m_bank
            return CompressorBlockReading(
                m_input_dbfs=LevelMeter.s_BlockRmsDbfs(bank.m_sanitized_buf[:block_length]),
                m_output_dbfs=LevelMeter.s_BlockRmsDbfs(bank.m_out_buf[:block_length]),
                m_max_gain_reduction_db=float(np.max(bank.m_gr_smooth_buf[:block_length])),
                m_max_upward_db=float(np.max(bank.m_up_smooth_buf[:block_length])),
                m_makeup_db=float(bank.m_mk_buf[block_length - 1]),
                m_total_gain_db=float(bank.m_total_gain_db_buf[block_length - 1]),
                m_momentary_lufs=self.__m_lufs.m_get_momentary_lufs(),
            )
        except Exception as exc:
            raise RuntimeError(f"Compressor reading failed: {exc}") from exc
        finally:
            pass

    def __m_delay_sound(self, sound: np.ndarray, block_length: int, lookahead: int) -> bool:
        """Delay sound by the lookahead; a change blends from the old delay to the new one."""
        try:
            if self.__m_read_delay is None:
                self.__m_read_delay = lookahead
            elif lookahead != self.__m_read_delay and not self.__m_delay_fade.m_is_active():
                self.__m_old_delay, self.__m_read_delay = self.__m_read_delay, lookahead
                self.__m_delay_fade.m_start()
            delayed = self.__m_bank.m_delayed_buf[:block_length]
            self.__m_delay.m_write_and_read(sound, delayed, self.__m_read_delay)
            if self.__m_delay_fade.m_is_active():
                old = self.__m_bank.m_old_delay_buf[:block_length]
                self.__m_delay.m_read_latest(old, self.__m_old_delay)
                self.__m_delay_fade.m_blend_into(old, delayed, delayed, block_length)
            return True
        except Exception as exc:
            raise RuntimeError(f"Compressor lookahead failed: {exc}") from exc
        finally:
            pass

    def __m_compute_gain_changes(
        self, profile: EffectiveCompressorProfile, block_length: int
    ) -> bool:
        """Turn the side chain into smoothed reduction and lift in dB."""
        try:
            bank = self.__m_bank
            if self.__m_detector.m_detect_downward_db_into(
                bank.m_sc_buf, bank.m_down_db_buf, block_length
            ) != block_length:
                raise RuntimeError("level detector failed")
            SoftKneeCurve.s_ReductionInto(
                bank.m_down_db_buf, bank.m_gr_target_buf, block_length,
                profile.m_thresh_db, profile.m_ratio, profile.m_knee_db,
                bank.m_gc_tmp_buf, bank.m_gc_mask,
            )
            if self.__m_detector.m_detect_upward_rms_db_into(
                bank.m_sc_buf, bank.m_up_db_buf, block_length
            ) != block_length:
                raise RuntimeError("level detector failed")
            if profile.m_upward_max_db > DspConstants.ZERO:
                SoftKneeGainComputer.s_ComputeUpwardBoostInto(
                    bank.m_up_db_buf, bank.m_up_target_buf, block_length,
                    profile.m_upward_max_db, profile.m_upward_ratio,
                    CompressorConstants.UPWARD_THRESH_DB, CompressorConstants.UPWARD_FLOOR_DB,
                    CompressorConstants.UPWARD_CUTOFF_DB,
                    scratch=bank.m_gc_tmp_buf, mask=bank.m_gc_mask,
                )
            else:
                bank.m_up_target_buf[:block_length].fill(DspConstants.ZERO)
            self.__m_ballistics.m_smooth_into(
                bank.m_gr_target_buf, bank.m_up_target_buf,
                bank.m_gr_smooth_buf, bank.m_up_smooth_buf, block_length,
            )
            return True
        except Exception as exc:
            raise RuntimeError(f"Compressor gain computation failed: {exc}") from exc
        finally:
            pass

    def __m_apply_gain(self, block_length: int) -> bool:
        """Multiply the delayed sound by lift + makeup - reduction."""
        try:
            bank = self.__m_bank
            if not self.__m_makeup.m_fill_ramp(bank.m_mk_buf[:block_length], block_length):
                raise RuntimeError("makeup ramp failed")
            total_gain_db = bank.m_total_gain_db_buf[:block_length]
            np.negative(bank.m_gr_smooth_buf[:block_length], out=total_gain_db)
            np.add(total_gain_db, bank.m_up_smooth_buf[:block_length], out=total_gain_db)
            np.add(total_gain_db, bank.m_mk_buf[:block_length], out=total_gain_db)
            gain_linear = bank.m_gain_lin_buf[:block_length]
            if not DspUnitConverter.s_DbToLinearInto(total_gain_db, gain_linear):
                raise RuntimeError("gain conversion failed")
            np.multiply(
                bank.m_delayed_buf[:block_length], gain_linear, out=bank.m_out_buf[:block_length]
            )
            return True
        except Exception as exc:
            raise RuntimeError(f"Compressor gain was not applied: {exc}") from exc
        finally:
            pass
