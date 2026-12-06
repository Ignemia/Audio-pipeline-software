"""Dual-track lock-free A/B audio recorder capturing Raw Mic and Selected Monitor WAV files."""

import json
import math
import re
import threading
import time
import wave
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path

import numpy as np

from src.audio.ring_buffer import SpscRingBuffer
from src.dsp_core import DspBaseConstants, ServiceResult, StatusCode
from src.dsp_graph import AuditionSelection
from src.dsp_math import DspUnitConverter
from src.visualizer.telemetry import TelemetryConstants


class RecorderStatus(Enum):
    """Lifecycle states of DualTrackRecorderService."""

    IDLE = "IDLE"
    RECORDING = "RECORDING"
    FINALIZING = "FINALIZING"
    ERROR = "ERROR"


class TrackKind(Enum):
    """Dual-track identifiers for raw vs. filtered A/B review."""

    RAW_INPUT = "raw"
    PROCESSED_MONITOR = "processed"


class RecorderConstants:
    """Storage naming, ring buffer sizing, and PCM WAV conversion constants."""

    REC_RING_CAPACITY: int = 32768
    DISK_CHUNK_FRAMES: int = 2048
    WRITER_POLL_SEC: float = 0.01
    WRITER_JOIN_TIMEOUT_SEC: float = 3.0
    MAX_DURATION_SEC: float = 300.0
    RECORDINGS_REL_DIR: str = "recordings"
    WAV_CHANNELS: int = 1
    WAV_SAMPLE_WIDTH_BYTES: int = 2
    INT16_MAX_SCALE: float = 32767.0
    CLIP_MIN: float = -1.0
    CLIP_MAX: float = 1.0
    RAW_SUFFIX: str = "_raw.wav"
    PROCESSED_SUFFIX: str = "_processed.wav"
    META_SUFFIX: str = "_meta.json"
    SAFE_ID_PATTERN: str = r"^[A-Za-z0-9_-]{3,80}$"
    WRITER_THREAD_NAME: str = "ResonantAudioDualTrackWriter"
    MSG_ALREADY_RECORDING: str = "Recording is already in progress"
    MSG_NOT_RECORDING: str = "No active recording to stop"
    MSG_NOT_FOUND: str = "Recording not found"
    MSG_INVALID_ID: str = "Invalid recording identifier"
    MSG_STARTED: str = "Dual-track A/B recording started"
    MSG_STOPPED: str = "Dual-track A/B recording finalized"
    MSG_DELETED: str = "Recording deleted"


class RecordingManifestKeys:
    """Canonical JSON keys for RecordingManifest persistence and REST payloads."""

    RECORDING_ID: str = "recording_id"
    CREATED_ISO: str = "created_iso"
    SAMPLE_RATE: str = "sample_rate"
    FRAME_COUNT: str = "frame_count"
    DURATION_SEC: str = "duration_sec"
    AUDITION_MODE: str = "audition_mode"
    AUDITION_LABEL: str = "audition_label"
    SELECTED_NODE_IDS: str = "selected_node_ids"
    NODE_PARAMS_SNAPSHOT: str = "node_params_snapshot"
    RAW_PEAK_DBFS: str = "raw_peak_dbfs"
    RAW_RMS_DBFS: str = "raw_rms_dbfs"
    PROC_PEAK_DBFS: str = "proc_peak_dbfs"
    PROC_RMS_DBFS: str = "proc_rms_dbfs"
    PEAK_DELTA_DB: str = "peak_delta_db"
    RMS_DELTA_DB: str = "rms_delta_db"
    RAW_AUDIO_URL: str = "raw_audio_url"
    PROC_AUDIO_URL: str = "processed_audio_url"
    ENVIRONMENT_MODE: str = "environment_mode"
    DEFAULT_ENVIRONMENT_MODE: str = "full_workstation"
    AEC_AVG_ERLE_DB: str = "aec_avg_erle_db"
    LOOPBACK_DEVICE_NAME: str = "loopback_device_name"
    INPUT_DEVICE_NAME: str = "input_device_name"
    INPUT_DEVICE_INDEX: str = "input_device_index"


class RecordingManifest:
    """Immutable metadata record for one synchronized Raw + Processed A/B filter recording."""

    def __init__(
        self,
        recording_id: str,
        created_iso: str,
        sample_rate: int,
        frame_count: int,
        audition_mode: str,
        audition_label: str,
        selected_node_ids: tuple[str, ...],
        node_params_snapshot: dict[str, object],
        raw_peak_dbfs: float,
        raw_rms_dbfs: float,
        proc_peak_dbfs: float,
        proc_rms_dbfs: float,
        environment_mode: str = RecordingManifestKeys.DEFAULT_ENVIRONMENT_MODE,
        aec_avg_erle_db: float | None = None,
        loopback_device_name: str = "",
        input_device_name: str = "",
        input_device_index: int | None = None,
    ) -> None:
        self._recording_id: str = recording_id
        self._created_iso: str = created_iso
        self.m_sample_rate: int = sample_rate
        self._frame_count: int = frame_count
        self._duration_sec: float = (
            float(frame_count) / float(sample_rate) if sample_rate > 0 else 0.0
        )
        self._audition_mode: str = audition_mode
        self._audition_label: str = audition_label
        self._selected_node_ids: tuple[str, ...] = selected_node_ids
        self._node_params_snapshot: dict[str, object] = node_params_snapshot
        self._raw_peak_dbfs: float = raw_peak_dbfs
        self._raw_rms_dbfs: float = raw_rms_dbfs
        self._proc_peak_dbfs: float = proc_peak_dbfs
        self._proc_rms_dbfs: float = proc_rms_dbfs
        self._environment_mode: str = environment_mode
        self._aec_avg_erle_db: float | None = aec_avg_erle_db
        self._loopback_device_name: str = loopback_device_name
        self._input_device_name: str = input_device_name
        self._input_device_index: int | None = input_device_index

    def get_recording_id(self) -> str:
        """Return unique recording identifier."""
        return self._recording_id

    def get_frame_count(self) -> int:
        """Return total synchronized sample frames written to both WAV tracks."""
        return self._frame_count

    def get_duration_sec(self) -> float:
        """Return recording duration in seconds."""
        return self._duration_sec

    def get_raw_peak_dbfs(self) -> float:
        """Return peak dBFS of the raw microphone track."""
        return self._raw_peak_dbfs

    def get_proc_peak_dbfs(self) -> float:
        """Return peak dBFS of the processed monitor track."""
        return self._proc_peak_dbfs

    def get_rms_delta_db(self) -> float:
        """Return processed RMS minus raw RMS in dB."""
        return self._proc_rms_dbfs - self._raw_rms_dbfs

    def get_input_device_name(self) -> str:
        """Return hardware microphone name active during this recording."""
        return self._input_device_name

    def get_input_device_index(self) -> int | None:
        """Return hardware microphone device index active during this recording."""
        return self._input_device_index

    def to_dict(self) -> dict[str, object]:
        """Serialize manifest to JSON dictionary including track audio URLs."""
        payload: dict[str, object] = {
            RecordingManifestKeys.RECORDING_ID: self._recording_id,
            RecordingManifestKeys.CREATED_ISO: self._created_iso,
            RecordingManifestKeys.SAMPLE_RATE: self.m_sample_rate,
            RecordingManifestKeys.FRAME_COUNT: self._frame_count,
            RecordingManifestKeys.DURATION_SEC: round(self._duration_sec, 3),
            RecordingManifestKeys.AUDITION_MODE: self._audition_mode,
            RecordingManifestKeys.AUDITION_LABEL: self._audition_label,
            RecordingManifestKeys.SELECTED_NODE_IDS: list(self._selected_node_ids),
            RecordingManifestKeys.NODE_PARAMS_SNAPSHOT: self._node_params_snapshot,
            RecordingManifestKeys.RAW_PEAK_DBFS: round(self._raw_peak_dbfs, 2),
            RecordingManifestKeys.RAW_RMS_DBFS: round(self._raw_rms_dbfs, 2),
            RecordingManifestKeys.PROC_PEAK_DBFS: round(self._proc_peak_dbfs, 2),
            RecordingManifestKeys.PROC_RMS_DBFS: round(self._proc_rms_dbfs, 2),
            RecordingManifestKeys.PEAK_DELTA_DB: round(
                self._proc_peak_dbfs - self._raw_peak_dbfs, 2
            ),
            RecordingManifestKeys.RMS_DELTA_DB: round(self._proc_rms_dbfs - self._raw_rms_dbfs, 2),
            RecordingManifestKeys.RAW_AUDIO_URL: (
                f"/api/recordings/{self._recording_id}/audio/{TrackKind.RAW_INPUT.value}"
            ),
            RecordingManifestKeys.PROC_AUDIO_URL: (
                f"/api/recordings/{self._recording_id}/audio/{TrackKind.PROCESSED_MONITOR.value}"
            ),
            RecordingManifestKeys.ENVIRONMENT_MODE: self._environment_mode,
        }
        if self._aec_avg_erle_db is not None:
            payload[RecordingManifestKeys.AEC_AVG_ERLE_DB] = round(self._aec_avg_erle_db, 2)
        if self._loopback_device_name:
            payload[RecordingManifestKeys.LOOPBACK_DEVICE_NAME] = self._loopback_device_name
        if self._input_device_name:
            payload[RecordingManifestKeys.INPUT_DEVICE_NAME] = self._input_device_name
        if self._input_device_index is not None:
            payload[RecordingManifestKeys.INPUT_DEVICE_INDEX] = self._input_device_index
        return payload

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "RecordingManifest":
        """Reconstruct a RecordingManifest from persisted JSON metadata."""
        raw_ids = data.get(RecordingManifestKeys.SELECTED_NODE_IDS, [])
        sel_ids = tuple(str(item) for item in raw_ids) if isinstance(raw_ids, list) else ()
        raw_params = data.get(RecordingManifestKeys.NODE_PARAMS_SNAPSHOT, {})
        params_dict = dict(raw_params) if isinstance(raw_params, dict) else {}
        raw_erle = data.get(RecordingManifestKeys.AEC_AVG_ERLE_DB)
        parsed_erle = float(raw_erle) if isinstance(raw_erle, (int, float)) else None
        raw_dev_idx = data.get(RecordingManifestKeys.INPUT_DEVICE_INDEX)
        parsed_dev_idx = (
            raw_dev_idx
            if isinstance(raw_dev_idx, int) and not isinstance(raw_dev_idx, bool)
            else None
        )
        return cls(
            recording_id=str(data.get(RecordingManifestKeys.RECORDING_ID, "")),
            created_iso=str(data.get(RecordingManifestKeys.CREATED_ISO, "")),
            sample_rate=int(
                str(
                    data.get(
                        RecordingManifestKeys.SAMPLE_RATE, DspBaseConstants.DEFAULT_SAMPLE_RATE
                    )
                )
            ),
            frame_count=int(str(data.get(RecordingManifestKeys.FRAME_COUNT, 0))),
            audition_mode=str(data.get(RecordingManifestKeys.AUDITION_MODE, "output")),
            audition_label=str(data.get(RecordingManifestKeys.AUDITION_LABEL, "Master Output")),
            selected_node_ids=sel_ids,
            node_params_snapshot=params_dict,
            raw_peak_dbfs=float(
                str(data.get(RecordingManifestKeys.RAW_PEAK_DBFS, TelemetryConstants.FLOOR_DBFS))
            ),
            raw_rms_dbfs=float(
                str(data.get(RecordingManifestKeys.RAW_RMS_DBFS, TelemetryConstants.FLOOR_DBFS))
            ),
            proc_peak_dbfs=float(
                str(data.get(RecordingManifestKeys.PROC_PEAK_DBFS, TelemetryConstants.FLOOR_DBFS))
            ),
            proc_rms_dbfs=float(
                str(data.get(RecordingManifestKeys.PROC_RMS_DBFS, TelemetryConstants.FLOOR_DBFS))
            ),
            environment_mode=str(
                data.get(
                    RecordingManifestKeys.ENVIRONMENT_MODE,
                    RecordingManifestKeys.DEFAULT_ENVIRONMENT_MODE,
                )
            ),
            aec_avg_erle_db=parsed_erle,
            loopback_device_name=str(data.get(RecordingManifestKeys.LOOPBACK_DEVICE_NAME, "")),
            input_device_name=str(data.get(RecordingManifestKeys.INPUT_DEVICE_NAME, "")),
            input_device_index=parsed_dev_idx,
        )


class WavTrackWriter:
    """Streams synchronized mono 16-bit PCM WAV pairs strictly on the background writer thread."""

    def __init__(self) -> None:
        self._raw_wav: wave.Wave_write | None = None
        self._proc_wav: wave.Wave_write | None = None
        self._frames_written: int = 0

    def open_pair(
        self,
        raw_path: Path,
        proc_path: Path,
        sample_rate: int,
    ) -> ServiceResult[bool]:
        """Create and initialize headers for both Raw and Processed WAV files."""
        try:
            raw_path.parent.mkdir(parents=True, exist_ok=True)
            raw_w = wave.open(str(raw_path), "wb")  # noqa: SIM115
            raw_w.setnchannels(RecorderConstants.WAV_CHANNELS)
            raw_w.setsampwidth(RecorderConstants.WAV_SAMPLE_WIDTH_BYTES)
            raw_w.setframerate(sample_rate)

            proc_w = wave.open(str(proc_path), "wb")  # noqa: SIM115
            proc_w.setnchannels(RecorderConstants.WAV_CHANNELS)
            proc_w.setsampwidth(RecorderConstants.WAV_SAMPLE_WIDTH_BYTES)
            proc_w.setframerate(sample_rate)

            self._raw_wav = raw_w
            self._proc_wav = proc_w
            self._frames_written = 0
            return ServiceResult.s_Ok(True, "WAV pair opened")
        except OSError as exc:
            self.close_pair()
            return ServiceResult.s_Err(
                f"Failed to open WAV files: {exc}", code=StatusCode.ERROR, data=False
            )

    @classmethod
    def _float32_to_pcm16_bytes(cls, samples: np.ndarray) -> bytes:
        """Clamp float32 [-1.0, +1.0] samples and encode as little-endian signed int16 bytes."""
        clipped = np.clip(samples, RecorderConstants.CLIP_MIN, RecorderConstants.CLIP_MAX)
        scaled = np.rint(clipped * RecorderConstants.INT16_MAX_SCALE).astype("<i2")
        return scaled.tobytes()

    def write_frames(self, raw_chunk: np.ndarray, proc_chunk: np.ndarray) -> int:
        """Write an identical sample count to both WAV files; returns frames written."""
        if self._raw_wav is None or self._proc_wav is None:
            return 0
        count = min(int(raw_chunk.shape[0]), int(proc_chunk.shape[0]))
        if count <= 0:
            return 0
        self._raw_wav.writeframes(self._float32_to_pcm16_bytes(raw_chunk[:count]))
        self._proc_wav.writeframes(self._float32_to_pcm16_bytes(proc_chunk[:count]))
        self._frames_written += count
        return count

    def get_frames_written(self) -> int:
        """Return cumulative synchronized frames flushed to disk."""
        return self._frames_written

    def close_pair(self) -> ServiceResult[int]:
        """Finalize WAV headers and close both file handles."""
        written = self._frames_written
        if self._raw_wav is not None:
            self._raw_wav.close()
            self._raw_wav = None
        if self._proc_wav is not None:
            self._proc_wav.close()
            self._proc_wav = None
        return ServiceResult.s_Ok(written, "WAV pair closed")


class DualTrackRecorderService:
    """Lock-free dual SPSC recorder capturing Raw Mic and Selected Monitor tracks for A/B review."""

    def __init__(
        self,
        storage_dir: Path | None = None,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        ring_capacity: int = RecorderConstants.REC_RING_CAPACITY,
        environment_mode: str = RecordingManifestKeys.DEFAULT_ENVIRONMENT_MODE,
    ) -> None:
        if storage_dir is None:
            repo_root = Path(__file__).resolve().parent.parent.parent
            self._storage_dir: Path = (repo_root / RecorderConstants.RECORDINGS_REL_DIR).resolve()
        else:
            self._storage_dir = storage_dir.resolve()

        self.m_sample_rate: int = sample_rate
        self._environment_mode: str = environment_mode
        self._status: RecorderStatus = RecorderStatus.IDLE
        self._raw_ring: SpscRingBuffer = SpscRingBuffer(capacity=ring_capacity)
        self._proc_ring: SpscRingBuffer = SpscRingBuffer(capacity=ring_capacity)
        self._disk_raw: np.ndarray = np.zeros(RecorderConstants.DISK_CHUNK_FRAMES, dtype=np.float32)
        self._disk_proc: np.ndarray = np.zeros(
            RecorderConstants.DISK_CHUNK_FRAMES, dtype=np.float32
        )
        self._wav_writer: WavTrackWriter = WavTrackWriter()
        self._writer_thread: threading.Thread | None = None
        self._stop_event: threading.Event = threading.Event()
        self._lifecycle_lock: threading.Lock = threading.Lock()
        self._id_regex: re.Pattern[str] = re.compile(RecorderConstants.SAFE_ID_PATTERN)

        # Active recording session metadata & running energy accumulators
        self._active_id: str = ""
        self._active_created_iso: str = ""
        self._active_audition: AuditionSelection = AuditionSelection()
        self._active_params: dict[str, object] = {}
        self._active_input_device_name: str = ""
        self._active_input_device_index: int | None = None
        self._raw_peak_lin: float = 0.0
        self._proc_peak_lin: float = 0.0
        self._raw_sum_sq: float = 0.0
        self._proc_sum_sq: float = 0.0
        self._stats_frames: int = 0

    def get_storage_dir(self) -> Path:
        """Return resolved directory where recordings are saved."""
        return self._storage_dir

    def get_status(self) -> RecorderStatus:
        """Return current recorder lifecycle status."""
        return self._status

    def is_recording(self) -> bool:
        """Return True when dual-track capture is actively accepting frames."""
        return self._status == RecorderStatus.RECORDING

    def get_environment_mode(self) -> str:
        """Return runtime environment mode recorded into new manifests."""
        return self._environment_mode

    def set_environment_mode(self, mode: str) -> bool:
        """Set runtime environment mode label stored in recording manifests."""
        self._environment_mode = mode
        return True

    def set_sample_rate(self, sample_rate: int) -> bool:
        """Update sample rate used for future recordings."""
        self.m_sample_rate = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
        return True

    def _generate_recording_id(self, audition: AuditionSelection) -> str:
        """Create a safe, chronological recording ID tagged with the auditioned filter."""
        now = datetime.now(timezone.utc)
        stamp = now.strftime("%Y%m%d_%H%M%S_%f")[:-3]
        raw_tag = "_".join(audition.m_get_selected_ids()) or "master"
        safe_tag = re.sub(r"[^A-Za-z0-9_-]+", "_", raw_tag)[:24]
        return f"rec_{stamp}_{safe_tag}"

    def start_recording(
        self,
        audition: AuditionSelection,
        node_params_snapshot: dict[str, object] | None = None,
        input_device_name: str = "",
        input_device_index: int | None = None,
    ) -> ServiceResult[str]:
        """Open dual WAV files and start background writer thread; returns recording_id."""
        with self._lifecycle_lock:
            if self._status == RecorderStatus.RECORDING:
                return ServiceResult.s_Err(
                    RecorderConstants.MSG_ALREADY_RECORDING,
                    code=StatusCode.INVALID_PARAMETER,
                )

            rec_id = self._generate_recording_id(audition)
            self._storage_dir.mkdir(parents=True, exist_ok=True)
            raw_path = self._storage_dir / f"{rec_id}{RecorderConstants.RAW_SUFFIX}"
            proc_path = self._storage_dir / f"{rec_id}{RecorderConstants.PROCESSED_SUFFIX}"

            open_res = self._wav_writer.open_pair(
                raw_path=raw_path,
                proc_path=proc_path,
                sample_rate=self.m_sample_rate,
            )
            if open_res.m_is_err():
                self._status = RecorderStatus.ERROR
                return ServiceResult.s_Err(open_res.m_get_message(), code=StatusCode.ERROR)

            self._raw_ring.reset()
            self._proc_ring.reset()
            self._stop_event.clear()

            self._active_id = rec_id
            self._active_created_iso = datetime.now(timezone.utc).isoformat()
            self._active_audition = audition
            self._active_params = dict(node_params_snapshot) if node_params_snapshot else {}
            self._active_input_device_name = input_device_name
            self._active_input_device_index = input_device_index
            self._raw_peak_lin = 0.0
            self._proc_peak_lin = 0.0
            self._raw_sum_sq = 0.0
            self._proc_sum_sq = 0.0
            self._stats_frames = 0

            self._status = RecorderStatus.RECORDING
            self._writer_thread = threading.Thread(
                target=self._writer_loop,
                name=RecorderConstants.WRITER_THREAD_NAME,
                daemon=True,
            )
            self._writer_thread.start()
            return ServiceResult.s_Ok(rec_id, RecorderConstants.MSG_STARTED)

    def push_aligned_pair(
        self,
        raw_samples: np.ndarray,
        processed_samples: np.ndarray,
    ) -> int:
        """Lock-free real-time push of identical-length (raw, processed) sample blocks."""
        if self._status != RecorderStatus.RECORDING:
            return 0
        count = min(
            int(raw_samples.shape[0]),
            int(processed_samples.shape[0]),
            self._raw_ring.available_write(),
            self._proc_ring.available_write(),
        )
        if count <= 0:
            return 0
        self._raw_ring.write(raw_samples[:count])
        self._proc_ring.write(processed_samples[:count])
        return count

    def _accumulate_stats(self, raw_chunk: np.ndarray, proc_chunk: np.ndarray) -> bool:
        """Update running peak linear amplitudes and sum-of-squares energy stats."""
        if raw_chunk.size == 0:
            return False
        raw_pk = float(np.max(np.abs(raw_chunk)))
        proc_pk = float(np.max(np.abs(proc_chunk)))
        if raw_pk > self._raw_peak_lin:
            self._raw_peak_lin = raw_pk
        if proc_pk > self._proc_peak_lin:
            self._proc_peak_lin = proc_pk
        self._raw_sum_sq += float(np.sum(np.square(raw_chunk, dtype=np.float64)))
        self._proc_sum_sq += float(np.sum(np.square(proc_chunk, dtype=np.float64)))
        self._stats_frames += int(raw_chunk.shape[0])
        return True

    def _writer_loop(self) -> int:
        """Drain dual SPSC rings continuously to WAV files until stopped and emptied."""
        max_frames = int(RecorderConstants.MAX_DURATION_SEC * float(self.m_sample_rate))
        while True:
            avail = min(
                self._raw_ring.available_read(),
                self._proc_ring.available_read(),
                RecorderConstants.DISK_CHUNK_FRAMES,
            )
            if avail > 0:
                raw_view = self._disk_raw[:avail]
                proc_view = self._disk_proc[:avail]
                self._raw_ring.read_into(raw_view)
                self._proc_ring.read_into(proc_view)
                if self._wav_writer.get_frames_written() < max_frames:
                    self._wav_writer.write_frames(raw_view, proc_view)
                    self._accumulate_stats(raw_view, proc_view)
                continue

            if self._stop_event.is_set():
                break
            time.sleep(RecorderConstants.WRITER_POLL_SEC)
        return self._wav_writer.get_frames_written()

    @classmethod
    def _linear_to_dbfs(cls, value: float) -> float:
        """Convert non-negative linear amplitude to clamped dBFS."""
        return DspUnitConverter.s_LinearToDb(value, TelemetryConstants.FLOOR_DBFS)

    def stop_recording(
        self,
        aec_avg_erle_db: float | None = None,
        loopback_device_name: str = "",
    ) -> ServiceResult[RecordingManifest]:
        """Flush rings, finalize WAV headers, write manifest JSON, and return RecordingManifest."""
        with self._lifecycle_lock:
            if self._status != RecorderStatus.RECORDING:
                return ServiceResult.s_Err(
                    RecorderConstants.MSG_NOT_RECORDING,
                    code=StatusCode.INVALID_PARAMETER,
                )

            self._status = RecorderStatus.FINALIZING
            self._stop_event.set()
            if self._writer_thread is not None and self._writer_thread.is_alive():
                self._writer_thread.join(timeout=RecorderConstants.WRITER_JOIN_TIMEOUT_SEC)
            self._writer_thread = None

            close_res = self._wav_writer.close_pair()
            total_frames = close_res.m_get_data() or 0

            raw_rms_lin = (
                math.sqrt(self._raw_sum_sq / float(self._stats_frames))
                if self._stats_frames > 0
                else 0.0
            )
            proc_rms_lin = (
                math.sqrt(self._proc_sum_sq / float(self._stats_frames))
                if self._stats_frames > 0
                else 0.0
            )

            manifest = RecordingManifest(
                recording_id=self._active_id,
                created_iso=self._active_created_iso,
                sample_rate=self.m_sample_rate,
                frame_count=total_frames,
                audition_mode=self._active_audition.m_get_mode().value,
                audition_label=self._active_audition.m_get_display_label(),
                selected_node_ids=self._active_audition.m_get_selected_ids(),
                node_params_snapshot=self._active_params,
                raw_peak_dbfs=self._linear_to_dbfs(self._raw_peak_lin),
                raw_rms_dbfs=self._linear_to_dbfs(raw_rms_lin),
                proc_peak_dbfs=self._linear_to_dbfs(self._proc_peak_lin),
                proc_rms_dbfs=self._linear_to_dbfs(proc_rms_lin),
                environment_mode=self._environment_mode,
                aec_avg_erle_db=aec_avg_erle_db,
                loopback_device_name=loopback_device_name,
                input_device_name=self._active_input_device_name,
                input_device_index=self._active_input_device_index,
            )

            meta_path = self._storage_dir / f"{self._active_id}{RecorderConstants.META_SUFFIX}"
            meta_path.write_text(json.dumps(manifest.to_dict(), indent=2), encoding="utf-8")

            self._status = RecorderStatus.IDLE
            return ServiceResult.s_Ok(manifest, RecorderConstants.MSG_STOPPED)

    def _is_valid_recording_id(self, recording_id: str) -> bool:
        """Validate recording_id strictly against safe character pattern (blocks traversal)."""
        return bool(self._id_regex.match(recording_id))

    def get_audio_file_path(
        self,
        recording_id: str,
        track: TrackKind,
    ) -> ServiceResult[Path]:
        """Resolve a recording's WAV path with strict storage_dir confinement."""
        if not self._is_valid_recording_id(recording_id):
            return ServiceResult.s_Err(
                RecorderConstants.MSG_INVALID_ID,
                code=StatusCode.INVALID_PARAMETER,
            )
        suffix = (
            RecorderConstants.RAW_SUFFIX
            if track == TrackKind.RAW_INPUT
            else RecorderConstants.PROCESSED_SUFFIX
        )
        candidate = (self._storage_dir / f"{recording_id}{suffix}").resolve()
        if not candidate.is_relative_to(self._storage_dir) or not candidate.is_file():
            return ServiceResult.s_Err(
                f"{RecorderConstants.MSG_NOT_FOUND}: {recording_id}/{track.value}",
                code=StatusCode.INVALID_PARAMETER,
            )
        return ServiceResult.s_Ok(candidate)

    def list_recordings(self) -> list[RecordingManifest]:
        """Load and return all saved RecordingManifests sorted newest-first."""
        if not self._storage_dir.exists():
            return []
        manifests: list[RecordingManifest] = []
        for meta_file in self._storage_dir.glob(f"*{RecorderConstants.META_SUFFIX}"):
            try:
                parsed = json.loads(meta_file.read_text(encoding="utf-8"))
                if isinstance(parsed, dict):
                    manifests.append(RecordingManifest.from_dict(parsed))
            except (OSError, ValueError):
                continue
        manifests.sort(key=lambda m: m.get_recording_id(), reverse=True)
        return manifests

    def delete_recording(self, recording_id: str) -> ServiceResult[bool]:
        """Delete WAV track pair and manifest JSON for recording_id safely."""
        if not self._is_valid_recording_id(recording_id):
            return ServiceResult.s_Err(
                RecorderConstants.MSG_INVALID_ID,
                code=StatusCode.INVALID_PARAMETER,
                data=False,
            )
        removed_any = False
        for suffix in (
            RecorderConstants.RAW_SUFFIX,
            RecorderConstants.PROCESSED_SUFFIX,
            RecorderConstants.META_SUFFIX,
        ):
            target = (self._storage_dir / f"{recording_id}{suffix}").resolve()
            if target.is_relative_to(self._storage_dir) and target.is_file():
                target.unlink()
                removed_any = True
        if not removed_any:
            return ServiceResult.s_Err(
                f"{RecorderConstants.MSG_NOT_FOUND}: {recording_id}",
                code=StatusCode.INVALID_PARAMETER,
                data=False,
            )
        return ServiceResult.s_Ok(True, RecorderConstants.MSG_DELETED)


__all__ = [
    "RecorderStatus",
    "TrackKind",
    "RecorderConstants",
    "RecordingManifestKeys",
    "RecordingManifest",
    "WavTrackWriter",
    "DualTrackRecorderService",
]
