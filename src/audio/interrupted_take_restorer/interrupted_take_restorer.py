"""Describes the recordings that were running when the app was ended from outside."""

import wave
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from src.audio.enums import TrackKind
from src.audio.recorder_constants import RecorderConstants
from src.audio.recording_library import RecordingLibrary
from src.audio.recording_manifest import RecordingManifest
from src.audio.track_level_accumulator import TrackLevelAccumulator
from src.common import RuntimeEnvironmentMode
from src.diagnostics import RuntimeEventCategory, RuntimeLog
from src.dsp_graph import AuditionConstants, AuditionMode
from src.dsp_math import AudioFormatAdapter


class InterruptedTakeRestorer:
    """Runs once at the start: both tracks are on the disk, only their description is missing."""

    def __init__(
        self,
        storage_dir: Path,
        library: RecordingLibrary,
        environment_mode: RuntimeEnvironmentMode | None,
    ) -> None:
        """storage_dir is the folder of library."""
        try:
            self.__m_storage_dir: Path = storage_dir
            self.__m_library: RecordingLibrary = library
            self.__m_environment_mode: RuntimeEnvironmentMode | None = environment_mode
        except Exception as exc:
            raise RuntimeError("Failed to initialize InterruptedTakeRestorer") from exc
        finally:
            pass

    def m_restore(self) -> int:
        """Describe every take without a description; return how many are listed again."""
        try:
            if not self.__m_storage_dir.is_dir():
                return 0
            suffix = RecorderConstants.TRACK_SUFFIXES[TrackKind.RAW_INPUT]
            restored = 0
            for raw_path in sorted(self.__m_storage_dir.glob(f"*{suffix}")):
                recording_id = raw_path.name.removesuffix(suffix)
                meta = raw_path.with_name(f"{recording_id}{RecorderConstants.META_SUFFIX}")
                if not meta.exists() and self.__m_restore_take(recording_id):
                    restored += 1
            return restored
        except Exception as exc:
            RuntimeLog.s_Error(
                RecorderConstants.MSG_RESTORE_FAILED, RuntimeEventCategory.RECORDING, exc=exc
            )
            return 0
        finally:
            pass

    def __m_restore_take(self, recording_id: str) -> bool:
        """Measure both tracks and save the description; False for a take without sound."""
        try:
            library = self.__m_library
            raw = self.c_Measure(library.m_get_track_path(recording_id, TrackKind.RAW_INPUT))
            processed = self.c_Measure(
                library.m_get_track_path(recording_id, TrackKind.PROCESSED_MONITOR)
            )
            (rate, raw_frames, raw_levels), (_, processed_frames, processed_levels) = raw, processed
            frames = min(raw_frames, processed_frames)
            if frames == 0:
                return False
            return library.m_save_manifest(
                RecordingManifest(
                    m_recording_id=recording_id,
                    m_created_iso=self.c_ReadStartTime(recording_id),
                    m_sample_rate=rate,
                    m_frame_count=frames,
                    m_audition_mode=AuditionMode.MASTER_OUTPUT,
                    m_audition_label=AuditionConstants.LABEL_MASTER,
                    m_selected_node_ids=(),
                    m_node_params_snapshot={},
                    m_raw_levels=raw_levels.m_measure(),
                    m_processed_levels=processed_levels.m_measure(),
                    m_environment_mode=self.__m_environment_mode,
                    m_notice=RecorderConstants.NOTICE_INTERRUPTED,
                )
            )
        except Exception:  # no such track, or not a WAV file: there is nothing to list
            return False
        finally:
            pass

    @staticmethod
    def c_Measure(path: Path) -> tuple[int, int, TrackLevelAccumulator]:
        """Return the sample rate, the frames and the levels of one track."""
        try:
            levels = TrackLevelAccumulator()
            with wave.open(str(path), "rb") as track:
                while data := track.readframes(RecorderConstants.DISK_CHUNK_FRAMES):
                    samples = np.frombuffer(data, dtype=np.int16)
                    levels.m_add(AudioFormatAdapter.s_PcmToFloat32(samples))
                return track.getframerate(), track.getnframes(), levels
        except Exception as exc:
            raise OSError(f"cannot read {path.name}: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_ReadStartTime(recording_id: str) -> str:
        """Return the start that the name of the take holds, as an ISO time; empty without one."""
        try:
            stamp = recording_id.removeprefix(RecorderConstants.ID_PREFIX)
            date, time_of_day, milliseconds = stamp.split("_")[:3]
            started = datetime.strptime(
                f"{date}_{time_of_day}_{milliseconds}", RecorderConstants.ID_TIME_FORMAT
            )
            return started.replace(tzinfo=timezone.utc).isoformat()
        except ValueError:
            return ""
        finally:
            pass
