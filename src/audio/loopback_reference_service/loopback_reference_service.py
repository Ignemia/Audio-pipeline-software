"""Runs the speaker capture and hands its clock-matched sound to the DSP worker."""

import threading
import time
from functools import partial

import numpy as np

from src.audio.enums import LoopbackReadState
from src.audio.i_loopback_stream import ILoopbackStream
from src.audio.i_loopback_stream_factory import ILoopbackStreamFactory
from src.audio.i_reference_block_source import IReferenceBlockSource
from src.audio.loopback_capture_link import LoopbackCaptureLink
from src.audio.loopback_clock_synchronizer import LoopbackClockSynchronizer
from src.audio.loopback_device_info import LoopbackDeviceInfo
from src.audio.loopback_diagnostics import LoopbackDiagnostics
from src.audio.loopback_json_keys import LoopbackJsonKeys
from src.audio.loopback_reference_service.enums import LoopbackCaptureState
from src.audio.loopback_reference_service.utils import Audio_Resolve_Friendly_Name
from src.audio.loopback_sync_constants import LoopbackSyncConstants
from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.audio.wasapi_loopback_stream_factory import WasapiLoopbackStreamFactory
from src.diagnostics import LoggedFailure, RuntimeEventCategory, RuntimeLog
from src.dsp_core import DspBaseConstants, ServiceResult
from src.dsp_math import DspConstants, LevelMeter, SpscRingBuffer


class LoopbackReferenceService(IReferenceBlockSource):
    """Starts, retargets and stops the speaker capture; LoopbackClockSynchronizer fits its clock."""

    def __init__(
        self,
        factory: ILoopbackStreamFactory | None = None,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        block_size: int = DspBaseConstants.DEFAULT_BUFFER_SIZE,
    ) -> None:
        """Prepare a stopped capture for the engine rate and block size."""
        try:
            self.__m_factory: ILoopbackStreamFactory = (
                factory if factory is not None else WasapiLoopbackStreamFactory()
            )
            self.__m_target_sample_rate: int = sample_rate
            self.__m_block_size: int = block_size
            self.__m_clock: LoopbackClockSynchronizer = LoopbackClockSynchronizer(
                sample_rate=sample_rate, block_size=block_size
            )
            self.__m_lock: threading.RLock = threading.RLock()
            self.__m_link: LoopbackCaptureLink | None = None
            self.__m_capture_state: LoopbackCaptureState = LoopbackCaptureState.OFF
            self.__m_is_opening_late: bool = False  # then OPENING is shown as LOST
            self.__m_lost_reason: str = ""  # why the state is LOST
            self.__m_thread: threading.Thread | None = None
            self.__m_held_threads: tuple[threading.Thread, ...] = ()  # outlived their stop
            self.__m_held_until_s: float = 0.0  # when the next capture stops waiting for them
            self.__m_stop_event: threading.Event = threading.Event()
            self.__m_enabled: bool = False
            self.__m_active_endpoint: str = WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID
            self.__m_active_device_name: str = WasapiLoopbackConstants.DEFAULT_FRIENDLY_NAME
            self.__m_read_state: LoopbackReadState = LoopbackReadState.OFF
            self.__m_read_error_count: int = 0
            self.__m_last_level_dbfs: float = DspBaseConstants.SILENCE_DBFS
        except Exception as exc:
            raise RuntimeError(f"Failed initializing LoopbackReferenceService: {exc}") from exc
        finally:
            pass

    def m_list_devices(self) -> ServiceResult[list[LoopbackDeviceInfo]]:
        """Return the speakers that can be captured, or why they cannot be read."""
        try:
            listed = self.__m_factory.m_list_render_devices()
            if listed.m_is_err():
                raise RuntimeError(listed.m_get_message())
            return listed
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.DEVICE, WasapiLoopbackConstants.MSG_LIST_FAILED, data=[]
            )
        finally:
            pass

    def m_get_ring(self) -> SpscRingBuffer:
        """Return the buffer of captured speaker sound that waits for the engine."""
        try:
            return self.__m_clock.m_get_ring()
        except Exception as exc:
            raise RuntimeError(f"Loopback buffer unavailable: {exc}") from exc
        finally:
            pass

    def m_get_thread(self) -> threading.Thread | None:
        """Return the capture thread; None while no capture runs."""
        try:
            return self.__m_thread
        except Exception:
            return None
        finally:
            pass

    def m_is_enabled(self) -> bool:
        """Return True while the capture runs."""
        try:
            return self.__m_enabled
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

    def m_update_sample_rate(self, sample_rate: int, block_size: int) -> ServiceResult[bool]:
        """Take a new engine rate and block size; a running capture is opened again for them."""
        try:
            with self.__m_lock:
                self.__m_target_sample_rate = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
                self.__m_block_size = max(LoopbackSyncConstants.MIN_BLOCK_SIZE, block_size)
                if self.__m_thread is None:
                    return self.__m_clock.m_configure(
                        self.__m_target_sample_rate,
                        self.__m_target_sample_rate,
                        self.__m_block_size,
                        packet_frames=0,
                    )
                self.m_stop()
                return self.m_start_capture(self.__m_active_endpoint)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{WasapiLoopbackConstants.MSG_CLOCK_FAIL}: {exc}", data=False
            )
        finally:
            pass

    def m_start_capture(
        self, endpoint_id: str = WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID
    ) -> ServiceResult[bool]:
        """Capture this speaker; one that cannot be opened is retried until m_stop.

        While Windows still holds the thread of an earlier capture, the new one waits for its end,
        at most HELD_WAIT_MAX_S after its stop. The state is OPENING until the speaker answers, and
        LOST when it is late.
        """
        try:
            clean_id = (endpoint_id or "").strip() or WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID
            result = ServiceResult.s_Ok(True, WasapiLoopbackConstants.MSG_LOOPBACK_UPDATED)
            with self.__m_lock:
                if self.__m_enabled and self.__m_active_endpoint == clean_id:
                    return result

                self.m_stop()
                self.__m_active_endpoint = clean_id
                self.__m_held_threads = tuple(
                    held for held in self.__m_held_threads if held.is_alive()
                )
                self.__m_stop_event = threading.Event()  # a stuck old thread keeps its own, set one
                self.__m_link = LoopbackCaptureLink(
                    self.__m_factory,
                    clean_id,
                    self.__m_stop_event,
                    self.__m_clock.m_ingest,
                    partial(self.__m_go_live, self.__m_stop_event),
                    partial(self.__m_go_lost, self.__m_stop_event),
                )
                self.__m_thread = threading.Thread(
                    target=partial(
                        self.__m_run_alone,
                        self.__m_link,
                        self.__m_stop_event,
                        self.__m_held_threads,
                    ),
                    name=WasapiLoopbackConstants.THREAD_NAME,
                    daemon=True,
                )
                self.__m_is_opening_late = bool(self.__m_held_threads) and (
                    time.monotonic() < self.__m_held_until_s
                )
                self.__m_capture_state = LoopbackCaptureState.OPENING
                self.__m_thread.start()  # from here on it writes the state
                if self.__m_is_opening_late:
                    return ServiceResult.s_Err(WasapiLoopbackConstants.MSG_OPEN_SLOW, data=False)
                opened = self.__m_link.m_wait_for_first_open(
                    WasapiLoopbackConstants.OPEN_WAIT_TIMEOUT_S
                )
                self.__m_is_opening_late = True  # says nothing once the thread wrote its state
                return result if opened.m_is_ok() else opened
        except Exception as exc:
            self.__m_is_opening_late = True
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.DEVICE, WasapiLoopbackConstants.MSG_START_FAIL, data=False
            )
        finally:
            pass

    def __m_run_alone(
        self,
        link: LoopbackCaptureLink,
        stop_event: threading.Event,
        held_threads: tuple[threading.Thread, ...],
    ) -> int:
        """Capture thread: run the link after the held threads; 0 when stopped before that.

        A thread held for too long is left behind. That is safe: it has its own stop event, which
        is set, its own stream and its own COM apartment, so it only closes what it opened.
        """
        try:
            while any(held.is_alive() for held in held_threads):
                if time.monotonic() >= self.__m_held_until_s:
                    RuntimeLog.s_Warning(
                        WasapiLoopbackConstants.MSG_FORMER_HELD, RuntimeEventCategory.DEVICE
                    )
                    break
                if stop_event.wait(WasapiLoopbackConstants.REOPEN_WAIT_FIRST_S):
                    return 0
            return link.m_run()
        except Exception:
            raise
        finally:
            pass

    def __m_refresh_device_name(self) -> str:
        """Look up and store the friendly name of the chosen speaker."""
        try:
            speakers = self.__m_factory.m_list_render_devices().m_get_data() or []
            self.__m_active_device_name = Audio_Resolve_Friendly_Name(
                speakers, self.__m_active_endpoint
            )
            return self.__m_active_device_name
        except Exception:
            return self.__m_active_device_name
        finally:
            pass

    def __m_go_live(
        self, stop_event: threading.Event, stream: ILoopbackStream
    ) -> ServiceResult[bool]:
        """Start the clock matching afresh, then the stream; the error says why it cannot run.

        A thread that Windows held longer than m_stop waits finds its own stop_event set: it
        must not touch what the next capture uses, nor report itself as running.
        """
        try:
            self.__m_refresh_device_name()
            if stop_event.is_set():
                return ServiceResult.s_Err(WasapiLoopbackConstants.MSG_START_FAIL, data=False)
            matched = self.__m_clock.m_configure(
                src_rate=stream.m_get_native_sample_rate(),
                dst_rate=self.__m_target_sample_rate,
                block_size=self.__m_block_size,
                packet_frames=stream.m_get_device_period_frames(),
            )
            if matched.m_is_err():
                return matched
            self.__m_publish_silence(LoopbackReadState.OFF)
            if not stream.m_start() or stop_event.is_set():
                return ServiceResult.s_Err(WasapiLoopbackConstants.MSG_START_FAIL, data=False)
            self.__m_lost_reason = ""
            self.__m_capture_state = LoopbackCaptureState.RUNNING
            self.__m_enabled = True
            RuntimeLog.s_Info(
                WasapiLoopbackConstants.MSG_CAPTURE_RUNNING,
                RuntimeEventCategory.DEVICE,
                device=self.__m_active_device_name,
            )
            return ServiceResult.s_Ok(True)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{WasapiLoopbackConstants.MSG_START_FAIL}: {exc}", data=False
            )
        finally:
            pass

    def __m_go_lost(self, stop_event: threading.Event, reason: str) -> bool:
        """Give the DSP worker silence from now on and report the lost speaker once."""
        try:
            if stop_event.is_set():  # Windows held this thread: the state is the next one's now
                return False
            self.__m_enabled = False
            self.__m_publish_silence(LoopbackReadState.OFF)
            if self.__m_capture_state != LoopbackCaptureState.RUNNING:  # never ran: name unknown
                self.__m_refresh_device_name()
                if stop_event.is_set():  # stopped while Windows was asked for the name
                    return False
            self.__m_lost_reason = reason
            self.__m_capture_state = LoopbackCaptureState.LOST
            return RuntimeLog.s_Warning(
                WasapiLoopbackConstants.MSG_CAPTURE_LOST,
                RuntimeEventCategory.DEVICE,
                device=self.__m_active_device_name,
                reason=reason,
            )
        except Exception:
            return False
        finally:
            pass

    def __m_publish_silence(self, reason: LoopbackReadState) -> LoopbackReadState:
        """Show why the DSP worker gets silence, and return it."""
        try:
            self.__m_last_level_dbfs = DspBaseConstants.SILENCE_DBFS
            self.__m_read_state = reason
            return reason
        except Exception:
            return reason
        finally:
            pass

    def __m_publish_sound(self, block: np.ndarray) -> LoopbackReadState:
        """Show the level of a delivered block; ACTIVE when it holds a signal."""
        try:
            self.__m_last_level_dbfs = LevelMeter.s_RmsDbfs(block)
            is_active = LevelMeter.s_Peak(block) > DspBaseConstants.REFERENCE_SIGNAL_PEAK
            self.__m_read_state = (
                LoopbackReadState.ACTIVE if is_active else LoopbackReadState.SILENT
            )
            return self.__m_read_state
        except Exception:
            raise
        finally:
            pass

    def m_read_aligned_block(
        self, dst: np.ndarray, count: int, now_s: float | None = None
    ) -> LoopbackReadState:
        """DSP worker: fill count samples without waiting; without speaker sound they are zero."""
        try:
            if count <= 0:
                return LoopbackReadState.OFF
            block = dst[:count]
            block.fill(DspConstants.ZERO)
            if not self.__m_enabled:
                return self.__m_publish_silence(LoopbackReadState.OFF)
            t_now = time.perf_counter() if now_s is None else float(now_s)
            state = self.__m_clock.m_read_block(block, count, t_now)
            if not state.m_has_signal():
                return self.__m_publish_silence(state)
            return self.__m_publish_sound(block)
        except Exception:
            self.__m_read_error_count += 1  # shown in the status: this thread writes no log
            dst[:count] = DspConstants.ZERO
            return self.__m_publish_silence(LoopbackReadState.FAILED)
        finally:
            pass

    def m_stop(self) -> bool:
        """End the capture; its thread closes the stream itself, also when it ends late."""
        try:
            with self.__m_lock:
                if self.__m_thread is None:
                    return True
                self.__m_enabled = False
                self.__m_stop_event.set()
                thread = self.__m_thread
                if thread.is_alive():
                    thread.join(timeout=WasapiLoopbackConstants.STOP_JOIN_TIMEOUT_S)
                if thread.is_alive():
                    self.__m_held_threads += (thread,)
                    self.__m_held_until_s = (
                        time.monotonic() + WasapiLoopbackConstants.HELD_WAIT_MAX_S
                    )
                self.__m_thread = None
                self.__m_link = None
                self.__m_enabled = False  # again: a reopen may have finished during the join
                self.__m_publish_silence(LoopbackReadState.OFF)
                self.__m_capture_state = LoopbackCaptureState.OFF
                self.__m_lost_reason = ""
                return self.__m_clock.m_reset()
        except Exception:
            return False
        finally:
            pass

    def m_get_diagnostics(self) -> LoopbackDiagnostics:
        """Return non-intrusive diagnostic snapshot of drift, fill, and WASAPI flags."""
        try:
            link = self.__m_link
            stream = link.m_get_stream() if link is not None else None
            return self.__m_clock.m_get_diagnostics(
                event_driven=stream is not None and stream.m_is_event_driven(),
                silent_keeper_active=stream is not None and stream.m_is_silent_keeper_active(),
                read_error_count=self.__m_read_error_count,
            )
        except Exception:
            return LoopbackDiagnostics()
        finally:
            pass

    def __m_get_shown_state(self) -> tuple[LoopbackCaptureState, str]:
        """Return the state for the status and why the speaker is not heard."""
        try:
            state = self.__m_capture_state
            if state == LoopbackCaptureState.OPENING and self.__m_is_opening_late:
                return LoopbackCaptureState.LOST, WasapiLoopbackConstants.MSG_OPEN_SLOW
            return state, self.__m_lost_reason
        except Exception:
            raise
        finally:
            pass

    def m_get_status_dict(self) -> dict[str, object]:
        """Serialize loopback capture state and clock-sync diagnostics for GET /api/state."""
        try:
            state, reason = self.__m_get_shown_state()
            status: dict[str, object] = {
                LoopbackJsonKeys.ENABLED: self.__m_enabled,
                LoopbackJsonKeys.STATE: state.value,
                LoopbackJsonKeys.REASON: reason,
                LoopbackJsonKeys.ID: self.__m_active_endpoint,
                LoopbackJsonKeys.NAME: self.__m_active_device_name,
                LoopbackJsonKeys.REFERENCE: self.__m_read_state.value,
                LoopbackJsonKeys.HAS_SIGNAL: self.__m_read_state.m_has_signal(),
                LoopbackJsonKeys.LEVEL_DBFS: round(self.__m_last_level_dbfs, 2),
            }
            status.update(self.m_get_diagnostics().m_to_dict())
            return status
        except Exception:
            return {LoopbackJsonKeys.ENABLED: False}
        finally:
            pass
