"""Keeps the capture of one speaker running and opens it again when it is lost."""

import threading
import time
from collections.abc import Callable

import numpy as np

from src.audio.i_loopback_stream import ILoopbackStream
from src.audio.i_loopback_stream_factory import ILoopbackStreamFactory
from src.audio.loopback_packet import LoopbackPacket
from src.audio.virtual_cable_detector import VirtualCableDetector
from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.diagnostics import FirstErrorLog, RuntimeEventCategory, RuntimeLog
from src.dsp_core import ServiceResult
from src.win32 import AudioThreadPriority, WindowsComApartmentScope


class LoopbackCaptureLink:
    """Opens, reads and closes the capture of one speaker and reopens it when it is lost.

    LoopbackReferenceService runs m_run on its capture thread; only that thread opens, reads and
    closes the stream. The audio thread never touches it.
    """

    def __init__(
        self,
        factory: ILoopbackStreamFactory,
        endpoint_id: str,
        stop_event: threading.Event,
        publish_packet: Callable[[LoopbackPacket], bool],
        go_live: Callable[[ILoopbackStream], ServiceResult[bool]],
        go_lost: Callable[[str], bool],
    ) -> None:
        """Bind the link to a speaker ('default' follows the Windows default speaker).

        go_live gets an opened stream, starts it and returns the reason when it cannot run;
        go_lost gets the reason. Neither is called any more once stop_event is set.
        """
        try:
            self.__m_factory: ILoopbackStreamFactory = factory
            self.__m_endpoint_id: str = endpoint_id
            self.__m_follows_default: bool = (
                endpoint_id == WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID
            )
            self.__m_stop_event: threading.Event = stop_event
            self.__m_publish_packet: Callable[[LoopbackPacket], bool] = publish_packet
            self.__m_go_live: Callable[[ILoopbackStream], ServiceResult[bool]] = go_live
            self.__m_go_lost: Callable[[str], bool] = go_lost
            self.__m_cable_detector: VirtualCableDetector = VirtualCableDetector()
            self.__m_stream: ILoopbackStream | None = None
            self.__m_is_first_open_done: threading.Event = threading.Event()
            self.__m_first_open: ServiceResult[bool] = ServiceResult.s_Err(
                WasapiLoopbackConstants.MSG_START_FAIL, data=False
            )
            self.__m_failures: FirstErrorLog = FirstErrorLog(RuntimeEventCategory.DEVICE)
            self.__m_captured_default_id: str = ""
            self.__m_refused_default_id: str = ""
            self.__m_next_default_check_s: float = time.monotonic()
            self.__m_read_errors: int = 0
            self.__m_reopen_wait_s: float = WasapiLoopbackConstants.REOPEN_WAIT_FIRST_S
        except Exception as exc:
            raise RuntimeError(f"Failed initializing LoopbackCaptureLink: {exc}") from exc
        finally:
            pass

    def m_get_stream(self) -> ILoopbackStream | None:
        """Return the running capture stream, or None while the link is closed."""
        try:
            return self.__m_stream
        except Exception:
            return None
        finally:
            pass

    def __m_open(self) -> ServiceResult[bool]:
        """Open and start the capture; a stream that does not start is closed again.

        'default' never means a virtual cable: a cable carries the user's own voice, and
        cancelling that would mute the user.
        """
        try:
            self.__m_close()
            if self.__m_follows_default and self.__m_is_default_virtual():
                return ServiceResult.s_Err(
                    WasapiLoopbackConstants.MSG_DEFAULT_IS_CABLE, data=False
                )
            default_id = (
                self.__m_factory.m_get_default_endpoint_id() if self.__m_follows_default else ""
            )
            open_res = self.__m_factory.m_open_loopback(self.__m_endpoint_id)
            stream = open_res.m_get_data()
            if open_res.m_is_err() or stream is None:
                return self.__m_refuse(open_res.m_get_message())
            self.__m_stream = stream
            if self.__m_stop_event.is_set():
                self.__m_close()
                return ServiceResult.s_Err(WasapiLoopbackConstants.MSG_START_FAIL, data=False)
            live = self.__m_go_live(stream)
            if live.m_is_err():
                self.__m_close()
                return self.__m_refuse(live.m_get_message())
            self.__m_captured_default_id = default_id
            self.__m_next_default_check_s = (
                time.monotonic() + WasapiLoopbackConstants.DEFAULT_CHECK_INTERVAL_S
            )
            self.__m_read_errors = 0
            self.__m_failures.m_forget()
            return ServiceResult.s_Ok(True, open_res.m_get_message())
        except Exception as exc:
            self.__m_close()
            return self.__m_refuse(str(exc), exc)
        finally:
            pass

    def __m_refuse(self, cause: str, exc: Exception | None = None) -> ServiceResult[bool]:
        """Log a new cause once, as the opening is repeated, and return the words for the user."""
        try:
            self.__m_failures.m_report(
                WasapiLoopbackConstants.MSG_OPEN_CAUSE.format(cause=cause), exc
            )
            return ServiceResult.s_Err(WasapiLoopbackConstants.MSG_OPEN_FAILED, data=False)
        except Exception:
            return ServiceResult.s_Err(WasapiLoopbackConstants.MSG_OPEN_FAILED, data=False)
        finally:
            pass

    def m_run(self) -> int:
        """Open the speaker and publish its packets until stopped; returns the packet count.

        The thread body. All of it stands in one COM apartment: the Windows objects of the
        stream are valid only while the apartment they were made in is open.
        """
        priority: AudioThreadPriority | None = None
        try:
            priority = AudioThreadPriority()
            raised = priority.m_raise()
            if raised.m_is_err():
                RuntimeLog.s_Warning(raised.m_get_message(), RuntimeEventCategory.DEVICE)
            with WindowsComApartmentScope():
                return self.__m_capture()
        except Exception as exc:
            RuntimeLog.s_Error(
                WasapiLoopbackConstants.MSG_THREAD_ENDED, RuntimeEventCategory.DEVICE, exc=exc
            )
            if not self.__m_stop_event.is_set():
                self.__m_go_lost(WasapiLoopbackConstants.MSG_THREAD_ENDED)
            return 0
        finally:
            self.__m_is_first_open_done.set()
            if priority is not None:
                priority.m_restore()

    def m_wait_for_first_open(self, timeout_s: float) -> ServiceResult[bool]:
        """Return how the first opening ended; it goes on in the thread after a timeout."""
        try:
            if self.__m_is_first_open_done.wait(timeout_s):
                return self.__m_first_open
            slow = WasapiLoopbackConstants.MSG_OPEN_SLOW
            RuntimeLog.s_Warning(slow, RuntimeEventCategory.DEVICE)
            return ServiceResult.s_Err(slow, data=False)
        except Exception as exc:
            return self.__m_refuse(str(exc), exc)
        finally:
            pass

    def __m_capture(self) -> int:
        """Open, read, close and reopen the stream until stopped; closed again at the end."""
        packets_processed = 0
        try:
            self.__m_first_open = self.__m_open()
            if self.__m_first_open.m_is_err() and not self.__m_stop_event.is_set():
                self.__m_go_lost(self.__m_first_open.m_get_message())
            self.__m_is_first_open_done.set()
            while not self.__m_stop_event.is_set():
                if self.__m_stream is None:
                    self.__m_wait_and_reopen()
                    continue
                packet = self.__m_read_packet()
                if self.__m_stop_event.is_set():
                    break
                if packet.m_frame_count() > 0:
                    self.__m_publish_packet(packet)
                    packets_processed += 1
                if self.__m_is_lost():
                    self.__m_go_lost(WasapiLoopbackConstants.MSG_SPEAKER_GONE)
                    self.__m_close()
            return packets_processed
        except Exception:
            raise
        finally:
            self.__m_close()

    def __m_wait_and_reopen(self) -> bool:
        """Wait, then try once to open the lost speaker; True when it runs again.

        The wait grows until sound arrives again and ends at once when stopped. It also gives
        the DSP worker time to leave the block it was in, so go_live resets the clock matching
        while nobody reads it.
        """
        try:
            wait_s = self.__m_reopen_wait_s
            self.__m_reopen_wait_s = min(
                WasapiLoopbackConstants.REOPEN_WAIT_MAX_S,
                wait_s * WasapiLoopbackConstants.REOPEN_WAIT_GROWTH,
            )
            if self.__m_stop_event.wait(wait_s):
                return False
            return self.__m_open().m_is_ok()
        except Exception:
            return False
        finally:
            pass

    def __m_read_packet(self) -> LoopbackPacket:
        """Wait for the next packet and return it; an empty packet when none arrived."""
        try:
            stream = self.__m_stream
            if stream is None:
                return LoopbackPacket(m_samples=np.zeros(0, dtype=np.float32), m_is_error=True)
            is_event_driven = stream.m_is_event_driven()
            if is_event_driven:
                stream.m_wait_for_packet(WasapiLoopbackConstants.EVENT_WAIT_TIMEOUT_MS)
            stream.m_keep_speakers_awake()
            packet = stream.m_read_packet(WasapiLoopbackConstants.MAX_PACKET_FRAMES)
            self.__m_read_errors = self.__m_read_errors + 1 if packet.m_is_error else 0
            if packet.m_frame_count() > 0:
                self.__m_reopen_wait_s = WasapiLoopbackConstants.REOPEN_WAIT_FIRST_S
            elif not is_event_driven:
                time.sleep(WasapiLoopbackConstants.CAPTURE_POLL_SLEEP_S)
            return packet
        except Exception:
            self.__m_read_errors += 1
            return LoopbackPacket(m_samples=np.zeros(0, dtype=np.float32), m_is_error=True)
        finally:
            pass

    def __m_is_lost(self) -> bool:
        """Return True when reads keep failing or another real speaker became the default."""
        try:
            if self.__m_read_errors >= WasapiLoopbackConstants.READ_ERROR_LIMIT:
                return True
            now_s = time.monotonic()
            if not self.__m_follows_default or now_s < self.__m_next_default_check_s:
                return False
            self.__m_next_default_check_s = (
                now_s + WasapiLoopbackConstants.DEFAULT_CHECK_INTERVAL_S
            )
            default_id = self.__m_factory.m_get_default_endpoint_id()
            if default_id in ("", self.__m_captured_default_id, self.__m_refused_default_id):
                return False
            if self.__m_is_default_virtual():
                self.__m_refused_default_id = default_id
                return False
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_is_default_virtual(self) -> bool:
        """Return True when the default speaker is a virtual cable."""
        try:
            return any(
                self.__m_cable_detector.m_is_auto_virtual(device.m_name)
                for device in self.__m_factory.m_list_render_devices().m_get_data() or []
                if device.m_is_default
            )
        except Exception:
            return False
        finally:
            pass

    def __m_close(self) -> bool:
        """Stop and release the capture stream; safe to call when nothing is open."""
        try:
            stream = self.__m_stream
            self.__m_stream = None
            return stream is not None and stream.m_close()
        except Exception:
            return False
        finally:
            pass
