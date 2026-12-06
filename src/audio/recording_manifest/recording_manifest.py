"""Immutable metadata record for one synchronized Raw + Processed A/B recording."""

from src.audio.enums import TrackKind
from src.audio.recording_manifest_keys import RecordingManifestKeys
from src.dsp_core import DspBaseConstants
from src.visualizer import TelemetryConstants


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
        """Store synchronized recording metadata and precompute track duration."""
        try:
            self.__m_recording_id: str = recording_id
            self.__m_created_iso: str = created_iso
            self.m_sample_rate: int = sample_rate
            self.__m_frame_count: int = frame_count
            self.__m_duration_sec: float = (
                float(frame_count) / float(sample_rate) if sample_rate > 0 else 0.0
            )
            self.__m_audition_mode: str = audition_mode
            self.__m_audition_label: str = audition_label
            self.__m_selected_node_ids: tuple[str, ...] = selected_node_ids
            self.__m_node_params_snapshot: dict[str, object] = node_params_snapshot
            self.__m_raw_peak_dbfs: float = raw_peak_dbfs
            self.__m_raw_rms_dbfs: float = raw_rms_dbfs
            self.__m_proc_peak_dbfs: float = proc_peak_dbfs
            self.__m_proc_rms_dbfs: float = proc_rms_dbfs
            self.__m_environment_mode: str = environment_mode
            self.__m_aec_avg_erle_db: float | None = aec_avg_erle_db
            self.__m_loopback_device_name: str = loopback_device_name
            self.__m_input_device_name: str = input_device_name
            self.__m_input_device_index: int | None = input_device_index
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

    def m_get_frame_count(self) -> int:
        """Return total synchronized sample frames written to both WAV tracks."""
        try:
            return self.__m_frame_count
        except Exception:
            return 0
        finally:
            pass

    def m_get_duration_sec(self) -> float:
        """Return recording duration in seconds."""
        try:
            return self.__m_duration_sec
        except Exception:
            return 0.0
        finally:
            pass

    def m_get_raw_peak_dbfs(self) -> float:
        """Return peak dBFS of the raw microphone track."""
        try:
            return self.__m_raw_peak_dbfs
        except Exception:
            return TelemetryConstants.FLOOR_DBFS
        finally:
            pass

    def m_get_proc_peak_dbfs(self) -> float:
        """Return peak dBFS of the processed monitor track."""
        try:
            return self.__m_proc_peak_dbfs
        except Exception:
            return TelemetryConstants.FLOOR_DBFS
        finally:
            pass

    def m_get_rms_delta_db(self) -> float:
        """Return processed RMS minus raw RMS in dB."""
        try:
            return self.__m_proc_rms_dbfs - self.__m_raw_rms_dbfs
        except Exception:
            return 0.0
        finally:
            pass

    def m_get_input_device_name(self) -> str:
        """Return hardware microphone name active during this recording."""
        try:
            return self.__m_input_device_name
        except Exception:
            return ""
        finally:
            pass

    def m_get_input_device_index(self) -> int | None:
        """Return hardware microphone device index active during this recording."""
        try:
            return self.__m_input_device_index
        except Exception:
            return None
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Serialize manifest to JSON dictionary including track audio URLs."""
        try:
            payload: dict[str, object] = {
                RecordingManifestKeys.RECORDING_ID: self.__m_recording_id,
                RecordingManifestKeys.CREATED_ISO: self.__m_created_iso,
                RecordingManifestKeys.SAMPLE_RATE: self.m_sample_rate,
                RecordingManifestKeys.FRAME_COUNT: self.__m_frame_count,
                RecordingManifestKeys.DURATION_SEC: round(self.__m_duration_sec, 3),
                RecordingManifestKeys.AUDITION_MODE: self.__m_audition_mode,
                RecordingManifestKeys.AUDITION_LABEL: self.__m_audition_label,
                RecordingManifestKeys.SELECTED_NODE_IDS: list(self.__m_selected_node_ids),
                RecordingManifestKeys.NODE_PARAMS_SNAPSHOT: self.__m_node_params_snapshot,
                RecordingManifestKeys.RAW_PEAK_DBFS: round(self.__m_raw_peak_dbfs, 2),
                RecordingManifestKeys.RAW_RMS_DBFS: round(self.__m_raw_rms_dbfs, 2),
                RecordingManifestKeys.PROC_PEAK_DBFS: round(self.__m_proc_peak_dbfs, 2),
                RecordingManifestKeys.PROC_RMS_DBFS: round(self.__m_proc_rms_dbfs, 2),
                RecordingManifestKeys.PEAK_DELTA_DB: round(
                    self.__m_proc_peak_dbfs - self.__m_raw_peak_dbfs, 2
                ),
                RecordingManifestKeys.RMS_DELTA_DB: round(
                    self.__m_proc_rms_dbfs - self.__m_raw_rms_dbfs, 2
                ),
                RecordingManifestKeys.RAW_AUDIO_URL: (
                    f"/api/recordings/{self.__m_recording_id}/audio/{TrackKind.RAW_INPUT.value}"
                ),
                RecordingManifestKeys.PROC_AUDIO_URL: (
                    f"/api/recordings/{self.__m_recording_id}/audio/"
                    f"{TrackKind.PROCESSED_MONITOR.value}"
                ),
                RecordingManifestKeys.ENVIRONMENT_MODE: self.__m_environment_mode,
            }
            if self.__m_aec_avg_erle_db is not None:
                payload[RecordingManifestKeys.AEC_AVG_ERLE_DB] = round(self.__m_aec_avg_erle_db, 2)
            if self.__m_loopback_device_name:
                payload[RecordingManifestKeys.LOOPBACK_DEVICE_NAME] = self.__m_loopback_device_name
            if self.__m_input_device_name:
                payload[RecordingManifestKeys.INPUT_DEVICE_NAME] = self.__m_input_device_name
            if self.__m_input_device_index is not None:
                payload[RecordingManifestKeys.INPUT_DEVICE_INDEX] = self.__m_input_device_index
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
            raw_erle = data.get(RecordingManifestKeys.AEC_AVG_ERLE_DB)
            parsed_erle = float(raw_erle) if isinstance(raw_erle, (int, float)) else None
            raw_dev_idx = data.get(RecordingManifestKeys.INPUT_DEVICE_INDEX)
            parsed_dev_idx = (
                raw_dev_idx
                if isinstance(raw_dev_idx, int) and not isinstance(raw_dev_idx, bool)
                else None
            )
            return RecordingManifest(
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
                    str(
                        data.get(
                            RecordingManifestKeys.RAW_PEAK_DBFS, TelemetryConstants.FLOOR_DBFS
                        )
                    )
                ),
                raw_rms_dbfs=float(
                    str(
                        data.get(
                            RecordingManifestKeys.RAW_RMS_DBFS, TelemetryConstants.FLOOR_DBFS
                        )
                    )
                ),
                proc_peak_dbfs=float(
                    str(
                        data.get(
                            RecordingManifestKeys.PROC_PEAK_DBFS, TelemetryConstants.FLOOR_DBFS
                        )
                    )
                ),
                proc_rms_dbfs=float(
                    str(
                        data.get(
                            RecordingManifestKeys.PROC_RMS_DBFS, TelemetryConstants.FLOOR_DBFS
                        )
                    )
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
        except Exception as exc:
            raise ValueError(f"Invalid RecordingManifest dictionary: {exc}") from exc
        finally:
            pass
