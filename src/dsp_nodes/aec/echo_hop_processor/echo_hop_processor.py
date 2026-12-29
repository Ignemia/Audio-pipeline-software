"""Signal path of the echo canceller: hop queue, delay, adaptive filter and post filter."""

import numpy as np

from src.dsp_core import BypassAction
from src.dsp_math import (
    AudioHopFramer,
    BypassCrossfader,
    DspConstants,
    FadeCurve,
    LevelMeter,
    ParametricCrossfader,
)
from src.dsp_nodes.aec.aec_constants import AecConstants
from src.dsp_nodes.aec.aec_settings import AecSettings
from src.dsp_nodes.aec.bulk_delay_estimator import BulkDelayEstimator
from src.dsp_nodes.aec.double_talk_detector import DoubleTalkDetector
from src.dsp_nodes.aec.echo_hop_reading import EchoHopReading
from src.dsp_nodes.aec.enums import AecDelayMode
from src.dsp_nodes.aec.pbfdaf_echo_canceller import PbfdafEchoCanceller
from src.dsp_nodes.aec.spectral_post_filter_service import SpectralPostFilterService


class EchoHopProcessor:
    """Owns the four engines and the queue that cuts blocks of any length into hops.

    The node checks and stores the settings and decides which features run; the processor
    holds the sound.
    """

    def __init__(self, sample_rate: int, settings: AecSettings) -> None:
        """Build the engines for sample_rate and hand them the settings."""
        try:
            self.__m_sample_rate: int = sample_rate
            self.__m_settings: AecSettings = settings
            self.__m_delay_est: BulkDelayEstimator = BulkDelayEstimator(sample_rate=sample_rate)
            self.__m_dtd: DoubleTalkDetector = DoubleTalkDetector(settings.m_dtd_sensitivity)
            self.__m_pbfdaf: PbfdafEchoCanceller = PbfdafEchoCanceller(
                sample_rate=sample_rate, tail_ms=settings.m_tail_ms
            )
            self.__m_post: SpectralPostFilterService = SpectralPostFilterService(sample_rate)
            hop = AecConstants.PBFDAF_BLOCK_SIZE
            self.__m_framer: AudioHopFramer = AudioHopFramer(
                hop_size=hop, capacity=AecConstants.HOP_QUEUE_CAPACITY
            )
            self.__m_cancel_fade: BypassCrossfader = BypassCrossfader(sample_rate)
            self.__m_ref_fade: ParametricCrossfader = ParametricCrossfader(
                sample_rate,
                AecConstants.REFERENCE_FADE_MS,
                hop,
                FadeCurve.RAISED_COSINE,
                np.float32,
            )
            self.__m_is_ref_new: bool = False  # the next hop is the first after a pause
            self.__m_silent_ref: np.ndarray = np.zeros(hop, dtype=np.float32)
            self.__m_faded_ref: np.ndarray = np.zeros(hop, dtype=np.float32)
            self.__m_is_framed: bool = True  # last block went through the hop queue
            self.__m_hop_mic: np.ndarray = np.zeros(hop, dtype=np.float32)
            self.__m_hop_ref: np.ndarray = np.zeros(hop, dtype=np.float32)
            self.__m_hop_aligned: np.ndarray = np.zeros(hop, dtype=np.float32)
            self.__m_hop_err: np.ndarray = np.zeros(hop, dtype=np.float32)
            self.__m_hop_echo: np.ndarray = np.zeros(hop, dtype=np.float32)
            self.__m_hop_out: np.ndarray = np.zeros(hop, dtype=np.float32)
            if not self.m_apply_settings(settings):
                raise RuntimeError(AecConstants.MSG_SETUP_FAILED)
        except Exception as exc:
            raise RuntimeError(f"Failed initializing EchoHopProcessor: {exc}") from exc
        finally:
            pass

    def m_apply_settings(self, settings: AecSettings) -> bool:
        """Hand the settings to the engines; False if one of them refused."""
        try:
            self.__m_settings = settings
            taken_over = (
                self.__m_dtd.m_set_sensitivity(settings.m_dtd_sensitivity),
                self.__m_pbfdaf.m_configure(self.__m_sample_rate, settings.m_tail_ms),
                self.__m_post.m_configure_post_params(settings),
            )
            return all(taken_over)
        except Exception:
            return False
        finally:
            pass

    def m_set_sample_rate(self, sample_rate: int) -> bool:
        """Adapt every engine to sample_rate; False if one of them refused."""
        try:
            self.__m_sample_rate = sample_rate
            configured = (
                self.__m_delay_est.m_configure(sample_rate),
                self.m_apply_settings(self.__m_settings),
                self.__m_post.m_configure_sample_rate(sample_rate),
                self.__m_cancel_fade.m_configure(sample_rate),
                self.__m_ref_fade.m_configure(sample_rate, AecConstants.REFERENCE_FADE_MS),
            )
            return all(configured)
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Forget all sound, the echo path and the delay; False if a part refused."""
        try:
            self.__m_is_framed = True
            results = (
                self.__m_delay_est.m_reset(),
                self.__m_dtd.m_reset(),
                self.__m_pbfdaf.m_reset(),
                self.__m_ref_fade.m_reset(),
                self.m_clear_audio(),
            )
            return all(results)
        except Exception:
            return False
        finally:
            pass

    def m_clear_audio(self) -> bool:
        """Forget queued microphone sound; keep the learned echo path and delay.

        The next hop cancels, or does not, without a blend.
        """
        try:
            self.__m_hop_echo.fill(DspConstants.ZERO)
            results = (
                self.__m_framer.m_reset(),
                self.__m_post.m_reset(),
                self.__m_cancel_fade.m_reset(),
            )
            return all(results)
        except Exception:
            return False
        finally:
            pass

    def m_clear_reference_history(self) -> bool:
        """Forget speaker sound from before a pause; keep the learned echo path and delay."""
        try:
            cleared = (
                self.__m_delay_est.m_clear_history(),
                self.__m_dtd.m_clear_history(),
                self.__m_pbfdaf.m_clear_history(),
                self.__m_post.m_clear_reference_history(),
                self.__m_ref_fade.m_reset(),
            )
            self.__m_is_ref_new = True
            return all(cleared)
        except Exception:
            return False
        finally:
            pass

    def m_get_delay_estimator(self) -> BulkDelayEstimator:
        """Return the engine that finds the speaker-to-microphone delay."""
        try:
            return self.__m_delay_est
        except Exception as exc:
            raise RuntimeError(f"Failed accessing BulkDelayEstimator: {exc}") from exc
        finally:
            pass

    def m_get_waiting_samples(self) -> int:
        """Return the delay of the queues that collect whole hops; 0 when blocks fit them."""
        try:
            return AecConstants.PBFDAF_BLOCK_SIZE if self.__m_is_framed else 0
        except Exception:
            return 0
        finally:
            pass

    def m_get_latency_samples(self, aec_on: bool) -> int:
        """Return how far the output of m_process is behind its input."""
        try:
            return self.m_get_waiting_samples() + self.__m_post.m_get_latency_samples(aec_on)
        except Exception as exc:
            raise RuntimeError(f"Echo canceller latency is unknown: {exc}") from exc
        finally:
            pass

    def m_get_reading(self) -> EchoHopReading:
        """Return the meters of the engines."""
        try:
            return EchoHopReading(
                m_delay_ms=self.__m_delay_est.m_get_estimated_delay_ms(),
                m_is_delay_locked=self.__m_delay_est.m_is_locked(),
                m_is_double_talk=self.__m_dtd.m_is_double_talk(),
                m_erle_db=self.__m_pbfdaf.m_get_erle_db(),
                m_divergence_resets=self.__m_pbfdaf.m_get_divergence_resets(),
                m_dereverb_reduction_db=self.__m_post.m_get_dereverb_reduction_db(),
                m_howl_bins=self.__m_post.m_get_howl_bins_attenuated(),
            )
        except Exception as exc:
            raise RuntimeError(f"Echo canceller reading failed: {exc}") from exc
        finally:
            pass

    def m_process(
        self,
        mic: np.ndarray,
        ref: np.ndarray,
        out: np.ndarray,
        aec_on: bool,
        ref_active: bool,
        keep_path: bool,
    ) -> bool:
        """Clean one block of any length; ref is the speaker sound of the same block.

        keep_path: stay on the path of the last hop, so that the delay does not jump.
        """
        try:
            count = int(mic.shape[0])
            is_single_hop = count == AecConstants.PBFDAF_BLOCK_SIZE
            self.__m_is_framed = not (is_single_hop and self.__m_framer.m_is_clean_aligned())
            if not self.__m_is_framed:
                return self.__m_process_hop(mic, ref, out, aec_on, ref_active, keep_path)
            step = AecConstants.HOP_QUEUE_STEP_SAMPLES
            for start in range(0, count, step):
                part = slice(start, min(start + step, count))
                length = part.stop - start
                pushed = self.__m_framer.m_push_pair(mic[part], ref[part], length)
                while self.__m_framer.m_pop_hop_pair(self.__m_hop_mic, self.__m_hop_ref):
                    self.__m_process_hop(
                        self.__m_hop_mic,
                        self.__m_hop_ref,
                        self.__m_hop_out,
                        aec_on,
                        ref_active,
                        keep_path,
                    )
                    stored = self.__m_framer.m_push_output_hop(self.__m_hop_out)
                    if stored != AecConstants.PBFDAF_BLOCK_SIZE:
                        raise RuntimeError(AecConstants.MSG_HOP_QUEUE_LOSS)
                popped = self.__m_framer.m_pop_output(out[part], length)
                if pushed != length or popped != length:
                    raise RuntimeError(AecConstants.MSG_HOP_QUEUE_LOSS)
            return True
        except Exception as exc:
            raise RuntimeError(f"AEC block failed: {exc}") from exc
        finally:
            pass

    def __m_process_hop(
        self,
        mic_hop: np.ndarray,
        ref_hop: np.ndarray,
        out_hop: np.ndarray,
        aec_on: bool,
        ref_active: bool,
        keep_path: bool,
    ) -> bool:
        """Run one 128-sample hop through delay search, adaptive filter and post filter.

        Cancelling stops with a blend: it goes on until the blend has ended. It starts at once,
        with an estimate that is silent at first (__m_start_reference).
        """
        try:
            erle_db = DspConstants.ZERO
            action = self.__m_cancel_fade.m_begin_block(aec_on)
            is_cancelling = action != BypassAction.PASSTHROUGH
            if is_cancelling:
                self.__m_align_reference(mic_hop, ref_hop, ref_active)
                erle_db = self.__m_pbfdaf.m_process_hop(
                    mic_hop=mic_hop,
                    ref_hop=self.__m_hop_aligned,
                    step_size=self.__m_settings.m_step_size,
                    divergence_guard=self.__m_settings.m_divergence_guard,
                    err_out=self.__m_hop_err,
                    echo_out=self.__m_hop_echo,
                    dtd=self.__m_dtd,
                    has_ref=ref_active,
                )
                blended = self.__m_cancel_fade.m_finish_block(mic_hop, self.__m_hop_err)
                np.copyto(self.__m_hop_err, blended)
            else:
                np.copyto(self.__m_hop_err, mic_hop, casting="unsafe")
                self.__m_hop_echo.fill(DspConstants.ZERO)
            self.__m_post.m_process_hop(
                err_hop=self.__m_hop_err,
                echo_hop=self.__m_hop_echo,
                aec_active=(is_cancelling and ref_active),
                out_hop=out_hop,
                stft_required=is_cancelling,
                dtd_active=self.__m_dtd.m_is_double_talk(),
                aligned_ref=self.__m_hop_aligned,  # read only while cancelling
                linear_erle_db=erle_db,
                keep_path=keep_path,
            )
            return True
        except Exception as exc:
            raise RuntimeError(f"AEC 128-hop pipeline failed: {exc}") from exc
        finally:
            pass

    def __m_start_reference(self, mic_hop: np.ndarray) -> bool:
        """Fade in the first speaker sound after a pause, and with it the echo estimate.

        The microphone still hears older speaker sound: a hard start would be one click per
        reflection of the room. A silent microphone hears none, so the sound is taken as it is.
        """
        try:
            self.__m_is_ref_new = False
            is_heard = LevelMeter.s_MeanSquare(mic_hop) > AecConstants.ENERGY_ACTIVE_FLOOR
            if not is_heard or not self.__m_pbfdaf.m_has_learned_path():
                return False
            return self.__m_ref_fade.m_start()
        except Exception as exc:
            raise RuntimeError(f"Speaker sound did not start: {exc}") from exc
        finally:
            pass

    def __m_align_reference(
        self, mic_hop: np.ndarray, ref_hop: np.ndarray, ref_active: bool
    ) -> bool:
        """Delay the speaker hop to its echo; after a jump the adaptive filter starts over."""
        try:
            settings = self.__m_settings
            if self.__m_is_ref_new:
                self.__m_start_reference(mic_hop)
            if self.__m_ref_fade.m_is_active():
                self.__m_ref_fade.m_blend_into(
                    self.__m_silent_ref, ref_hop, self.__m_faded_ref, ref_hop.shape[0]
                )
                ref_hop = self.__m_faded_ref
            resets = self.__m_pbfdaf.m_get_divergence_resets()
            self.__m_delay_est.m_push_history(ref_hop, mic_hop)
            if settings.m_delay_mode == AecDelayMode.AUTO:
                hop = AecConstants.PBFDAF_BLOCK_SIZE
                self.__m_delay_est.m_track_delay(
                    ref_in=ref_hop,
                    current_erle_db=self.__m_pbfdaf.m_get_erle_db(),
                    tail_samples=self.__m_pbfdaf.m_get_partitions() * hop,
                    dtd_active=self.__m_dtd.m_is_double_talk(),
                    has_ref=ref_active,
                    divergence_resets=resets,
                )
            else:
                self.__m_delay_est.m_set_manual_delay(settings.m_manual_delay_ms, resets)
            self.__m_delay_est.m_align(ref_hop, self.__m_hop_aligned)
            if not self.__m_delay_est.m_consume_delay_jump():
                return False
            self.__m_pbfdaf.m_reset()
            self.__m_dtd.m_reset()
            self.__m_post.m_notify_linear_reset()
            self.__m_hop_echo.fill(DspConstants.ZERO)
            return True
        except Exception as exc:
            raise RuntimeError(f"Speaker alignment failed: {exc}") from exc
        finally:
            pass
