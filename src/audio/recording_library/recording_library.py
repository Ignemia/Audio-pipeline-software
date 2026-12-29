"""Folder of the finished recordings: names, files and descriptions of the takes."""

import json
import re
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

from src.audio.enums import TrackKind
from src.audio.recorder_constants import RecorderConstants
from src.audio.recording_manifest import RecordingManifest
from src.common import AtomicFileWriter
from src.diagnostics import LoggedFailure, RuntimeEventCategory, RuntimeLog
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_graph import AuditionSelection


class RecordingLibrary:
    """Lists, finds, describes and deletes takes; every path stays inside its folder."""

    def __init__(self, storage_dir: Path) -> None:
        """Bind the folder of the takes; it is created with the first take."""
        try:
            self.__m_storage_dir: Path = storage_dir.resolve()
            self.__m_id_regex: re.Pattern[str] = re.compile(RecorderConstants.SAFE_ID_PATTERN)
            self.__m_reported_files: set[str] = set()  # damaged ones, each logged once
            self.__m_undescribed: dict[str, RecordingManifest] = {}  # not saved, listed from here
        except Exception as exc:
            raise RuntimeError(f"Failed initializing RecordingLibrary: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_MakeRecordingId(audition: AuditionSelection) -> str:
        """Create a safe, chronological recording ID tagged with the auditioned filter."""
        try:
            now = datetime.now(timezone.utc)
            cut = RecorderConstants.ID_TIME_CUT_DIGITS
            stamp = now.strftime(RecorderConstants.ID_TIME_FORMAT)[:-cut]
            raw_tag = "_".join(audition.m_selected_ids) or RecorderConstants.ID_DEFAULT_TAG
            safe_tag = re.sub(RecorderConstants.UNSAFE_ID_RUN_PATTERN, "_", raw_tag)
            safe_tag = safe_tag[: RecorderConstants.ID_TAG_MAX_CHARS]
            return f"{RecorderConstants.ID_PREFIX}{stamp}_{safe_tag}"
        except Exception as exc:  # a shared fallback name would overwrite an earlier take
            raise RuntimeError(f"No name for the recording: {exc}") from exc
        finally:
            pass

    def m_get_track_path(self, recording_id: str, track: TrackKind) -> Path:
        """Return where a track of a new take is written."""
        try:
            return self.__m_storage_dir / f"{recording_id}{RecorderConstants.TRACK_SUFFIXES[track]}"
        except Exception as exc:
            raise RuntimeError(f"No path for track {track}: {exc}") from exc
        finally:
            pass

    def m_save_manifest(self, manifest: RecordingManifest) -> bool:
        """Write the description of a take completely or not at all; False when it failed.

        A take whose description failed stays listed, with a notice, until the app ends.
        """
        try:
            name = f"{manifest.m_recording_id}{RecorderConstants.META_SUFFIX}"
            payload = json.dumps(manifest.m_to_dict(), indent=2).encode("utf-8")
            if not AtomicFileWriter.s_Write(self.__m_storage_dir / name, payload):
                raise OSError(name)
            return True
        except Exception as exc:
            notice = f"{manifest.m_notice} {RecorderConstants.NOTICE_NOT_DESCRIBED}".strip()
            self.__m_undescribed[manifest.m_recording_id] = replace(manifest, m_notice=notice)
            RuntimeLog.s_Error(
                RecorderConstants.MSG_MANIFEST_NOT_SAVED, RuntimeEventCategory.RECORDING, exc=exc
            )
            return False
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
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.RECORDING)
        finally:
            pass

    def m_list_recordings(self) -> list[RecordingManifest]:
        """Return the descriptions of all takes, newest first; a damaged one is left out."""
        try:
            if not self.__m_storage_dir.exists():
                return []
            files = self.__m_storage_dir.glob(f"*{RecorderConstants.META_SUFFIX}")
            read = (self.__m_read_manifest(meta_file) for meta_file in files)
            manifests = [manifest for manifest in read if manifest is not None]
            manifests.extend(self.__m_undescribed.copy().values())
            manifests.sort(key=lambda manifest: manifest.m_recording_id, reverse=True)
            return manifests
        except Exception as exc:
            RuntimeLog.s_Error(
                RecorderConstants.MSG_LIST_FAILED, RuntimeEventCategory.RECORDING, exc=exc
            )
            return []
        finally:
            pass

    def __m_read_manifest(self, meta_file: Path) -> RecordingManifest | None:
        """Read one description; None for a damaged one, which is logged the first time."""
        try:
            parsed = json.loads(meta_file.read_text(encoding="utf-8"))
            if not isinstance(parsed, dict):
                raise ValueError(RecorderConstants.MSG_NOT_AN_OBJECT)
            return RecordingManifest.s_FromDict(parsed)
        except Exception as exc:
            if meta_file.name not in self.__m_reported_files:
                self.__m_reported_files.add(meta_file.name)
                RuntimeLog.s_Error(
                    RecorderConstants.MSG_MANIFEST_UNREADABLE,
                    RuntimeEventCategory.RECORDING,
                    exc=exc,
                    file=meta_file.name,
                )
            return None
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
            self.__m_undescribed.pop(recording_id, None)
            return ServiceResult.s_Ok(True, RecorderConstants.MSG_DELETED)
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.RECORDING, data=False)
        finally:
            pass
