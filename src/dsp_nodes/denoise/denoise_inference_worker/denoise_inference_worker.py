"""Off-audio-thread denoiser: ring, 48 kHz resampler, hop framer, one engine, output ring."""

import time
from collections import deque
from collections.abc import Callable

import numpy as np

from src.common import WorkerThread
from src.dsp_core import DspBaseConstants, DspLog, ServiceResult, StatusCode
from src.dsp_inference import InferenceConstants
from src.dsp_math import (
    DspUnitConverter,
    LateHopMonitor,
    MonoHopFramer,
    SpscRingBuffer,
    StreamingResampler,
)
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.denoise_engine import DenoiseEngine
from src.dsp_nodes.denoise.enums import DenoiseHealth
from src.win32 import AudioThreadPriority


class DenoiseInferenceWorker:
    """The audio thread only calls m_push, m_pull and m_restart_stream; none of them waits.

    Sample n of the output ring always belongs to sample n of the input since the stream started,
    so a late engine can never shift the voice in time: late samples are skipped. A failed hop is
    written as well and marked in a second ring. When the input ring overflows (the engine stood
    still for more than a second) the stream starts afresh.
    """

    RATE: int = InferenceConstants.SAMPLE_RATE
    HOP: int = InferenceConstants.HOP_SAMPLES

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        """clock times the restart limit."""
        try:
            self.__m_clock: Callable[[], float] = clock
            self.__m_engine: DenoiseEngine | None = None
            self.__m_on_restart: Callable[[], bool] | None = None
            self.__m_monitor: LateHopMonitor = LateHopMonitor(
                DenoiseConstants.LATE_WINDOW_HOPS, DenoiseConstants.BUSY_PERCENTILE
            )
            self.__m_input: SpscRingBuffer = SpscRingBuffer(DenoiseConstants.RING_CAPACITY)
            self.__m_output: SpscRingBuffer = SpscRingBuffer(DenoiseConstants.RING_CAPACITY)
            self.__m_marks: SpscRingBuffer = SpscRingBuffer(DenoiseConstants.RING_CAPACITY)
            self.__m_drained: np.ndarray = np.zeros(DenoiseConstants.RING_CAPACITY, np.float32)
            self.__m_mark_block: np.ndarray = np.zeros(
                DenoiseConstants.MAX_BLOCK_SAMPLES, np.float32
            )
            self.__m_mark_hop: np.ndarray = np.zeros(
                DenoiseConstants.MAX_HOPS_PER_MODEL_HOP * self.HOP
                + DenoiseConstants.RATE_MARGIN_SAMPLES,
                np.float32,
            )
            self.__m_to_model: StreamingResampler = StreamingResampler()
            self.__m_to_host: StreamingResampler = StreamingResampler()
            self.__m_framer: MonoHopFramer = MonoHopFramer(self.HOP)
            self.__m_hop_in: np.ndarray = np.zeros(self.HOP, np.float32)
            self.__m_hop_out: np.ndarray = np.zeros(self.HOP, np.float32)
            self.__m_host_rate: int = self.RATE
            self.__m_wanted_stream: int = 0
            self.__m_done_stream: int = 0
            self.__m_stream_start: int = 0  # where the wanted stream begins in the input ring
            self.__m_position: int = 0
            self.__m_base: int = 0
            self.__m_first_voice: int = 0  # output before it is only the start-up of the model
            self.__m_missing: bool = False
            self.__m_missed: int = 0
            self.__m_seen_missed: int = 0
            self.__m_hop_ok: bool = True
            self.__m_clear_model: bool = True
            self.__m_fault: bool = False
            self.__m_restarts: deque[float] = deque(maxlen=DenoiseConstants.MAX_RESTARTS)
            self.__m_thread: WorkerThread = WorkerThread(
                DenoiseConstants.WORKER_THREAD_NAME, self.__m_thread_main
            )
        except Exception as exc:
            raise RuntimeError("Failed to initialize DenoiseInferenceWorker") from exc
        finally:
            pass

    def m_set_on_restart(self, on_restart: Callable[[], bool]) -> bool:
        """on_restart runs on the worker thread after a dead engine was started again."""
        try:
            self.__m_on_restart = on_restart
            return True
        except Exception:
            return False
        finally:
            pass

    def m_configure(self, host_rate: int, engine: DenoiseEngine) -> ServiceResult[bool]:
        """Take over the one engine, which is started already."""
        try:
            if self.m_is_running():
                return ServiceResult.s_Err(
                    DenoiseConstants.MSG_STILL_RUNNING, StatusCode.ERROR, False
                )
            self.m_close_engine()
            self.__m_engine = engine
            self.__m_fault = False
            self.__m_hop_ok = True
            self.__m_restarts.clear()
            self.__m_monitor.m_reset()
            return self.m_set_host_rate(host_rate)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_set_host_rate(self, host_rate: int) -> ServiceResult[bool]:
        """Resample between the audio device's rate and 48 kHz; only while stopped."""
        try:
            if self.m_is_running():
                return ServiceResult.s_Err(
                    DenoiseConstants.MSG_STILL_RUNNING, StatusCode.ERROR, False
                )
            for resampler, source, target in (
                (self.__m_to_model, host_rate, self.RATE),
                (self.__m_to_host, self.RATE, host_rate),
            ):
                result = resampler.m_configure(source, target)
                if result.m_is_err():
                    return result
            self.__m_host_rate = host_rate
            self.m_restart_stream()
            return ServiceResult.s_Ok(True, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_get_engine(self) -> DenoiseEngine | None:
        """Return the engine, or None before m_configure."""
        try:
            return self.__m_engine
        except Exception:
            return None
        finally:
            pass

    def m_get_monitor(self) -> LateHopMonitor:
        """Return the compute times and misses."""
        try:
            return self.__m_monitor
        except Exception:
            return LateHopMonitor(
                DenoiseConstants.LATE_WINDOW_HOPS, DenoiseConstants.BUSY_PERCENTILE
            )
        finally:
            pass

    def m_get_core_delay(self) -> int:
        """Return the engine's and resamplers' delay in samples of the audio device."""
        try:
            if self.__m_engine is None:
                return 0
            inside = self.__m_engine.m_get_core_latency_samples()
            inside += self.__m_to_host.m_get_group_delay_samples()
            before = self.__m_to_model.m_get_group_delay_samples()
            return round(inside * self.__m_host_rate / self.RATE + before)
        except Exception:
            return 0
        finally:
            pass

    def m_get_lag(self, block: int, stability_ms: float) -> int:
        """Return how far behind the input the output is read, so that it is ready in time."""
        try:
            hop = -(-self.HOP * self.__m_host_rate // self.RATE)
            margin = (
                0 if self.__m_to_model.m_is_identity() else DenoiseConstants.RATE_MARGIN_SAMPLES
            )
            stability = DspUnitConverter.s_MsToSamples(stability_ms, self.__m_host_rate)
            return hop + max(block, hop) + stability + margin
        except Exception:
            return 0
        finally:
            pass

    def m_restart_stream(self, clear_model: bool = True, is_mid_voice: bool = False) -> bool:
        """Audio thread: forget everything queued; the next block starts a new stream.

        Blocks that arrive before the engine is ready for it wait in the input ring.

        clear_model False keeps what the model has learned about the voice and the room noise; a
        model that starts afresh in the middle of a word swallows its next syllable. is_mid_voice:
        the microphone goes on without a break, so the silence that a model gives out until its
        first input is through must not replace the voice; m_pull skips it.
        """
        try:
            self.__m_clear_model = self.__m_clear_model or clear_model
            self.__m_stream_start = self.__m_input.m_get_write_position()
            self.__m_wanted_stream += 1
            self.__m_position = 0
            self.__m_first_voice = self.m_get_core_delay() if is_mid_voice else 0
            self.__m_missing = False
            if not self.m_is_running():
                self.__m_begin_stream()
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_begin_stream(self) -> bool:
        """Worker side of m_restart_stream: keep what was queued after it, and say where the
        output of the new stream begins.
        """
        try:
            wanted = self.__m_wanted_stream
            self.__m_input.m_skip_to(self.__m_stream_start)
            self.__m_framer.m_reset()
            self.__m_to_model.m_reset()
            self.__m_to_host.m_reset()
            clear, self.__m_clear_model = self.__m_clear_model, False
            if clear and self.__m_engine is not None:
                self.__m_engine.m_reset()
            self.__m_base = self.__m_output.m_get_write_position()
            self.__m_hop_ok = True  # a late hop of the old stream says nothing about this one
            self.__m_done_stream = wanted
            return True
        except Exception:
            return False
        finally:
            pass

    def m_push(self, buf: np.ndarray, sample_count: int) -> int:
        """Audio thread: queue one block, also while the engine prepares a new stream."""
        try:
            if self.__m_input.m_available_write() < sample_count:
                self.m_restart_stream(clear_model=False, is_mid_voice=True)
                self.__m_missing = True
                return 0
            self.__m_position += sample_count
            return self.__m_input.m_write(buf[:sample_count])
        except Exception:
            return 0
        finally:
            pass

    def m_pull(self, out: np.ndarray, sample_count: int, lag: int) -> int:
        """Audio thread: write the block that is lag samples old; returns its usable length."""
        try:
            start = self.__m_position - sample_count - lag
            is_starting = self.__m_wanted_stream != self.__m_done_stream
            if is_starting or start < self.__m_first_voice:
                return 0
            target = self.__m_base + start
            ready = min(sample_count, self.__m_output.m_get_write_position() - target)
            self.__m_output.m_skip_to(target)
            self.__m_marks.m_skip_to(target)
            if ready <= 0:
                self.__m_missing = True
                self.__m_missed += 1
                return 0
            marks = self.__m_mark_block[:ready]
            self.__m_output.m_read_into(out[:ready])
            self.__m_marks.m_read_into(marks)
            self.__m_missing = ready < sample_count
            if self.__m_missing:
                self.__m_missed += 1
            return ready if marks.min() > 0.0 else int(marks.argmin())
        except Exception:
            return 0
        finally:
            pass

    def m_step_sync(self, buf: np.ndarray, sample_count: int) -> int:
        """Offline and tests: push and run inline; returns the hops run."""
        try:
            self.m_push(buf, sample_count)
            return self.__m_drain()
        except Exception:
            return 0
        finally:
            pass

    def __m_drain(self) -> int:
        """Run every complete hop that is queued."""
        try:
            count = self.__m_input.m_available_read()  # first: later blocks may be a new stream
            if self.__m_wanted_stream != self.__m_done_stream:
                self.__m_begin_stream()
                return 0
            if count <= 0:
                return 0
            samples = self.__m_drained[:count]
            self.__m_input.m_read_into(samples)
            if not self.__m_to_model.m_is_identity():
                samples = self.__m_to_model.m_process(samples)
            hops = 0
            position = 0
            total = int(samples.shape[0])
            while position < total:
                position += self.__m_framer.m_push(samples[position:], total - position)
                while self.__m_framer.m_pop_hop(self.__m_hop_in):
                    self.__m_run_hop()
                    hops += 1
            return hops
        except Exception as exc:
            if not self.__m_fault:  # once, not for every block
                DspLog.s_Error(
                    DenoiseConstants.MSG_WORKER_FAILED, DenoiseConstants.LOG_COMPONENT, exc=exc
                )
            self.__m_fault = True  # the thread must survive
            return 0
        finally:
            pass

    def __m_run_hop(self) -> bool:
        """Clean one hop, pass it on, account for it, and restart a dead engine."""
        try:
            engine = self.__m_engine
            if engine is None:
                return False
            good, spent_ms = self.__m_infer_hop(engine)
            self.__m_write_hop(good)
            self.__m_account_hop(good, spent_ms)
            if not good and not engine.m_is_alive():
                self.__m_restart_engine(engine)
            return good
        except Exception as exc:
            raise RuntimeError(f"Denoise hop failed: {exc}") from exc
        finally:
            pass

    def __m_infer_hop(self, engine: DenoiseEngine) -> tuple[bool, float]:
        """Run the model; return whether the hop is usable (silence if not) and its time in ms."""
        try:
            began = time.perf_counter()
            good = engine.m_process_hop(self.__m_hop_in, self.__m_hop_out)
            spent_ms = (time.perf_counter() - began) * DspBaseConstants.MS_PER_SEC
            good = good and bool(np.isfinite(self.__m_hop_out).all())
            if not good:
                self.__m_hop_out.fill(0.0)
            return good, spent_ms
        except Exception as exc:
            raise RuntimeError(f"Denoise inference failed: {exc}") from exc
        finally:
            pass

    def __m_write_hop(self, good: bool) -> bool:
        """Resample the cleaned hop and queue it with its good or bad marks."""
        try:
            samples = self.__m_hop_out
            if not self.__m_to_host.m_is_identity():
                samples = self.__m_to_host.m_process(samples)
            marks = self.__m_mark_hop[: samples.shape[0]]
            marks.fill(1.0 if good else 0.0)
            self.__m_marks.m_write(marks)  # before the audio: the reader trusts the audio position
            self.__m_output.m_write(samples)
            return True
        except Exception as exc:
            raise RuntimeError(f"Denoise output failed: {exc}") from exc
        finally:
            pass

    def __m_account_hop(self, good: bool, spent_ms: float) -> bool:
        """Record the compute time and misses; a good hop clears the fault."""
        try:
            late = not good or self.__m_missed != self.__m_seen_missed
            self.__m_seen_missed = self.__m_missed
            self.__m_monitor.m_record(spent_ms, late)
            self.__m_hop_ok = good
            if good:
                self.__m_fault = False
            return True
        except Exception as exc:
            raise RuntimeError(f"Denoise statistics failed: {exc}") from exc
        finally:
            pass

    def __m_restart_engine(self, engine: DenoiseEngine) -> bool:
        """Start the same model again, a limited number of times per minute."""
        try:
            now = self.__m_clock()
            full = len(self.__m_restarts) == DenoiseConstants.MAX_RESTARTS
            if full and now - self.__m_restarts[0] < DenoiseConstants.RESTART_WINDOW_S:
                if not self.__m_fault:  # a dead engine comes here on every hop
                    DspLog.s_Error(DenoiseConstants.MSG_CRASHED, DenoiseConstants.LOG_COMPONENT)
                self.__m_fault = True
                return False
            self.__m_restarts.append(now)
            DspLog.s_Warning(DenoiseConstants.MSG_RESTARTING, DenoiseConstants.LOG_COMPONENT)
            engine.m_close()
            restarted = engine.m_start()
            started = restarted.m_is_ok()
            if not started:
                DspLog.s_Warning(restarted.m_get_message(), DenoiseConstants.LOG_COMPONENT)
            if started and self.__m_on_restart is not None:
                self.__m_on_restart()
            return started
        except Exception:
            return False
        finally:
            pass

    def m_get_health(self) -> DenoiseHealth:
        """Return RUNNING, DRY while the fail policy plays, or FAULT."""
        try:
            if self.__m_fault:
                return DenoiseHealth.FAULT
            if self.__m_missing or not self.__m_hop_ok:
                return DenoiseHealth.DRY
            return DenoiseHealth.RUNNING
        except Exception:
            return DenoiseHealth.FAULT
        finally:
            pass

    def __m_thread_main(self) -> bool:
        """Drain, and sleep a millisecond when nothing is queued."""
        priority = AudioThreadPriority()
        try:
            priority.m_raise()
            while self.__m_thread.m_begin_round():
                waiting = self.__m_wanted_stream != self.__m_done_stream
                if self.__m_drain() == 0 and not waiting:
                    time.sleep(DenoiseConstants.WORKER_IDLE_S)
            return True
        except Exception:
            return False
        finally:
            priority.m_restore()

    def m_start(self) -> ServiceResult[bool]:
        """Start the thread (idempotent), or keep one that was too busy to stop."""
        try:
            return self.__m_thread.m_start(self.m_restart_stream)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_stop(self) -> ServiceResult[bool]:
        """Join the thread within two seconds; the engine stays loaded."""
        try:
            return self.__m_thread.m_stop(DenoiseConstants.WORKER_JOIN_S)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_is_running(self) -> bool:
        """Return True while the thread lives."""
        try:
            return self.__m_thread.m_is_running()
        except Exception:
            return False
        finally:
            pass

    def m_close_engine(self) -> bool:
        """Unload the model; only while stopped."""
        try:
            if self.m_is_running() or self.__m_engine is None:
                return False
            engine, self.__m_engine = self.__m_engine, None
            return engine.m_close()
        except Exception:
            return False
        finally:
            pass
