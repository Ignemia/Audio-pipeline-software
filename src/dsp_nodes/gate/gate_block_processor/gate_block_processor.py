"""Signal path of the noise gate: side chain, level, room floor, gain and lookahead."""

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math import (
    DspConstants,
    DspUnitConverter,
    FadingDelayLine,
    LevelDetectMode,
    SampleSanitizer,
)
from src.dsp_nodes.gate.ambient_noise_floor_tracker import AmbientNoiseFloorTracker
from src.dsp_nodes.gate.enums import GateState
from src.dsp_nodes.gate.gate_block_reading import GateBlockReading
from src.dsp_nodes.gate.gate_constants import GateConstants
from src.dsp_nodes.gate.gate_level_detector import GateLevelDetector
from src.dsp_nodes.gate.gate_scratch_bank import GateScratchBank
from src.dsp_nodes.gate.gate_settings import GateSettings
from src.dsp_nodes.gate.gate_sidechain_filter import GateSidechainFilter
from src.dsp_nodes.gate.noise_gate_state_machine import NoiseGateStateMachine


class GateBlockProcessor:
    """Owns the filter, detector, trackers, delay and work arrays of one NoiseGateNode.

    A block takes two calls: m_measure, then m_gate. In between the node can change the
    thresholds, as a finished calibration does.
    """

    def __init__(self, sample_rate: int, settings: GateSettings) -> None:
        """Build every part for sample_rate from settings."""
        try:
            self.__m_sample_rate: int = sample_rate
            self.__m_sidechain: GateSidechainFilter = GateSidechainFilter(
                sample_rate=sample_rate,
                enabled=settings.m_sidechain_enabled,
                hpf_hz=settings.m_sidechain_hpf_hz,
                lpf_hz=settings.m_sidechain_lpf_hz,
            )
            self.__m_floor: AmbientNoiseFloorTracker = AmbientNoiseFloorTracker(sample_rate)
            self.__m_detector: GateLevelDetector = GateLevelDetector(
                sample_rate=sample_rate,
                mode=LevelDetectMode.RMS,
                rms_window_ms=settings.m_rms_window_ms,
            )
            self.__m_floor_detector: GateLevelDetector = GateLevelDetector(
                sample_rate=sample_rate, mode=LevelDetectMode.RMS
            )
            self.__m_detect_mode: LevelDetectMode = LevelDetectMode.RMS
            self.__m_state_machine: NoiseGateStateMachine = NoiseGateStateMachine(
                sample_rate=sample_rate,
                attack_ms=settings.m_attack_ms,
                hold_ms=settings.m_get_effective_hold_ms(),
                release_ms=settings.m_release_ms,
                floor_db=settings.m_floor_db,
            )
            self.__m_bank: GateScratchBank = GateScratchBank(
                GateConstants.INITIAL_SCRATCH_CAPACITY
            )
            self.__m_delay: FadingDelayLine = FadingDelayLine(
                sample_rate,
                GateBlockProcessor.c_LongestDelay(sample_rate),
                GateConstants.LOOKAHEAD_FADE_MS,
                GateConstants.INITIAL_SCRATCH_CAPACITY,
            )
            self.__m_delay_samples: int = 0
            self.__m_block_length: int = 0
            self.__m_peak_dbfs: float = DspBaseConstants.SILENCE_DBFS
            self.__m_floor_dbfs: float = GateConstants.FLOOR_INIT_DBFS
        except Exception as exc:
            raise RuntimeError(f"Failed initializing GateBlockProcessor: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_LongestDelay(sample_rate: int) -> int:
        """Return MAX_LOOKAHEAD_MS in samples, at least one."""
        try:
            longest_ms = GateConstants.MAX_LOOKAHEAD_MS
            return max(1, DspUnitConverter.s_MsToSamples(longest_ms, sample_rate))
        except Exception as exc:
            raise RuntimeError(f"Longest gate lookahead is unknown: {exc}") from exc
        finally:
            pass

    def m_configure(
        self, sample_rate: int, settings: GateSettings, detect_mode: LevelDetectMode
    ) -> bool:
        """Take over the sample rate and settings; False if a part refused them."""
        try:
            self.__m_detect_mode = detect_mode
            configured = (
                self.__m_configure_lookahead(sample_rate, settings),
                self.__m_sidechain.m_configure(
                    sample_rate=sample_rate,
                    enabled=settings.m_sidechain_enabled,
                    hpf_hz=settings.m_sidechain_hpf_hz,
                    lpf_hz=settings.m_sidechain_lpf_hz,
                ),
                self.__m_floor.m_configure(sample_rate=sample_rate),
                self.__m_detector.m_configure(
                    sample_rate=sample_rate,
                    mode=detect_mode,
                    rms_window_ms=settings.m_rms_window_ms,
                ),
                self.__m_floor_detector.m_configure(
                    sample_rate=sample_rate, mode=LevelDetectMode.RMS
                ),
                self.__m_state_machine.m_configure_ballistics(
                    sample_rate=sample_rate,
                    attack_ms=settings.m_attack_ms,
                    hold_ms=settings.m_get_effective_hold_ms(),
                    release_ms=settings.m_release_ms,
                    floor_db=settings.m_floor_db,
                ),
            )
            return all(configured)
        except Exception:
            return False
        finally:
            pass

    def __m_configure_lookahead(self, sample_rate: int, settings: GateSettings) -> bool:
        """Size the delay line for sample_rate; the next block blends to a changed delay."""
        try:
            is_resized = True
            if sample_rate != self.__m_sample_rate:
                self.__m_sample_rate = sample_rate
                is_resized = self.__m_delay.m_configure(
                    sample_rate,
                    GateBlockProcessor.c_LongestDelay(sample_rate),
                    GateConstants.LOOKAHEAD_FADE_MS,
                )
            self.__m_delay_samples = settings.m_get_lookahead_samples(sample_rate)
            return is_resized
        except Exception:
            return False
        finally:
            pass

    def m_get_latency_samples(self) -> int:
        """Return the lookahead delay of the sound in samples."""
        try:
            return self.__m_delay_samples
        except Exception:
            return 0
        finally:
            pass

    def m_get_state(self) -> GateState:
        """Return the phase the gate is in."""
        try:
            return self.__m_state_machine.m_get_state()
        except Exception:
            return GateState.CLOSED
        finally:
            pass

    def m_is_open(self) -> bool:
        """Return True while the gate lets sound through."""
        try:
            return self.__m_state_machine.m_is_open()
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear every memory and close the gate; False if a part refused."""
        try:
            self.__m_peak_dbfs = DspBaseConstants.SILENCE_DBFS
            self.__m_floor_dbfs = GateConstants.FLOOR_INIT_DBFS
            results = (
                self.__m_sidechain.m_reset(),
                self.__m_floor.m_reset(),
                self.__m_detector.m_reset(),
                self.__m_floor_detector.m_reset(),
                self.__m_state_machine.m_reset(),
                self.m_clear_lookahead(),
            )
            return all(results)
        except Exception:
            return False
        finally:
            pass

    def m_clear_lookahead(self) -> bool:
        """Forget the delayed sound only; the gate stays as open as it is."""
        try:
            return self.__m_delay.m_reset()
        except Exception:
            return False
        finally:
            pass

    def m_measure(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Take in one block and return a view of its side-chain level per sample in dBFS."""
        try:
            count = int(audio_buffer.shape[0])
            bank = self.__m_bank
            if not bank.m_ensure(count):
                raise RuntimeError("scratch buffers cannot be grown")
            self.__m_block_length = count
            SampleSanitizer.s_SanitizeInto(audio_buffer, bank.m_sanitized_buf)
            self.__m_sidechain.m_process_into(bank.m_sanitized_buf, bank.m_sc_buf, count)
            self.__m_peak_dbfs = self.__m_detector.m_detect_dbfs_into(
                bank.m_sc_buf, bank.m_env_db_buf, count
            )
            self.__m_floor_dbfs = self.__m_floor.m_update_block(
                self.__m_measure_floor_levels(count), count
            )
            return bank.m_env_db_buf[:count]
        except Exception as exc:
            raise RuntimeError(f"Gate level measurement failed: {exc}") from exc
        finally:
            pass

    def __m_measure_floor_levels(self, count: int) -> np.ndarray:
        """Return the short-term RMS level of the block for the room floor.

        The levels of single samples, as the peak detector gives them, never look steady.
        """
        try:
            bank = self.__m_bank
            if self.__m_detect_mode == LevelDetectMode.RMS:
                # Fed here too, so that a switch to Peak does not start from an old level.
                self.__m_floor_detector.m_follow_only(bank.m_sc_buf, count)
                return bank.m_env_db_buf
            self.__m_floor_detector.m_detect_dbfs_into(bank.m_sc_buf, bank.m_floor_db_buf, count)
            return bank.m_floor_db_buf
        except Exception as exc:
            raise RuntimeError(f"Gate floor level failed: {exc}") from exc
        finally:
            pass

    def __m_get_crest_db(self) -> float:
        """Return how far the detector reads steady noise above its RMS level."""
        try:
            is_peak = self.__m_detect_mode == LevelDetectMode.PEAK
            return GateConstants.FLOOR_PEAK_CREST_DB if is_peak else DspConstants.ZERO
        except Exception as exc:
            raise RuntimeError(f"Gate crest margin is missing: {exc}") from exc
        finally:
            pass

    def m_gate(self, settings: GateSettings) -> tuple[np.ndarray, GateBlockReading]:
        """Gate the measured block; return a view of the output array and the meters.

        Without lookahead the gain meets the sound at once, with it the delayed sound.
        """
        try:
            count = self.__m_block_length
            bank = self.__m_bank
            open_db, close_db = self.__m_floor.m_compute_effective_thresholds(
                settings.m_thresh_db,
                settings.m_get_effective_close_thresh_db(),
                settings.m_auto_floor_margin,
                self.__m_get_crest_db(),
            )
            state = self.__m_state_machine.m_compute_gain_envelope(
                bank.m_env_db_buf, open_db, close_db, bank.m_gain_buf, count
            )
            sound = bank.m_delayed_buf[:count]
            self.__m_delay.m_process_into(
                bank.m_sanitized_buf[:count], sound, self.__m_delay_samples
            )
            output = bank.m_out_buf[:count]
            np.multiply(sound, bank.m_gain_buf[:count], out=output)
            reading = GateBlockReading(
                m_open_thresh_db=open_db,
                m_close_thresh_db=close_db,
                m_gain_linear=self.__m_state_machine.m_get_current_gain(),
                m_state=state,
                m_is_open=self.__m_state_machine.m_is_open(),
                m_peak_dbfs=self.__m_peak_dbfs,
                m_hold_remaining_samples=self.__m_state_machine.m_get_hold_remaining_samples(),
                m_ambient_floor_dbfs=self.__m_floor_dbfs,
            )
            return output, reading
        except Exception as exc:
            raise RuntimeError(f"Gate block DSP failed: {exc}") from exc
        finally:
            pass

    def m_get_idle_reading(self, settings: GateSettings) -> GateBlockReading:
        """Return what the gate shows before its first block: closed and silent."""
        try:
            return GateBlockReading(
                m_open_thresh_db=settings.m_thresh_db,
                m_close_thresh_db=settings.m_get_effective_close_thresh_db(),
                m_gain_linear=self.__m_state_machine.m_get_current_gain(),
            )
        except Exception as exc:
            raise RuntimeError(f"Gate idle reading failed: {exc}") from exc
        finally:
            pass
