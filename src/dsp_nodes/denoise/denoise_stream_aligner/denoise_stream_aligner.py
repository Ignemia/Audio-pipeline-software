"""Keeps the microphone and the cleaned voice in step: delay line, lag and worker traffic."""

import numpy as np

from src.dsp_core import DspLog
from src.dsp_math import CircularDelayLine, DryWetMixer, SampleSanitizer
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.denoise_inference_worker import DenoiseInferenceWorker
from src.dsp_nodes.denoise.denoise_param_keys import DenoiseParamKeys
from src.dsp_nodes.denoise.denoise_parameter_config import DenoiseParameterConfig
from src.dsp_nodes.denoise.denoise_stream_aligner.utils import (
    Denoise_Dry_Gain,
    Denoise_Reduction_Db,
)


class DenoiseStreamAligner:
    """Owns the block buffers and the mixer. Every array is sized before audio starts."""

    def __init__(self, worker: DenoiseInferenceWorker, sample_rate: int) -> None:
        """Nothing is sized for an engine until m_size."""
        try:
            self.__m_worker: DenoiseInferenceWorker = worker
            self.__m_mixer: DryWetMixer = DryWetMixer(
                sample_rate, DenoiseConstants.MAX_BLOCK_SAMPLES
            )
            self.__m_delay_line: CircularDelayLine = CircularDelayLine(1)
            self.__m_scratch: np.ndarray = np.zeros(
                (4, DenoiseConstants.MAX_BLOCK_SAMPLES), np.float32
            )
            self.__m_block: int = 0
            self.__m_lag: int = 0
            self.__m_delay: int = 0
            self.__m_new_geometry: bool = True
            self.__m_reduction_db: float = 0.0
            self.__m_has_played_input: bool = False
        except Exception as exc:
            raise RuntimeError("Failed to initialize DenoiseStreamAligner") from exc
        finally:
            pass

    def m_size(self, host_rate: int) -> bool:
        """An engine is loaded: size the delay line for the longest delay it can need.

        False, with a log line, when the resamplers or the delay line refuse.
        """
        try:
            rated = self.__m_worker.m_set_host_rate(host_rate)
            if rated.m_is_err():
                DspLog.s_Warning(rated.m_get_message(), DenoiseConstants.LOG_COMPONENT)
                return False
            lag = self.__m_worker.m_get_lag(
                DenoiseConstants.MAX_BLOCK_SAMPLES, DenoiseConstants.MAX_STABILITY_MS
            )
            if not self.__m_delay_line.m_configure(
                self.__m_worker.m_get_core_delay() + lag, DenoiseConstants.MAX_BLOCK_SAMPLES
            ):
                DspLog.s_Warning(
                    DenoiseConstants.MSG_NO_DELAY_LINE, DenoiseConstants.LOG_COMPONENT
                )
                return False
            self.__m_block = 0
            self.__m_new_geometry = True
            return True
        except Exception as exc:
            raise RuntimeError(f"Denoise delay line failed: {exc}") from exc
        finally:
            pass

    def m_forget_geometry(self) -> bool:
        """Fresh stream: the next block sets the delay again."""
        try:
            self.__m_block = 0
            self.__m_new_geometry = True
            self.__m_reduction_db = 0.0
            return True
        except Exception:
            return False
        finally:
            pass

    def m_request_geometry(self) -> bool:
        """The stability buffer changed: the next block sets the delay again."""
        try:
            self.__m_new_geometry = True
            return True
        except Exception:
            return False
        finally:
            pass

    def m_is_unstarted(self) -> bool:
        """Return True while no block has been played with the engine."""
        try:
            return self.__m_block == 0
        except Exception:
            return False
        finally:
            pass

    def m_needs_geometry(self, sample_count: int) -> bool:
        """Return True before a block of this size can be processed."""
        try:
            return self.__m_new_geometry or sample_count > self.__m_block
        except Exception:
            return True
        finally:
            pass

    def m_set_geometry(self, sample_count: int, stability_ms: float) -> bool:
        """First block, a larger block or a new stability buffer: the delay changes."""
        try:
            if self.__m_block > 0:
                self.__m_worker.m_restart_stream(clear_model=False, is_mid_voice=True)
                self.__m_mixer.m_request_declick()
            self.__m_block = max(self.__m_block, sample_count)
            self.__m_lag = self.__m_worker.m_get_lag(self.__m_block, stability_ms)
            self.__m_delay = self.__m_worker.m_get_core_delay() + self.__m_lag
            self.__m_new_geometry = False
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_latency_samples(self, stability_ms: float) -> int:
        """Return engine delay + hop + block + stability, also before the next block."""
        try:
            if self.__m_new_geometry:
                lag = self.__m_worker.m_get_lag(self.__m_block, stability_ms)
                return self.__m_worker.m_get_core_delay() + lag
            return self.__m_delay
        except Exception:
            return 0
        finally:
            pass

    def m_get_waiting_samples(self) -> int:
        """Return the hop and the block that are waited for, without the stability buffer."""
        try:
            return self.__m_worker.m_get_lag(self.__m_block, 0.0)
        except Exception:
            return 0
        finally:
            pass

    def m_get_delay_samples(self) -> int:
        """Return the delay of the blocks that are playing now."""
        try:
            return self.__m_delay
        except Exception:
            return 0
        finally:
            pass

    def m_get_reduction_db(self) -> float:
        """Return how much quieter the output is than the microphone."""
        try:
            return self.__m_reduction_db
        except Exception:
            return 0.0
        finally:
            pass

    def m_set_sample_rate(self, sample_rate: int, parameters: dict[str, object]) -> bool:
        """A new device rate: rebuild the fades and take the mix settings over at once."""
        try:
            self.__m_mixer.m_configure(sample_rate)
            return self.__m_hand_over_mix(parameters, True)
        except Exception:
            return False
        finally:
            pass

    def m_apply_mix(self, parameters: dict[str, object]) -> bool:
        """Take the mix settings over: faded once audio has played, at once before."""
        try:
            return self.__m_hand_over_mix(parameters, self.m_is_unstarted())
        except Exception:
            return False
        finally:
            pass

    def __m_hand_over_mix(self, parameters: dict[str, object], immediate: bool) -> bool:
        """Hand the mix settings to the mixer."""
        try:
            limit = DenoiseParameterConfig.s_Number(parameters, DenoiseParamKeys.LIMIT)
            mixer = self.__m_mixer
            take_gain = mixer.m_snap_dry_gain if immediate else mixer.m_set_dry_gain
            take_gain(Denoise_Dry_Gain(limit))
            return self.__m_mixer.m_set_mute(DenoiseParameterConfig.s_IsMuteWanted(parameters))
        except Exception:
            return False
        finally:
            pass

    def m_play_without_engine(
        self, audio_buffer: np.ndarray, sample_count: int, silent: bool
    ) -> np.ndarray:
        """Pass the microphone, or silence; the mixer joins the next block to what played here."""
        try:
            self.__m_has_played_input = not silent
            if silent:
                silence = self.m_get_silence(sample_count)
                self.__m_mixer.m_hold(0.0)
                return silence
            self.__m_mixer.m_hold(float(audio_buffer[-1]))
            return audio_buffer
        except Exception:
            return audio_buffer
        finally:
            pass

    def m_take_over_from_input(self) -> bool:
        """True once, before an engine's first block, when the microphone played until now."""
        try:
            was_input = self.__m_has_played_input
            self.__m_has_played_input = False
            return was_input
        except Exception:
            return False
        finally:
            pass

    def m_get_silence(self, sample_count: int) -> np.ndarray:
        """Return a block of silence."""
        try:
            _, _, _, out = self.__m_scratch[:, :sample_count]  # as named in m_process
            out.fill(0.0)
            return out
        except Exception as exc:
            raise RuntimeError(f"Denoise buffer failed: {exc}") from exc
        finally:
            pass

    def m_restart_stream(self, clear_model: bool = True) -> bool:
        """Forget all queued and delayed audio."""
        try:
            self.__m_worker.m_restart_stream(clear_model)
            self.__m_delay_line.m_reset()
            self.__m_mixer.m_reset()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_process(
        self, audio_buffer: np.ndarray, sample_count: int, run_async: bool
    ) -> np.ndarray:
        """Queue the block, take what is clean, mix it with the equally delayed microphone."""
        try:
            source, dry, wet, out = self.__m_scratch[:, :sample_count]
            SampleSanitizer.s_SanitizeInto(audio_buffer, source)
            self.__m_delay_line.m_write_and_read(source, dry, self.__m_delay)
            if run_async:
                self.__m_worker.m_push(source, sample_count)
            else:
                self.__m_worker.m_step_sync(source, sample_count)
            valid = self.__m_worker.m_pull(wet, sample_count, self.__m_lag)
            self.__m_mixer.m_mix_into(dry, wet, valid, out, sample_count)
            self.__m_reduction_db = Denoise_Reduction_Db(dry, out, self.__m_reduction_db)
            return out
        except Exception as exc:
            raise RuntimeError(f"Denoise block failed: {exc}") from exc
        finally:
            pass
