"""Brings the sound of the engine into the clock of one playback device."""

import math
import time
from collections.abc import Callable

import numpy as np

from src.audio.master_output_constants import MasterOutputConstants
from src.audio.output_cut_fader import OutputCutFader
from src.dsp_core import DspBaseConstants, DspErrorText, TimeUnitConstants
from src.dsp_math import (
    ConsumerPhaseFillEstimator,
    DspConstants,
    FillLevelDriftController,
    RingBufferConstants,
    SpscRingBuffer,
    VariableRateResampler,
)


class DriftCorrectedOutputFeed:
    """Resamples mono DSP blocks into a ring that the callback of a playback device empties.

    The DSP worker calls m_push_block: a PI loop on the ring fill picks the resampling ratio once
    per block, the resampler renders the block in bounded chunks at that ratio and the result is
    written into an SPSC ring, so blocks of any length (a low-rate mic upsampled to the engine
    rate) are absorbed. The PortAudio callback only copies from the ring into every output channel
    (mono duplicated) and never allocates or blocks.

    Stability guards follow docs/dsp_research/loopback_clock_sync.md section 4. The callback primes
    once target + half a device period + half a push is queued and trims any excess, so the loop
    starts at its target. The integrator is held while unprimed (anti-windup), a ring over-filled
    past max(4096, 8 pushes), clamped below the ring capacity, is trimmed back in one step (hard
    skip), and the smoothed fill is re-seeded after every underrun or hard skip. OutputCutFader
    turns the cuts this makes in the sound into short blends.

    Nothing here is locked: m_configure is allowed only while no block is pushed and no callback
    runs, which the owner of the device sees to.

    The buffer of the device has holes of its own: when a callback comes later than that buffer
    lasts, the device has played silence in between and tells nobody. Such a gap is counted.

    A block or callback that ends by an exception is counted and its text kept; neither is logged
    here, because both run on threads that must not wait.
    """

    def __init__(self, clock: Callable[[], float] | None = None) -> None:
        """Pre-allocate ring, resampler and scratch buffers.

        clock (seconds, monotonic; default time.perf_counter) timestamps device reads for the
        sawtooth-free fill estimate; simulations and tests inject a virtual clock.
        """
        try:
            self.__m_clock: Callable[[], float] = clock if clock is not None else time.perf_counter
            self.__m_estimator: ConsumerPhaseFillEstimator = ConsumerPhaseFillEstimator()
            self.__m_read_seq: int = 0
            self.__m_read_time: float = DspConstants.ZERO
            self.__m_read_frames: int = 0
            self.__m_ring: SpscRingBuffer = SpscRingBuffer(MasterOutputConstants.RING_CAPACITY)
            self.__m_resampler: VariableRateResampler = VariableRateResampler()
            self.__m_ctrl: FillLevelDriftController = FillLevelDriftController()
            self.__m_cuts: OutputCutFader = OutputCutFader(DspBaseConstants.DEFAULT_SAMPLE_RATE)
            self.__m_callback_scratch: np.ndarray = np.zeros(
                MasterOutputConstants.CALLBACK_SCRATCH_FRAMES, dtype=np.float32
            )
            self.__m_out_scratch: np.ndarray = np.zeros(
                MasterOutputConstants.PUSH_CHUNK_FRAMES * 2
                + MasterOutputConstants.OUT_SCRATCH_MARGIN,
                dtype=np.float32,
            )
            self.__m_primed: bool = False
            self.__m_target: int = 1
            self.__m_last_push: int = 0
            self.__m_hard_skips: int = 0
            self.__m_device_buffer_s: float = DspConstants.ZERO  # 0.0: unknown
            self.__m_device_holes: int = 0
            self.__m_failed_blocks: int = 0  # written by the DSP worker only
            self.__m_failed_callbacks: int = 0  # written by the device callback only
            self.__m_last_error: str = ""
            self.__m_seen_events: int = 0
            self.__m_out_acc: float = DspConstants.ZERO
        except Exception as exc:
            raise RuntimeError(f"Failed initializing DriftCorrectedOutputFeed: {exc}") from exc
        finally:
            pass

    def m_configure(self, sample_rate: int, block_size: int) -> bool:
        """Start empty and unprimed for a device at sample_rate and engine blocks of block_size."""
        try:
            self.__m_target = self.s_TargetFill(sample_rate, block_size)
            self.__m_ctrl.m_configure(sample_rate, float(self.__m_target))
            self.__m_estimator.m_configure(sample_rate)
            self.__m_read_frames = 0
            self.__m_resampler.m_configure(sample_rate, sample_rate)
            self.__m_cuts = OutputCutFader(sample_rate)
            frames = self.__m_target * RingBufferConstants.BLOCK_MULTIPLIER  # never below a block
            self.__m_ring = SpscRingBuffer.s_Ensure(
                self.__m_ring, max(MasterOutputConstants.RING_CAPACITY, frames)
            )
            self.__m_ring.m_reset()
            self.__m_out_acc = DspConstants.ZERO
            self.__m_primed = False
            self.__m_last_push = 0
            self.__m_hard_skips = 0
            self.__m_device_buffer_s = DspConstants.ZERO
            self.__m_device_holes = 0
            self.__m_failed_blocks = 0
            self.__m_failed_callbacks = 0
            self.__m_last_error = ""
            self.__m_seen_events = 0
            return True
        except Exception as exc:
            raise RuntimeError(f"Output feed cannot be prepared: {exc}") from exc
        finally:
            pass

    def m_set_device_buffer(self, buffer_ms: float) -> bool:
        """Take how long the open device plays from its own buffer; before its first callback."""
        try:
            self.__m_device_buffer_s = buffer_ms / TimeUnitConstants.MS_PER_SEC
            return self.__m_device_buffer_s > DspConstants.ZERO
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_TargetFill(sample_rate: int, block_size: int) -> int:
        """Return the ring fill target in samples: max(block_size, TARGET_FILL_MS at the rate)."""
        try:
            target_ms = MasterOutputConstants.TARGET_FILL_MS
            ms_fill = sample_rate * target_ms / TimeUnitConstants.MS_PER_SEC
            return max(block_size, int(ms_fill))
        except Exception as exc:
            raise RuntimeError(f"Failed computing output fill target: {exc}") from exc
        finally:
            pass

    def m_push_block(self, block: np.ndarray) -> int:
        """DSP worker: resample block by the PI ratio in bounded chunks; return samples queued.

        A failure is counted (m_get_failed_blocks) and returns 0.
        """
        try:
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
                queued += self.__m_render(block[start : start + step], ratio)
            return queued
        except Exception as exc:
            self.__m_failed_blocks += 1
            self.__m_last_error = DspErrorText.s_Format(exc.__cause__ or exc)
            return 0
        finally:
            pass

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

    def __m_render(self, src: np.ndarray, ratio: float) -> int:
        """Render one chunk (at most PUSH_CHUNK_FRAMES) at ratio into the ring."""
        try:
            self.__m_out_acc += float(src.shape[0]) / ratio
            out_n = min(int(self.__m_out_acc), int(self.__m_out_scratch.shape[0]))
            self.__m_out_acc -= float(out_n)
            if out_n <= 0:
                return 0
            done = self.__m_resampler.m_synthesize_into(src, self.__m_out_scratch, out_n, ratio)
            return self.__m_ring.m_write(self.__m_out_scratch[:done])
        except Exception:
            raise  # m_push_block counts the block as failed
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

    def __m_is_hole(self, gap_s: float) -> bool:
        """Return True when the device ran dry in the time between two callbacks."""
        try:
            return DspConstants.ZERO < self.__m_device_buffer_s < gap_s
        except Exception:
            return False
        finally:
            pass

    def __m_play_silence(self, outdata: np.ndarray, frames: int) -> bool:
        """Nothing is ready to be played: end a running fade-out, then stay silent."""
        try:
            if not self.__m_cuts.m_is_active():
                outdata.fill(DspConstants.ZERO)
                return False
            mono = self.__m_callback_scratch[:frames]
            mono.fill(DspConstants.ZERO)
            self.__m_cuts.m_play(mono)
            self.__m_fill_channels(outdata, mono)
            return False
        except Exception:
            raise  # m_audio_callback counts it and plays silence
        finally:
            pass

    def __m_fill_channels(self, outdata: np.ndarray, mono: np.ndarray) -> bool:
        """Copy mono into every channel of the device."""
        try:
            for channel in range(int(outdata.shape[1])):
                outdata[: mono.shape[0], channel] = mono
            return True
        except Exception:
            raise
        finally:
            pass

    def m_audio_callback(
        self, outdata: np.ndarray, frames: int, time_info: object, status: object
    ) -> bool:
        """PortAudio callback: copy queued mono into every channel; silence until primed.

        Priming waits for target + (frames + last push) / 2 and trims any excess to exactly that
        level, the mean pre-push fill then sits at target. A ring over-filled past the emergency
        limit is trimmed to the same level (hard skip), once a running blend has ended. Returns
        True when queued audio was played (sounddevice ignores the value).
        """
        try:
            _ = (time_info, status)
            ring = self.__m_ring
            if frames > self.__m_callback_scratch.shape[0]:
                raise ValueError(MasterOutputConstants.MSG_PERIOD_TOO_LONG)
            push = self.__m_last_push
            level = self.__m_target + (frames + push) // 2
            avail = ring.m_available_read()
            if not self.__m_primed and avail < level:
                return self.__m_play_silence(outdata, frames)
            self.__m_read_seq += 1
            is_continued = self.__m_primed  # the callback before this one played to its end
            if not is_continued:
                ring.m_skip(avail - level)
                self.__m_cuts.m_begin()
                self.__m_primed = True
            elif (
                avail > self.__m_emergency_limit(frames, push, level)
                and not self.__m_cuts.m_is_active()
            ):
                self.__m_cuts.m_skip(ring, avail - level)
                self.__m_hard_skips += 1
            mono = self.__m_callback_scratch[:frames]
            played = ring.m_read_into(mono)
            read_time = self.__m_clock()
            if is_continued and self.__m_is_hole(read_time - self.__m_read_time):
                self.__m_device_holes += 1
            self.__m_read_time = read_time
            self.__m_read_frames = frames
            self.__m_read_seq += 1
            if played < frames:
                self.__m_primed = False
                self.__m_cuts.m_break_off(mono, played)
            else:
                self.__m_cuts.m_play(mono)
            self.__m_fill_channels(outdata, mono)
            return True
        except Exception as exc:
            if self.__m_read_seq % 2:
                self.__m_read_seq += 1
            outdata.fill(DspConstants.ZERO)
            self.__m_failed_callbacks += 1
            self.__m_last_error = DspErrorText.s_Format(exc.__cause__ or exc)
            return False
        finally:
            pass

    def m_get_target_fill(self) -> int:
        """Return the ring fill in samples the loop holds."""
        try:
            return self.__m_target
        except Exception:
            return 1
        finally:
            pass

    def m_get_drift_ppm(self) -> float:
        """Return the clock difference of engine and device."""
        try:
            return self.__m_ctrl.m_get_drift_ppm()
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    def m_get_fill_ms(self) -> float:
        """Return the smoothed fill of the ring in ms."""
        try:
            return self.__m_ctrl.m_get_fill_ms()
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    def m_get_underruns(self) -> int:
        """Return how often the device found too little sound."""
        try:
            return self.__m_ring.m_get_underrun_count()
        except Exception:
            return 0
        finally:
            pass

    def m_get_overruns(self) -> int:
        """Return how often the ring was full."""
        try:
            return self.__m_ring.m_get_overrun_count()
        except Exception:
            return 0
        finally:
            pass

    def m_get_hard_skips(self) -> int:
        """Return how often an over-filled ring was trimmed."""
        try:
            return self.__m_hard_skips
        except Exception:
            return 0
        finally:
            pass

    def m_get_device_holes(self) -> int:
        """Return how often the device ran dry because a callback came too late."""
        try:
            return self.__m_device_holes
        except Exception:
            return 0
        finally:
            pass

    def m_get_failed_blocks(self) -> int:
        """Return how many pushed blocks ended by an exception."""
        try:
            return self.__m_failed_blocks
        except Exception:
            return 0
        finally:
            pass

    def m_get_failed_callbacks(self) -> int:
        """Return how many device callbacks ended by an exception and played silence."""
        try:
            return self.__m_failed_callbacks
        except Exception:
            return 0
        finally:
            pass

    def m_get_last_error(self) -> str:
        """Return the text of the last failed block or callback; empty when none failed."""
        try:
            return self.__m_last_error
        except Exception:
            return ""
        finally:
            pass
