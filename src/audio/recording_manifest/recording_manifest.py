"""Immutable metadata record for one synchronized Raw + Processed A/B recording."""

from src.audio.recording_manifest_keys import RecordingManifestKeys
from src.audio.track_levels import TrackLevels
from src.common import JsonNumber, RuntimeEnvironmentMode
from src.dsp_core import DspBaseConstants
from src.dsp_graph import AuditionConstants, AuditionMode


class RecordingManifest:
    """Immutable metadata record for one synchronized Raw + Processed A/B filter recording."""

    def __init__(
        self,
        recording_id: str,
        created_iso: str,
        sample_rate: int,
        frame_count: int,
        audition_mode: AuditionMode,
        audition_label: str,
        selected_node_ids: tuple[str, ...],
        node_params_snapshot: dict[str, object],
        raw_levels: TrackLevels,
        processed_levels: TrackLevels,
        environment_mode: RuntimeEnvironmentMode | None,
        aec_avg_erle_db: float | None = None,
        loopback_device_name: str = "",
        input_device_name: str = "",
        input_device_index: int | None = None,
        notice: str = "",
        dropped_frames: int = 0,
    ) -> None:
        """Store synchronized recording metadata and precompute track duration."""
        try:
            self.__m_recording_id: str = recording_id
            self.__m_created_iso: str = created_iso
            self.m_sample_rate: int = sample_rate
            self.__m_frame_count: int = frame_count
            self.__m_duration_sec: float = (
                float(frame_count) / float(sample_rate) if sample_rate > 0 else 0.0
            )
            self.__m_audition_mode: AuditionMode = audition_mode
            self.__m_audition_label: str = audition_label
            self.__m_selected_node_ids: tuple[str, ...] = selected_node_ids
            self.__m_node_params_snapshot: dict[str, object] = node_params_snapshot
            self.__m_raw_levels: TrackLevels = raw_levels
            self.__m_processed_levels: TrackLevels = processed_levels
            self.__m_environment_mode: RuntimeEnvironmentMode | None = environment_mode
            self.__m_aec_avg_erle_db: float | None = aec_avg_erle_db
            self.__m_loopback_device_name: str = loopback_device_name
            self.__m_input_device_name: str = input_device_name
            self.__m_input_device_index: int | None = input_device_index
            self.__m_notice: str = notice
            self.__m_dropped_frames: int = dropped_frames
        except Exception as exc:
            raise RuntimeError(f"Failed initializing RecordingManifest: {exc}") from exc
        finally:
            pass

    def m_get_recording_id(self) -> str:
        """Return unique recording identifier."""
        try:
            return self.__m_recording_id
        except Exception:
            return ""
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Serialize manifest to JSON dictionary."""
        try:
            payload: dict[str, object] = {
                RecordingManifestKeys.RECORDING_ID: self.__m_recording_id,
                RecordingManifestKeys.CREATED_ISO: self.__m_created_iso,
                RecordingManifestKeys.SAMPLE_RATE: self.m_sample_rate,
                RecordingManifestKeys.FRAME_COUNT: self.__m_frame_count,
                RecordingManifestKeys.DURATION_SEC: round(self.__m_duration_sec, 3),
                RecordingManifestKeys.AUDITION_MODE: self.__m_audition_mode.value,
                RecordingManifestKeys.AUDITION_LABEL: self.__m_audition_label,
                RecordingManifestKeys.SELECTED_NODE_IDS: list(self.__m_selected_node_ids),
                RecordingManifestKeys.NODE_PARAMS_SNAPSHOT: self.__m_node_params_snapshot,
                **self.__m_raw_levels.m_to_dict(
                    RecordingManifestKeys.RAW_PEAK_DBFS, RecordingManifestKeys.RAW_RMS_DBFS
                ),
                **self.__m_processed_levels.m_to_dict(
                    RecordingManifestKeys.PROC_PEAK_DBFS, RecordingManifestKeys.PROC_RMS_DBFS
                ),
                RecordingManifestKeys.PEAK_DELTA_DB: round(
                    self.__m_processed_levels.m_peak_dbfs - self.__m_raw_levels.m_peak_dbfs, 2
                ),
                RecordingManifestKeys.RMS_DELTA_DB: round(
                    self.__m_processed_levels.m_rms_dbfs - self.__m_raw_levels.m_rms_dbfs, 2
                ),
                RecordingManifestKeys.ENVIRONMENT_MODE: (
                    self.__m_environment_mode.value if self.__m_environment_mode else ""
                ),
            }
            if self.__m_aec_avg_erle_db is not None:
                payload[RecordingManifestKeys.AEC_AVG_ERLE_DB] = round(self.__m_aec_avg_erle_db, 2)
            if self.__m_loopback_device_name:
                payload[RecordingManifestKeys.LOOPBACK_DEVICE_NAME] = self.__m_loopback_device_name
            if self.__m_input_device_name:
                payload[RecordingManifestKeys.INPUT_DEVICE_NAME] = self.__m_input_device_name
            if self.__m_input_device_index is not None:
                payload[RecordingManifestKeys.INPUT_DEVICE_INDEX] = self.__m_input_device_index
            if self.__m_dropped_frames > 0:
                payload[RecordingManifestKeys.DROPPED_FRAMES] = self.__m_dropped_frames
            if self.__m_notice:
                payload[RecordingManifestKeys.NOTICE] = self.__m_notice
            return payload
        except Exception:
            return {}
        finally:
            pass

    @staticmethod
    def s_FromDict(data: dict[str, object]) -> "RecordingManifest":
        """Reconstruct a RecordingManifest from persisted JSON metadata."""
        try:
            raw_ids = data.get(RecordingManifestKeys.SELECTED_NODE_IDS, [])
            sel_ids = tuple(str(item) for item in raw_ids) if isinstance(raw_ids, list) else ()
            raw_params = data.get(RecordingManifestKeys.NODE_PARAMS_SNAPSHOT, {})
            params_dict = dict(raw_params) if isinstance(raw_params, dict) else {}
            parsed_erle = JsonNumber.s_Float(data.get(RecordingManifestKeys.AEC_AVG_ERLE_DB))
            parsed_dev_idx = JsonNumber.s_Int(data.get(RecordingManifestKeys.INPUT_DEVICE_INDEX))
            raw_mode = data.get(RecordingManifestKeys.AUDITION_MODE)
            audition_mode = next(
                (mode for mode in AuditionMode if mode.value == raw_mode),
                AuditionMode.MASTER_OUTPUT,
            )
            sample_rate = JsonNumber.s_Int(data.get(RecordingManifestKeys.SAMPLE_RATE))
            frame_count = JsonNumber.s_Int(data.get(RecordingManifestKeys.FRAME_COUNT))
            return RecordingManifest(
                recording_id=str(data.get(RecordingManifestKeys.RECORDING_ID, "")),
                created_iso=str(data.get(RecordingManifestKeys.CREATED_ISO, "")),
                sample_rate=sample_rate or DspBaseConstants.DEFAULT_SAMPLE_RATE,
                frame_count=frame_count or 0,
                audition_mode=audition_mode,
                audition_label=str(
                    data.get(RecordingManifestKeys.AUDITION_LABEL, AuditionConstants.LABEL_MASTER)
                ),
                selected_node_ids=sel_ids,
                node_params_snapshot=params_dict,
                raw_levels=TrackLevels.s_FromDict(
                    data,
                    RecordingManifestKeys.RAW_PEAK_DBFS,
                    RecordingManifestKeys.RAW_RMS_DBFS,
                ),
                processed_levels=TrackLevels.s_FromDict(
                    data,
                    RecordingManifestKeys.PROC_PEAK_DBFS,
                    RecordingManifestKeys.PROC_RMS_DBFS,
                ),
                environment_mode=RuntimeEnvironmentMode.s_TryFromStr(
                    data.get(RecordingManifestKeys.ENVIRONMENT_MODE)
                ),
                aec_avg_erle_db=parsed_erle,
                loopback_device_name=str(data.get(RecordingManifestKeys.LOOPBACK_DEVICE_NAME, "")),
                input_device_name=str(data.get(RecordingManifestKeys.INPUT_DEVICE_NAME, "")),
                input_device_index=parsed_dev_idx,
                notice=str(data.get(RecordingManifestKeys.NOTICE, "")),
                dropped_frames=JsonNumber.s_Int(data.get(RecordingManifestKeys.DROPPED_FRAMES))
                or 0,
            )
        except Exception as exc:
            raise ValueError(f"Invalid RecordingManifest dictionary: {exc}") from exc
        finally:
            pass
