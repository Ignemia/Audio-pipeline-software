"""Off-audio-thread denoiser: ring, 48 kHz resampler, hop framer, one engine, output ring."""

import threading
import time
from collections import deque
from collections.abc import Callable

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import AudioThreadPriority, InferenceConstants
from src.dsp_math import MonoHopFramer, SpscRingBuffer, StreamingResampler
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants as C
from src.dsp_nodes.denoise.denoise_engine import DenoiseEngine
from src.dsp_nodes.denoise.enums import DenoiseHealth
from src.dsp_nodes.denoise.late_hop_monitor import LateHopMonitor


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
            self.__m_monitor: LateHopMonitor = LateHopMonitor()
            self.__m_input: SpscRingBuffer = SpscRingBuffer(C.RING_CAPACITY)
            self.__m_output: SpscRingBuffer = SpscRingBuffer(C.RING_CAPACITY)
            self.__m_marks: SpscRingBuffer = SpscRingBuffer(C.RING_CAPACITY)
            self.__m_drained: np.ndarray = np.zeros(C.RING_CAPACITY, np.float32)
            self.__m_mark_block: np.ndarray = np.zeros(C.MAX_BLOCK_SAMPLES, np.float32)
            self.__m_mark_hop: np.ndarray = np.zeros(
                4 * self.HOP + C.RATE_MARGIN_SAMPLES, np.float32
            )
            self.__m_to_model: StreamingResampler = StreamingResampler()
            self.__m_to_host: StreamingResampler = StreamingResampler()
            self.__m_framer: MonoHopFramer = MonoHopFramer(self.HOP)
            self.__m_hop_in: np.ndarray = np.zeros(self.HOP, np.float32)
            self.__m_hop_out: np.ndarray = np.zeros(self.HOP, np.float32)
            self.__m_host_rate: int = self.RATE
            self.__m_wanted_stream: int = 0
            self.__m_done_stream: int = 0
            self.__m_paused: bool = True
            self.__m_position: int = 0
            self.__m_base: int = 0
            self.__m_missing: bool = False
            self.__m_missed: int = 0
            self.__m_seen_missed: int = 0
            self.__m_hop_ok: bool = True
            self.__m_clear_model: bool = True
            self.__m_fault: bool = False
            self.__m_restarts: deque[float] = deque(maxlen=C.MAX_RESTARTS)
            self.__m_thread: threading.Thread | None = None
            self.__m_stop: threading.Event = threading.Event()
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
                return ServiceResult.s_Err(C.MSG_STILL_RUNNING, StatusCode.ERROR, False)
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
                return ServiceResult.s_Err(C.MSG_STILL_RUNNING, StatusCode.ERROR, False)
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
            return LateHopMonitor()
        finally:
            pass

    @staticmethod
    def s_FilterDelay(resampler: StreamingResampler) -> float:
        """Return the exact delay of a resampler in its input samples."""
        try:
            if resampler.m_is_identity():
                return 0.0
            phases = resampler.m_get_ratio()[0]
            return resampler.m_get_group_delay_samples() + 0.5 * (1.0 - 1.0 / phases)
        except Exception:
            return 0.0
        finally:
            pass

    def m_get_core_delay(self) -> int:
        """Return the engine's and resamplers' delay in samples of the audio device."""
        try:
            if self.__m_engine is None:
                return 0
            inside = self.__m_engine.m_get_core_latency_samples() + self.s_FilterDelay(
                self.__m_to_host
            )
            return round(
                inside * self.__m_host_rate / self.RATE + self.s_FilterDelay(self.__m_to_model)
            )
        except Exception:
            return 0
        finally:
            pass

    def m_get_lag(self, block: int, stability_ms: float) -> int:
        """Return how far behind the input the output is read, so that it is ready in time."""
        try:
            hop = -(-self.HOP * self.__m_host_rate // self.RATE)
            margin = 0 if self.__m_to_model.m_is_identity() else C.RATE_MARGIN_SAMPLES
            stability = round(stability_ms * self.__m_host_rate / 1000.0)
            return hop + max(block, hop) + stability + margin
        except Exception:
            return 0
        finally:
            pass

    def m_restart_stream(self, clear_model: bool = True) -> bool:
        """Audio thread: forget everything queued; the next block starts a new stream.

        clear_model False keeps what the model has learned about the room noise.
        """
        try:
            self.__m_clear_model = self.__m_clear_model or clear_model
            self.__m_wanted_stream += 1
            self.__m_paused = True
            self.__m_missing = False
            if not self.m_is_running():
                self.__m_begin_stream()
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_begin_stream(self) -> bool:
        """Worker side of m_restart_stream."""
        try:
            wanted = self.__m_wanted_stream
            self.__m_input.m_skip(self.__m_input.m_available_read())
            self.__m_framer.m_reset()
            self.__m_to_model.m_reset()
            self.__m_to_host.m_reset()
            clear, self.__m_clear_model = self.__m_clear_model, False
            if clear and self.__m_engine is not None:
                self.__m_engine.m_reset()
            self.__m_done_stream = wanted
            return True
        except Exception:
            return False
        finally:
            pass

    def m_push(self, buf: np.ndarray, n: int) -> int:
        """Audio thread: queue one block; 0 while a new stream is being prepared."""
        try:
            if self.__m_wanted_stream != self.__m_done_stream:
                return 0
            if self.__m_paused:
                self.__m_base = self.__m_output.m_get_write_position()
                self.__m_output.m_skip_to(self.__m_base)
                self.__m_marks.m_skip_to(self.__m_base)
                self.__m_position = 0
                self.__m_paused = False
            if self.__m_input.m_available_write() < n:
                self.m_restart_stream()
                self.__m_missing = True
                return 0
            self.__m_position += n
            return self.__m_input.m_write(buf[:n])
        except Exception:
            return 0
        finally:
            pass

    def m_pull(self, out: np.ndarray, n: int, lag: int) -> int:
        """Audio thread: write the block that is lag samples old; returns its usable length."""
        try:
            start = self.__m_position - n - lag
            if self.__m_paused or start < 0:
                return 0
            target = self.__m_base + start
            ready = min(n, self.__m_output.m_get_write_position() - target)
            self.__m_output.m_skip_to(target)
            self.__m_marks.m_skip_to(target)
            if ready <= 0:
                self.__m_missing = True
                self.__m_missed += 1
                return 0
            marks = self.__m_mark_block[:ready]
            self.__m_output.m_read_into(out[:ready])
            self.__m_marks.m_read_into(marks)
            self.__m_missing = ready < n
            if self.__m_missing:
                self.__m_missed += 1
            return ready if marks.min() > 0.0 else int(marks.argmin())
        except Exception:
            return 0
        finally:
            pass

    def m_step_sync(self, buf: np.ndarray, n: int) -> int:
        """Offline and tests: push and run inline; returns the hops run."""
        try:
            self.m_push(buf, n)
            return self.__m_drain()
        except Exception:
            return 0
        finally:
            pass

    def __m_drain(self) -> int:
        """Run every complete hop that is queued."""
        try:
            if self.__m_wanted_stream != self.__m_done_stream:
                self.__m_begin_stream()
                return 0
            count = self.__m_input.m_available_read()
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
        except Exception:
            self.__m_fault = True  # the thread must survive
            return 0
        finally:
            pass

    def __m_run_hop(self) -> bool:
        """Clean one hop, mark it good or bad, and restart a dead engine."""
        try:
            engine = self.__m_engine
            if engine is None:
                return False
            began = time.perf_counter()
            good = engine.m_process_hop(self.__m_hop_in, self.__m_hop_out)
            spent_ms = (time.perf_counter() - began) * 1000.0
            good = good and bool(np.isfinite(self.__m_hop_out).all())
            if not good:
                self.__m_hop_out.fill(0.0)
            samples = self.__m_hop_out
            if not self.__m_to_host.m_is_identity():
                samples = self.__m_to_host.m_process(samples)
            marks = self.__m_mark_hop[: samples.shape[0]]
            marks.fill(1.0 if good else 0.0)
            self.__m_marks.m_write(marks)  # before the audio: the reader trusts the audio position
            self.__m_output.m_write(samples)
            late = not good or self.__m_missed != self.__m_seen_missed
            self.__m_seen_missed = self.__m_missed
            self.__m_monitor.m_record(spent_ms, late)
            self.__m_hop_ok = good
            if good:
                self.__m_fault = False
            elif not engine.m_is_alive():
                self.__m_restart_engine(engine)
            return good
        except Exception as exc:
            raise RuntimeError(f"Denoise hop failed: {exc}") from exc
        finally:
            pass

    def __m_restart_engine(self, engine: DenoiseEngine) -> bool:
        """Start the same model again, a limited number of times per minute."""
        try:
            now = self.__m_clock()
            full = len(self.__m_restarts) == C.MAX_RESTARTS
            if full and now - self.__m_restarts[0] < C.RESTART_WINDOW_S:
                self.__m_fault = True
                return False
            self.__m_restarts.append(now)
            engine.m_close()
            started = engine.m_start().m_is_ok()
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
            while not self.__m_stop.is_set():
                waiting = self.__m_wanted_stream != self.__m_done_stream
                if self.__m_drain() == 0 and not waiting:
                    time.sleep(C.WORKER_IDLE_S)
            return True
        except Exception:
            return False
        finally:
            priority.m_restore()

    def m_start(self) -> ServiceResult[bool]:
        """Start the thread (idempotent), or keep one that was too busy to stop."""
        try:
            if self.__m_stop.is_set() and self.__m_thread is not None:
                self.__m_stop.clear()
                self.__m_thread.join(C.WORKER_LEAVE_S)  # it may have been leaving already
            if self.m_is_running():
                return ServiceResult.s_Ok(True, "")
            self.m_restart_stream()
            self.__m_stop.clear()
            self.__m_thread = threading.Thread(
                target=self.__m_thread_main, name=C.WORKER_THREAD_NAME, daemon=True
            )
            self.__m_thread.start()
            return ServiceResult.s_Ok(True, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_stop(self) -> ServiceResult[bool]:
        """Join the thread within two seconds; the engine stays loaded."""
        try:
            self.__m_stop.set()
            if self.__m_thread is not None:
                self.__m_thread.join(C.WORKER_JOIN_S)
            if self.m_is_running():
                return ServiceResult.s_Err(C.MSG_STILL_RUNNING, StatusCode.ERROR, False)
            self.__m_thread = None
            return ServiceResult.s_Ok(True, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_is_running(self) -> bool:
        """Return True while the thread lives."""
        try:
            return self.__m_thread is not None and self.__m_thread.is_alive()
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
