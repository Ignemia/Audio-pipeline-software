"""Lock-free dual SPSC recorder capturing Raw Mic and Selected Monitor tracks for A/B review."""

import threading
from collections.abc import Callable
from pathlib import Path

import numpy as np

from src.audio.dual_track_recorder_service.enums import RecorderStatus
from src.audio.i_take_block_sink import ITakeBlockSink
from src.audio.interrupted_take_restorer import InterruptedTakeRestorer
from src.audio.recorder_constants import RecorderConstants
from src.audio.recording_library import RecordingLibrary
from src.audio.recording_manifest import RecordingManifest
from src.audio.running_take import RunningTake
from src.common import RuntimeEnvironmentMode
from src.diagnostics import RuntimeEventCategory, RuntimeLog
from src.dsp_core import DspBaseConstants, ServiceResult, StatusCode
from src.dsp_graph import AuditionSelection
from src.dsp_math import RingBufferConstants


class DualTrackRecorderService(ITakeBlockSink):
    """Starts and ends takes, one at a time; RunningTake holds what belongs to one of them."""

    def __init__(
        self,
        storage_dir: Path | None = None,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        *,
        environment_mode: RuntimeEnvironmentMode | None,
    ) -> None:
        """Bind the folder of the takes and the rate of the next one."""
        try:
            if storage_dir is None:
                repo_root = Path(__file__).resolve().parent.parent.parent.parent
                storage_dir = repo_root / RecorderConstants.RECORDINGS_REL_DIR
            self.__m_library: RecordingLibrary = RecordingLibrary(storage_dir)
            self.__m_restorer: InterruptedTakeRestorer = InterruptedTakeRestorer(
                storage_dir, self.__m_library, environment_mode
            )
            self.__m_sample_rate: int = sample_rate
            self.__m_ring_frames: int = RecorderConstants.REC_RING_CAPACITY
            self.__m_environment_mode: RuntimeEnvironmentMode | None = environment_mode
            self.__m_status: RecorderStatus = RecorderStatus.IDLE
            self.__m_take: RunningTake | None = None  # the running or the last one
            self.__m_lifecycle_lock: threading.Lock = threading.Lock()
        except Exception as exc:
            raise RuntimeError(f"Failed initializing DualTrackRecorderService: {exc}") from exc
        finally:
            pass

    def m_get_library(self) -> RecordingLibrary:
        """Return the finished takes."""
        try:
            return self.__m_library
        except Exception as exc:
            raise RuntimeError(f"Recording library unavailable: {exc}") from exc
        finally:
            pass

    def m_restore_interrupted_takes(self) -> int:
        """At the start: list the takes that were running when the app was ended from outside."""
        try:
            if self.__m_status == RecorderStatus.RECORDING:
                return 0
            return self.__m_restorer.m_restore()
        except Exception:
            return 0
        finally:
            pass

    def m_get_status(self) -> RecorderStatus:
        """Return current recorder lifecycle status."""
        try:
            return self.__m_status
        except Exception:
            return RecorderStatus.ERROR
        finally:
            pass

    def m_is_recording(self) -> bool:
        """Return True when dual-track capture is actively accepting frames."""
        try:
            return self.__m_status == RecorderStatus.RECORDING
        except Exception:
            return False
        finally:
            pass

    def m_get_recorded_sec(self) -> float:
        """Return how much sound the running take holds; 0.0 when none runs."""
        try:
            take = self.__m_take
            if take is None or self.__m_status != RecorderStatus.RECORDING:
                return 0.0
            return take.m_get_recorded_sec()
        except Exception:
            return 0.0
        finally:
            pass

    def m_set_stream_format(self, sample_rate: int, block_frames: int) -> bool:
        """Set rate and block length of the next takes; a take of another rate gets no more sound.

        One file cannot hold two rates. The take stays open, so that the user's stop saves it.
        """
        try:
            with self.__m_lifecycle_lock:
                self.__m_sample_rate = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
                self.__m_ring_frames = max(
                    RecorderConstants.REC_RING_CAPACITY,
                    block_frames * RingBufferConstants.BLOCK_MULTIPLIER,
                )
                if self.__m_take is not None and self.__m_status == RecorderStatus.RECORDING:
                    self.__m_take.m_follow_rate(self.__m_sample_rate)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_start_recording(
        self,
        audition: AuditionSelection,
        node_params_snapshot: dict[str, object] | None = None,
        input_device_name: str = "",
        input_device_index: int | None = None,
        end_full_take: Callable[[str], object] | None = None,
    ) -> ServiceResult[str]:
        """Open dual WAV files and start background writer thread; returns recording_id.

        A take that reached the longest duration or cannot be written any more ends by itself:
        end_full_take is called with its id, or else it is saved without details.
        """
        try:
            with self.__m_lifecycle_lock:
                if self.__m_status == RecorderStatus.RECORDING:
                    return ServiceResult.s_Err(
                        RecorderConstants.MSG_ALREADY_RECORDING,
                        code=StatusCode.INVALID_PARAMETER,
                    )
                if self.__m_status == RecorderStatus.FINALIZING:  # the disk still stalls
                    return ServiceResult.s_Err(
                        RecorderConstants.MSG_STILL_SAVING, code=StatusCode.CONFLICT
                    )

                take = RunningTake(
                    audition,
                    self.__m_sample_rate,
                    self.__m_ring_frames,
                    node_params_snapshot,
                    input_device_name,
                    input_device_index,
                )
                open_res = take.m_open_files(self.__m_library)
                if open_res.m_is_err():
                    self.__m_status = RecorderStatus.ERROR
                    RuntimeLog.s_Error(open_res.m_get_message(), RuntimeEventCategory.RECORDING)
                    return open_res.m_as_error()

                self.__m_take = take
                threading.Thread(
                    target=self.__m_write_take,
                    args=(take, end_full_take),
                    name=RecorderConstants.WRITER_THREAD_NAME,
                    daemon=True,
                ).start()
                self.__m_status = RecorderStatus.RECORDING
                return ServiceResult.s_Ok(take.m_get_id(), RecorderConstants.MSG_STARTED)
        except Exception as exc:
            RuntimeLog.s_Error(
                RecorderConstants.MSG_START_FAILED, RuntimeEventCategory.RECORDING, exc=exc
            )
            return ServiceResult.s_Err(f"Failed starting recording: {exc}", code=StatusCode.ERROR)
        finally:
            pass

    def m_push_aligned_pair(
        self,
        raw_samples: np.ndarray,
        processed_samples: np.ndarray,
        delay_samples: int = 0,
    ) -> int:
        """DSP worker: hand one block to the running take without waiting; returns what it took."""
        try:
            take = self.__m_take
            if take is None or self.__m_status != RecorderStatus.RECORDING:
                return 0
            return take.m_push_aligned_pair(raw_samples, processed_samples, delay_samples)
        except Exception:
            return 0
        finally:
            pass

    def __m_write_take(
        self, take: RunningTake, end_full_take: Callable[[str], object] | None
    ) -> bool:
        """Writer thread: write one take and its description; True when both are on the disk.

        Only this thread waits for the disk. A take that is full is ended by a thread of its
        own, as the user would end it: whoever ends a take waits for this thread.
        """
        try:
            if take.m_write_until_end():
                threading.Thread(
                    target=self.__m_end_full_take,
                    args=(take.m_get_id(), end_full_take),
                    name=RecorderConstants.FULL_TAKE_THREAD_NAME,
                    daemon=True,
                ).start()
                take.m_wait_for_end()
            outcome = self.__m_save_take(take)
            take.m_set_outcome(outcome)
            return outcome.m_is_ok()
        except Exception as exc:
            self.__m_status = RecorderStatus.ERROR
            take.m_set_outcome(ServiceResult.s_Err(RecorderConstants.MSG_STOP_FAILED))
            return not RuntimeLog.s_Error(
                RecorderConstants.MSG_STOP_FAILED, RuntimeEventCategory.RECORDING, exc=exc
            )
        finally:
            pass

    def __m_end_full_take(
        self, take_id: str, end_full_take: Callable[[str], object] | None
    ) -> bool:
        """End a take that can hold no more sound; False when that failed.

        The take then stays open, so that the user's stop saves it.
        """
        try:
            if end_full_take is not None:
                end_full_take(take_id)
                return True
            return self.m_stop_recording(take_id=take_id).m_is_ok()
        except Exception as exc:
            return not RuntimeLog.s_Error(
                RecorderConstants.MSG_STOP_FAILED, RuntimeEventCategory.RECORDING, exc=exc
            )
        finally:
            pass

    def m_stop_recording(
        self,
        aec_avg_erle_db: float | None = None,
        loopback_device_name: str = "",
        notice: str = "",
        take_id: str = "",
    ) -> ServiceResult[RecordingManifest]:
        """End the take once it is on the disk with its description, and return that manifest.

        With a disk that stalls this is an error; the writer thread then saves the take later.
        Nothing else waits meanwhile: only the change of the status holds the lock.
        A notice says why the take ends without the user; one it has already stays.
        With a take_id only that take is ended, never one that was started after it.
        """
        try:
            with self.__m_lifecycle_lock:
                take = self.__m_take
                is_running = self.__m_status == RecorderStatus.RECORDING
                if take is None or not is_running or take_id not in ("", take.m_get_id()):
                    return ServiceResult.s_Err(
                        RecorderConstants.MSG_NOT_RECORDING,
                        code=StatusCode.INVALID_PARAMETER,
                    )

                self.__m_status = RecorderStatus.FINALIZING
                take.m_end(notice, aec_avg_erle_db, loopback_device_name)
            outcome = take.m_wait_for_outcome()
            if outcome is not None:
                return outcome
            saved_later = RecorderConstants.MSG_SAVED_LATER
            RuntimeLog.s_Error(saved_later, RuntimeEventCategory.RECORDING)
            return ServiceResult.s_Err(saved_later)
        except Exception as exc:
            self.__m_status = RecorderStatus.ERROR
            RuntimeLog.s_Error(
                RecorderConstants.MSG_STOP_FAILED, RuntimeEventCategory.RECORDING, exc=exc
            )
            return ServiceResult.s_Err(f"Stop recording failed: {exc}", code=StatusCode.ERROR)
        finally:
            pass

    def __m_save_take(self, take: RunningTake) -> ServiceResult[RecordingManifest]:
        """Writer thread: describe the take whose files are closed; then the recorder is free."""
        try:
            manifest = take.m_make_manifest(self.__m_environment_mode)
            is_saved = self.__m_library.m_save_manifest(manifest)
            self.__m_status = RecorderStatus.IDLE
            if not is_saved:
                return ServiceResult.s_Err(RecorderConstants.MSG_MANIFEST_NOT_SAVED)
            return ServiceResult.s_Ok(manifest, RecorderConstants.MSG_STOPPED)
        except Exception as exc:
            self.__m_status = RecorderStatus.ERROR
            RuntimeLog.s_Error(
                RecorderConstants.MSG_STOP_FAILED, RuntimeEventCategory.RECORDING, exc=exc
            )
            return ServiceResult.s_Err(f"Stop recording failed: {exc}", code=StatusCode.ERROR)
        finally:
            pass
