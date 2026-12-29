"""One A/B recording from its first sample to its description."""

import threading
import time
from datetime import datetime, timezone

import numpy as np

from src.audio.enums import TrackKind
from src.audio.recorder_constants import RecorderConstants
from src.audio.recording_library import RecordingLibrary
from src.audio.recording_manifest import RecordingManifest
from src.audio.track_level_accumulator import TrackLevelAccumulator
from src.audio.wav_track_writer import WavTrackWriter
from src.common import RuntimeEnvironmentMode
from src.diagnostics import RuntimeEventCategory, RuntimeLog
from src.dsp_core import ServiceResult, TimeUnitConstants
from src.dsp_graph import AuditionSelection
from src.dsp_math import SpscRingBuffer


class RunningTake:
    """Holds all that belongs to one take; every recording makes a new one.

    The DSP worker calls m_push_aligned_pair, the writer thread m_write_until_end; between them
    stand two lock-free rings. The rest belongs to the recorder.
    """

    def __init__(
        self,
        audition: AuditionSelection,
        sample_rate: int,
        ring_frames: int,
        node_params: dict[str, object] | None = None,
        input_device_name: str = "",
        input_device_index: int | None = None,
    ) -> None:
        """Name the take and prepare its rings; ring_frames is what may wait for the disk."""
        try:
            self.__m_id: str = RecordingLibrary.s_MakeRecordingId(audition)
            self.__m_created_iso: str = datetime.now(timezone.utc).isoformat()
            self.__m_audition: AuditionSelection = audition
            self.__m_sample_rate: int = sample_rate  # of both files
            self.__m_node_params: dict[str, object] = dict(node_params) if node_params else {}
            self.__m_input_device_name: str = input_device_name
            self.__m_input_device_index: int | None = input_device_index
            self.__m_echo_reduction_db: float | None = None
            self.__m_speaker_name: str = ""
            self.__m_notice: str = ""  # why the take accepts no more sound
            self.__m_dropped_frames: int = 0  # did not fit into the rings
            self.__m_failed_frames: int = 0  # an error kept them out of a ring
            self.__m_unwritten_frames: int = 0  # reached the writer thread, but not the files
            self.__m_evened_delay: int = 0  # by how much the processed track is moved forward
            self.__m_max_delay: int = int(
                RecorderConstants.MAX_TRACK_DELAY_SEC * float(sample_rate)
            )
            # The raw sound waits in its ring until the filters have let the same moment out.
            self.__m_raw_ring: SpscRingBuffer = SpscRingBuffer(ring_frames + self.__m_max_delay)
            self.__m_proc_ring: SpscRingBuffer = SpscRingBuffer(ring_frames)
            for ring in (self.__m_raw_ring, self.__m_proc_ring):
                ring.m_reset()  # touches the memory here, so that the DSP worker need not
            chunk = RecorderConstants.DISK_CHUNK_FRAMES
            self.__m_silence: np.ndarray = np.zeros(chunk, dtype=np.float32)
            self.__m_disk_raw: np.ndarray = np.zeros(chunk, dtype=np.float32)
            self.__m_disk_proc: np.ndarray = np.zeros(chunk, dtype=np.float32)
            self.__m_raw_levels: TrackLevelAccumulator = TrackLevelAccumulator()
            self.__m_proc_levels: TrackLevelAccumulator = TrackLevelAccumulator()
            self.__m_wav_writer: WavTrackWriter = WavTrackWriter()
            self.__m_stop_event: threading.Event = threading.Event()
            self.__m_has_outcome: threading.Event = threading.Event()
            self.__m_outcome: ServiceResult[RecordingManifest] | None = None
        except Exception as exc:
            raise RuntimeError(f"Failed initializing RunningTake: {exc}") from exc
        finally:
            pass

    def m_get_id(self) -> str:
        """Return the name of the take in the library."""
        try:
            return self.__m_id
        except Exception as exc:
            raise RuntimeError(f"Recording id unavailable: {exc}") from exc
        finally:
            pass

    def m_get_recorded_sec(self) -> float:
        """Return how much sound the files hold."""
        try:
            return self.__m_wav_writer.m_get_frames_written() / self.__m_sample_rate
        except Exception:
            return 0.0
        finally:
            pass

    def m_open_files(self, library: RecordingLibrary) -> ServiceResult[bool]:
        """Create both files in the folder of library, before anything else is called."""
        try:
            return self.__m_wav_writer.m_open_pair(
                raw_path=library.m_get_track_path(self.__m_id, TrackKind.RAW_INPUT),
                proc_path=library.m_get_track_path(self.__m_id, TrackKind.PROCESSED_MONITOR),
                sample_rate=self.__m_sample_rate,
            )
        except Exception as exc:
            return ServiceResult.s_Err(
                RecorderConstants.MSG_WAV_OPEN_FAILED.format(error=exc), data=False
            )
        finally:
            pass

    def m_follow_rate(self, sample_rate: int) -> bool:
        """Take no more sound once the engine runs at another rate; False then."""
        try:
            if sample_rate == self.__m_sample_rate:
                return True
            self.__m_notice = RecorderConstants.NOTICE_RATE_CHANGED
            return False
        except Exception:
            return False
        finally:
            pass

    def m_push_aligned_pair(
        self, raw_samples: np.ndarray, processed_samples: np.ndarray, delay_samples: int
    ) -> int:
        """DSP worker: queue one block of both tracks without waiting; returns what fitted.

        The processed sound is delay_samples behind; both files hold the same moment at the
        same place, also after a change of the delay during the take.
        Samples that do not fit, because the disk stalls, are counted for the user; so is a
        block that an error kept out (this thread writes no log).
        """
        try:
            if self.__m_notice:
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
            if self.__m_raw_ring.m_write(raw_samples[:count]) < count:
                return self.__m_count_failed_block(raw_samples)
            skipped = self.__m_even_out_delay(delay_samples, count)
            kept = count - skipped
            if kept > 0 and self.__m_proc_ring.m_write(processed_samples[skipped:count]) < kept:
                return self.__m_count_failed_block(raw_samples)
            return count
        except Exception:
            return self.__m_count_failed_block(raw_samples)
        finally:
            pass

    def __m_count_failed_block(self, block: np.ndarray) -> int:
        """Count a block that an error kept out of a ring; returns 0, the samples taken.

        When only the raw sound got in, the next block fills the gap with silence.
        """
        try:
            self.__m_failed_frames += int(block.shape[0])
            self.__m_evened_delay = (
                self.__m_raw_ring.m_get_write_position()
                - self.__m_proc_ring.m_get_write_position()
            )
            return 0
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
                self.__m_evened_delay -= self.__m_proc_ring.m_write(self.__m_silence[:gap])
            return 0
        except Exception:
            return 0
        finally:
            pass

    def m_write_until_end(self) -> bool:
        """Writer thread: fill and close both files; True when nobody has ended the take yet.

        Only this thread touches the files, so a stalled disk holds nobody else.
        """
        try:
            is_full = self.__m_drain_rings()
            closed = self.__m_wav_writer.m_close_pair()
            if closed.m_is_err():
                self.__m_note_write_failure(closed.m_get_message())
            return is_full and not self.__m_stop_event.is_set()
        except Exception:
            raise
        finally:
            pass

    def __m_drain_rings(self) -> bool:
        """Write both rings to the files until stopped; True when the take is full."""
        try:
            is_full = False
            max_frames = int(RecorderConstants.MAX_DURATION_SEC * float(self.__m_sample_rate))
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
                        is_full = self.__m_write_chunk(raw_view, proc_view) or is_full
                    else:
                        is_full = True
                        self.__m_notice = self.__m_notice or RecorderConstants.NOTICE_LONGEST_TAKE
                    continue

                if is_full or self.__m_stop_event.is_set():
                    break
                time.sleep(RecorderConstants.WRITER_POLL_SEC)
            return is_full
        except Exception as exc:
            self.__m_note_write_failure(str(exc), exc)
            return True
        finally:
            pass

    def __m_write_chunk(self, raw_chunk: np.ndarray, proc_chunk: np.ndarray) -> bool:
        """Write and measure one chunk of both tracks; True when the disk refused it first."""
        try:
            is_first_failure = not self.__m_wav_writer.m_get_failure()
            written = self.__m_wav_writer.m_write_frames(raw_chunk, proc_chunk)
            self.__m_unwritten_frames += raw_chunk.shape[0] - written
            self.__m_raw_levels.m_add(raw_chunk[:written])
            self.__m_proc_levels.m_add(proc_chunk[:written])
            if written == raw_chunk.shape[0] or not is_first_failure:
                return False
            self.__m_note_write_failure(self.__m_wav_writer.m_get_failure())
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_note_write_failure(self, reason: str, exc: Exception | None = None) -> bool:
        """Log why the disk takes no more sound; the take ends there, if it has not before."""
        try:
            ended_here = RecorderConstants.NOTICE_WRITE_FAILED.format(reason=reason)
            self.__m_notice = self.__m_notice or ended_here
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

    def m_end(self, notice: str, echo_reduction_db: float | None, speaker_name: str) -> bool:
        """Let the writer thread finish the files; a notice the take has already stays."""
        try:
            self.__m_notice = self.__m_notice or notice
            self.__m_echo_reduction_db = echo_reduction_db
            self.__m_speaker_name = speaker_name
            self.__m_stop_event.set()
            return True
        except Exception:
            raise
        finally:
            pass

    def m_wait_for_end(self) -> bool:
        """Writer thread: wait until a full take is ended, by itself or by the user."""
        try:
            return self.__m_stop_event.wait()
        except Exception:
            raise
        finally:
            pass

    def m_set_outcome(self, outcome: ServiceResult[RecordingManifest]) -> bool:
        """Writer thread, at its end: tell whoever waits how the saving went."""
        try:
            self.__m_outcome = outcome
            return True
        except Exception:
            raise
        finally:
            self.__m_has_outcome.set()

    def m_wait_for_outcome(self) -> ServiceResult[RecordingManifest] | None:
        """Wait until the take is saved; None when the disk stalls for too long."""
        try:
            self.__m_has_outcome.wait(timeout=RecorderConstants.WRITER_JOIN_TIMEOUT_SEC)
            return self.__m_outcome
        except Exception:
            raise
        finally:
            pass

    def __m_describe_losses(self) -> str:
        """Return what the user should know about a take that is not complete ('' if it is)."""
        try:
            sentences = [self.__m_notice] if self.__m_notice else []
            is_held_back = self.__m_evened_delay > 0 and self.__m_failed_frames == 0
            if is_held_back and self.__m_wav_writer.m_get_frames_written() == 0:
                sentences.append(RecorderConstants.NOTICE_TOO_SHORT)
            for sentence, frames in (
                (RecorderConstants.NOTICE_SAMPLES_LOST, self.__m_dropped_frames),
                (RecorderConstants.NOTICE_NOT_WRITTEN, self.__m_unwritten_frames),
                (RecorderConstants.NOTICE_BLOCKS_FAILED, self.__m_failed_frames),
            ):
                if frames > 0:
                    lost_ms = round(TimeUnitConstants.MS_PER_SEC * frames / self.__m_sample_rate)
                    sentences.append(sentence.format(lost_ms=lost_ms))
            return " ".join(sentences)
        except Exception:
            return self.__m_notice
        finally:
            pass

    def m_make_manifest(
        self, environment_mode: RuntimeEnvironmentMode | None
    ) -> RecordingManifest:
        """Return the description of the take, once its files are closed."""
        try:
            return RecordingManifest(
                m_recording_id=self.__m_id,
                m_created_iso=self.__m_created_iso,
                m_sample_rate=self.__m_sample_rate,
                m_frame_count=self.__m_wav_writer.m_get_frames_written(),
                m_audition_mode=self.__m_audition.m_mode,
                m_audition_label=self.__m_audition.m_get_display_label(),
                m_selected_node_ids=self.__m_audition.m_selected_ids,
                m_node_params_snapshot=self.__m_node_params,
                m_raw_levels=self.__m_raw_levels.m_measure(),
                m_processed_levels=self.__m_proc_levels.m_measure(),
                m_environment_mode=environment_mode,
                m_aec_avg_erle_db=self.__m_echo_reduction_db,
                m_loopback_device_name=self.__m_speaker_name,
                m_input_device_name=self.__m_input_device_name,
                m_input_device_index=self.__m_input_device_index,
                m_notice=self.__m_describe_losses(),
                m_dropped_frames=(
                    self.__m_dropped_frames + self.__m_unwritten_frames + self.__m_failed_frames
                ),
            )
        except Exception as exc:
            raise RuntimeError(f"The recording could not be described: {exc}") from exc
        finally:
            pass
