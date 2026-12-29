"""Off-DSP-thread detector pipeline: ring -> 16 kHz resampler -> hop framer -> runner -> queue."""

import math
import time

import numpy as np

from src.common import WorkerThread
from src.dsp_core import DspBaseConstants, DspLog, ServiceResult, StatusCode
from src.dsp_math import (
    DspUnitConverter,
    MonoHopFramer,
    ResampledHopSource,
    SpscRingBuffer,
    StreamingResampler,
)
from src.dsp_nodes.speech_gate.enums import VadOutputColumn
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants
from src.dsp_nodes.speech_gate.vad_model_runner import VadModelRunner
from src.win32 import AudioThreadPriority


class VadInferenceWorker:
    """Runs a VadModelRunner per hop either inline (m_step_sync) or on its own thread.

    The DSP thread only calls m_push (ring write, drop-newest when full) and m_drain_hops.
    Both modes queue the effective probability (speech, or max(speech, singing) when singing
    opens the gate) of every hop in a hop queue, so the DSP thread steps the decision once per
    hop (KD-018 C1). Any exception on the way to a decision latches a fault until m_reset, so
    the node can apply its fail policy, and is logged once. A new runner or a fresh start goes
    to the running thread as a request, so the DSP thread never waits for it.
    """

    def __init__(self, ring_capacity: int = SpeechGateConstants.SAMPLE_RING_CAPACITY) -> None:
        """Pre-allocate the ring, drain buffer and per-hop scratch."""
        try:
            self.__m_min_capacity: int = ring_capacity
            self.__m_ring: SpscRingBuffer = SpscRingBuffer(ring_capacity)
            self.__m_drain: np.ndarray = np.zeros(self.__m_ring.m_get_capacity(), np.float32)
            self.__m_resampler: StreamingResampler = StreamingResampler()
            self.__m_framer: MonoHopFramer = MonoHopFramer(
                SpeechGateConstants.HEURISTIC_HOP_SAMPLES
            )
            self.__m_source: ResampledHopSource = ResampledHopSource(
                self.__m_resampler, self.__m_framer
            )
            self.__m_hop: np.ndarray = np.zeros(
                SpeechGateConstants.HEURISTIC_HOP_SAMPLES, dtype=np.float32
            )
            self.__m_out: np.ndarray = np.zeros(len(VadOutputColumn), dtype=np.float32)
            self.__m_hop_queue: SpscRingBuffer = SpscRingBuffer(
                SpeechGateConstants.HOP_QUEUE_CAPACITY
            )
            self.__m_hop_one: np.ndarray = np.zeros(1, dtype=np.float32)
            self.__m_dropped_hops: int = 0
            self.__m_runner: VadModelRunner | None = None
            self.__m_host_rate: int = 0
            self.__m_next_runner: VadModelRunner | None = None
            self.__m_change_position: int = 0  # audio pushed before it is not for the new start
            self.__m_changes_wanted: int = 0  # written by the DSP thread only
            self.__m_changes_done: int = 0
            self.__m_fault: bool = False
            self.__m_unusable_hops: int = 0  # in a row
            self.__m_is_inline: bool = True  # detection runs on the audio thread
            self.__m_log_slot: int = DspLog.s_RegisterComponent(SpeechGateConstants.LOG_COMPONENT)
            self.__m_singing_opens: bool = False
            self.__m_last_inference_us: float = 0.0
            self.__m_dropped: int = 0
            self.__m_thread: WorkerThread = WorkerThread(
                SpeechGateConstants.WORKER_THREAD_NAME, self.__m_thread_main
            )
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize VadInferenceWorker: {exc}") from exc
        finally:
            pass

    def m_configure(self, host_rate: int, runner: VadModelRunner) -> ServiceResult[bool]:
        """Bind runner and resample host_rate -> model rate; call only while stopped."""
        try:
            if runner is None:
                return ServiceResult.s_Err(
                    SpeechGateConstants.MSG_RUNNER_REQUIRED, StatusCode.ERROR, False
                )
            bound = self.__m_bind_runner(host_rate, runner)
            if bound.m_is_err():
                return bound
            self.__m_size_ring(host_rate)
            self.__m_changes_done = self.__m_changes_wanted  # an older request is void
            self.m_reset()
            return ServiceResult.s_Ok(True, SpeechGateConstants.MSG_WORKER_CONFIGURED)
        except Exception as exc:
            failed = f"{SpeechGateConstants.MSG_WORKER_CONFIGURE_FAILED}: {exc}"
            return ServiceResult.s_Err(failed, StatusCode.ERROR)
        finally:
            pass

    def __m_bind_runner(self, host_rate: int, runner: VadModelRunner) -> ServiceResult[bool]:
        """Fit resampler and framer to the runner; only for the owner of these objects."""
        try:
            res = self.__m_resampler.m_configure(host_rate, runner.m_get_model_sample_rate())
            if res.m_is_err():
                return res
            hop = runner.m_get_hop_samples()
            if not self.__m_framer.m_configure(hop):
                invalid = f"{SpeechGateConstants.MSG_INVALID_HOP} {hop}"
                return ServiceResult.s_Err(invalid, StatusCode.ERROR, False)
            if self.__m_hop.shape[0] != hop:
                self.__m_hop = np.zeros(hop, dtype=np.float32)
            self.__m_host_rate = host_rate
            self.__m_runner = runner
            self.__m_next_runner = runner
            return ServiceResult.s_Ok(True, SpeechGateConstants.MSG_WORKER_CONFIGURED)
        except Exception as exc:
            raise RuntimeError(f"Binding the detector failed: {exc}") from exc
        finally:
            pass

    def m_request_change(self, runner: VadModelRunner | None = None) -> bool:
        """DSP thread: ask the running thread to start over, with runner if given; never waits.

        False when the runner cannot be used. m_is_changing is True until the thread has done it.
        """
        try:
            if runner is not None:
                if min(runner.m_get_hop_samples(), runner.m_get_model_sample_rate()) < 1:
                    return False
                self.__m_next_runner = runner
            self.__m_change_position = self.__m_ring.m_get_write_position()
            self.__m_changes_wanted += 1  # last: the thread looks at this one first
            return True
        except Exception:
            return False
        finally:
            pass

    def m_is_changing(self) -> bool:
        """Return True while queued decisions still come from before the last request."""
        try:
            return self.__m_changes_done != self.__m_changes_wanted
        except Exception:
            return False
        finally:
            pass

    def __m_serve_change(self) -> bool:
        """Owner of the detector: do what m_request_change asked for."""
        wanted = self.__m_changes_wanted
        try:
            if wanted == self.__m_changes_done:
                return False
            runner = self.__m_next_runner
            self.__m_ring.m_skip_to(self.__m_change_position)
            if runner is not None and runner is not self.__m_runner:
                bound = self.__m_bind_runner(self.__m_host_rate, runner)
                if bound.m_is_err():
                    raise RuntimeError(bound.m_get_message())
            self.__m_clear_detection()
            return True
        except Exception as exc:
            self.__m_latch_fault(exc)
            return False
        finally:
            self.__m_changes_done = wanted

    def __m_size_ring(self, host_rate: int) -> bool:
        """Size ring and drain buffer for the largest blocks at host_rate (not while running).

        A microphone below the host rate makes blocks longer than the buffer it was set to, so
        the worst case is the largest buffer captured at the lowest rate.
        """
        try:
            stretch = math.ceil(host_rate / DspBaseConstants.MIN_SAMPLE_RATE)
            largest_block = DspBaseConstants.MAX_BLOCK_SAMPLES * max(1, stretch)
            wanted = max(self.__m_min_capacity, SpeechGateConstants.RING_BLOCKS * largest_block)
            self.__m_ring = SpscRingBuffer.s_Ensure(self.__m_ring, wanted)
            if self.__m_drain.shape[0] != self.__m_ring.m_get_capacity():
                self.__m_drain = np.zeros(self.__m_ring.m_get_capacity(), np.float32)
            return True
        except Exception as exc:
            raise RuntimeError("VAD worker ring sizing failed") from exc
        finally:
            pass

    def m_set_singing_opens_gate(self, enabled: bool) -> bool:
        """Toggle p_eff = max(speech, singing) for runners with a singing head."""
        try:
            self.__m_singing_opens = enabled
            return True
        except Exception:
            return False
        finally:
            pass

    def m_push(self, audio_buffer: np.ndarray, sample_count: int) -> int:
        """DSP thread: copy sample_count samples into the ring; a full ring drops and counts."""
        try:
            written = self.__m_ring.m_write(audio_buffer[:sample_count])
            if written < sample_count:
                self.__m_dropped += sample_count - written
            return written
        except Exception:
            return 0
        finally:
            pass

    def m_step_sync(self, audio_buffer: np.ndarray, sample_count: int) -> int:
        """Without the thread: run every completed hop inline; returns hops run this call.

        The queue then holds the decisions of this call only (m_drain_hops); pass at most
        MAX_BLOCK_SAMPLES at a time so that it cannot overflow.
        """
        try:
            self.__m_is_inline = True
            self.__m_serve_change()
            self.__m_hop_queue.m_skip(self.__m_hop_queue.m_available_read())
            return self.__m_consume(audio_buffer[:sample_count])
        except Exception:
            return 0
        finally:
            pass

    def m_drain_hops(self, out: np.ndarray) -> int:
        """DSP thread: move queued hop decisions, oldest first, into out."""
        try:
            count = min(self.__m_hop_queue.m_available_read(), int(out.shape[0]))
            if count <= 0:
                return 0
            return self.__m_hop_queue.m_read_into(out[:count])
        except Exception:
            return 0
        finally:
            pass

    def __m_consume(self, samples: np.ndarray) -> int:
        """Resample, frame and infer; returns hops processed. A failure latches the fault."""
        try:
            hops = 0
            for _ in self.__m_source.m_hops(samples, self.__m_hop):
                probability = self.__m_infer_hop()
                if probability is not None:
                    self.__m_queue_hop(probability)
                hops += 1
            return hops
        except Exception as exc:
            self.__m_latch_fault(exc)
            return 0
        finally:
            pass

    def __m_latch_fault(self, exc: Exception) -> bool:
        """Remember the first failure and log it."""
        try:
            if self.__m_fault:
                return False
            self.__m_fault = True
            return self.__m_log_failure(exc)
        except Exception:
            return False
        finally:
            pass

    def __m_log_failure(self, exc: Exception) -> bool:
        """Log on the lane of the calling thread; the audio thread may only push an event."""
        try:
            if self.__m_is_inline:
                return DspLog.s_RtException(self.__m_log_slot, exc)
            return DspLog.s_Error(
                SpeechGateConstants.MSG_DETECTOR_FAILED, SpeechGateConstants.LOG_COMPONENT, exc=exc
            )
        except Exception:
            return False
        finally:
            pass

    def __m_infer_hop(self) -> float | None:
        """Return p_eff of the framed hop, or None while no detector can answer."""
        try:
            runner = self.__m_runner
            if runner is None or self.__m_fault or not runner.m_is_ready():
                return None
            started_ns = time.perf_counter_ns()
            is_answered = runner.m_infer_into(self.__m_hop, self.__m_out)
            spent_ns = time.perf_counter_ns() - started_ns
            self.__m_last_inference_us = spent_ns / DspBaseConstants.NS_PER_US
            speech = self.__m_out[VadOutputColumn.SPEECH]
            self.__m_count_unusable(is_answered and math.isfinite(speech))
            return self.__m_effective_probability(runner)
        except Exception as exc:
            raise RuntimeError(f"Detector failed: {exc}") from exc
        finally:
            pass

    def __m_count_unusable(self, is_usable: bool) -> int:
        """Count hops without a usable answer in a row; one usable hop ends that fault."""
        try:
            self.__m_unusable_hops = 0 if is_usable else self.__m_unusable_hops + 1
            if self.__m_unusable_hops == SpeechGateConstants.MAX_UNUSABLE_HOPS:
                self.__m_log_failure(RuntimeError(SpeechGateConstants.MSG_UNUSABLE_HOPS))
            return self.__m_unusable_hops
        except Exception as exc:
            raise RuntimeError("Counting unusable hops failed") from exc
        finally:
            pass

    def __m_queue_hop(self, probability: float) -> bool:
        """Append one decision to the hop queue; a full queue drops it and counts the drop."""
        try:
            self.__m_hop_one[0] = probability
            if self.__m_hop_queue.m_write(self.__m_hop_one) < 1:
                self.__m_dropped_hops += 1
                return False
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_effective_probability(self, runner: VadModelRunner) -> float:
        """p_speech, or max(p_speech, p_singing) when singing opens the gate (NaN kept)."""
        try:
            p_speech = float(self.__m_out[VadOutputColumn.SPEECH])
            if not self.__m_singing_opens or not runner.m_supports_singing():
                return p_speech
            p_sing = float(self.__m_out[VadOutputColumn.SINGING])
            if not math.isfinite(p_sing):
                return p_speech
            return p_sing if not math.isfinite(p_speech) else max(p_speech, p_sing)
        except Exception:
            return math.nan
        finally:
            pass

    def __m_thread_main(self) -> int:
        """Worker loop: drain the ring, infer, sleep briefly when idle."""
        priority = AudioThreadPriority()
        try:
            priority.m_raise()
            self.__m_is_inline = False
            idle_s = SpeechGateConstants.WORKER_IDLE_SLEEP_MS / DspBaseConstants.MS_PER_SEC
            while self.__m_thread.m_begin_round():
                self.__m_serve_change()
                avail = min(self.__m_ring.m_available_read(), self.__m_drain.shape[0])
                if avail <= 0:
                    time.sleep(idle_s)
                    continue
                self.__m_ring.m_read_into(self.__m_drain[:avail])
                self.__m_consume(self.__m_drain[:avail])
            return 0
        except Exception as exc:
            self.__m_latch_fault(exc)
            return 1
        finally:
            priority.m_restore()

    def __m_clear_queues(self) -> bool:
        """Drop what was queued before a new worker thread."""
        try:
            self.__m_ring.m_reset()
            self.__m_hop_queue.m_reset()
            self.__m_dropped_hops = 0
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_ReplaceBusy() -> "VadInferenceWorker":
        """A new worker in place of one whose thread did not stop, so no two threads share one."""
        try:
            DspLog.s_Warning(SpeechGateConstants.MSG_WORKER_LEFT, SpeechGateConstants.LOG_COMPONENT)
            return VadInferenceWorker()
        except Exception as exc:
            raise RuntimeError("Replacing the speech detection worker failed") from exc
        finally:
            pass

    def m_start(self) -> ServiceResult[bool]:
        """Start the worker thread (idempotent), or keep one that was too busy to stop."""
        try:
            started = self.__m_thread.m_start(self.__m_clear_queues)
            if started.m_is_err():
                return started
            return ServiceResult.s_Ok(True, SpeechGateConstants.MSG_WORKER_STARTED)
        except Exception as exc:
            failed = f"{SpeechGateConstants.MSG_WORKER_START_FAILED}: {exc}"
            return ServiceResult.s_Err(failed, StatusCode.ERROR, False)
        finally:
            pass

    def m_stop(self) -> ServiceResult[bool]:
        """Signal and join the worker thread (idempotent)."""
        try:
            stopped = self.__m_thread.m_stop(SpeechGateConstants.WORKER_JOIN_TIMEOUT_S)
            if stopped.m_is_err():
                return stopped
            self.__m_serve_change()  # one the thread did not come to
            return ServiceResult.s_Ok(True, SpeechGateConstants.MSG_WORKER_STOPPED)
        except Exception as exc:
            failed = f"{SpeechGateConstants.MSG_WORKER_STOP_FAILED}: {exc}"
            return ServiceResult.s_Err(failed, StatusCode.ERROR, False)
        finally:
            pass

    def m_is_running(self) -> bool:
        """Return True while the thread is alive."""
        try:
            return self.__m_thread.m_is_running()
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear queued audio and hops and the detector state; call only while stopped."""
        try:
            self.__m_ring.m_reset()
            self.__m_hop_queue.m_skip(self.__m_hop_queue.m_available_read())
            return self.__m_clear_detection()
        except Exception:
            return False
        finally:
            pass

    def __m_clear_detection(self) -> bool:
        """Forget the audio heard so far and the fault; the queues are left alone."""
        try:
            self.__m_dropped_hops = 0
            self.__m_resampler.m_reset()
            self.__m_framer.m_reset()
            if self.__m_runner is not None:
                self.__m_runner.m_reset()
            self.__m_fault = False
            self.__m_unusable_hops = 0
            self.__m_last_inference_us = 0.0
            return True
        except Exception:
            return False
        finally:
            pass

    def m_has_fault(self) -> bool:
        """Return True after an error (until m_reset) and while the answers are unusable."""
        try:
            if self.m_is_changing():
                return False
            repeats = self.__m_unusable_hops >= SpeechGateConstants.MAX_UNUSABLE_HOPS
            return self.__m_fault or repeats
        except Exception:
            return True
        finally:
            pass

    def m_get_last_inference_us(self) -> float:
        """Return the last hop's inference time in microseconds."""
        try:
            return self.__m_last_inference_us
        except Exception:
            return 0.0
        finally:
            pass

    def m_get_resampler_delay_ms(self) -> float:
        """Return the resampler group delay at the model rate in milliseconds."""
        try:
            runner = self.__m_runner
            if runner is None:
                return 0.0
            upsampling, downsampling = self.__m_resampler.m_get_ratio()
            model_rate = runner.m_get_model_sample_rate()
            host_rate = model_rate * downsampling / max(1, upsampling)
            delay = self.__m_resampler.m_get_group_delay_samples()
            return DspUnitConverter.s_SamplesToMs(delay, max(1.0, host_rate))
        except Exception:
            return 0.0
        finally:
            pass

    def m_get_dropped_hops(self) -> int:
        """Return hop decisions dropped because the hop queue was full."""
        try:
            return self.__m_dropped_hops
        except Exception:
            return 0
        finally:
            pass

    def m_get_dropped_samples(self) -> int:
        """Return host-rate samples dropped because the ring was full."""
        try:
            return self.__m_dropped
        except Exception:
            return 0
        finally:
            pass
