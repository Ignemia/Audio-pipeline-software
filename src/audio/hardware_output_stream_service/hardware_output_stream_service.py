"""Drift-corrected server-side output stream feeding one playback device (Task 21-002A)."""

import threading
from collections.abc import Callable
from typing import Any

import numpy as np

from src.audio.drift_corrected_output_feed import DriftCorrectedOutputFeed
from src.audio.enums import OutputSinkState
from src.audio.i_audio_stream_factory import IAudioStreamFactory
from src.audio.i_managed_audio_stream import IManagedAudioStream
from src.audio.master_output_constants import MasterOutputConstants
from src.audio.output_sink_json_keys import OutputSinkJsonKeys
from src.audio.output_sink_status import OutputSinkStatus
from src.diagnostics import RuntimeEventCategory, RuntimeLog
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_math import DspConstants


class HardwareOutputStreamService:
    """One playback device: opens, watches and closes its stream and reports its state.

    The sound itself goes through a DriftCorrectedOutputFeed. The lock keeps the DSP worker out of
    the feed while the device is opened or closed.
    """

    def __init__(
        self, stream_factory: IAudioStreamFactory, clock: Callable[[], float] | None = None
    ) -> None:
        """Bind the stream factory; clock (seconds, monotonic) is for simulations and tests."""
        try:
            self.__m_factory: IAudioStreamFactory = stream_factory
            self.__m_feed: DriftCorrectedOutputFeed = DriftCorrectedOutputFeed(clock)
            self.m_audio_callback: Callable[[np.ndarray, int, object, object], bool] = (
                self.__m_feed.m_audio_callback  # called by the device, not under the lock
            )
            self.__m_lock: threading.Lock = threading.Lock()
            self.__m_stream: IManagedAudioStream | None = None
            self.__m_rate: int = 0
            self.__m_dropped_blocks: int = 0
            self.__m_device_name: str = ""
            self.__m_device_index: int = -1
            self.__m_state: OutputSinkState = OutputSinkState.NONE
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
                self.__m_stop_checks = 0
                self.__m_dropped_blocks = 0
                self.__m_feed.m_configure(sample_rate, block_size)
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
                self.__m_feed.m_set_device_buffer(stream.m_get_latency_ms())
                if not stream.m_start():
                    stream.m_close()
                    return self.__m_fail_locked(MasterOutputConstants.MSG_NOT_STARTED)
                self.__m_stream = stream
                self.__m_state = OutputSinkState.STREAMING
                self.__m_message = MasterOutputConstants.MSG_OPENED
                self.__m_retryable = False
                return ServiceResult.s_Ok(True, MasterOutputConstants.MSG_OPENED)
        except Exception as exc:
            RuntimeLog.s_Error(
                MasterOutputConstants.MSG_ERROR, RuntimeEventCategory.DEVICE, exc=exc
            )
            with self.__m_lock:  # the old stream is closed by now: an error the pass retries
                return self.__m_fail_locked(MasterOutputConstants.MSG_ERROR)
        finally:
            pass

    def __m_fail_locked(self, message: str) -> ServiceResult[bool]:
        """Record a retryable open failure (lock held) and return the failure result."""
        try:
            self.__m_retryable = True
            self.__m_state = OutputSinkState.ERROR
            self.__m_message = message
            return ServiceResult.s_Err(self.__m_message, StatusCode.ERROR, False)
        except Exception:
            return ServiceResult.s_Err(MasterOutputConstants.MSG_ERROR, StatusCode.ERROR, False)
        finally:
            pass

    def __m_close_locked(self) -> bool:
        """Stop and close the current stream (lock held); a failure is logged."""
        try:
            stream = self.__m_stream
            self.__m_stream = None
            if stream is None:
                return True
            is_closed = all([stream.m_stop(), stream.m_close()])
            if not is_closed:
                RuntimeLog.s_Warning(
                    MasterOutputConstants.MSG_NOT_CLOSED, RuntimeEventCategory.DEVICE
                )
            return is_closed
        except Exception:
            return False
        finally:
            pass

    def __m_set_idle(
        self,
        device_name: str,
        state: OutputSinkState,
        message: str,
        is_retryable: bool = False,
    ) -> bool:
        """Close any stream and record device_name with a non-streaming state and message."""
        try:
            with self.__m_lock:
                self.__m_close_locked()
                self.__m_retryable = is_retryable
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
            return self.__m_set_idle("", OutputSinkState.NONE, MasterOutputConstants.MSG_CLOSED)
        except Exception:
            return False
        finally:
            pass

    def m_set_missing(self, device_name: str) -> bool:
        """Close any stream and report that the saved device is not present."""
        try:
            return self.__m_set_idle(
                device_name,
                OutputSinkState.MISSING,
                MasterOutputConstants.MSG_DEVICE_NOT_FOUND.format(name=device_name),
            )
        except Exception:
            return False
        finally:
            pass

    def m_set_error(self, device_name: str, message: str, is_retryable: bool = False) -> bool:
        """Close any stream and report that device_name cannot be used, with the reason.

        is_retryable: the reconnect pass tries the device again.
        """
        try:
            return self.__m_set_idle(device_name, OutputSinkState.ERROR, message, is_retryable)
        except Exception:
            return False
        finally:
            pass

    def m_close_if_stopped(self) -> bool:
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
                self.__m_fail_locked(MasterOutputConstants.MSG_STREAM_STOPPED)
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
            return self.__m_stream is not None
        except Exception:
            return False
        finally:
            pass

    def m_is_open_on(self, device_index: int, sample_rate: int, block_size: int) -> bool:
        """Return True while a stream runs with this device, rate and fill target."""
        try:
            stream = self.__m_stream
            return (
                stream is not None
                and self.__m_device_index == device_index
                and self.__m_rate == sample_rate
                and self.__m_feed.m_get_target_fill()
                == self.__m_feed.s_TargetFill(sample_rate, block_size)
                and stream.m_is_active()
            )
        except Exception:
            return False
        finally:
            pass

    def m_push_block(self, block: np.ndarray) -> int:
        """DSP worker: hand one block to the feed; return samples queued.

        The worker never waits: a block that meets a taken lock is dropped and counted.
        """
        locked = False
        try:
            if self.__m_stream is None or block is None:
                return 0
            locked = self.__m_lock.acquire(blocking=False)
            if not locked:
                self.__m_dropped_blocks += 1
                return 0
            if self.__m_stream is None:
                return 0
            return self.__m_feed.m_push_block(block)
        except Exception:
            return 0
        finally:
            if locked:
                self.__m_lock.release()

    def m_get_status_dict(self) -> dict[str, Any]:
        """Return m_get_status() as the API's dictionary."""
        try:
            return self.m_get_status().m_to_dict()
        except Exception:
            return {OutputSinkJsonKeys.STATE: OutputSinkState.ERROR.value}
        finally:
            pass

    def m_get_status(self) -> OutputSinkStatus:
        """Return device, state, drift, fill, xrun counters and retryable.

        Read-only: a streaming sink whose stream reads inactive is reported as error /
        MSG_STREAM_STOPPED and retryable, but stays open until the reconnect pass confirms the
        stop (m_close_if_stopped), so one failed device query never closes a healthy stream.
        """
        try:
            state, message, retryable = self.__m_state, self.__m_message, self.__m_retryable
            stream = self.__m_stream
            # a stream that was closed or replaced during the question did not stop on its own
            stopped = stream is not None and not stream.m_is_active() and stream is self.__m_stream
            if stopped and state == OutputSinkState.STREAMING:
                state = OutputSinkState.ERROR
                message = MasterOutputConstants.MSG_STREAM_STOPPED
                retryable = True
            return OutputSinkStatus(
                m_state=state,
                m_device=self.__m_device_name,
                m_device_index=self.__m_device_index,
                m_message=message,
                m_retryable=retryable,
                m_drift_ppm=round(self.__m_feed.m_get_drift_ppm(), 2),
                m_fill_ms=round(self.__m_feed.m_get_fill_ms(), 2),
                m_device_latency_ms=(
                    round(stream.m_get_latency_ms(), 2) if stream is not None else DspConstants.ZERO
                ),
                m_underruns=self.__m_feed.m_get_underruns(),
                m_overruns=self.__m_feed.m_get_overruns(),
                m_hard_skips=self.__m_feed.m_get_hard_skips(),
                m_device_holes=self.__m_feed.m_get_device_holes(),
                m_dropped_blocks=self.__m_dropped_blocks,
                m_failed_blocks=self.__m_feed.m_get_failed_blocks(),
                m_failed_callbacks=self.__m_feed.m_get_failed_callbacks(),
                m_last_error=self.__m_feed.m_get_last_error(),
            )
        except Exception:
            return OutputSinkStatus(m_state=OutputSinkState.ERROR)
        finally:
            pass
