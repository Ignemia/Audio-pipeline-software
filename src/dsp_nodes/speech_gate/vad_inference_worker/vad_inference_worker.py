"""Off-DSP-thread detector pipeline: ring -> 16 kHz resampler -> hop framer -> runner -> queue."""

import math
import time
from typing import Any

import numpy as np

from src.common import WorkerThread
from src.dsp_core import DspBaseConstants, ServiceResult, StatusCode
from src.dsp_math import DspUnitConverter, MonoHopFramer, SpscRingBuffer, StreamingResampler
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants
from src.win32 import AudioThreadPriority


class VadInferenceWorker:
    """Runs a VadModelRunner per hop either inline (m_step_sync) or on its own thread.

    The DSP thread only calls m_push (ring write, drop-newest when full) and m_drain_hops.
    The thread queues the effective probability (speech, or max(speech, singing) when singing
    opens the gate) of every hop in a hop queue, so the DSP thread steps the decision once per
    hop (KD-018 C1). Any runner exception latches a fault until m_reset so the node can apply
    its fail policy.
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
            self.__m_hop: np.ndarray = np.zeros(
                SpeechGateConstants.HEURISTIC_HOP_SAMPLES, dtype=np.float32
            )
            self.__m_out: np.ndarray = np.zeros(2, dtype=np.float32)
            self.__m_results: np.ndarray = np.zeros(
                SpeechGateConstants.SYNC_RESULT_CAPACITY, dtype=np.float32
            )
            self.__m_result_count: int = 0
            self.__m_hop_queue: SpscRingBuffer = SpscRingBuffer(
                SpeechGateConstants.HOP_QUEUE_CAPACITY
            )
            self.__m_hop_one: np.ndarray = np.zeros(1, dtype=np.float32)
            self.__m_dropped_hops: int = 0
            self.__m_runner: Any = None
            self.__m_fault: bool = False
            self.__m_fault_message: str = ""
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

    def m_configure(self, host_rate: int, runner: Any) -> ServiceResult[bool]:
        """Bind runner and resample host_rate -> model rate; call only while stopped."""
        try:
            if runner is None:
                return ServiceResult.s_Err(
                    SpeechGateConstants.MSG_RUNNER_REQUIRED, StatusCode.ERROR, False
                )
            res = self.__m_resampler.m_configure(host_rate, runner.m_get_model_sample_rate())
            if res.m_is_err():
                return res
            self.__m_size_ring(host_rate)
            hop = int(runner.m_get_hop_samples())
            if not self.__m_framer.m_configure(hop):
                invalid = f"{SpeechGateConstants.MSG_INVALID_HOP} {hop}"
                return ServiceResult.s_Err(invalid, StatusCode.ERROR, False)
            if self.__m_hop.shape[0] != hop:
                self.__m_hop = np.zeros(hop, dtype=np.float32)
            self.__m_runner = runner
            self.m_reset()
            return ServiceResult.s_Ok(True, SpeechGateConstants.MSG_WORKER_CONFIGURED)
        except Exception as exc:
            failed = f"{SpeechGateConstants.MSG_WORKER_CONFIGURE_FAILED}: {exc}"
            return ServiceResult.s_Err(failed, StatusCode.ERROR)
        finally:
            pass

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
        """SYNCHRONOUS mode: run every completed hop inline; returns hops run this call."""
        try:
            self.__m_result_count = 0
            return self.__m_consume(audio_buffer[:sample_count], False)
        except Exception:
            return 0
        finally:
            pass

    def m_get_sync_results(self) -> np.ndarray:
        """Return the p_eff values produced by the last m_step_sync (view, do not keep)."""
        try:
            return self.__m_results[: self.__m_result_count]
        except Exception:
            return self.__m_results[:0]
        finally:
            pass

    def m_drain_hops(self, out: np.ndarray) -> int:
        """DSP thread (ASYNC_WORKER): move queued hop decisions, oldest first, into out."""
        try:
            count = min(self.__m_hop_queue.m_available_read(), int(out.shape[0]))
            if count <= 0:
                return 0
            return self.__m_hop_queue.m_read_into(out[:count])
        except Exception:
            return 0
        finally:
            pass

    def __m_consume(self, samples: np.ndarray, queue_hops: bool) -> int:
        """Resample, frame and infer; returns hops processed."""
        try:
            resampled = self.__m_resampler.m_process(samples)
            hops = 0
            pos = 0
            total = int(resampled.shape[0])
            while pos < total:
                pos += self.__m_framer.m_push(resampled[pos:], total - pos)
                while self.__m_framer.m_has_hop():
                    self.__m_framer.m_pop_hop(self.__m_hop)
                    probability = self.__m_infer_hop()
                    if probability is not None:
                        self.__m_store_hop(probability, queue_hops)
                    hops += 1
            return hops
        except Exception:
            return 0
        finally:
            pass

    def __m_infer_hop(self) -> float | None:
        """Return p_eff of the framed hop, or None; a runner exception latches the fault."""
        try:
            runner = self.__m_runner
            if runner is None or self.__m_fault or not runner.m_is_ready():
                return None
            started_ns = time.perf_counter_ns()
            try:
                runner.m_infer_into(self.__m_hop, self.__m_out)
            except Exception as exc:
                self.__m_fault = True
                self.__m_fault_message = str(exc)
                return None
            spent_ns = time.perf_counter_ns() - started_ns
            self.__m_last_inference_us = spent_ns / DspBaseConstants.NS_PER_US
            return self.__m_effective_probability(runner)
        except Exception:
            return None
        finally:
            pass

    def __m_store_hop(self, probability: float, queue_hops: bool) -> bool:
        """Hand one decision on: to the hop queue (threaded) or the results of this call."""
        try:
            if queue_hops:
                return self.__m_queue_hop(probability)
            if self.__m_result_count >= self.__m_results.shape[0]:
                self.__m_results = np.resize(self.__m_results, self.__m_results.shape[0] * 2)
            self.__m_results[self.__m_result_count] = probability
            self.__m_result_count += 1
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_queue_hop(self, probability: float) -> bool:
        """Worker thread: append one decision; a full queue drops it and counts the drop."""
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

    def __m_effective_probability(self, runner: Any) -> float:
        """p_speech, or max(p_speech, p_singing) when singing opens the gate (NaN kept)."""
        try:
            p_speech = float(self.__m_out[0])
            if not self.__m_singing_opens or not runner.m_supports_singing():
                return p_speech
            p_sing = float(self.__m_out[1])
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
            idle_s = SpeechGateConstants.WORKER_IDLE_SLEEP_MS / DspBaseConstants.MS_PER_SEC
            while self.__m_thread.m_begin_round():
                avail = min(self.__m_ring.m_available_read(), self.__m_drain.shape[0])
                if avail <= 0:
                    time.sleep(idle_s)
                    continue
                self.__m_ring.m_read_into(self.__m_drain[:avail])
                self.__m_consume(self.__m_drain[:avail], True)
            return 0
        except Exception as exc:
            self.__m_fault = True
            self.__m_fault_message = f"VAD worker crashed: {exc}"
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
        """Clear queued audio and hops, resampler/framer/runner state and the fault."""
        try:
            self.__m_ring.m_reset()
            self.__m_hop_queue.m_skip(self.__m_hop_queue.m_available_read())
            self.__m_dropped_hops = 0
            self.__m_resampler.m_reset()
            self.__m_framer.m_reset()
            if self.__m_runner is not None:
                self.__m_runner.m_reset()
            self.__m_result_count = 0
            self.__m_fault = False
            self.__m_fault_message = ""
            self.__m_last_inference_us = 0.0
            return True
        except Exception:
            return False
        finally:
            pass

    def m_has_fault(self) -> bool:
        """Return True after a runner exception (latched until m_reset)."""
        try:
            return self.__m_fault
        except Exception:
            return True
        finally:
            pass

    def m_get_fault_message(self) -> str:
        """Return the latched fault text."""
        try:
            return self.__m_fault_message
        except Exception:
            return ""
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
            up, down = self.__m_resampler.m_get_ratio()
            host_rate = runner.m_get_model_sample_rate() * down / max(1, up)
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
