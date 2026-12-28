"""Dual-track A/B recording REST controller; the live monitor keeps playing."""

from pathlib import Path

from src.api.api_response_keys import ApiResponseKeys
from src.api.api_route import ApiRoute
from src.api.api_route_constants import ApiRouteConstants
from src.api.api_router import ApiRouter
from src.api.base_api_controller import BaseApiController
from src.api.browser_audio_stream_service import BrowserAudioStreamService
from src.api.controller_constants import ControllerConstants
from src.api.enums import HttpMethod
from src.audio import (
    AudioEngineService,
    DeviceDiscoveryService,
    DualTrackRecorderService,
    RecordingManifest,
    RecordingManifestKeys,
    TrackKind,
)
from src.common import JsonNumber
from src.config import SettingsJsonKeys
from src.diagnostics import RuntimeEventCategory
from src.dsp_core import NodeIds, ServiceResult, StatusCode, TelemetryKeys
from src.dsp_graph import AudioPipelineService, GraphConstants
from src.dsp_nodes.aec import AecTelemetryKeys
from src.dsp_nodes.io_common import IoNodeParamKeys


class RecordingController(BaseApiController):
    """Exposes dual-track A/B recording controls; the live monitor is not muted."""

    def __init__(
        self,
        recorder: DualTrackRecorderService,
        engine: AudioEngineService,
        pipeline: AudioPipelineService,
        browser_stream: BrowserAudioStreamService,
        discovery: DeviceDiscoveryService | None = None,
    ) -> None:
        """Bind dual-track recorder, engine, pipeline, monitor stream, and device discovery."""
        try:
            self.__m_recorder: DualTrackRecorderService = recorder
            self.__m_engine: AudioEngineService = engine
            self.__m_pipeline: AudioPipelineService = pipeline
            self.__m_browser_stream: BrowserAudioStreamService = browser_stream
            self.__m_discovery: DeviceDiscoveryService | None = discovery
        except Exception:
            raise
        finally:
            pass

    def __m_resolve_active_input_device(self) -> tuple[str, int | None]:
        """Resolve the actual active hardware microphone name and index for manifest metadata."""
        dev_idx = self.__m_engine.m_get_config().m_get_input_device_index()
        try:
            if self.__m_discovery is not None:
                if not self.__m_discovery.m_get_cached_devices():
                    self.__m_discovery.m_scan_devices()
                if dev_idx is not None:
                    found = self.__m_discovery.m_find_device_by_index(dev_idx).m_get_data()
                    if found is not None:
                        return (found.m_get_name(), found.m_get_index())
                def_in = self.__m_discovery.m_get_default_input().m_get_data()
                if def_in is not None:
                    return (def_in.m_get_name(), def_in.m_get_index())
            in_res = self.__m_pipeline.m_get_graph().m_get_node(GraphConstants.INPUT_NODE_ID)
            in_node = in_res.m_get_data()
            if in_res.m_is_ok() and in_node is not None:
                raw_dev = in_node.m_get_all_parameters().get(IoNodeParamKeys.DEV)
                if isinstance(raw_dev, str) and raw_dev.strip():
                    return (raw_dev.strip(), dev_idx)
            return ("", dev_idx)
        except Exception:
            return ("", dev_idx)
        finally:
            pass

    def __m_to_payload(self, manifest: RecordingManifest) -> dict[str, object]:
        """Serialize a take for the page, adding the addresses of its two audio tracks."""
        try:
            payload = manifest.m_to_dict()
            prefix = (
                f"{ApiRouteConstants.ROUTE_RECORDING_AUDIO_PREFIX}{manifest.m_get_recording_id()}"
                f"{ApiRouteConstants.ROUTE_RECORDING_AUDIO_SEGMENT}"
            )
            payload[RecordingManifestKeys.RAW_AUDIO_URL] = f"{prefix}{TrackKind.RAW_INPUT.value}"
            payload[RecordingManifestKeys.PROC_AUDIO_URL] = (
                f"{prefix}{TrackKind.PROCESSED_MONITOR.value}"
            )
            return payload
        except Exception:
            return {}
        finally:
            pass

    def m_register_routes(self, router: ApiRouter) -> bool:
        """Register recording lifecycle and catalog endpoints."""
        try:
            router.m_register_route(
                ApiRoute(
                    HttpMethod.GET,
                    ApiRouteConstants.ROUTE_RECORDINGS,
                    self.m_list_recordings,
                    RuntimeEventCategory.RECORDING,
                )
            )
            router.m_register_route(
                ApiRoute(
                    HttpMethod.POST,
                    ApiRouteConstants.ROUTE_RECORDINGS_START,
                    self.m_start_recording,
                    RuntimeEventCategory.RECORDING,
                )
            )
            router.m_register_route(
                ApiRoute(
                    HttpMethod.POST,
                    ApiRouteConstants.ROUTE_RECORDINGS_STOP,
                    self.m_stop_recording,
                    RuntimeEventCategory.RECORDING,
                )
            )
            router.m_register_route(
                ApiRoute(
                    HttpMethod.DELETE,
                    ApiRouteConstants.ROUTE_RECORDING_ITEM,
                    self.m_delete_recording,
                    RuntimeEventCategory.RECORDING,
                )
            )
            return True
        except Exception:
            return False
        finally:
            pass

    def m_start_recording(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Suppress live page monitoring, ensure mic engine runs, and capture Raw+Selected."""
        try:
            if not self.__m_engine.m_is_running():
                start_eng = self.__m_engine.m_start()
                if start_eng.m_is_err():
                    return ServiceResult.s_Err(
                        start_eng.m_get_message(), code=start_eng.m_get_code()
                    )

            mic_name, mic_idx = self.__m_resolve_active_input_device()
            params_snapshot: dict[str, object] = {}
            for node in self.__m_pipeline.m_get_graph().m_get_all_nodes():
                node_params = node.m_get_all_parameters()
                if node.m_get_node_id() == GraphConstants.INPUT_NODE_ID and mic_name:
                    node_params[IoNodeParamKeys.DEV] = mic_name
                params_snapshot[node.m_get_node_id()] = {
                    SettingsJsonKeys.ENABLED: node.m_is_enabled(),
                    SettingsJsonKeys.MODE: node.m_get_config_mode().value,
                    SettingsJsonKeys.PARAMS: node_params,
                }
            if isinstance(payload.get(ApiResponseKeys.NOTE), str):
                params_snapshot[ApiResponseKeys.USER_NOTE] = payload[ApiResponseKeys.NOTE]

            # The live monitor keeps playing while A/B recording runs.
            self.__m_browser_stream.m_set_recording_mute(False)
            audition = self.__m_pipeline.m_get_audition_selection()
            res = self.__m_recorder.m_start_recording(
                audition=audition,
                node_params_snapshot=params_snapshot,
                input_device_name=mic_name,
                input_device_index=mic_idx,
            )
            rec_id = res.m_get_data()
            if res.m_is_err() or rec_id is None:
                self.__m_browser_stream.m_set_recording_mute(False)
                return ServiceResult.s_Err(res.m_get_message(), code=res.m_get_code())

            return ServiceResult.s_Ok(
                {
                    ApiResponseKeys.RECORDING_ID: rec_id,
                    ApiResponseKeys.AUDITION: audition.m_to_dict(),
                    ApiResponseKeys.MONITOR_MUTED_FOR_RECORDING: False,
                },
                res.m_get_message(),
            )
        except Exception as exc:
            self.__m_browser_stream.m_set_recording_mute(False)
            return ServiceResult.s_Err(f"Failed to start recording: {exc}")
        finally:
            pass

    def m_stop_recording(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Stop dual-track capture and finalize the WAV files."""
        try:
            aec_erle: float | None = None
            loopback_name = ""
            aec_res = self.__m_pipeline.m_get_graph().m_get_node(NodeIds.AEC)
            aec_node = aec_res.m_get_data()
            if aec_res.m_is_ok() and aec_node is not None and aec_node.m_is_enabled():
                custom = aec_node.m_get_telemetry().m_to_dict().get(TelemetryKeys.CUSTOM_METRICS)
                if isinstance(custom, dict):
                    aec_erle = JsonNumber.s_Float(custom.get(AecTelemetryKeys.ERLE_DB))
                loopback_name = (
                    self.__m_engine.m_get_loopback_service().m_get_active_device_name()
                )

            res = self.__m_recorder.m_stop_recording(
                aec_avg_erle_db=aec_erle,
                loopback_device_name=loopback_name,
            )
            self.__m_browser_stream.m_set_recording_mute(False)
            manifest = res.m_get_data()
            if res.m_is_err() or manifest is None:
                return ServiceResult.s_Err(res.m_get_message(), code=res.m_get_code())
            return ServiceResult.s_Ok(self.__m_to_payload(manifest), res.m_get_message())
        except Exception as exc:
            self.__m_browser_stream.m_set_recording_mute(False)
            return ServiceResult.s_Err(f"Failed to stop recording: {exc}")
        finally:
            pass

    def m_list_recordings(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Return newest-first list of saved dual-track recording manifests."""
        try:
            takes = self.__m_recorder.m_list_recordings()
            manifests = [self.__m_to_payload(take) for take in takes]
            return ServiceResult.s_Ok(
                {
                    ApiResponseKeys.RECORDINGS: manifests,
                    ApiResponseKeys.COUNT: len(manifests),
                },
                ControllerConstants.MSG_RECORDINGS_LISTED,
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Failed to list recordings: {exc}")
        finally:
            pass

    def m_delete_recording(
        self,
        params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Delete WAV files and manifest for rec_id."""
        try:
            rec_id = params.get("rec_id", "")
            res = self.__m_recorder.m_delete_recording(rec_id)
            if res.m_is_err():
                return ServiceResult.s_Err(res.m_get_message(), code=res.m_get_code())
            return ServiceResult.s_Ok({ApiResponseKeys.DELETED_ID: rec_id}, res.m_get_message())
        except Exception as exc:
            return ServiceResult.s_Err(f"Failed to delete recording: {exc}")
        finally:
            pass

    def m_resolve_audio_file(self, rec_id: str, track_name: str) -> ServiceResult[Path]:
        """Resolve validated WAV file path for GET /api/recordings/<rec_id>/audio/<track>."""
        try:
            track = TrackKind.s_TryFromStr(track_name)
            if track is None:
                return ServiceResult.s_Err(
                    f"Track '{track_name}' not found",
                    code=StatusCode.INVALID_PARAMETER,
                )
            return self.__m_recorder.m_get_audio_file_path(recording_id=rec_id, track=track)
        except Exception as exc:
            return ServiceResult.s_Err(f"Failed to resolve recording file: {exc}")
        finally:
            pass
