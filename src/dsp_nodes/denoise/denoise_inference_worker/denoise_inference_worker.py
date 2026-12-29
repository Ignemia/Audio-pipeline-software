"""Off-audio-thread denoiser: ring, 48 kHz resampler, hop framer, one engine, output ring."""

import time
from collections.abc import Callable

import numpy as np

from src.common import WorkerThread
from src.dsp_core import (
    DspEventCode,
    DspLog,
    ServiceResult,
    StatusCode,
    TimeUnitConstants,
)
from src.dsp_inference import InferenceConstants
from src.dsp_math import (
    DspUnitConverter,
    LateHopMonitor,
    MonoHopFramer,
    ResampledHopSource,
    SpscRingBuffer,
    StreamingResampler,
)
from src.dsp_nodes.denoise.aligned_output_ring import AlignedOutputRing
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.denoise_engine import DenoiseEngine
from src.dsp_nodes.denoise.engine_restart_limiter import EngineRestartLimiter
from src.dsp_nodes.denoise.enums import DenoiseHealth
from src.win32 import AudioThreadPriority


class DenoiseInferenceWorker:
    """The audio thread only calls m_push, m_pull and m_restart_stream; none of them waits.

    When the input ring overflows (the engine stood still for more than a second) the stream starts
    afresh, and also after an error that lost samples. The worker thread only reports that one: the
    restart belongs to the audio thread.
    """

    RATE: int = InferenceConstants.SAMPLE_RATE
    HOP: int = InferenceConstants.HOP_SAMPLES

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        """clock times the restart limit."""
        try:
            self.__m_limiter: EngineRestartLimiter = EngineRestartLimiter(clock)
            self.__m_engine: DenoiseEngine | None = None
            self.__m_on_restart: Callable[[], bool] | None = None
            self.__m_monitor: LateHopMonitor = LateHopMonitor(
                DenoiseConstants.LATE_WINDOW_HOPS, DenoiseConstants.BUSY_PERCENTILE
            )
            self.__m_input: SpscRingBuffer = SpscRingBuffer(DenoiseConstants.RING_CAPACITY)
            self.__m_output: AlignedOutputRing = AlignedOutputRing(
                DenoiseConstants.MAX_HOPS_PER_MODEL_HOP * self.HOP
                + DenoiseConstants.RATE_MARGIN_SAMPLES
            )
            self.__m_drained: np.ndarray = np.zeros(DenoiseConstants.RING_CAPACITY, np.float32)
            self.__m_to_model: StreamingResampler = StreamingResampler()
            self.__m_to_host: StreamingResampler = StreamingResampler()
            self.__m_framer: MonoHopFramer = MonoHopFramer(self.HOP)
            self.__m_source: ResampledHopSource = ResampledHopSource(
                self.__m_to_model, self.__m_framer
            )
            self.__m_hop_in: np.ndarray = np.zeros(self.HOP, np.float32)
            self.__m_hop_out: np.ndarray = np.zeros(self.HOP, np.float32)
            self.__m_host_rate: int = self.RATE
            self.__m_wanted_stream: int = 0
            self.__m_done_stream: int = 0
            self.__m_broken_stream: int = -1  # the worker lost samples of it; m_push restarts
            self.__m_stream_start: int = 0  # where the wanted stream begins in the input ring
            self.__m_hop_ok: bool = True
            self.__m_clear_model: bool = True
            self.__m_start_up_samples: float = 0  # still to come from a model that began afresh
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
            self.__m_limiter.m_clear()
            self.__m_hop_ok = True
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
            inside = self.__m_count_start_up(self.__m_engine)
            before = self.__m_to_model.m_get_group_delay_samples()
            return round(inside * self.__m_host_rate / self.RATE + before)
        except Exception:
            return 0
        finally:
            pass

    def __m_count_start_up(self, engine: DenoiseEngine) -> float:
        """Return how many 48 kHz samples leave a fresh engine before its first input is through."""
        try:
            behind = self.__m_to_host.m_get_group_delay_samples()
            return engine.m_get_core_latency_samples() + behind
        except Exception as exc:
            raise RuntimeError(f"Denoise delay is unknown: {exc}") from exc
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
            self.__m_output.m_restart(self.m_get_core_delay() if is_mid_voice else 0)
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
            if clear and self.__m_engine is not None and not self.__m_engine.m_reset():
                # this also runs inline on the audio thread, so an event and no log call
                DspLog.s_RtEvent(DspEventCode.MODEL_RESET_FAILED, DenoiseConstants.LOG_SLOT)
            self.__m_output.m_begin_stream()
            self.__m_hop_ok = True  # a late hop of the old stream says nothing about this one
            self.__m_start_up_samples = 0  # m_pull skips what a new stream has to skip
            self.__m_done_stream = wanted
            return True
        except Exception:
            return False
        finally:
            pass

    def m_push(self, buf: np.ndarray, sample_count: int) -> int:
        """Audio thread: queue one block, also while the engine prepares a new stream."""
        try:
            is_full = self.__m_input.m_available_write() < sample_count
            if is_full or self.__m_broken_stream == self.__m_wanted_stream:
                self.m_restart_stream(clear_model=False, is_mid_voice=True)
                self.__m_output.m_report_lost_input()
            if is_full:
                return 0
            self.__m_output.m_advance(sample_count)
            return self.__m_input.m_write(buf[:sample_count])
        except Exception:
            return 0
        finally:
            pass

    def m_pull(self, out: np.ndarray, sample_count: int, lag: int) -> int:
        """Audio thread: write the block that is lag samples old; returns its usable length."""
        try:
            if self.__m_wanted_stream != self.__m_done_stream:
                return 0
            return self.__m_output.m_pull(out, sample_count, lag)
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
        """Run every complete hop that is queued; a stream that lost samples waits for m_push."""
        try:
            count = self.__m_input.m_available_read()  # first: later blocks may be a new stream
            if self.__m_wanted_stream != self.__m_done_stream:
                self.__m_begin_stream()
                return 0
            if count <= 0 or self.__m_broken_stream == self.__m_done_stream:
                return 0
            samples = self.__m_drained[:count]
            self.__m_input.m_read_into(samples)
            hops = 0
            for _ in self.__m_source.m_hops(samples, self.__m_hop_in):
                self.__m_run_hop()
                hops += 1
            return hops
        except Exception as exc:
            self.__m_broken_stream = self.__m_done_stream  # the output is no longer in line
            self.__m_limiter.m_report_failure(exc)  # the thread must survive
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
            good = self.__m_pass_start_up(engine) and good
            self.__m_write_hop(good)
            self.__m_account_hop(good, spent_ms)
            if not good and not engine.m_is_alive():
                self.__m_restart_engine(engine)
            return good
        except Exception as exc:
            raise RuntimeError(f"Denoise hop failed: {exc}") from exc
        finally:
            pass

    def __m_pass_start_up(self, engine: DenoiseEngine) -> bool:
        """Return False for the hops that a model gives out before its first input is through.

        The fail policy plays then: this silence must not replace the voice.
        """
        try:
            is_through = self.__m_start_up_samples <= 0
            self.__m_start_up_samples = max(0, self.__m_start_up_samples - self.HOP)
            if engine.m_has_forgotten_stream():  # counts from the next hop on
                self.__m_start_up_samples = self.__m_count_start_up(engine)
            return is_through
        except Exception as exc:
            raise RuntimeError(f"Denoise start-up failed: {exc}") from exc
        finally:
            pass

    def __m_infer_hop(self, engine: DenoiseEngine) -> tuple[bool, float]:
        """Run the model; return whether the hop is usable (silence if not) and its time in ms.

        The silence of a hop that raised keeps its place, so all later ones stay in time. The model
        may not have heard it: what it still holds from before would come late and is not played.
        """
        began = 0.0
        try:
            began = time.perf_counter()
            good = engine.m_process_hop(self.__m_hop_in, self.__m_hop_out)
            spent_ms = (time.perf_counter() - began) * TimeUnitConstants.MS_PER_SEC
            good = good and bool(np.isfinite(self.__m_hop_out).all())
            if not good:
                self.__m_hop_out.fill(0.0)
            return good, spent_ms
        except Exception as exc:
            self.__m_hop_out.fill(0.0)
            self.__m_limiter.m_report_failure(exc)
            self.__m_start_up_samples = self.HOP + self.__m_count_start_up(engine)
            return False, (time.perf_counter() - began) * TimeUnitConstants.MS_PER_SEC
        finally:
            pass

    def __m_write_hop(self, good: bool) -> bool:
        """Resample the cleaned hop and queue it with its good or bad marks."""
        try:
            samples = self.__m_hop_out
            if not self.__m_to_host.m_is_identity():
                samples = self.__m_to_host.m_process_shared(samples)
            if not self.__m_output.m_write(samples, good):
                raise RuntimeError("the output ring did not take the hop")
            return True
        except Exception as exc:
            raise RuntimeError(f"Denoise output failed: {exc}") from exc
        finally:
            pass

    def __m_account_hop(self, good: bool, spent_ms: float) -> bool:
        """Record the compute time and misses; a good hop clears the fault."""
        try:
            is_late = self.__m_output.m_has_new_misses()
            self.__m_monitor.m_record(spent_ms, is_late or not good)
            self.__m_hop_ok = good
            if good:
                self.__m_limiter.m_note_good_hop()
            return True
        except Exception as exc:
            raise RuntimeError(f"Denoise statistics failed: {exc}") from exc
        finally:
            pass

    def __m_restart_engine(self, engine: DenoiseEngine) -> bool:
        """Start the same model again, a limited number of times per minute."""
        try:
            if not self.__m_limiter.m_begin_restart():
                return False
            DspLog.s_Warning(DenoiseConstants.MSG_RESTARTING, DenoiseConstants.LOG_COMPONENT)
            engine.m_close()
            restarted = engine.m_start()
            started = restarted.m_is_ok()
            self.__m_limiter.m_end_restart(started)
            if not started:
                DspLog.s_Warning(restarted.m_get_message(), DenoiseConstants.LOG_COMPONENT)
            if started:
                self.__m_start_up_samples = self.__m_count_start_up(engine)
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
            if self.__m_limiter.m_is_fault():
                return DenoiseHealth.FAULT
            if self.__m_output.m_is_missing() or not self.__m_hop_ok:
                return DenoiseHealth.DRY
            return DenoiseHealth.RUNNING
        except Exception:
            return DenoiseHealth.FAULT
        finally:
            pass

    def __m_thread_main(self) -> bool:
        """Drain, and sleep a millisecond when nothing is queued."""
        priority: AudioThreadPriority | None = None
        try:
            priority = AudioThreadPriority()
            raised = priority.m_raise()
            if raised.m_is_err():
                DspLog.s_Warning(raised.m_get_message(), DenoiseConstants.LOG_COMPONENT)
            while self.__m_thread.m_begin_round():
                waiting = self.__m_wanted_stream != self.__m_done_stream
                if self.__m_drain() == 0 and not waiting:
                    time.sleep(DenoiseConstants.WORKER_IDLE_S)
            return True
        except Exception:
            return False
        finally:
            if priority is not None:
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
