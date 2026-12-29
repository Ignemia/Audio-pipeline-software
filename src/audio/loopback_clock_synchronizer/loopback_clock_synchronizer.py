"""Matches the clock of the captured speaker to the clock of the engine."""

import numpy as np

from src.audio.enums import LoopbackReadState
from src.audio.loopback_diagnostics import LoopbackDiagnostics
from src.audio.loopback_packet import LoopbackPacket
from src.audio.loopback_sync_constants import LoopbackSyncConstants
from src.audio.packet_timing_snapshot import PacketTimingSnapshot
from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.dsp_core import DspBaseConstants, ServiceResult
from src.dsp_math import (
    ClockDriftConstants,
    ClockDriftController,
    DspConstants,
    PacketTimingDll,
    ScratchBuffer,
    SpscRingBuffer,
    VariableRateResampler,
)


class LoopbackClockSynchronizer:
    """Takes speaker packets on the capture thread and gives engine blocks to the DSP worker.

    m_ingest belongs to the capture thread, m_read_block to the DSP worker; between them stand a
    lock-free ring and one frozen timing snapshot. m_configure and m_reset are for the owner,
    who first makes the worker stop reading.
    """

    def __init__(self, sample_rate: int, block_size: int) -> None:
        """Pre-allocate ring and scratch; both clocks start at sample_rate."""
        try:
            self.__m_ring: SpscRingBuffer = SpscRingBuffer(
                capacity=LoopbackSyncConstants.RING_CAPACITY
            )
            self.__m_timing_dll: PacketTimingDll = PacketTimingDll(
                sample_rate=sample_rate, packet_frames=block_size
            )
            self.__m_drift_ctrl: ClockDriftController = ClockDriftController(
                src_rate=sample_rate,
                dst_rate=sample_rate,
                unit_frames=block_size,
                packet_frames=block_size,
            )
            self.__m_resampler: VariableRateResampler = VariableRateResampler(
                src_rate=sample_rate, dst_rate=sample_rate
            )
            self.__m_scratch: np.ndarray = np.zeros(
                LoopbackSyncConstants.SRC_SCRATCH_INIT_CAPACITY, dtype=np.float32
            )
            self.__m_src_rate: int = sample_rate
            self.__m_dst_rate: int = sample_rate
            self.__m_packet_frames: int = block_size
            self.__m_unit_frames: int = block_size  # longest block read so far
            self.__m_consumed: PacketTimingSnapshot = PacketTimingSnapshot()
            self.__m_latest: PacketTimingSnapshot = PacketTimingSnapshot()
            self.__m_is_anchored: bool = False
            self.__m_qpc_offset_s: float = DspConstants.ZERO
            self.__m_underruns: int = 0
            self.__m_hard_skips: int = 0
            self.__m_discontinuities: int = 0
            self.__m_packet_errors: int = 0  # written by the capture thread only
            self.__m_timing_errors: int = 0  # written by the DSP worker only
        except Exception as exc:
            raise RuntimeError(f"Failed initializing LoopbackClockSynchronizer: {exc}") from exc
        finally:
            pass

    def m_configure(
        self, src_rate: int, dst_rate: int, block_size: int, packet_frames: int
    ) -> ServiceResult[bool]:
        """Start afresh for a speaker rate, an engine rate and the frames per packet.

        A rate that cannot be converted is an error: the reference would run at a wrong speed.
        """
        try:
            self.__m_src_rate = max(DspBaseConstants.MIN_SAMPLE_RATE, src_rate)
            self.__m_dst_rate = dst_rate
            self.__m_packet_frames = packet_frames if packet_frames > 0 else block_size
            self.__m_unit_frames = block_size
            self.__m_consumed = PacketTimingSnapshot()
            self.__m_latest = PacketTimingSnapshot()
            self.__m_is_anchored = False
            self.__m_qpc_offset_s = DspConstants.ZERO
            self.__m_underruns = 0
            self.__m_hard_skips = 0
            self.__m_discontinuities = 0
            self.__m_packet_errors = 0
            self.__m_timing_errors = 0
            self.__m_ring.m_reset()
            converter = self.__m_resampler.m_configure(
                src_rate=self.__m_src_rate, dst_rate=self.__m_dst_rate
            )
            if converter.m_is_err():
                return converter
            if not self.__m_timing_dll.m_configure(
                sample_rate=self.__m_src_rate, packet_frames=self.__m_packet_frames
            ):
                return ServiceResult.s_Err(WasapiLoopbackConstants.MSG_CLOCK_FAIL, data=False)
            return self.__m_configure_drift()
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{WasapiLoopbackConstants.MSG_CLOCK_FAIL}: {exc}", data=False
            )
        finally:
            pass

    def __m_configure_drift(self) -> ServiceResult[bool]:
        """Give the drift control the present rates and block lengths."""
        try:
            return self.__m_drift_ctrl.m_configure(
                src_rate=self.__m_src_rate,
                dst_rate=self.__m_dst_rate,
                unit_frames=self.__m_unit_frames,
                packet_frames=self.__m_packet_frames,
            )
        except Exception:
            raise
        finally:
            pass

    def m_reset(self) -> bool:
        """Forget queued sound and learned clocks; the counters stay for the status."""
        try:
            self.__m_ring.m_reset()
            self.__m_drift_ctrl.m_reset()
            self.__m_timing_dll.m_reset()
            self.__m_resampler.m_reset()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_ingest(self, packet: LoopbackPacket) -> bool:
        """Capture thread: queue one packet and publish its timing for the DSP worker.

        A packet that fails is counted for the status and returns False.
        """
        try:
            is_expected = packet.m_frame_count() > 0 and self.__m_ring.m_available_write() > 0
            if self.__m_ring.m_write(packet.m_samples) == 0 and is_expected:
                self.__m_packet_errors += 1  # not a full ring: its copy failed
            previous = self.__m_latest  # this thread is the only writer
            is_break = packet.m_is_discontinuity and previous.m_sequence > 0
            self.__m_latest = PacketTimingSnapshot(
                m_sequence=previous.m_sequence + 1,
                # Running totals: the worker may skip packets.
                m_frames=previous.m_frames + packet.m_frame_count(),
                m_timestamp_s=self.__m_stamp(packet),
                m_break_count=previous.m_break_count + int(is_break),
            )
            return True
        except Exception:
            self.__m_packet_errors += 1
            return False
        finally:
            pass

    def __m_stamp(self, packet: LoopbackPacket) -> float:
        """Return the capture time on the local clock; the hardware time is the steadier one."""
        try:
            if packet.m_qpc_ns <= 0 or packet.m_arrival_s <= DspConstants.ZERO:
                return packet.m_effective_timestamp_s()
            hardware_s = float(packet.m_qpc_ns) * WasapiLoopbackConstants.NS_TO_SEC
            drift_s = abs(hardware_s - self.__m_qpc_offset_s - packet.m_arrival_s)
            if not self.__m_is_anchored or drift_s > LoopbackSyncConstants.QPC_REANCHOR_DRIFT_S:
                self.__m_qpc_offset_s = hardware_s - packet.m_arrival_s
                self.__m_is_anchored = True
            return hardware_s - self.__m_qpc_offset_s
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    def __m_take_timing(self) -> bool:
        """DSP worker: feed the timing loop with the packets since the last block."""
        try:
            latest = self.__m_latest  # one frozen object: never torn
            last = self.__m_consumed
            if latest.m_sequence <= last.m_sequence or latest.m_frames <= last.m_frames:
                return False
            self.__m_consumed = latest
            self.__m_discontinuities += latest.m_break_count - last.m_break_count
            self.__m_timing_dll.m_update(
                latest.m_timestamp_s,
                latest.m_frames - last.m_frames,
                latest.m_break_count > last.m_break_count,
                packets=latest.m_sequence - last.m_sequence,
            )
            return True
        except Exception:
            self.__m_timing_errors += 1
            return False
        finally:
            pass

    def m_read_block(
        self, destination: np.ndarray, count: int, now_s: float
    ) -> LoopbackReadState:
        """DSP worker: fill count samples in engine time, or say why destination stays as it is."""
        try:
            self.__m_take_timing()
            if not self.__m_drift_ctrl.m_is_primed() and not self.__m_prime(count, now_s):
                return LoopbackReadState.PRIMING
            if not self.__m_convert_block(destination, count, now_s):
                return LoopbackReadState.UNDERRUN
            return LoopbackReadState.ACTIVE
        except Exception:
            raise
        finally:
            pass

    def __m_get_measured_packet_frames(self) -> int:
        """Return the frames per packet the timing loop saw, else the announced number."""
        try:
            measured = self.__m_timing_dll.m_get_packet_frames()
            return measured if measured > 0 else self.__m_packet_frames
        except Exception:
            return self.__m_packet_frames
        finally:
            pass

    def __m_prime(self, count: int, now_s: float) -> bool:
        """Start once enough sound is queued, trimmed to the level the drift control holds.

        A drift control that does not take a longer block stays unstarted; the next block tries
        again.
        """
        try:
            if count > self.__m_unit_frames:
                former_frames = self.__m_unit_frames
                self.__m_unit_frames = count
                if self.__m_configure_drift().m_is_err():
                    self.__m_unit_frames = former_frames
                    return False
            threshold = self.__m_drift_ctrl.m_get_prime_threshold_src()
            available = self.__m_ring.m_available_read()
            if not self.__m_timing_dll.m_is_initialized() or available < threshold:
                return False
            rate_scale = float(self.__m_dst_rate) / float(self.__m_src_rate)
            packet_frames = self.__m_get_measured_packet_frames()
            desired = round(
                (self.__m_drift_ctrl.m_get_target_fill_dst() / rate_scale)
                - self.__m_timing_dll.m_estimate_progress(now_s) * float(packet_frames)
            )
            if available > max(threshold, desired + (packet_frames // 2)):
                self.__m_ring.m_skip(available - max(threshold, desired))
            return self.__m_drift_ctrl.m_mark_primed(now_s)
        except Exception:
            raise
        finally:
            pass

    def __m_convert_block(self, destination: np.ndarray, count: int, now_s: float) -> bool:
        """Convert one block at the ratio of the drift control; False after an underrun."""
        try:
            ratio_correction = self.__m_drift_ctrl.m_update(
                avail_src=self.__m_ring.m_available_read(),
                resampler_queued_src=self.__m_resampler.m_get_queued_src_samples(),
                out_count=count,
                now_s=now_s,
                packet_progress=self.__m_timing_dll.m_estimate_progress(now_s),
                packet_frames=self.__m_timing_dll.m_get_packet_frames(),
            )
            needed = self.__m_resampler.m_needed_source_samples(count, ratio_correction)
            if self.__m_ring.m_available_read() < needed:
                self.__m_drift_ctrl.m_clear_primed()
                self.__m_resampler.m_reset()
                self.__m_underruns += 1
                return False
            self.__m_scratch = ScratchBuffer.s_Ensure(self.__m_scratch, needed)
            source = self.__m_scratch[:needed]
            if needed > 0:
                self.__m_ring.m_read_into(source)
            self.__m_resampler.m_synthesize_into(
                source, destination[:count], count, ratio_corr=ratio_correction
            )
            self.__m_skip_backlog(needed)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_skip_backlog(self, taken: int) -> bool:
        """Cut a queue the ratio can no longer shorten in time down to the start level.

        taken is what the block just read took out of the queue: the start level included it.
        """
        try:
            start_level = self.__m_drift_ctrl.m_get_prime_threshold_src()
            limit = max(
                round(ClockDriftConstants.EMERGENCY_START_LEVELS * start_level),
                round(LoopbackSyncConstants.BACKLOG_KEPT_S * self.__m_src_rate),
                ClockDriftConstants.EMERGENCY_HIGH_MULT * self.__m_get_measured_packet_frames(),
            )
            queued = self.__m_ring.m_available_read()
            if queued <= limit:
                return False
            self.__m_ring.m_skip(queued - max(0, start_level - taken))
            self.__m_hard_skips += 1
            return True
        except Exception:
            raise
        finally:
            pass

    def m_get_ring(self) -> SpscRingBuffer:
        """Return the buffer of captured speaker sound that waits for the engine."""
        try:
            return self.__m_ring
        except Exception as exc:
            raise RuntimeError(f"Loopback buffer unavailable: {exc}") from exc
        finally:
            pass

    def m_get_diagnostics(
        self,
        event_driven: bool = False,
        silent_keeper_active: bool = False,
        read_error_count: int = 0,
    ) -> LoopbackDiagnostics:
        """Return clocks, fill and counters, together with what the owner knows of the device."""
        try:
            return LoopbackDiagnostics(
                m_drift_ppm=self.__m_drift_ctrl.m_get_drift_ppm(),
                m_fill_ms=self.__m_drift_ctrl.m_get_fill_ms(),
                m_target_fill_ms=self.__m_drift_ctrl.m_get_target_fill_ms(),
                m_underrun_count=self.__m_underruns,
                m_hard_skip_count=self.__m_hard_skips,
                m_discontinuity_count=self.__m_discontinuities,
                m_event_driven=event_driven,
                m_silent_keeper_active=silent_keeper_active,
                m_primed=self.__m_drift_ctrl.m_is_primed(),
                m_read_error_count=read_error_count + self.__m_timing_errors,
                m_packet_error_count=self.__m_packet_errors,
            )
        except Exception:
            return LoopbackDiagnostics()
        finally:
            pass
