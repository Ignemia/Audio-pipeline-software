"""Manages event-driven WASAPI loopback capture and lock-free ASRC synchronization."""

import threading
import time

import numpy as np

from src.audio.i_loopback_stream import ILoopbackStream
from src.audio.i_loopback_stream_factory import ILoopbackStreamFactory
from src.audio.loopback_device_info import LoopbackDeviceInfo
from src.audio.loopback_diagnostics import LoopbackDiagnostics
from src.audio.loopback_reference_service.utils import (
    Audio_Prime_Drift_If_Ready,
    Audio_Pull_Periodic_Resampled,
    Audio_Pull_Unperiodic_Compat,
    Audio_Resolve_Friendly_Name,
    Audio_Resolve_Qpc_Timestamp,
)
from src.audio.spsc_ring_buffer import SpscRingBuffer
from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.audio.wasapi_loopback_stream_factory import WasapiLoopbackStreamFactory
from src.dsp_core import DspBaseConstants, ServiceResult, StatusCode
from src.dsp_math import (
    ClockDriftController,
    DspConstants,
    LevelMeter,
    PacketTimingDll,
    VariableRateResampler,
)
from src.win32 import AudioThreadPriority


class LoopbackReferenceService:
    """Manages event-driven WASAPI loopback capture and lock-free consumer-pull ASRC sync."""

    def __init__(
        self,
        factory: ILoopbackStreamFactory | None = None,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        block_size: int = DspBaseConstants.DEFAULT_BUFFER_SIZE,
    ) -> None:
        """Initialize loopback factory, ring buffer, DLL, drift PI, and scratch buffers."""
        try:
            self.__m_factory: ILoopbackStreamFactory = (
                factory if factory is not None else WasapiLoopbackStreamFactory()
            )
            self.__m_target_sample_rate: int = sample_rate
            self.__m_block_size: int = block_size
            self.__m_src_sample_rate: int = sample_rate
            self.m_ring: SpscRingBuffer = SpscRingBuffer(
                capacity=WasapiLoopbackConstants.RING_CAPACITY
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
            self.__m_var_resampler: VariableRateResampler = VariableRateResampler(
                src_rate=sample_rate, dst_rate=sample_rate
            )
            self.__m_src_scratch: np.ndarray = np.zeros(
                WasapiLoopbackConstants.SRC_SCRATCH_INIT_CAPACITY, dtype=np.float32
            )
            self.__m_lock: threading.RLock = threading.RLock()
            self.__m_stream: ILoopbackStream | None = None
            self.m_thread: threading.Thread | None = None
            self.m_stop_event: threading.Event = threading.Event()
            self.m_enabled: bool = False
            self.__m_periodic_mode: bool = False
            self.__m_packet_frames: int = block_size
            self.__m_drift_unit_frames: int = block_size
            self.m_pkt_seq: int = 0
            self.__m_consumed_pkt_seq: int = 0
            self.m_latest_pkt_snap: tuple[int, int, float, bool] = (
                0,
                0,
                DspConstants.ZERO,
                False,
            )
            self.__m_qpc_offset_anchored: bool = False
            self.__m_qpc_to_local_offset_s: float = DspConstants.ZERO
            self.__m_underrun_count: int = 0
            self.__m_hard_skip_count: int = 0
            self.__m_discontinuity_count: int = 0
            self.__m_active_endpoint: str = WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID
            self.__m_active_device_name: str = WasapiLoopbackConstants.DEFAULT_FRIENDLY_NAME
            self.__m_has_signal: bool = False
            self.__m_last_level_dbfs: float = DspBaseConstants.SILENCE_DBFS
        except Exception as exc:
            raise RuntimeError(f"Failed initializing LoopbackReferenceService: {exc}") from exc
        finally:
            pass

    def m_list_devices(self) -> list[LoopbackDeviceInfo]:
        """Return render endpoints eligible for loopback reference."""
        try:
            return self.__m_factory.m_list_render_devices()
        except Exception:
            return []
        finally:
            pass

    def m_is_enabled(self) -> bool:
        """Return True when loopback capture is armed."""
        try:
            return self.m_enabled
        except Exception:
            return False
        finally:
            pass

    def m_get_active_endpoint_id(self) -> str:
        """Return currently configured speaker endpoint ID or 'default'."""
        try:
            return self.__m_active_endpoint
        except Exception:
            return WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID
        finally:
            pass

    def m_get_active_device_name(self) -> str:
        """Return friendly name of active loopback speaker device."""
        try:
            return self.__m_active_device_name
        except Exception:
            return WasapiLoopbackConstants.DEFAULT_FRIENDLY_NAME
        finally:
            pass

    def m_get_loopback_level_dbfs(self) -> float:
        """Return most recent loopback RMS level in dBFS."""
        try:
            return self.__m_last_level_dbfs
        except Exception:
            return DspBaseConstants.SILENCE_DBFS
        finally:
            pass

    def m_has_live_signal(self) -> bool:
        """Return True if non-silent speaker audio was recently captured."""
        try:
            return self.__m_has_signal
        except Exception:
            return False
        finally:
            pass

    def __m_reset_sync_state(self, src_rate: int, period_frames: int) -> bool:
        """Configure DLL, PI drift controller, and Smith-Gossett ASRC for rate/period."""
        try:
            self.__m_src_sample_rate = max(DspBaseConstants.MIN_SAMPLE_RATE, src_rate)
            self.__m_periodic_mode = period_frames > 0
            self.__m_packet_frames = period_frames if period_frames > 0 else self.__m_block_size
            self.__m_drift_unit_frames = self.__m_block_size
            self.m_pkt_seq = 0
            self.__m_consumed_pkt_seq = 0
            self.m_latest_pkt_snap = (0, 0, DspConstants.ZERO, False)
            self.__m_qpc_offset_anchored = False
            self.__m_qpc_to_local_offset_s = DspConstants.ZERO
            self.__m_underrun_count = 0
            self.__m_hard_skip_count = 0
            self.__m_discontinuity_count = 0
            self.m_ring.m_reset()
            self.__m_var_resampler.m_configure(
                src_rate=self.__m_src_sample_rate, dst_rate=self.__m_target_sample_rate
            )
            self.__m_timing_dll.m_configure(
                sample_rate=self.__m_src_sample_rate, packet_frames=self.__m_packet_frames
            )
            self.__m_drift_ctrl.m_configure(
                src_rate=self.__m_src_sample_rate,
                dst_rate=self.__m_target_sample_rate,
                unit_frames=self.__m_drift_unit_frames,
                packet_frames=self.__m_packet_frames,
            )
            return True
        except Exception:
            return False
        finally:
            pass

    def m_update_sample_rate(self, sample_rate: int, block_size: int) -> bool:
        """Update DSP sample rate and block size cleanly without racing capture thread."""
        try:
            with self.__m_lock:
                self.__m_target_sample_rate = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
                self.__m_block_size = max(WasapiLoopbackConstants.MIN_BLOCK_SIZE, block_size)
                was_enabled = self.m_enabled
                active_endpoint = self.__m_active_endpoint
                if was_enabled:
                    self.m_stop()
                    self.m_set_target_device(endpoint_id=active_endpoint, enabled=True)
                    return True
                src_rate = (
                    self.__m_stream.m_get_native_sample_rate()
                    if self.__m_stream is not None
                    else self.__m_target_sample_rate
                )
                period_frames = (
                    self.__m_stream.m_get_device_period_frames()
                    if self.__m_stream is not None
                    else 0
                )
                self.__m_reset_sync_state(src_rate=src_rate, period_frames=period_frames)
                return True
        except Exception:
            return False
        finally:
            pass

    def m_set_target_device(
        self,
        endpoint_id: str = WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID,
        enabled: bool = True,
    ) -> ServiceResult[bool]:
        """Start, retarget, or stop WASAPI loopback capture safely."""
        try:
            clean_id = (
                endpoint_id.strip()
                if endpoint_id and endpoint_id.strip()
                else WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID
            )
            with self.__m_lock:
                if not enabled:
                    self.m_stop()
                    self.__m_active_endpoint = clean_id
                    self.__m_active_device_name = Audio_Resolve_Friendly_Name(
                        self.__m_factory.m_list_render_devices(), clean_id
                    )
                    return ServiceResult.s_Ok(True, WasapiLoopbackConstants.MSG_LOOPBACK_UPDATED)
                if (
                    self.m_enabled
                    and self.__m_active_endpoint == clean_id
                    and self.__m_stream is not None
                ):
                    return ServiceResult.s_Ok(True, WasapiLoopbackConstants.MSG_LOOPBACK_UPDATED)

                self.m_stop()
                open_res = self.__m_factory.m_open_loopback(clean_id)
                stream = open_res.m_get_data()
                self.__m_active_endpoint = clean_id
                self.__m_active_device_name = Audio_Resolve_Friendly_Name(
                    self.__m_factory.m_list_render_devices(), clean_id
                )
                if open_res.m_is_err() or stream is None:
                    self.m_enabled = False
                    self.__m_has_signal = False
                    self.__m_last_level_dbfs = DspBaseConstants.SILENCE_DBFS
                    return ServiceResult.s_Err(
                        open_res.m_get_message(), code=StatusCode.ERROR, data=False
                    )

                self.__m_reset_sync_state(
                    src_rate=stream.m_get_native_sample_rate(),
                    period_frames=stream.m_get_device_period_frames(),
                )
                self.__m_stream = stream
                self.m_enabled = True
                self.__m_has_signal = False
                self.__m_last_level_dbfs = DspBaseConstants.SILENCE_DBFS
                self.m_stop_event.clear()
                stream.m_start()
                self.m_thread = threading.Thread(
                    target=self.__m_capture_loop,
                    name=WasapiLoopbackConstants.THREAD_NAME,
                    daemon=True,
                )
                self.m_thread.start()
                return ServiceResult.s_Ok(True, WasapiLoopbackConstants.MSG_LOOPBACK_UPDATED)
        except Exception as exc:
            return ServiceResult.s_Err(f"Loopback retarget failed: {exc}", data=False)
        finally:
            pass

    def __m_capture_loop(self) -> int:
        """Capture source-rate loopback packets and publish timing snapshots to ring."""
        packets_processed = 0
        priority = AudioThreadPriority()
        try:
            priority.m_raise()
            while not self.m_stop_event.is_set():
                stream = self.__m_stream
                if stream is None:
                    break
                if stream.m_is_event_driven():
                    stream.m_wait_for_packet(WasapiLoopbackConstants.EVENT_WAIT_TIMEOUT_MS)
                    if self.m_stop_event.is_set():
                        break
                pkt = stream.m_read_packet(WasapiLoopbackConstants.MAX_PACKET_FRAMES)
                n_frames = pkt.m_frame_count()
                if n_frames > 0:
                    self.m_ring.m_write(pkt.m_samples)
                    (
                        ts_s,
                        self.__m_qpc_offset_anchored,
                        self.__m_qpc_to_local_offset_s,
                    ) = Audio_Resolve_Qpc_Timestamp(
                        pkt, self.__m_qpc_offset_anchored, self.__m_qpc_to_local_offset_s
                    )
                    self.m_pkt_seq += 1
                    is_disc = pkt.m_is_discontinuity and self.m_pkt_seq > 1
                    self.m_latest_pkt_snap = (self.m_pkt_seq, n_frames, ts_s, is_disc)
                    self.__m_has_signal = (
                        False
                        if pkt.m_is_silent
                        else LevelMeter.s_Peak(pkt.m_samples)
                        > WasapiLoopbackConstants.SIGNAL_PEAK_THRESHOLD
                    )
                    packets_processed += 1
                elif not stream.m_is_event_driven():
                    time.sleep(WasapiLoopbackConstants.CAPTURE_POLL_SLEEP_S)
            return packets_processed
        except Exception:
            return packets_processed
        finally:
            priority.m_restore()

    def __m_ingest_producer_timing(self) -> int:
        """Consume any new producer timing snapshot safely on the DSP worker thread."""
        try:
            snap_seq, n_frames, ts_s, is_disc = self.m_latest_pkt_snap
            if snap_seq != self.__m_consumed_pkt_seq and n_frames > 0:
                self.__m_consumed_pkt_seq = snap_seq
                if is_disc:
                    self.__m_discontinuity_count += 1
                self.__m_timing_dll.m_update(
                    timestamp_s=ts_s, packet_frames=n_frames, discontinuity=is_disc
                )
                return 1
            return 0
        except Exception:
            return 0
        finally:
            pass

    def __m_read_periodic_asrc(self, dst: np.ndarray, count: int, now_s: float) -> bool:
        """Pull clock-drift-compensated loopback block via Adriaensen DLL/PI + ASRC."""
        try:
            if not self.__m_drift_ctrl.m_is_primed():
                primed, self.__m_drift_unit_frames = Audio_Prime_Drift_If_Ready(
                    self.m_ring,
                    self.__m_drift_ctrl,
                    self.__m_timing_dll,
                    self.__m_src_sample_rate,
                    self.__m_target_sample_rate,
                    self.__m_drift_unit_frames,
                    self.__m_packet_frames,
                    count,
                    now_s,
                )
                if not primed:
                    dst[:count] = DspConstants.ZERO
                    self.__m_last_level_dbfs = DspBaseConstants.SILENCE_DBFS
                    self.__m_has_signal = False
                    return False

            ok, underrun, hard_skip, self.__m_src_scratch = Audio_Pull_Periodic_Resampled(
                self.m_ring,
                self.__m_var_resampler,
                self.__m_drift_ctrl,
                self.__m_timing_dll,
                self.__m_src_scratch,
                dst,
                count,
                now_s,
                self.__m_packet_frames,
            )
            if underrun:
                self.__m_underrun_count += 1
            if hard_skip:
                self.__m_hard_skip_count += 1
            if not ok:
                self.__m_last_level_dbfs = DspBaseConstants.SILENCE_DBFS
                self.__m_has_signal = False
                return False

            self.__m_last_level_dbfs = LevelMeter.s_RmsDbfs(dst[:count])
            active = LevelMeter.s_Peak(dst[:count]) > WasapiLoopbackConstants.SIGNAL_PEAK_THRESHOLD
            self.__m_has_signal = active
            return active
        except Exception:
            dst[:count] = DspConstants.ZERO
            self.__m_has_signal = False
            return False
        finally:
            pass

    def m_read_aligned_block(
        self, dst: np.ndarray, count: int, now_s: float | None = None
    ) -> bool:
        """Strictly non-blocking lock-free pull of drift-corrected loopback samples."""
        try:
            if count <= 0:
                return False
            if not self.m_enabled:
                dst[:count] = DspConstants.ZERO
                self.__m_last_level_dbfs = DspBaseConstants.SILENCE_DBFS
                self.__m_has_signal = False
                return False

            self.__m_ingest_producer_timing()
            if self.__m_periodic_mode:
                t_now = time.perf_counter() if now_s is None else float(now_s)
                return self.__m_read_periodic_asrc(dst=dst, count=count, now_s=t_now)

            ok, self.__m_src_scratch = Audio_Pull_Unperiodic_Compat(
                self.m_ring,
                self.__m_var_resampler,
                self.__m_src_scratch,
                dst,
                count,
                self.__m_block_size,
            )
            if not ok:
                self.__m_last_level_dbfs = DspBaseConstants.SILENCE_DBFS
                self.__m_has_signal = False
                return False
            self.__m_last_level_dbfs = LevelMeter.s_RmsDbfs(dst[:count])
            active = LevelMeter.s_Peak(dst[:count]) > WasapiLoopbackConstants.SIGNAL_PEAK_THRESHOLD
            self.__m_has_signal = active
            return active
        except Exception:
            return False
        finally:
            pass

    def m_stop(self) -> bool:
        """Stop background loopback capture thread and release stream handles."""
        try:
            with self.__m_lock:
                self.m_enabled = False
                self.__m_has_signal = False
                self.__m_last_level_dbfs = DspBaseConstants.SILENCE_DBFS
                self.m_stop_event.set()
                if self.m_thread is not None and self.m_thread.is_alive():
                    self.m_thread.join(timeout=WasapiLoopbackConstants.STOP_JOIN_TIMEOUT_S)
                self.m_thread = None
                if self.__m_stream is not None:
                    self.__m_stream.m_close()
                    self.__m_stream = None
                self.m_ring.m_reset()
                self.__m_drift_ctrl.m_reset()
                self.__m_timing_dll.m_reset()
                self.__m_var_resampler.m_reset()
                return True
        except Exception:
            return False
        finally:
            pass

    def m_get_diagnostics(self) -> LoopbackDiagnostics:
        """Return non-intrusive diagnostic snapshot of drift, fill, and WASAPI flags."""
        try:
            stream = self.__m_stream
            return LoopbackDiagnostics(
                drift_ppm=self.__m_drift_ctrl.m_get_drift_ppm(),
                fill_ms=self.__m_drift_ctrl.m_get_fill_ms(),
                target_fill_ms=self.__m_drift_ctrl.m_get_target_fill_ms(),
                underrun_count=self.__m_underrun_count,
                hard_skip_count=self.__m_hard_skip_count,
                discontinuity_count=self.__m_discontinuity_count,
                event_driven=(stream.m_is_event_driven() if stream is not None else False),
                silent_keeper_active=(
                    stream.m_is_silent_keeper_active() if stream is not None else False
                ),
                primed=self.__m_drift_ctrl.m_is_primed(),
            )
        except Exception:
            return LoopbackDiagnostics()
        finally:
            pass

    def m_get_status_dict(self) -> dict[str, object]:
        """Serialize loopback capture state and clock-sync diagnostics for GET /api/state."""
        try:
            status: dict[str, object] = {
                WasapiLoopbackConstants.KEY_ENABLED: self.m_enabled,
                WasapiLoopbackConstants.KEY_ID: self.__m_active_endpoint,
                WasapiLoopbackConstants.KEY_NAME: self.__m_active_device_name,
                WasapiLoopbackConstants.KEY_HAS_SIGNAL: self.__m_has_signal,
                WasapiLoopbackConstants.KEY_LEVEL_DBFS: round(self.__m_last_level_dbfs, 2),
            }
            status.update(self.m_get_diagnostics().m_to_dict())
            return status
        except Exception:
            return {WasapiLoopbackConstants.KEY_ENABLED: False}
        finally:
            pass
