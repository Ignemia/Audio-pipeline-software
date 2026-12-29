"""Immutable metadata record for one synchronized Raw + Processed A/B recording."""

from dataclasses import dataclass

from src.audio.recording_manifest_keys import RecordingManifestKeys
from src.audio.track_levels import TrackLevels
from src.common import JsonNumber, RuntimeEnvironmentMode
from src.dsp_core import DspBaseConstants
from src.dsp_graph import AuditionConstants, AuditionMode


@dataclass(frozen=True)
class RecordingManifest:
    """Immutable metadata record for one synchronized Raw + Processed A/B filter recording."""

    m_recording_id: str
    m_created_iso: str
    m_sample_rate: int
    m_frame_count: int
    m_audition_mode: AuditionMode
    m_audition_label: str
    m_selected_node_ids: tuple[str, ...]
    m_node_params_snapshot: dict[str, object]
    m_raw_levels: TrackLevels
    m_processed_levels: TrackLevels
    m_environment_mode: RuntimeEnvironmentMode | None
    m_aec_avg_erle_db: float | None = None
    m_loopback_device_name: str = ""
    m_input_device_name: str = ""
    m_input_device_index: int | None = None
    m_notice: str = ""
    m_dropped_frames: int = 0

    def m_to_dict(self) -> dict[str, object]:
        """Serialize manifest to JSON dictionary."""
        try:
            duration_sec = (
                float(self.m_frame_count) / float(self.m_sample_rate)
                if self.m_sample_rate > 0
                else 0.0
            )
            payload: dict[str, object] = {
                RecordingManifestKeys.RECORDING_ID: self.m_recording_id,
                RecordingManifestKeys.CREATED_ISO: self.m_created_iso,
                RecordingManifestKeys.SAMPLE_RATE: self.m_sample_rate,
                RecordingManifestKeys.FRAME_COUNT: self.m_frame_count,
                RecordingManifestKeys.DURATION_SEC: round(duration_sec, 3),
                RecordingManifestKeys.AUDITION_MODE: self.m_audition_mode.value,
                RecordingManifestKeys.AUDITION_LABEL: self.m_audition_label,
                RecordingManifestKeys.SELECTED_NODE_IDS: list(self.m_selected_node_ids),
                RecordingManifestKeys.NODE_PARAMS_SNAPSHOT: self.m_node_params_snapshot,
                **self.m_raw_levels.m_to_dict(
                    RecordingManifestKeys.RAW_PEAK_DBFS, RecordingManifestKeys.RAW_RMS_DBFS
                ),
                **self.m_processed_levels.m_to_dict(
                    RecordingManifestKeys.PROC_PEAK_DBFS, RecordingManifestKeys.PROC_RMS_DBFS
                ),
                RecordingManifestKeys.PEAK_DELTA_DB: round(
                    self.m_processed_levels.m_peak_dbfs - self.m_raw_levels.m_peak_dbfs, 2
                ),
                RecordingManifestKeys.RMS_DELTA_DB: round(
                    self.m_processed_levels.m_rms_dbfs - self.m_raw_levels.m_rms_dbfs, 2
                ),
                RecordingManifestKeys.ENVIRONMENT_MODE: (
                    self.m_environment_mode.value if self.m_environment_mode else ""
                ),
            }
            if self.m_aec_avg_erle_db is not None:
                payload[RecordingManifestKeys.AEC_AVG_ERLE_DB] = round(self.m_aec_avg_erle_db, 2)
            if self.m_loopback_device_name:
                payload[RecordingManifestKeys.LOOPBACK_DEVICE_NAME] = self.m_loopback_device_name
            if self.m_input_device_name:
                payload[RecordingManifestKeys.INPUT_DEVICE_NAME] = self.m_input_device_name
            if self.m_input_device_index is not None:
                payload[RecordingManifestKeys.INPUT_DEVICE_INDEX] = self.m_input_device_index
            if self.m_dropped_frames > 0:
                payload[RecordingManifestKeys.DROPPED_FRAMES] = self.m_dropped_frames
            if self.m_notice:
                payload[RecordingManifestKeys.NOTICE] = self.m_notice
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
                m_recording_id=str(data.get(RecordingManifestKeys.RECORDING_ID, "")),
                m_created_iso=str(data.get(RecordingManifestKeys.CREATED_ISO, "")),
                m_sample_rate=sample_rate or DspBaseConstants.DEFAULT_SAMPLE_RATE,
                m_frame_count=frame_count or 0,
                m_audition_mode=audition_mode,
                m_audition_label=str(
                    data.get(RecordingManifestKeys.AUDITION_LABEL, AuditionConstants.LABEL_MASTER)
                ),
                m_selected_node_ids=sel_ids,
                m_node_params_snapshot=params_dict,
                m_raw_levels=TrackLevels.s_FromDict(
                    data,
                    RecordingManifestKeys.RAW_PEAK_DBFS,
                    RecordingManifestKeys.RAW_RMS_DBFS,
                ),
                m_processed_levels=TrackLevels.s_FromDict(
                    data,
                    RecordingManifestKeys.PROC_PEAK_DBFS,
                    RecordingManifestKeys.PROC_RMS_DBFS,
                ),
                m_environment_mode=RuntimeEnvironmentMode.s_TryFromStr(
                    data.get(RecordingManifestKeys.ENVIRONMENT_MODE)
                ),
                m_aec_avg_erle_db=parsed_erle,
                m_loopback_device_name=str(
                    data.get(RecordingManifestKeys.LOOPBACK_DEVICE_NAME, "")
                ),
                m_input_device_name=str(data.get(RecordingManifestKeys.INPUT_DEVICE_NAME, "")),
                m_input_device_index=parsed_dev_idx,
                m_notice=str(data.get(RecordingManifestKeys.NOTICE, "")),
                m_dropped_frames=JsonNumber.s_Int(data.get(RecordingManifestKeys.DROPPED_FRAMES))
                or 0,
            )
        except Exception as exc:
            raise ValueError(f"Invalid RecordingManifest dictionary: {exc}") from exc
        finally:
            pass
