"""Lock-free dual SPSC recorder capturing Raw Mic and Selected Monitor tracks for A/B review."""

import threading
import time
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from src.audio.enums import RecorderStatus, TrackKind
from src.audio.i_take_block_sink import ITakeBlockSink
from src.audio.interrupted_take_restorer import InterruptedTakeRestorer
from src.audio.recorder_constants import RecorderConstants
from src.audio.recording_library import RecordingLibrary
from src.audio.recording_manifest import RecordingManifest
from src.audio.track_level_accumulator import TrackLevelAccumulator
from src.audio.wav_track_writer import WavTrackWriter
from src.common import RuntimeEnvironmentMode
from src.diagnostics import RuntimeEventCategory, RuntimeLog
from src.dsp_core import DspBaseConstants, ServiceResult, StatusCode, TimeUnitConstants
from src.dsp_graph import AuditionSelection
from src.dsp_math import RingBufferConstants, SpscRingBuffer


class DualTrackRecorderService(ITakeBlockSink):
    """Lock-free dual SPSC recorder capturing Raw Mic and Selected Monitor tracks."""

    def __init__(
        self,
        storage_dir: Path | None = None,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        *,
        environment_mode: RuntimeEnvironmentMode | None,
    ) -> None:
        """Initialize dual SPSC ring buffers, writer thread primitives, and accumulators."""
        try:
            if storage_dir is None:
                repo_root = Path(__file__).resolve().parent.parent.parent.parent
                storage_dir = repo_root / RecorderConstants.RECORDINGS_REL_DIR
            self.__m_library: RecordingLibrary = RecordingLibrary(storage_dir)
            self.__m_restorer: InterruptedTakeRestorer = InterruptedTakeRestorer(
                storage_dir, self.__m_library, environment_mode
            )
            self.__m_sample_rate: int = sample_rate
            self.__m_take_rate: int = sample_rate  # rate of both files of the running take
            self.__m_take_notice: str = ""  # why the running take accepts no more sound
            self.__m_dropped_frames: int = 0  # did not fit into the rings of the running take
            self.__m_unwritten_frames: int = 0  # reached the writer thread, but not the files
            self.__m_ring_frames: int = RecorderConstants.REC_RING_CAPACITY
            self.__m_environment_mode: RuntimeEnvironmentMode | None = environment_mode
            self.__m_status: RecorderStatus = RecorderStatus.IDLE
            self.__m_raw_ring: SpscRingBuffer = SpscRingBuffer(RecorderConstants.REC_RING_CAPACITY)
            self.__m_proc_ring: SpscRingBuffer = SpscRingBuffer(RecorderConstants.REC_RING_CAPACITY)
            self.__m_silence: np.ndarray = np.zeros(
                RecorderConstants.DISK_CHUNK_FRAMES, dtype=np.float32
            )
            self.__m_evened_delay: int = 0  # by how much the processed track is moved forward
            self.__m_max_delay: int = 0
            self.__m_disk_raw: np.ndarray = np.zeros(
                RecorderConstants.DISK_CHUNK_FRAMES, dtype=np.float32
            )
            self.__m_disk_proc: np.ndarray = np.zeros(
                RecorderConstants.DISK_CHUNK_FRAMES, dtype=np.float32
            )
            self.__m_wav_writer: WavTrackWriter = WavTrackWriter()
            self.__m_stop_event: threading.Event = threading.Event()  # one for each take
            self.__m_all_written: threading.Event = threading.Event()  # one for each take
            self.__m_lifecycle_lock: threading.Lock = threading.Lock()
            self.__m_active_id: str = ""
            self.__m_active_created_iso: str = ""
            self.__m_active_audition: AuditionSelection = AuditionSelection()
            self.__m_active_params: dict[str, object] = {}
            self.__m_active_input_device_name: str = ""
            self.__m_active_input_device_index: int | None = None
            self.__m_active_echo_db: float | None = None
            self.__m_active_speaker_name: str = ""
            self.__m_raw_levels: TrackLevelAccumulator = TrackLevelAccumulator()
            self.__m_proc_levels: TrackLevelAccumulator = TrackLevelAccumulator()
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
            if self.__m_status != RecorderStatus.RECORDING:
                return 0.0
            return self.__m_wav_writer.m_get_frames_written() / self.__m_take_rate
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
                is_open = self.__m_status == RecorderStatus.RECORDING
                if is_open and self.__m_sample_rate != self.__m_take_rate:
                    self.__m_take_notice = RecorderConstants.NOTICE_RATE_CHANGED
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
        the writer thread calls end_full_take with its id, or else saves it without details.
        """
        try:
            with self.__m_lifecycle_lock:
                if self.__m_status == RecorderStatus.RECORDING:
                    return ServiceResult.s_Err(
                        RecorderConstants.MSG_ALREADY_RECORDING,
                        code=StatusCode.INVALID_PARAMETER,
                    )
                if self.__m_status == RecorderStatus.FINALIZING:  # its thread uses rings and files
                    return ServiceResult.s_Err(
                        RecorderConstants.MSG_STILL_SAVING, code=StatusCode.CONFLICT
                    )

                rec_id = RecordingLibrary.s_MakeRecordingId(audition)

                self.__m_take_rate = self.__m_sample_rate
                self.__m_take_notice = ""
                open_res = self.__m_wav_writer.m_open_pair(
                    raw_path=self.__m_library.m_get_track_path(rec_id, TrackKind.RAW_INPUT),
                    proc_path=self.__m_library.m_get_track_path(
                        rec_id, TrackKind.PROCESSED_MONITOR
                    ),
                    sample_rate=self.__m_take_rate,
                )
                if open_res.m_is_err():
                    self.__m_status = RecorderStatus.ERROR
                    RuntimeLog.s_Error(open_res.m_get_message(), RuntimeEventCategory.RECORDING)
                    return open_res.m_as_error()

                # The raw sound waits in its ring until the filters have let the same moment out.
                self.__m_max_delay = int(
                    RecorderConstants.MAX_TRACK_DELAY_SEC * float(self.__m_take_rate)
                )
                self.__m_raw_ring = SpscRingBuffer.s_Ensure(
                    self.__m_raw_ring, self.__m_ring_frames + self.__m_max_delay
                )
                self.__m_proc_ring = SpscRingBuffer.s_Ensure(
                    self.__m_proc_ring, self.__m_ring_frames
                )
                self.__m_raw_ring.m_reset()
                self.__m_proc_ring.m_reset()
                self.__m_evened_delay = 0
                self.__m_dropped_frames = 0
                self.__m_unwritten_frames = 0
                self.__m_stop_event = threading.Event()  # an old thread keeps its own, set one
                self.__m_all_written = threading.Event()

                self.__m_active_id = rec_id
                self.__m_active_created_iso = datetime.now(timezone.utc).isoformat()
                self.__m_active_audition = audition
                self.__m_active_params = dict(node_params_snapshot) if node_params_snapshot else {}
                self.__m_active_input_device_name = input_device_name
                self.__m_active_input_device_index = input_device_index
                self.__m_raw_levels = TrackLevelAccumulator()
                self.__m_proc_levels = TrackLevelAccumulator()

                threading.Thread(
                    target=self.__m_write_take,
                    args=(rec_id, self.__m_stop_event, self.__m_all_written, end_full_take),
                    name=RecorderConstants.WRITER_THREAD_NAME,
                    daemon=True,
                ).start()
                self.__m_status = RecorderStatus.RECORDING
                return ServiceResult.s_Ok(rec_id, RecorderConstants.MSG_STARTED)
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
        """Lock-free real-time push of identical-length (raw, processed) sample blocks.

        The processed sound is delay_samples behind; both files hold the same moment at the
        same place, also after a change of the delay during the take.
        Samples that do not fit, because the disk stalls, are counted for the user.
        """
        try:
            if self.__m_status != RecorderStatus.RECORDING or self.__m_take_notice:
                return 0
            offered = min(int(raw_samples.shape[0]), int(processed_samples.shape[0]))
            count = min(
                offered,
                self.__m_raw_ring.m_available_write(),
                self.__m_proc_ring.m_available_write(),
            )
            self.__m_dropped_frames += offered - count
            if count <= 0:
                return 0
            self.__m_raw_ring.m_write(raw_samples[:count])
            skipped = self.__m_even_out_delay(delay_samples, count)
            if skipped < count:
                self.__m_proc_ring.m_write(processed_samples[skipped:count])
            return count
        except Exception:
            return 0
        finally:
            pass

    def __m_even_out_delay(self, delay_samples: int, count: int) -> int:
        """Return how many samples of this processed block to leave out; add silence instead.

        A longer delay than before repeats a stretch of time, which is left out. A shorter one
        skips a stretch, which becomes silence. A big change takes a few blocks.
        """
        try:
            change = min(max(0, delay_samples), self.__m_max_delay) - self.__m_evened_delay
            if change >= 0:
                skipped = min(change, count)
                self.__m_evened_delay += skipped
                return skipped
            free = self.__m_proc_ring.m_available_write() - count
            gap = min(-change, free, self.__m_silence.shape[0])
            if gap > 0:
                self.__m_proc_ring.m_write(self.__m_silence[:gap])
                self.__m_evened_delay -= gap
            return 0
        except Exception:
            return 0
        finally:
            pass

    def __m_write_take(
        self,
        take_id: str,
        stop_event: threading.Event,
        all_written: threading.Event,
        end_full_take: Callable[[str], object] | None,
    ) -> bool:
        """Writer thread: write one take; True when it ended the take because it is full.

        Only this thread touches the files, so a stalled disk holds nobody else. A stop that
        did not wait so long leaves the saving to this thread.
        """
        try:
            is_full = self.__m_writer_loop(stop_event)
            closed = self.__m_wav_writer.m_close_pair()
            if closed.m_is_err():
                self.__m_note_write_failure(closed.m_get_message())
            all_written.set()  # before the end: a stop by the user must not wait for this thread
            if stop_event.is_set():
                with self.__m_lifecycle_lock:  # after the stop, which has saved the take or not
                    is_owed = self.__m_status == RecorderStatus.FINALIZING
                    if is_owed and take_id == self.__m_active_id:
                        self.__m_save_take()
                return False
            if not is_full:
                return False
            if end_full_take is not None:
                end_full_take(take_id)
                return True
            return self.m_stop_recording(take_id=take_id).m_is_ok()
        except Exception as exc:
            return not RuntimeLog.s_Error(
                RecorderConstants.MSG_STOP_FAILED, RuntimeEventCategory.RECORDING, exc=exc
            )
        finally:
            all_written.set()

    def __m_writer_loop(self, stop_event: threading.Event) -> bool:
        """Drain both rings to the WAV files until stopped; True when the take is full."""
        try:
            is_full = False
            max_frames = int(RecorderConstants.MAX_DURATION_SEC * float(self.__m_take_rate))
            while True:
                avail = min(
                    self.__m_raw_ring.m_available_read(),
                    self.__m_proc_ring.m_available_read(),
                    RecorderConstants.DISK_CHUNK_FRAMES,
                )
                if avail > 0:
                    raw_view = self.__m_disk_raw[:avail]
                    proc_view = self.__m_disk_proc[:avail]
                    self.__m_raw_ring.m_read_into(raw_view)
                    self.__m_proc_ring.m_read_into(proc_view)
                    if self.__m_wav_writer.m_get_frames_written() < max_frames:
                        is_first_failure = not self.__m_wav_writer.m_get_failure()
                        written = self.__m_wav_writer.m_write_frames(raw_view, proc_view)
                        self.__m_unwritten_frames += avail - written
                        self.__m_raw_levels.m_add(raw_view[:written])
                        self.__m_proc_levels.m_add(proc_view[:written])
                        if written < avail and is_first_failure:
                            is_full = True
                            self.__m_note_write_failure(self.__m_wav_writer.m_get_failure())
                    else:
                        is_full = True
                        self.__m_take_notice = (
                            self.__m_take_notice or RecorderConstants.NOTICE_LONGEST_TAKE
                        )
                    continue

                if is_full or stop_event.is_set():
                    break
                time.sleep(RecorderConstants.WRITER_POLL_SEC)
            return is_full
        except Exception as exc:
            self.__m_note_write_failure(str(exc), exc)
            return True
        finally:
            pass

    def __m_note_write_failure(self, reason: str, exc: Exception | None = None) -> bool:
        """Log why the disk takes no more sound; the take ends there, if it has not before."""
        try:
            ended_here = RecorderConstants.NOTICE_WRITE_FAILED.format(reason=reason)
            self.__m_take_notice = self.__m_take_notice or ended_here
            return RuntimeLog.s_Error(
                RecorderConstants.MSG_WRITER_ENDED,
                RuntimeEventCategory.RECORDING,
                exc=exc,
                reason=reason,
            )
        except Exception:
            return False
        finally:
            pass

    def __m_describe_take(self) -> str:
        """Return what the user should know about a take that is not complete ('' if it is)."""
        try:
            sentences = [self.__m_take_notice] if self.__m_take_notice else []
            if self.__m_evened_delay > 0 and self.__m_wav_writer.m_get_frames_written() == 0:
                sentences.append(RecorderConstants.NOTICE_TOO_SHORT)
            for sentence, frames in (
                (RecorderConstants.NOTICE_SAMPLES_LOST, self.__m_dropped_frames),
                (RecorderConstants.NOTICE_NOT_WRITTEN, self.__m_unwritten_frames),
            ):
                if frames > 0:
                    lost_ms = round(TimeUnitConstants.MS_PER_SEC * frames / self.__m_take_rate)
                    sentences.append(sentence.format(lost_ms=lost_ms))
            return " ".join(sentences)
        except Exception:
            return self.__m_take_notice
        finally:
            pass

    def m_stop_recording(
        self,
        aec_avg_erle_db: float | None = None,
        loopback_device_name: str = "",
        notice: str = "",
        take_id: str = "",
    ) -> ServiceResult[RecordingManifest]:
        """End the take once all its sound is on the disk, and return its manifest.

        With a disk that stalls this is an error; the writer thread then saves the take later.
        A notice says why the take ends without the user; one it has already stays.
        With a take_id only that take is ended, never one that was started after it.
        """
        try:
            with self.__m_lifecycle_lock:
                is_other_take = bool(take_id) and take_id != self.__m_active_id
                if self.__m_status != RecorderStatus.RECORDING or is_other_take:
                    return ServiceResult.s_Err(
                        RecorderConstants.MSG_NOT_RECORDING,
                        code=StatusCode.INVALID_PARAMETER,
                    )

                self.__m_status = RecorderStatus.FINALIZING
                self.__m_take_notice = self.__m_take_notice or notice
                self.__m_active_echo_db = aec_avg_erle_db
                self.__m_active_speaker_name = loopback_device_name
                self.__m_stop_event.set()
                if self.__m_all_written.wait(timeout=RecorderConstants.WRITER_JOIN_TIMEOUT_SEC):
                    return self.__m_save_take()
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

    def __m_save_take(self) -> ServiceResult[RecordingManifest]:
        """Describe the take whose files are closed; the recorder is free again (lock held)."""
        try:
            manifest = RecordingManifest(
                m_recording_id=self.__m_active_id,
                m_created_iso=self.__m_active_created_iso,
                m_sample_rate=self.__m_take_rate,
                m_frame_count=self.__m_wav_writer.m_get_frames_written(),
                m_audition_mode=self.__m_active_audition.m_mode,
                m_audition_label=self.__m_active_audition.m_get_display_label(),
                m_selected_node_ids=self.__m_active_audition.m_selected_ids,
                m_node_params_snapshot=self.__m_active_params,
                m_raw_levels=self.__m_raw_levels.m_measure(),
                m_processed_levels=self.__m_proc_levels.m_measure(),
                m_environment_mode=self.__m_environment_mode,
                m_aec_avg_erle_db=self.__m_active_echo_db,
                m_loopback_device_name=self.__m_active_speaker_name,
                m_input_device_name=self.__m_active_input_device_name,
                m_input_device_index=self.__m_active_input_device_index,
                m_notice=self.__m_describe_take(),
                m_dropped_frames=self.__m_dropped_frames + self.__m_unwritten_frames,
            )

            self.__m_status = RecorderStatus.IDLE
            if not self.__m_library.m_save_manifest(manifest):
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
