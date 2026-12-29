"""Lock-free dual SPSC recorder capturing Raw Mic and Selected Monitor tracks for A/B review."""

import re
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from src.audio.dual_track_recorder_service.utils import (
    Audio_Generate_Recording_Id,
    Audio_Load_Manifests,
    Audio_Measure_Levels,
    Audio_Write_Manifest_Json,
)
from src.audio.enums import RecorderStatus, TrackKind
from src.audio.recorder_constants import RecorderConstants
from src.audio.recording_manifest import RecordingManifest
from src.audio.wav_track_writer import WavTrackWriter
from src.common import RuntimeEnvironmentMode
from src.dsp_core import DspBaseConstants, ServiceResult, StatusCode
from src.dsp_graph import AuditionSelection
from src.dsp_math import LevelMeter, RingBufferConstants, SpscRingBuffer


class DualTrackRecorderService:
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
                self.__m_storage_dir: Path = (
                    repo_root / RecorderConstants.RECORDINGS_REL_DIR
                ).resolve()
            else:
                self.__m_storage_dir = storage_dir.resolve()

            self.m_sample_rate: int = sample_rate
            self.__m_take_rate: int = sample_rate  # rate of both files of the running take
            self.__m_take_notice: str = ""  # why the running take accepts no more sound
            self.__m_dropped_frames: int = 0  # did not fit into the rings of the running take
            self.__m_ring_frames: int = RecorderConstants.REC_RING_CAPACITY
            self.__m_environment_mode: RuntimeEnvironmentMode | None = environment_mode
            self.__m_status: RecorderStatus = RecorderStatus.IDLE
            self.__m_raw_ring: SpscRingBuffer = SpscRingBuffer(RecorderConstants.REC_RING_CAPACITY)
            self.__m_proc_ring: SpscRingBuffer = SpscRingBuffer(RecorderConstants.REC_RING_CAPACITY)
            self.__m_disk_raw: np.ndarray = np.zeros(
                RecorderConstants.DISK_CHUNK_FRAMES, dtype=np.float32
            )
            self.__m_disk_proc: np.ndarray = np.zeros(
                RecorderConstants.DISK_CHUNK_FRAMES, dtype=np.float32
            )
            self.__m_wav_writer: WavTrackWriter = WavTrackWriter()
            self.__m_writer_thread: threading.Thread | None = None
            self.__m_stop_event: threading.Event = threading.Event()
            self.__m_lifecycle_lock: threading.Lock = threading.Lock()
            self.__m_id_regex: re.Pattern[str] = re.compile(RecorderConstants.SAFE_ID_PATTERN)

            self.__m_active_id: str = ""
            self.__m_active_created_iso: str = ""
            self.__m_active_audition: AuditionSelection = AuditionSelection()
            self.__m_active_params: dict[str, object] = {}
            self.__m_active_input_device_name: str = ""
            self.__m_active_input_device_index: int | None = None
            self.__m_raw_peak_lin: float = 0.0
            self.__m_proc_peak_lin: float = 0.0
            self.__m_raw_sum_sq: float = 0.0
            self.__m_proc_sum_sq: float = 0.0
            self.__m_stats_frames: int = 0
        except Exception as exc:
            raise RuntimeError(f"Failed initializing DualTrackRecorderService: {exc}") from exc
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

    def m_set_stream_format(self, sample_rate: int, block_frames: int) -> bool:
        """Set rate and block length of the next takes; a take of another rate gets no more sound.

        One file cannot hold two rates. The take stays open, so that the user's stop saves it.
        """
        try:
            with self.__m_lifecycle_lock:
                self.m_sample_rate = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
                self.__m_ring_frames = max(
                    RecorderConstants.REC_RING_CAPACITY,
                    block_frames * RingBufferConstants.BLOCK_MULTIPLIER,
                )
                is_open = self.__m_status == RecorderStatus.RECORDING
                if is_open and self.m_sample_rate != self.__m_take_rate:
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
    ) -> ServiceResult[str]:
        """Open dual WAV files and start background writer thread; returns recording_id."""
        try:
            with self.__m_lifecycle_lock:
                if self.__m_status == RecorderStatus.RECORDING:
                    return ServiceResult.s_Err(
                        RecorderConstants.MSG_ALREADY_RECORDING,
                        code=StatusCode.INVALID_PARAMETER,
                    )

                rec_id = Audio_Generate_Recording_Id(audition)
                self.__m_storage_dir.mkdir(parents=True, exist_ok=True)
                suffixes = RecorderConstants.TRACK_SUFFIXES
                raw_path = self.__m_storage_dir / f"{rec_id}{suffixes[TrackKind.RAW_INPUT]}"
                proc_path = (
                    self.__m_storage_dir / f"{rec_id}{suffixes[TrackKind.PROCESSED_MONITOR]}"
                )

                self.__m_take_rate = self.m_sample_rate
                self.__m_take_notice = ""
                open_res = self.__m_wav_writer.m_open_pair(
                    raw_path=raw_path,
                    proc_path=proc_path,
                    sample_rate=self.__m_take_rate,
                )
                if open_res.m_is_err():
                    self.__m_status = RecorderStatus.ERROR
                    return open_res.m_as_error()

                self.__m_raw_ring = SpscRingBuffer.s_Ensure(self.__m_raw_ring, self.__m_ring_frames)
                self.__m_proc_ring = SpscRingBuffer.s_Ensure(
                    self.__m_proc_ring, self.__m_ring_frames
                )
                self.__m_raw_ring.m_reset()
                self.__m_proc_ring.m_reset()
                self.__m_dropped_frames = 0
                self.__m_stop_event.clear()

                self.__m_active_id = rec_id
                self.__m_active_created_iso = datetime.now(timezone.utc).isoformat()
                self.__m_active_audition = audition
                self.__m_active_params = dict(node_params_snapshot) if node_params_snapshot else {}
                self.__m_active_input_device_name = input_device_name
                self.__m_active_input_device_index = input_device_index
                self.__m_raw_peak_lin = 0.0
                self.__m_proc_peak_lin = 0.0
                self.__m_raw_sum_sq = 0.0
                self.__m_proc_sum_sq = 0.0
                self.__m_stats_frames = 0

                self.__m_status = RecorderStatus.RECORDING
                self.__m_writer_thread = threading.Thread(
                    target=self.__m_writer_loop,
                    name=RecorderConstants.WRITER_THREAD_NAME,
                    daemon=True,
                )
                self.__m_writer_thread.start()
                return ServiceResult.s_Ok(rec_id, RecorderConstants.MSG_STARTED)
        except Exception as exc:
            return ServiceResult.s_Err(f"Failed starting recording: {exc}", code=StatusCode.ERROR)
        finally:
            pass

    def m_push_aligned_pair(
        self,
        raw_samples: np.ndarray,
        processed_samples: np.ndarray,
    ) -> int:
        """Lock-free real-time push of identical-length (raw, processed) sample blocks.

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
            self.__m_proc_ring.m_write(processed_samples[:count])
            return count
        except Exception:
            return 0
        finally:
            pass

    def __m_accumulate_stats(self, raw_chunk: np.ndarray, proc_chunk: np.ndarray) -> bool:
        """Update running peak linear amplitudes and sum-of-squares energy stats."""
        try:
            if raw_chunk.size == 0:
                return False
            raw_pk = LevelMeter.s_Peak(raw_chunk)
            proc_pk = LevelMeter.s_Peak(proc_chunk)
            if raw_pk > self.__m_raw_peak_lin:
                self.__m_raw_peak_lin = raw_pk
            if proc_pk > self.__m_proc_peak_lin:
                self.__m_proc_peak_lin = proc_pk
            self.__m_raw_sum_sq += LevelMeter.s_Energy(raw_chunk, np.float64)
            self.__m_proc_sum_sq += LevelMeter.s_Energy(proc_chunk, np.float64)
            self.__m_stats_frames += int(raw_chunk.shape[0])
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_writer_loop(self) -> int:
        """Drain dual SPSC rings continuously to WAV files until stopped and emptied."""
        try:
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
                        self.__m_wav_writer.m_write_frames(raw_view, proc_view)
                        self.__m_accumulate_stats(raw_view, proc_view)
                    elif not self.__m_take_notice:
                        self.__m_take_notice = RecorderConstants.NOTICE_LONGEST_TAKE
                    continue

                if self.__m_stop_event.is_set():
                    break
                time.sleep(RecorderConstants.WRITER_POLL_SEC)
            return self.__m_wav_writer.m_get_frames_written()
        except Exception:
            return self.__m_wav_writer.m_get_frames_written()
        finally:
            pass

    def __m_describe_take(self) -> str:
        """Return what the user should know about a take that is not complete ('' if it is)."""
        try:
            if self.__m_dropped_frames <= 0:
                return self.__m_take_notice
            lost_ms = DspBaseConstants.MS_PER_SEC * self.__m_dropped_frames / self.__m_take_rate
            lost = RecorderConstants.NOTICE_SAMPLES_LOST.format(lost_ms=round(lost_ms))
            return f"{self.__m_take_notice} {lost}".strip()
        except Exception:
            return self.__m_take_notice
        finally:
            pass

    def m_stop_recording(
        self,
        aec_avg_erle_db: float | None = None,
        loopback_device_name: str = "",
    ) -> ServiceResult[RecordingManifest]:
        """Flush rings, finalize WAV headers, write manifest JSON, and return manifest."""
        try:
            with self.__m_lifecycle_lock:
                if self.__m_status != RecorderStatus.RECORDING:
                    return ServiceResult.s_Err(
                        RecorderConstants.MSG_NOT_RECORDING,
                        code=StatusCode.INVALID_PARAMETER,
                    )

                self.__m_status = RecorderStatus.FINALIZING
                self.__m_stop_event.set()
                if self.__m_writer_thread is not None and self.__m_writer_thread.is_alive():
                    self.__m_writer_thread.join(timeout=RecorderConstants.WRITER_JOIN_TIMEOUT_SEC)
                self.__m_writer_thread = None

                close_res = self.__m_wav_writer.m_close_pair()
                total_frames = close_res.m_get_data() or 0

                manifest = RecordingManifest(
                    recording_id=self.__m_active_id,
                    created_iso=self.__m_active_created_iso,
                    sample_rate=self.__m_take_rate,
                    frame_count=total_frames,
                    audition_mode=self.__m_active_audition.m_get_mode(),
                    audition_label=self.__m_active_audition.m_get_display_label(),
                    selected_node_ids=self.__m_active_audition.m_get_selected_ids(),
                    node_params_snapshot=self.__m_active_params,
                    raw_levels=Audio_Measure_Levels(
                        self.__m_raw_peak_lin, self.__m_raw_sum_sq, self.__m_stats_frames
                    ),
                    processed_levels=Audio_Measure_Levels(
                        self.__m_proc_peak_lin, self.__m_proc_sum_sq, self.__m_stats_frames
                    ),
                    environment_mode=self.__m_environment_mode,
                    aec_avg_erle_db=aec_avg_erle_db,
                    loopback_device_name=loopback_device_name,
                    input_device_name=self.__m_active_input_device_name,
                    input_device_index=self.__m_active_input_device_index,
                    notice=self.__m_describe_take(),
                    dropped_frames=self.__m_dropped_frames,
                )

                self.__m_status = RecorderStatus.IDLE
                if not Audio_Write_Manifest_Json(self.__m_storage_dir, manifest):
                    return ServiceResult.s_Err(RecorderConstants.MSG_MANIFEST_NOT_SAVED)
                return ServiceResult.s_Ok(manifest, RecorderConstants.MSG_STOPPED)
        except Exception as exc:
            self.__m_status = RecorderStatus.ERROR
            return ServiceResult.s_Err(f"Stop recording failed: {exc}", code=StatusCode.ERROR)
        finally:
            pass

    def __m_is_valid_recording_id(self, recording_id: str) -> bool:
        """Validate recording_id strictly against safe character pattern."""
        try:
            return bool(self.__m_id_regex.match(recording_id))
        except Exception:
            return False
        finally:
            pass

    def m_get_audio_file_path(
        self,
        recording_id: str,
        track: TrackKind,
    ) -> ServiceResult[Path]:
        """Resolve a recording's WAV path with strict storage_dir confinement."""
        try:
            if not self.__m_is_valid_recording_id(recording_id):
                return ServiceResult.s_Err(
                    RecorderConstants.MSG_INVALID_ID,
                    code=StatusCode.INVALID_PARAMETER,
                )
            suffix = RecorderConstants.TRACK_SUFFIXES[track]
            candidate = (self.__m_storage_dir / f"{recording_id}{suffix}").resolve()
            if not candidate.is_relative_to(self.__m_storage_dir) or not candidate.is_file():
                return ServiceResult.s_Err(
                    f"{RecorderConstants.MSG_NOT_FOUND}: {recording_id}/{track.value}",
                    code=StatusCode.NOT_FOUND,
                )
            return ServiceResult.s_Ok(candidate)
        except Exception as exc:
            return ServiceResult.s_Err(f"Failed locating audio track: {exc}")
        finally:
            pass

    def m_list_recordings(self) -> list[RecordingManifest]:
        """Load and return all saved RecordingManifests sorted newest-first."""
        try:
            return Audio_Load_Manifests(self.__m_storage_dir)
        except Exception:
            return []
        finally:
            pass

    def m_delete_recording(self, recording_id: str) -> ServiceResult[bool]:
        """Delete WAV track pair and manifest JSON for recording_id safely."""
        try:
            if not self.__m_is_valid_recording_id(recording_id):
                return ServiceResult.s_Err(
                    RecorderConstants.MSG_INVALID_ID,
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            removed_any = False
            for suffix in (
                *RecorderConstants.TRACK_SUFFIXES.values(),
                RecorderConstants.META_SUFFIX,
            ):
                target = (self.__m_storage_dir / f"{recording_id}{suffix}").resolve()
                if target.is_relative_to(self.__m_storage_dir) and target.is_file():
                    target.unlink()
                    removed_any = True
            if not removed_any:
                return ServiceResult.s_Err(
                    f"{RecorderConstants.MSG_NOT_FOUND}: {recording_id}",
                    code=StatusCode.NOT_FOUND,
                    data=False,
                )
            return ServiceResult.s_Ok(True, RecorderConstants.MSG_DELETED)
        except Exception as exc:
            return ServiceResult.s_Err(f"Failed deleting recording: {exc}", data=False)
        finally:
            pass
