"""Drift-corrected server-side output stream feeding one playback device (Task 21-002A)."""

import math
import threading
import time
from collections.abc import Callable
from typing import Any

import numpy as np

from src.audio.i_audio_stream_factory import IAudioStreamFactory
from src.audio.i_managed_audio_stream import IManagedAudioStream
from src.audio.master_output_constants import MasterOutputConstants
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_math import (
    ConsumerPhaseFillEstimator,
    DspConstants,
    FillLevelDriftController,
    SpscRingBuffer,
    VariableRateResampler,
)


class HardwareOutputStreamService:
    """Streams mono DSP blocks into a device on its own clock via producer-side ASRC.

    The DSP worker calls m_push_block: a PI loop on the ring fill picks the resampling ratio once
    per block, the resampler renders the block in bounded chunks at that ratio and the result is
    written into an SPSC ring, so blocks of any length (a low-rate mic upsampled to the engine
    rate) are absorbed. The PortAudio callback only copies from the ring into every output channel
    (mono duplicated) and never allocates or blocks.

    Stability guards follow docs/dsp_research/loopback_clock_sync.md section 4. The callback primes
    once target + half a device period + half a push is queued and trims any excess, so the loop
    starts at its target. The integrator is held while unprimed (anti-windup), a ring over-filled
    past max(4096, 8 pushes), clamped below the ring capacity, is trimmed back in one step (hard
    skip), and the smoothed fill is re-seeded after every underrun or hard skip.
    """

    def __init__(
        self, stream_factory: IAudioStreamFactory, clock: Callable[[], float] | None = None
    ) -> None:
        """Bind the stream factory and clock; pre-allocate ring, resampler and scratch buffers.

        clock (seconds, monotonic; default time.perf_counter) timestamps device reads for the
        sawtooth-free fill estimate; simulations and tests inject a virtual clock.
        """
        try:
            self.__m_factory: IAudioStreamFactory = stream_factory
            self.__m_clock: Callable[[], float] = clock if clock is not None else time.perf_counter
            self.__m_estimator: ConsumerPhaseFillEstimator = ConsumerPhaseFillEstimator()
            self.__m_read_seq: int = 0
            self.__m_read_time: float = DspConstants.ZERO
            self.__m_read_frames: int = 0
            self.__m_lock: threading.Lock = threading.Lock()
            self.__m_stream: IManagedAudioStream | None = None
            self.__m_ring: SpscRingBuffer = SpscRingBuffer(MasterOutputConstants.RING_CAPACITY)
            self.__m_resampler: VariableRateResampler = VariableRateResampler()
            self.__m_ctrl: FillLevelDriftController = FillLevelDriftController()
            self.__m_cb_scratch: np.ndarray = np.zeros(
                MasterOutputConstants.CALLBACK_SCRATCH_FRAMES, dtype=np.float32
            )
            self.__m_out_scratch: np.ndarray = np.zeros(
                MasterOutputConstants.PUSH_CHUNK_FRAMES * 2
                + MasterOutputConstants.OUT_SCRATCH_MARGIN,
                dtype=np.float32,
            )
            self.__m_active: bool = False
            self.__m_primed: bool = False
            self.__m_target: int = 1
            self.__m_rate: int = 0
            self.__m_last_push: int = 0
            self.__m_hard_skips: int = 0
            self.__m_dropped_blocks: int = 0
            self.__m_seen_events: int = 0
            self.__m_out_acc: float = DspConstants.ZERO
            self.__m_device_name: str = ""
            self.__m_device_index: int = -1
            self.__m_state: str = MasterOutputConstants.STATE_NONE
            self.__m_message: str = ""
            self.__m_retryable: bool = False
            self.__m_stop_checks: int = 0
        except Exception as exc:
            raise RuntimeError(f"Failed initializing HardwareOutputStreamService: {exc}") from exc
        finally:
            pass

    def m_open(
        self, device_index: int, device_name: str, sample_rate: int, block_size: int
    ) -> ServiceResult[bool]:
        """(Re)open the stream on device_index at the engine rate; closes any previous stream.

        The device stream asks for HOST_PERIOD_FRAMES (0): WASAPI then calls back once per device
        period, so `frames` is the real period the priming level needs (a 128-frame request is
        split into bursts of about four callbacks per 10 ms period).
        """
        try:
            with self.__m_lock:
                self.__m_close_locked()
                self.__m_device_name = device_name
                self.__m_device_index = device_index
                self.__m_rate = sample_rate
                self.__m_target = self.c_TargetFill(sample_rate, block_size)
                self.__m_stop_checks = 0
                self.__m_ctrl.m_configure(sample_rate, float(self.__m_target))
                self.__m_estimator.m_configure(sample_rate)
                self.__m_read_frames = 0
                self.__m_resampler.m_configure(sample_rate, sample_rate)
                req_cap = SpscRingBuffer.c_NextPowerOfTwo(
                    max(
                        MasterOutputConstants.RING_CAPACITY,
                        block_size * MasterOutputConstants.RING_BLOCK_MULTIPLIER,
                    )
                )
                if self.__m_ring.m_get_capacity() != req_cap:
                    self.__m_ring = SpscRingBuffer(req_cap)
                else:
                    self.__m_ring.m_reset()
                self.__m_out_acc = DspConstants.ZERO
                self.__m_primed = False
                self.__m_last_push = 0
                self.__m_hard_skips = 0
                self.__m_dropped_blocks = 0
                self.__m_seen_events = 0
                res = self.__m_factory.m_open_output_stream(
                    device_index,
                    sample_rate,
                    MasterOutputConstants.HOST_PERIOD_FRAMES,
                    MasterOutputConstants.OUTPUT_CHANNELS,
                    self.m_audio_callback,
                )
                stream = res.m_get_data()
                if res.m_is_err() or stream is None:
                    return self.__m_fail_locked(res.m_get_message())
                if not stream.m_start():
                    stream.m_close()
                    return self.__m_fail_locked("Output stream failed to start")
                self.__m_stream = stream
                self.__m_active = True
                self.__m_state = MasterOutputConstants.STATE_STREAMING
                self.__m_message = MasterOutputConstants.MSG_OPENED
                self.__m_retryable = False
                return ServiceResult.s_Ok(True, MasterOutputConstants.MSG_OPENED)
        except Exception as exc:
            return ServiceResult.s_Err(f"Failed opening output: {exc}", StatusCode.ERROR, False)
        finally:
            pass

    @staticmethod
    def c_TargetFill(sample_rate: int, block_size: int) -> int:
        """Return the ring fill target in samples: max(block_size, TARGET_FILL_MS at the rate)."""
        try:
            ms_fill = sample_rate * MasterOutputConstants.TARGET_FILL_MS / DspConstants.MS_PER_SEC
            return max(block_size, int(ms_fill))
        except Exception as exc:
            raise RuntimeError(f"Failed computing output fill target: {exc}") from exc
        finally:
            pass

    def __m_fail_locked(self, message: str) -> ServiceResult[bool]:
        """Record a retryable open failure (lock held) and return the failure result."""
        try:
            self.__m_active = False
            self.__m_retryable = True
            self.__m_state = MasterOutputConstants.STATE_ERROR
            self.__m_message = message
            return ServiceResult.s_Err(self.__m_message, StatusCode.ERROR, False)
        except Exception:
            return ServiceResult.s_Err("Output stream error", StatusCode.ERROR, False)
        finally:
            pass

    def __m_close_locked(self) -> bool:
        """Stop and close the current stream (lock held)."""
        try:
            self.__m_active = False
            stream = self.__m_stream
            self.__m_stream = None
            if stream is not None:
                stream.m_stop()
                stream.m_close()
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_set_idle(
        self, device_name: str, state: str, message: str, retryable: bool = False
    ) -> bool:
        """Close any stream and record device_name with a non-streaming state and message."""
        try:
            with self.__m_lock:
                self.__m_close_locked()
                self.__m_retryable = retryable
                self.__m_device_name = device_name
                self.__m_device_index = -1
                self.__m_rate = 0
                self.__m_state = state
                self.__m_message = message
            return True
        except Exception:
            return False
        finally:
            pass

    def m_close(self) -> bool:
        """Close the stream and return to the None state."""
        try:
            return self.__m_set_idle(
                "", MasterOutputConstants.STATE_NONE, MasterOutputConstants.MSG_CLOSED
            )
        except Exception:
            return False
        finally:
            pass

    def m_set_missing(self, device_name: str) -> bool:
        """Close any stream and report that the saved device is not present."""
        try:
            return self.__m_set_idle(
                device_name,
                MasterOutputConstants.STATE_MISSING,
                f"Device '{device_name}' not found",
            )
        except Exception:
            return False
        finally:
            pass

    def m_set_error(self, device_name: str, message: str, retryable: bool = False) -> bool:
        """Close any stream and report that device_name cannot be used, with the reason."""
        try:
            return self.__m_set_idle(
                device_name, MasterOutputConstants.STATE_ERROR, message, retryable
            )
        except Exception:
            return False
        finally:
            pass

    def m_check_stream(self) -> bool:
        """Turn a stream the device stopped on its own into a retryable error; True if it did.

        Only a confirmed stop counts: the stream must read inactive on STOPPED_CONFIRM_CHECKS
        consecutive calls (one failed PortAudio/COM query also reads inactive); an active read
        resets the count. Then the dead stream is closed outside the audio callback and the
        device name kept, so pushes stop and the reconnect pass re-opens it (unplugged, disabled,
        taken over). Called only by the reconnect pass, never by the status getter. The device is
        asked without the lock: m_push_block drops its block while the lock is taken.
        """
        try:
            stream = self.__m_stream
            if stream is None or stream.m_is_active():
                self.__m_stop_checks = 0
                return False
            with self.__m_lock:
                if stream is not self.__m_stream:
                    return False
                self.__m_stop_checks += 1
                if self.__m_stop_checks < MasterOutputConstants.STOPPED_CONFIRM_CHECKS:
                    return False
                self.__m_stop_checks = 0
                self.__m_close_locked()
                self.__m_state = MasterOutputConstants.STATE_ERROR
                self.__m_message = MasterOutputConstants.MSG_STREAM_STOPPED
                self.__m_retryable = True
                return True
        except Exception:
            return False
        finally:
            pass

    def m_is_retryable(self) -> bool:
        """Return True when a reconnect should re-open this sink (open failed or stream stopped)."""
        try:
            return self.__m_retryable
        except Exception:
            return False
        finally:
            pass

    def m_is_active(self) -> bool:
        """Return True while a stream is open and accepting blocks."""
        try:
            return self.__m_active
        except Exception:
            return False
        finally:
            pass

    def m_is_open_on(self, device_index: int, sample_rate: int, block_size: int) -> bool:
        """Return True while a running stream on device_index at sample_rate has the fill target
        block_size implies, so an engine buffer change re-opens it with the new target.
        """
        try:
            stream = self.__m_stream
            return (
                self.__m_active
                and stream is not None
                and self.__m_device_index == device_index
                and self.__m_rate == sample_rate
                and self.__m_target == self.c_TargetFill(sample_rate, block_size)
                and stream.m_is_active()
            )
        except Exception:
            return False
        finally:
            pass

    def m_push_block(self, block: np.ndarray) -> int:
        """DSP worker: resample block by the PI ratio in bounded chunks; return samples queued.

        The worker never waits: a block that meets a taken lock is dropped and counted.
        """
        locked = False
        try:
            if not self.__m_active or block is None:
                return 0
            locked = self.__m_lock.acquire(blocking=False)
            if not locked:
                self.__m_dropped_blocks += 1
                return 0
            if not self.__m_active:
                return 0
            total = int(block.shape[0])
            if total <= 0:
                return 0
            events = self.__m_ring.m_get_underrun_count() + self.__m_hard_skips
            if events != self.__m_seen_events:
                self.__m_seen_events = events
                self.__m_ctrl.m_reseed_fill()
            self.__m_last_push = total
            ratio = (
                self.__m_ctrl.m_update(self.__m_estimate_fill(), total)
                if self.__m_primed
                else self.__m_ctrl.m_get_hold_ratio()
            )
            chunks = math.ceil(total / MasterOutputConstants.PUSH_CHUNK_FRAMES)
            step = math.ceil(total / chunks)
            queued = 0
            for start in range(0, total, step):
                queued += self.__m_render_locked(block[start : start + step], ratio)
            return queued
        except Exception:
            return 0
        finally:
            if locked:
                self.__m_lock.release()

    def __m_estimate_fill(self) -> float:
        """Return the sawtooth-free ring fill (KD-010), consistent with the last device read.

        The callback bumps __m_read_seq to odd before it reads and to even after it has published
        the read time and length, so a fill sampled between two equal even values belongs to that
        read. After READ_SEQ_ATTEMPTS failed snapshots the raw fill is used.
        """
        try:
            ring = self.__m_ring
            for _ in range(MasterOutputConstants.READ_SEQ_ATTEMPTS):
                seq = self.__m_read_seq
                if seq % 2:
                    continue
                fill = ring.m_available_read()
                read_time = self.__m_read_time
                read_frames = self.__m_read_frames
                if seq == self.__m_read_seq:
                    return self.__m_estimator.m_estimate(
                        fill, self.__m_clock(), read_time, read_frames
                    )
            return float(ring.m_available_read())
        except Exception:
            return float(self.__m_ring.m_available_read())
        finally:
            pass

    def __m_render_locked(self, src: np.ndarray, ratio: float) -> int:
        """Render one chunk (at most PUSH_CHUNK_FRAMES) at ratio into the ring (lock held)."""
        try:
            self.__m_out_acc += float(src.shape[0]) / ratio
            out_n = min(int(self.__m_out_acc), int(self.__m_out_scratch.shape[0]))
            self.__m_out_acc -= float(out_n)
            if out_n <= 0:
                return 0
            done = self.__m_resampler.m_synthesize_into(src, self.__m_out_scratch, out_n, ratio)
            return self.__m_ring.m_write(self.__m_out_scratch[:done])
        except Exception:
            return 0
        finally:
            pass

    def __m_emergency_limit(self, frames: int, push: int, level: int) -> int:
        """Return the ring fill above which the callback hard-skips back to level.

        base = frames + max(EMERGENCY_MIN_FRAMES, EMERGENCY_PUSH_FACTOR * push) is clamped to
        ceiling = capacity - push, so the ring trims while the next push still fits instead of
        overrunning (base alone exceeds the 16384-sample ring once push >= ~2048). It never drops
        below floor = level + push + frames: the normal peak seen by a callback is the priming level
        plus one push, and one device period covers pushes landing in a burst, so a healthy
        stream never false-triggers. floor wins only when a push is too long for the ring.
        """
        try:
            base = frames + max(
                MasterOutputConstants.EMERGENCY_MIN_FRAMES,
                MasterOutputConstants.EMERGENCY_PUSH_FACTOR * push,
            )
            ceiling = self.__m_ring.m_get_capacity() - push
            return max(min(base, ceiling), level + push + frames)
        except Exception:
            return self.__m_ring.m_get_capacity()
        finally:
            pass

    def m_audio_callback(
        self, outdata: np.ndarray, frames: int, time_info: object, status: object
    ) -> bool:
        """PortAudio callback: copy queued mono into every channel; silence until primed.

        Priming waits for target + (frames + last push) / 2 and trims any excess to exactly that
        level, the mean pre-push fill then sits at target. A ring over-filled past the emergency
        limit is trimmed to the same level (hard skip). Returns True when queued audio was played
        (sounddevice ignores the value).
        """
        try:
            _ = (time_info, status)
            ring = self.__m_ring
            if frames > self.__m_cb_scratch.shape[0]:
                outdata.fill(DspConstants.ZERO)
                return False
            push = self.__m_last_push
            level = self.__m_target + (frames + push) // 2
            avail = ring.m_available_read()
            if not self.__m_primed and avail < level:
                outdata.fill(DspConstants.ZERO)
                return False
            self.__m_read_seq += 1
            if not self.__m_primed:
                ring.m_skip(avail - level)
                self.__m_primed = True
            elif avail > self.__m_emergency_limit(frames, push, level):
                ring.m_skip(avail - level)
                self.__m_hard_skips += 1
            mono = self.__m_cb_scratch[:frames]
            short = ring.m_available_read() < frames
            ring.m_read_into(mono)
            self.__m_read_time = self.__m_clock()
            self.__m_read_frames = frames
            self.__m_read_seq += 1
            for channel in range(int(outdata.shape[1])):
                outdata[:frames, channel] = mono
            if short:
                self.__m_primed = False
            return True
        except Exception:
            if self.__m_read_seq % 2:
                self.__m_read_seq += 1
            outdata.fill(DspConstants.ZERO)
            return False
        finally:
            pass

    def m_get_status_dict(self) -> dict[str, Any]:
        """Return device, state, drift, fill, xrun counters and retryable for the API.

        Read-only: a streaming sink whose stream reads inactive is reported as error /
        MSG_STREAM_STOPPED and retryable, but stays open until the reconnect pass confirms the
        stop (m_check_stream), so one failed device query never closes a healthy stream.
        """
        try:
            state, message, retryable = self.__m_state, self.__m_message, self.__m_retryable
            stream = self.__m_stream
            # a stream that was closed or replaced during the question did not stop on its own
            stopped = stream is not None and not stream.m_is_active() and stream is self.__m_stream
            if stopped and state == MasterOutputConstants.STATE_STREAMING:
                state = MasterOutputConstants.STATE_ERROR
                message = MasterOutputConstants.MSG_STREAM_STOPPED
                retryable = True
            return {
                MasterOutputConstants.KEY_DEVICE: self.__m_device_name,
                MasterOutputConstants.KEY_DEVICE_INDEX: self.__m_device_index,
                MasterOutputConstants.KEY_STATE: state,
                MasterOutputConstants.KEY_MESSAGE: message,
                MasterOutputConstants.KEY_RETRYABLE: retryable,
                MasterOutputConstants.KEY_DRIFT_PPM: round(self.__m_ctrl.m_get_drift_ppm(), 2),
                MasterOutputConstants.KEY_FILL_MS: round(self.__m_ctrl.m_get_fill_ms(), 2),
                MasterOutputConstants.KEY_DEVICE_LATENCY_MS: (
                    round(stream.m_get_latency_ms(), 2) if stream is not None else DspConstants.ZERO
                ),
                MasterOutputConstants.KEY_UNDERRUNS: self.__m_ring.m_get_underrun_count(),
                MasterOutputConstants.KEY_OVERRUNS: self.__m_ring.m_get_overrun_count(),
                MasterOutputConstants.KEY_HARD_SKIPS: self.__m_hard_skips,
                MasterOutputConstants.KEY_DROPPED_BLOCKS: self.__m_dropped_blocks,
            }
        except Exception:
            return {MasterOutputConstants.KEY_STATE: MasterOutputConstants.STATE_ERROR}
        finally:
            pass
