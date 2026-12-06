"""SOLID REST API controllers connecting the browser workstation to Phase 2/M03 audio services."""

import time
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from pathlib import Path

from src import AppMetadata
from src.api.audio_stream import AudioStreamConstants, BrowserAudioStreamService
from src.api.graph_edge_parser import GraphEdgeParser, NodeIdNormalizer
from src.api.routes import ApiRoute, ApiRouteConstants, ApiRouter, HttpMethod
from src.audio.command_executor import INodeCommandExecutor
from src.audio.devices import AudioDeviceDirection, DeviceDiscoveryService
from src.audio.engine import (
    AudioEngineConfig,
    AudioEngineService,
    BufferSizePreset,
    MonitorOutputTarget,
)
from src.audio.inline_command_executor import InlineCommandExecutor
from src.audio.loopback import LoopbackReferenceService, WasapiLoopbackConstants
from src.audio.loopback_target_resolver import LoopbackTargetResolver
from src.audio.recorder import DualTrackRecorderService, TrackKind
from src.config import (
    GlobalSettingsModel,
    NumericClampHelper,
    PipelineStateStoreService,
    RuntimeEnvironmentPolicy,
    SettingsExportConstants,
    SettingsExportSections,
    SettingsExportService,
    SettingsImportService,
    SettingsJsonKeys,
    SettingsRuntimeHydrator,
    SettingsSchemaConstants,
    TolerantSettingsLoader,
    UserSettingsDocument,
)
from src.dsp_core import (
    AudioNode,
    DspBaseConstants,
    ICalibratable,
    NodeConfigMode,
    NodeIds,
    ServiceResult,
    StatusCode,
    TelemetryKeys,
)
from src.dsp_graph import (
    AudioGraphService,
    AudioPipelineService,
    AuditionConstants,
    AuditionSelection,
    GraphConstants,
    GraphEdge,
    GraphJsonKeys,
)
from src.dsp_nodes.aec import AecTelemetryKeys
from src.dsp_nodes.gate import GateConstants
from src.dsp_nodes.io_common import IoNodeParamKeys
from src.visualizer import TelemetryCollectorService


class ApiResponseKeys:
    """Canonical REST payload keys across all controllers."""

    NAME: str = "name"
    VERSION: str = "version"
    UPTIME_SEC: str = "uptime_sec"
    ENGINE_STATUS: str = "engine_status"
    ENGINE_CONFIG: str = "engine_config"
    DSP_ERRORS: str = "dsp_errors"
    DSP_HEALTH: str = "dsp_health"
    LAST_ERROR: str = "last_error"
    LOOPBACK: str = "loopback"
    PLAYBACK_OUTPUTS: str = "playback_outputs"
    DEVICE_ID: str = "device_id"
    MONITOR_STREAM_URL: str = "monitor_stream_url"
    MONITOR_MUTED_FOR_RECORDING: str = "monitor_muted_for_recording"
    RECORDER_STATUS: str = "recorder_status"
    IS_RECORDING: str = "is_recording"
    AUDITION: str = "audition"
    GRAPH: str = "graph"
    SETTINGS: str = "settings"
    SETTINGS_STATUS: str = "settings_status"
    ENVIRONMENT: str = "environment"
    PREVIEW: str = "preview"
    GLOBAL_SETTINGS: str = "global_settings"
    HYDRATION: str = "hydration"
    MONITOR_ENABLED: str = "monitor_enabled"
    STREAM_URL: str = "stream_url"
    SELECTED_NODE_IDS: str = "selected_node_ids"
    NODE_ID: str = "node_id"
    TELEMETRY: str = "telemetry"
    RECORDING_ID: str = "recording_id"
    USER_NOTE: str = "user_note"
    RECORDINGS: str = "recordings"
    COUNT: str = "count"
    DELETED_ID: str = "deleted_id"
    NOTE: str = "note"
    DOCUMENT: str = "document"
    FILENAME: str = "filename"
    DOWNLOAD_HEADERS: str = "download_headers"
    SECTIONS: str = "sections"
    SCHEMA_VERSION: str = "schema_version"
    REPORT: str = "report"
    LIVE_APPLIED: str = "live_applied"
    PERSISTED: str = "persisted"
    CALIBRATING: str = "calibrating"
    DURATION_MS: str = "duration_ms"
    DOCUMENT: str = "document"
    FILENAME: str = "filename"
    DOWNLOAD_HEADERS: str = "download_headers"
    SECTIONS: str = "sections"
    SCHEMA_VERSION: str = "schema_version"
    REPORT: str = "report"
    LIVE_APPLIED: str = "live_applied"
    PERSISTED: str = "persisted"


class ControllerConstants:
    """Encapsulated controller error messages and status labels."""

    MSG_HEALTHY: str = "Healthy"
    MSG_DEVICES_LISTED: str = "Devices listed"
    MSG_DEVICES_REFRESHED: str = "Devices refreshed"
    MSG_STATE_RETRIEVED: str = "State retrieved"
    MSG_GLOBAL_UPDATED: str = "Global settings updated"
    MSG_MONITOR_UPDATED: str = "Browser monitoring updated"
    MSG_MONITOR_FLAG_REQ: str = "Boolean field 'enabled' is required"
    MSG_DEVICE_ID_STR_REQ: str = "Field 'device_id' must be a string"
    MSG_GRAPH_RETRIEVED: str = "Graph retrieved"
    MSG_EDGES_LIST_REQ: str = "Field 'edges' must be a list of edge objects"
    MSG_EDGE_OBJ_REQ: str = "Each edge entry must be a JSON object"
    MSG_AUDITION_STATE: str = "Audition state"
    MSG_AUDITION_ARG_REQ: str = "Provide 'selected_node_ids' (list) or 'node_id' (str)"
    MSG_AUDITION_UPDATED: str = "Audition selection updated"
    MSG_NODE_RETRIEVED: str = "Node retrieved"
    MSG_TELEMETRY_SNAPSHOT: str = "Telemetry snapshot"
    MSG_RECORDINGS_LISTED: str = "Recordings listed"
    MSG_SETTINGS_RETRIEVED: str = "Settings retrieved"
    MSG_LAYOUT_UPDATED: str = "Layout updated"
    MSG_LAYOUT_EMPTY: str = "Provide at least one of 'node_positions', 'active_nodes', or 'ui'"
    MSG_INVALID_POSITIONS: str = "Field 'node_positions' must be an object"
    MSG_INVALID_ACTIVE_NODES: str = "Field 'active_nodes' must be a list of node IDs"
    MSG_INVALID_UI_OBJ: str = "Field 'ui' must be an object"
    MSG_INVALID_UI_NUMS: str = "UI window width/height must be finite integers"
    MSG_GRAPH_CYCLE_IN_SETTINGS: str = "Settings graph contains a feedback cycle"
    MSG_SELF_LOOP_IN_SETTINGS: str = "Settings graph cannot contain self-loop edges"
    MSG_GATE_CAL_NOT_FOUND: str = "Noise Gate node not found or invalid"


class BaseApiController(ABC):
    """Abstract contract for domain REST controllers registering onto ApiRouter."""

    @abstractmethod
    def register_routes(self, router: ApiRouter) -> bool:
        """Bind all controller endpoints onto router."""
        ...


class HealthController(BaseApiController):
    """Exposes GET /api/health returning app version, uptime, and audio engine status."""

    def __init__(self, engine: AudioEngineService) -> None:
        self._engine: AudioEngineService = engine
        self._boot_monotonic: float = time.monotonic()

    def register_routes(self, router: ApiRouter) -> bool:
        """Register GET /api/health."""
        return router.register_route(
            ApiRoute(HttpMethod.GET, ApiRouteConstants.ROUTE_HEALTH, self.get_health)
        )

    def get_health(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Return server version, uptime in seconds, and engine status."""
        return ServiceResult.s_Ok(
            {
                ApiResponseKeys.NAME: AppMetadata.NAME,
                ApiResponseKeys.VERSION: AppMetadata.VERSION,
                ApiResponseKeys.UPTIME_SEC: round(time.monotonic() - self._boot_monotonic, 2),
                ApiResponseKeys.ENGINE_STATUS: self._engine.get_status().value,
            },
            ControllerConstants.MSG_HEALTHY,
        )


class DeviceController(BaseApiController):
    """Exposes GET /api/devices and POST /api/devices/refresh for hardware mic & speaker loopback
    discovery.
    """

    def __init__(
        self,
        discovery: DeviceDiscoveryService,
        loopback_service: LoopbackReferenceService | None = None,
    ) -> None:
        self._discovery: DeviceDiscoveryService = discovery
        self._loopback: LoopbackReferenceService | None = loopback_service

    def register_routes(self, router: ApiRouter) -> bool:
        """Register hardware device endpoints."""
        router.register_route(
            ApiRoute(HttpMethod.GET, ApiRouteConstants.ROUTE_DEVICES, self.get_devices)
        )
        router.register_route(
            ApiRoute(
                HttpMethod.POST,
                ApiRouteConstants.ROUTE_DEVICES_REFRESH,
                self.refresh_devices,
            )
        )
        return True

    def _build_device_payload(self) -> dict[str, object]:
        """Return mic/output PortAudio endpoints plus optional WASAPI render loopback list."""
        payload = self._discovery.build_api_payload()
        if self._loopback is not None:
            payload[ApiResponseKeys.PLAYBACK_OUTPUTS] = [
                dev.to_dict() for dev in self._loopback.list_devices()
            ]
        return payload

    def get_devices(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Scan devices if cache is empty and return API payload."""
        if not self._discovery.get_cached_devices():
            self._discovery.scan_devices(force_refresh=False)
        return ServiceResult.s_Ok(
            self._build_device_payload(),
            ControllerConstants.MSG_DEVICES_LISTED,
        )

    def refresh_devices(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Force PortAudio refresh and return updated endpoint list."""
        self._discovery.scan_devices(force_refresh=True)
        return ServiceResult.s_Ok(
            self._build_device_payload(),
            ControllerConstants.MSG_DEVICES_REFRESHED,
        )


class EngineControlController(BaseApiController):
    """Exposes GET /api/state, PUT /api/global, and POST /api/monitor."""

    def __init__(
        self,
        engine: AudioEngineService,
        discovery: DeviceDiscoveryService,
        pipeline: AudioPipelineService,
        recorder: DualTrackRecorderService,
        browser_stream: BrowserAudioStreamService,
        state_store: PipelineStateStoreService | None = None,
        env_policy: RuntimeEnvironmentPolicy | None = None,
        command_executor: INodeCommandExecutor | None = None,
    ) -> None:
        self._engine: AudioEngineService = engine
        self._executor: INodeCommandExecutor = (
            command_executor if command_executor is not None else engine.get_command_executor()
        )
        self._discovery: DeviceDiscoveryService = discovery
        self._pipeline: AudioPipelineService = pipeline
        self._recorder: DualTrackRecorderService = recorder
        self._browser_stream: BrowserAudioStreamService = browser_stream
        self._state_store: PipelineStateStoreService | None = state_store
        self._env_policy: RuntimeEnvironmentPolicy = (
            env_policy if env_policy is not None else RuntimeEnvironmentPolicy()
        )

    def register_routes(self, router: ApiRouter) -> bool:
        """Register state, global settings, and monitoring toggle endpoints."""
        router.register_route(
            ApiRoute(HttpMethod.GET, ApiRouteConstants.ROUTE_STATE, self.get_state)
        )
        router.register_route(
            ApiRoute(HttpMethod.PUT, ApiRouteConstants.ROUTE_GLOBAL, self.update_global)
        )
        router.register_route(
            ApiRoute(HttpMethod.POST, ApiRouteConstants.ROUTE_MONITOR, self.set_monitor)
        )
        router.register_route(
            ApiRoute(HttpMethod.POST, ApiRouteConstants.ROUTE_AUDIO_LOOPBACK, self.set_loopback)
        )
        return True

    def get_state(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Return unified engine, graph, audition, monitor stream, recorder, and settings state."""
        result: dict[str, object] = {
            ApiResponseKeys.ENGINE_STATUS: self._engine.get_status().value,
            ApiResponseKeys.ENGINE_CONFIG: self._engine.get_config().to_dict(),
            ApiResponseKeys.DSP_ERRORS: {
                ApiResponseKeys.COUNT: self._engine.get_dsp_error_count(),
                ApiResponseKeys.LAST_ERROR: self._engine.get_last_dsp_error(),
            },
            ApiResponseKeys.DSP_HEALTH: self._engine.get_dsp_health(),
            ApiResponseKeys.LOOPBACK: self._engine.get_loopback_service().get_status_dict(),
            ApiResponseKeys.MONITOR_STREAM_URL: AudioStreamConstants.ROUTE_MONITOR_STREAM,
            ApiResponseKeys.MONITOR_MUTED_FOR_RECORDING: (
                self._browser_stream.is_muted_for_recording()
            ),
            ApiResponseKeys.RECORDER_STATUS: self._recorder.get_status().value,
            ApiResponseKeys.IS_RECORDING: self._recorder.is_recording(),
            ApiResponseKeys.AUDITION: self._pipeline.m_get_audition_selection().m_to_dict(),
            ApiResponseKeys.GRAPH: self._pipeline.m_get_graph().m_to_topology_dict(),
            ApiResponseKeys.ENVIRONMENT: self._env_policy.m_to_dict(self._pipeline.m_get_graph()),
        }
        if self._state_store is not None:
            result[ApiResponseKeys.SETTINGS] = self._state_store.m_get_state_dict()
            result[ApiResponseKeys.SETTINGS_STATUS] = (
                self._state_store.m_get_sync_status().m_to_dict()
            )
        return ServiceResult.s_Ok(result, ControllerConstants.MSG_STATE_RETRIEVED)

    def _resolve_input_device(
        self,
        payload: dict[str, object],
    ) -> tuple[int | None, int, str | None, str | None]:
        """Resolve input device index, rate, name, and host API from global payload."""
        if not self._discovery.get_cached_devices():
            self._discovery.scan_devices(force_refresh=False)

        current_cfg = self._engine.get_config()
        dev_idx = current_cfg.get_input_device_index()
        in_rate = current_cfg.get_input_sample_rate()
        std_rate = current_cfg.get_sample_rate() or DspBaseConstants.DEFAULT_SAMPLE_RATE
        dev_name: str | None = None
        host_api: str | None = None

        raw_idx = payload.get(SettingsJsonKeys.INPUT_DEVICE_INDEX)
        raw_mic_name = payload.get(SettingsJsonKeys.MIC_ALIAS) or payload.get(
            SettingsJsonKeys.INPUT_DEVICE_NAME
        )

        if isinstance(raw_idx, int) and not isinstance(raw_idx, bool):
            dev_idx = raw_idx
            found = self._discovery.find_device_by_index(raw_idx).m_get_data()
            if found is not None:
                dev_name = found.get_name()
                host_api = found.get_host_api().value
                if found.get_supported_rates():
                    in_rate = (
                        std_rate
                        if found.supports_rate(std_rate)
                        else found.get_supported_rates()[0]
                    )
        elif isinstance(raw_mic_name, str) and raw_mic_name.strip():
            found = self._discovery.find_device_by_name(
                raw_mic_name, AudioDeviceDirection.INPUT
            ).m_get_data()
            if found is not None:
                dev_idx = found.get_index()
                dev_name = found.get_name()
                host_api = found.get_host_api().value
                if found.get_supported_rates():
                    in_rate = (
                        std_rate
                        if found.supports_rate(std_rate)
                        else found.get_supported_rates()[0]
                    )
            else:
                dev_name = raw_mic_name.strip()

        return (dev_idx, in_rate, dev_name, host_api)

    def _apply_global_node_settings(
        self,
        dev_name: str | None,
        target_mode: NodeConfigMode | None,
    ) -> ServiceResult[bool]:
        """Apply input device name and app mode onto live nodes (runs on the DSP worker)."""
        graph = self._pipeline.m_get_graph()
        if dev_name is not None:
            in_res = graph.m_get_node(GraphConstants.INPUT_NODE_ID)
            in_node = in_res.m_get_data()
            if in_res.m_is_ok() and in_node is not None:
                in_node.m_set_parameter(IoNodeParamKeys.DEV, dev_name)
        if target_mode is not None:
            for node in graph.m_get_all_nodes():
                node.m_set_config_mode(target_mode)
        return ServiceResult.s_Ok(True)

    def _revert_engine_config(self, prev_cfg: AudioEngineConfig) -> bool:
        """Compensate a reconfigure whose follow-up node apply failed; True when the revert took."""
        return self._engine.reconfigure(prev_cfg).m_is_ok()

    def update_global(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Update global settings and reconfigure audio engine only if stream settings changed.

        Order: engine reconfigure, live node apply on the DSP worker, then persist. A failed node
        apply reverts the reconfigure and leaves the persisted document untouched.
        """
        cur =self._engine.get_config()
        buffer_preset = cur.get_buffer_size_preset()

        has_buf = (
            SettingsJsonKeys.BUFFER_ALIAS in payload or SettingsJsonKeys.BUFFER_SIZE in payload
        )
        if has_buf:
            raw_buf = (
                payload[SettingsJsonKeys.BUFFER_ALIAS]
                if SettingsJsonKeys.BUFFER_ALIAS in payload
                else payload[SettingsJsonKeys.BUFFER_SIZE]
            )
            parsed_buf = NumericClampHelper.s_ParseInt(raw_buf)
            preset = BufferSizePreset.from_int(parsed_buf) if parsed_buf is not None else None
            if preset is None:
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_INVALID_BUFFER,
                    code=StatusCode.INVALID_PARAMETER,
                )
            buffer_preset = preset

        target_mode: NodeConfigMode | None = None
        if SettingsJsonKeys.APP_MODE in payload:
            target_mode = GlobalSettingsModel.s_TryParseMode(payload[SettingsJsonKeys.APP_MODE])
            if target_mode is None:
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_INVALID_APP_MODE,
                    code=StatusCode.INVALID_PARAMETER,
                )

        dev_idx, in_rate, dev_name, host_api = self._resolve_input_device(payload)
        mon_enabled = (
            bool(payload[ApiResponseKeys.MONITOR_ENABLED])
            if ApiResponseKeys.MONITOR_ENABLED in payload
            and isinstance(payload[ApiResponseKeys.MONITOR_ENABLED], bool)
            else cur.is_monitor_enabled()
        )

        new_cfg = AudioEngineConfig(
            input_device_index=dev_idx,
            sample_rate=cur.get_sample_rate(),
            input_sample_rate=in_rate,
            buffer_size=buffer_preset,
            monitor_target=MonitorOutputTarget.BROWSER_PAGE,
            monitor_enabled=mon_enabled,
        )

        reconf_msg = ControllerConstants.MSG_GLOBAL_UPDATED
        reconfigured = False
        if not new_cfg.equals_engine_settings(cur):
            reconf_res = self._engine.reconfigure(new_cfg)
            if reconf_res.m_is_err():
                return ServiceResult.s_Err(reconf_res.m_get_message(), code=reconf_res.m_get_code())
            reconf_msg = reconf_res.m_get_message()
            reconfigured = True

        # Apply-then-commit (as update_node): live nodes first, persist only once they accepted.
        if dev_name is not None or target_mode is not None:
            node_res = self._executor.execute(
                lambda: self._apply_global_node_settings(dev_name, target_mode)
            )
            if node_res.m_is_err():
                if reconfigured:
                    self._revert_engine_config(cur)
                return ServiceResult.s_Err(node_res.m_get_message(), code=node_res.m_get_code())

        if self._state_store is not None:
            store_patch: dict[str, object] = dict(payload)
            store_patch[SettingsJsonKeys.BUFFER_SIZE] = buffer_preset.value
            store_patch[SettingsJsonKeys.INPUT_DEVICE_INDEX] = dev_idx
            if dev_name is not None:
                store_patch[SettingsJsonKeys.INPUT_DEVICE_NAME] = dev_name
            if host_api is not None:
                store_patch[SettingsJsonKeys.INPUT_DEVICE_HOST_API] = host_api

            store_res = self._state_store.m_update_global_settings(
                store_patch,
                propagate_mode=True,
            )
            if store_res.m_is_err():
                return ServiceResult.s_Err(store_res.m_get_message(), code=store_res.m_get_code())

        response_data: dict[str, object] = {
            ApiResponseKeys.ENGINE_STATUS: self._engine.get_status().value,
            ApiResponseKeys.ENGINE_CONFIG: self._engine.get_config().to_dict(),
        }
        if self._state_store is not None:
            response_data[ApiResponseKeys.GLOBAL_SETTINGS] = (
                self._state_store.m_get_document_snapshot()
                .m_get_global_settings()
                .m_to_dict()
            )
            response_data[ApiResponseKeys.SETTINGS_STATUS] = (
                self._state_store.m_get_sync_status().m_to_dict()
            )

        return ServiceResult.s_Ok(response_data, reconf_msg)

    def set_monitor(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Enable or disable live in-browser monitoring; boots audio engine if needed."""
        if SettingsJsonKeys.ENABLED not in payload or not isinstance(
            payload[SettingsJsonKeys.ENABLED], bool
        ):
            return ServiceResult.s_Err(
                ControllerConstants.MSG_MONITOR_FLAG_REQ,
                code=StatusCode.INVALID_PARAMETER,
            )
        enabled = bool(payload[SettingsJsonKeys.ENABLED])
        self._engine.set_monitoring_enabled(enabled)

        if enabled and not self._engine.is_running():
            start_res = self._engine.start()
            if start_res.m_is_err():
                self._engine.set_monitoring_enabled(False)
                return ServiceResult.s_Err(start_res.m_get_message(), code=start_res.m_get_code())

        return ServiceResult.s_Ok(
            {
                ApiResponseKeys.MONITOR_ENABLED: self._engine.get_config().is_monitor_enabled(),
                ApiResponseKeys.ENGINE_STATUS: self._engine.get_status().value,
                ApiResponseKeys.STREAM_URL: AudioStreamConstants.ROUTE_MONITOR_STREAM,
            },
            ControllerConstants.MSG_MONITOR_UPDATED,
        )

    def set_loopback(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Switch or toggle speaker loopback capture target via POST /api/audio/loopback."""
        raw_dev = payload.get(
            ApiResponseKeys.DEVICE_ID, WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID
        )
        if not isinstance(raw_dev, str):
            return ServiceResult.s_Err(
                ControllerConstants.MSG_DEVICE_ID_STR_REQ,
                code=StatusCode.INVALID_PARAMETER,
            )
        raw_enabled = payload.get(SettingsJsonKeys.ENABLED, True)
        if not isinstance(raw_enabled, bool):
            return ServiceResult.s_Err(
                ControllerConstants.MSG_MONITOR_FLAG_REQ,
                code=StatusCode.INVALID_PARAMETER,
            )
        res = self._engine.set_loopback_target(
            raw_dev.strip() or WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID, raw_enabled
        )
        if res.m_is_err():
            return ServiceResult.s_Err(res.m_get_message(), code=res.m_get_code())
        return ServiceResult.s_Ok(
            self._engine.get_loopback_service().get_status_dict(),
            res.m_get_message(),
        )


class GraphController(BaseApiController):
    """Exposes DAG rewiring, node parameter updates, and 4-mode Click-to-Audition endpoints."""

    def __init__(
        self,
        graph: AudioGraphService,
        pipeline: AudioPipelineService,
        state_store: PipelineStateStoreService | None = None,
        env_policy: RuntimeEnvironmentPolicy | None = None,
        engine: AudioEngineService | None = None,
        command_executor: INodeCommandExecutor | None = None,
    ) -> None:
        self._graph: AudioGraphService = graph
        self._pipeline: AudioPipelineService = pipeline
        self._state_store: PipelineStateStoreService | None = state_store
        self._env_policy: RuntimeEnvironmentPolicy = (
            env_policy if env_policy is not None else RuntimeEnvironmentPolicy()
        )
        self._engine: AudioEngineService | None = engine
        self._executor: INodeCommandExecutor = self._resolve_executor(command_executor, engine)

    @classmethod
    def _resolve_executor(
        cls,
        command_executor: INodeCommandExecutor | None,
        engine: AudioEngineService | None,
    ) -> INodeCommandExecutor:
        """Prefer an explicit executor, else the engine's worker executor, else run inline."""
        if command_executor is not None:
            return command_executor
        if engine is not None:
            return engine.get_command_executor()
        return InlineCommandExecutor()

    def register_routes(self, router: ApiRouter) -> bool:
        """Register graph topology, audition, and node parameter endpoints."""
        router.register_route(
            ApiRoute(HttpMethod.GET, ApiRouteConstants.ROUTE_GRAPH, self.get_graph)
        )
        router.register_route(
            ApiRoute(HttpMethod.POST, ApiRouteConstants.ROUTE_GRAPH_EDGES, self.update_edges)
        )
        router.register_route(
            ApiRoute(HttpMethod.GET, ApiRouteConstants.ROUTE_AUDITION, self.get_audition)
        )
        router.register_route(
            ApiRoute(HttpMethod.POST, ApiRouteConstants.ROUTE_AUDITION, self.set_audition)
        )
        router.register_route(
            ApiRoute(HttpMethod.POST, ApiRouteConstants.ROUTE_GATE_CALIBRATE, self.calibrate_gate)
        )
        router.register_route(ApiRoute(HttpMethod.GET, ApiRouteConstants.ROUTE_NODE, self.get_node))
        router.register_route(
            ApiRoute(HttpMethod.PUT, ApiRouteConstants.ROUTE_NODE, self.update_node)
        )
        return True

    def get_graph(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Return full DAG topology, compiled execution order, and environment gate metadata."""
        topology = self._graph.m_to_topology_dict()
        topology[ApiResponseKeys.ENVIRONMENT] = self._env_policy.m_to_dict(self._graph)
        return ServiceResult.s_Ok(
            topology,
            ControllerConstants.MSG_GRAPH_RETRIEVED,
        )

    def update_edges(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Parse edge list from browser canvas, reject cycles, and compile execution plan."""
        raw_edges = payload.get(GraphJsonKeys.EDGES)
        if not isinstance(raw_edges, list):
            return ServiceResult.s_Err(
                ControllerConstants.MSG_EDGES_LIST_REQ,
                code=StatusCode.INVALID_PARAMETER,
            )

        parsed: list[GraphEdge] = []
        for item in raw_edges:
            if not isinstance(item, dict):
                return ServiceResult.s_Err(
                    ControllerConstants.MSG_EDGE_OBJ_REQ,
                    code=StatusCode.INVALID_PARAMETER,
                )
            edge_res = GraphEdgeParser.parse(item)
            edge = edge_res.m_get_data()
            if edge_res.m_is_err() or edge is None:
                return ServiceResult.s_Err(
                    edge_res.m_get_message(),
                    code=StatusCode.INVALID_PARAMETER,
                )
            parsed.append(edge)

        env_res = self._env_policy.m_validate_edges(parsed, self._graph)
        if env_res.m_is_err():
            return ServiceResult.s_Err(env_res.m_get_message(), code=env_res.m_get_code())

        replace_res = self._executor.execute(lambda: self._graph.m_replace_edges(parsed))
        plan = replace_res.m_get_data()
        if replace_res.m_is_err() or plan is None:
            return ServiceResult.s_Err(replace_res.m_get_message(), code=replace_res.m_get_code())

        if self._state_store is not None:
            raw_active = payload.get(SettingsJsonKeys.ACTIVE_NODES)
            active_list: list[str] | None = (
                [str(nid) for nid in raw_active] if isinstance(raw_active, list) else None
            )
            store_res = self._state_store.m_update_graph_topology(
                parsed,
                active_nodes=active_list,
            )
            if store_res.m_is_err():
                return ServiceResult.s_Err(store_res.m_get_message(), code=store_res.m_get_code())

        self._sync_aec_loopback()
        return ServiceResult.s_Ok(plan.m_to_dict(), replace_res.m_get_message())

    def _sync_aec_loopback(self) -> bool:
        """Keep AudioEngineService loopback active iff 'aec' is wired/auditioned and effectively
        needs
        loopback.
        """
        if self._engine is None:
            return False
        res = self._graph.m_get_node(NodeIds.AEC)
        aec_node = res.m_get_data()
        if res.m_is_err() or aec_node is None:
            return False
        plan_ids = self._graph.m_get_active_plan().m_get_ordered_ids()
        sel_ids = self._pipeline.m_get_audition_selection().m_get_selected_ids()
        aec_in_use = (NodeIds.AEC in plan_ids) or (NodeIds.AEC in sel_ids)
        target = LoopbackTargetResolver.resolve(aec_node, aec_in_use)
        self._engine.set_loopback_target(target.device, target.should_run)
        return True

    def get_audition(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Return active audition mode and selected node IDs."""
        return ServiceResult.s_Ok(
            self._pipeline.m_get_audition_selection().m_to_dict(),
            ControllerConstants.MSG_AUDITION_STATE,
        )

    def set_audition(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Switch audition selection and trigger 5 ms raised-cosine crossfade."""
        raw_ids = payload.get(ApiResponseKeys.SELECTED_NODE_IDS)
        if raw_ids is None and isinstance(payload.get(ApiResponseKeys.NODE_ID), str):
            raw_ids = [payload[ApiResponseKeys.NODE_ID]]
        if not isinstance(raw_ids, list):
            return ServiceResult.s_Err(
                ControllerConstants.MSG_AUDITION_ARG_REQ,
                code=StatusCode.INVALID_PARAMETER,
            )

        normalized = [NodeIdNormalizer.normalize(str(nid)) for nid in raw_ids]
        env_res = self._env_policy.m_validate_audition_ids(normalized, self._graph)
        if env_res.m_is_err():
            return ServiceResult.s_Err(env_res.m_get_message(), code=env_res.m_get_code())
        for nid in normalized:
            if self._graph.m_get_node(nid).m_is_err():
                return ServiceResult.s_Err(
                    f"Node '{nid}' not found in graph",
                    code=StatusCode.INVALID_PARAMETER,
                )

        raw_mode = payload.get(AuditionConstants.KEY_MODE)
        parsed_mode = None
        if raw_mode is not None:
            parsed_mode = AuditionSelection.s_TryParseMode(raw_mode)
            if parsed_mode is None:
                return ServiceResult.s_Err(
                    AuditionConstants.MSG_INVALID_AUDITION_MODE,
                    code=StatusCode.INVALID_PARAMETER,
                )

        if len(normalized) > 1:
            plan = self._graph.m_get_active_plan()
            ordered_subset = [nid for nid in plan.m_get_ordered_ids() if nid in normalized]
            remaining = [nid for nid in normalized if nid not in ordered_subset]
            canonical_ids = ordered_subset + remaining
        else:
            canonical_ids = normalized

        selection = AuditionSelection.s_FromNodeIds(canonical_ids, explicit_mode=parsed_mode)
        select_res = self._executor.execute(
            lambda: self._pipeline.m_set_audition_selection(selection)
        )
        if select_res.m_is_err():
            return ServiceResult.s_Err(select_res.m_get_message(), code=select_res.m_get_code())
        self._sync_aec_loopback()
        if self._state_store is not None:
            store_res = self._state_store.m_update_audition_selection(selection)
            if store_res.m_is_err():
                return ServiceResult.s_Err(store_res.m_get_message(), code=store_res.m_get_code())
        return ServiceResult.s_Ok(selection.m_to_dict(), ControllerConstants.MSG_AUDITION_UPDATED)

    @classmethod
    def _restore_node_snapshot(
        cls,
        node: AudioNode,
        enabled: bool,
        mode: NodeConfigMode,
        params: dict[str, object],
    ) -> bool:
        """Restore prior parameter values after a rejected mutation without resetting DSP state."""
        return node.m_restore_parameter_snapshot(params, enabled=enabled, mode=mode).m_is_ok()

    def _apply_node_update(
        self,
        node: AudioNode,
        enabled: bool | None,
        mode: NodeConfigMode | None,
        filtered_params: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Snapshot, apply, and on failure roll back one node update (runs on the DSP worker)."""
        prev_enabled = node.m_is_enabled()
        prev_mode = node.m_get_config_mode()
        prev_params = node.m_get_all_parameters()
        batch_res = node.m_apply_parameter_batch(filtered_params, enabled=enabled, mode=mode)
        if batch_res.m_is_err():
            self._restore_node_snapshot(node, prev_enabled, prev_mode, prev_params)
            return ServiceResult.s_Err(
                batch_res.m_get_message(),
                code=StatusCode.INVALID_PARAMETER,
            )

        node_params_now = node.m_get_all_parameters()
        param_updates: dict[str, object] = {
            key_str: node_params_now.get(key_str, val) for key_str, val in filtered_params.items()
        }
        for derived_key in node_params_now:
            if derived_key not in param_updates:
                param_updates[derived_key] = node_params_now[derived_key]
        return ServiceResult.s_Ok(param_updates)

    def get_node(
        self,
        params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Return single AudioNode parameters, enabled state, readiness, and telemetry."""
        node_id = NodeIdNormalizer.normalize(params.get(ApiResponseKeys.NODE_ID, ""))
        res = self._graph.m_get_node(node_id)
        node = res.m_get_data()
        if res.m_is_err() or node is None:
            return ServiceResult.s_Err(
                f"Node '{node_id}' not found",
                code=StatusCode.INVALID_PARAMETER,
            )
        if isinstance(node, ICalibratable):
            cal = node.m_consume_calibration_result()
            if cal is not None and self._state_store is not None:
                self._state_store.m_update_node_settings(
                    node_id=node_id,
                    params=cal.m_get_params(),
                )
        return ServiceResult.s_Ok(
            {
                ApiResponseKeys.NODE_ID: node.m_get_node_id(),
                ApiResponseKeys.NAME: node.m_get_name(),
                SettingsJsonKeys.ENABLED: node.m_is_enabled(),
                SettingsJsonKeys.MODE: node.m_get_config_mode().value,
                GraphJsonKeys.IMPLEMENTATION_STATUS: node.m_get_implementation_status().value,
                GraphJsonKeys.IS_IMPLEMENTED: node.m_is_implemented(),
                SettingsJsonKeys.PARAMS: node.m_get_all_parameters(),
                ApiResponseKeys.TELEMETRY: node.m_get_telemetry().m_to_dict(),
            },
            ControllerConstants.MSG_NODE_RETRIEVED,
        )

    def update_node(
        self,
        params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Validate and update AudioNode state, supporting atomic rollback and preview mode."""
        node_id = NodeIdNormalizer.normalize(params.get(ApiResponseKeys.NODE_ID, ""))
        env_res = self._env_policy.m_validate_node_id(node_id, self._graph)
        if env_res.m_is_err():
            return ServiceResult.s_Err(env_res.m_get_message(), code=env_res.m_get_code())

        res = self._graph.m_get_node(node_id)
        node = res.m_get_data()
        if res.m_is_err() or node is None:
            return ServiceResult.s_Err(
                f"Node '{node_id}' not found",
                code=StatusCode.INVALID_PARAMETER,
            )

        next_enabled: bool | None = None
        if SettingsJsonKeys.BYPASSED in payload and isinstance(
            payload[SettingsJsonKeys.BYPASSED], bool
        ):
            next_enabled = not payload[SettingsJsonKeys.BYPASSED]
        raw_enabled = payload.get(SettingsJsonKeys.ENABLED)
        if isinstance(raw_enabled, bool):
            next_enabled = raw_enabled

        parsed_mode: NodeConfigMode | None = None
        if SettingsJsonKeys.MODE in payload and isinstance(payload[SettingsJsonKeys.MODE], str):
            parsed_mode = GlobalSettingsModel.s_TryParseMode(payload[SettingsJsonKeys.MODE])
            if parsed_mode is None:
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_INVALID_APP_MODE,
                    code=StatusCode.INVALID_PARAMETER,
                )

        excluded_keys = {
            SettingsJsonKeys.BYPASSED,
            SettingsJsonKeys.ENABLED,
            SettingsJsonKeys.MODE,
            SettingsJsonKeys.ACTIVE_PRESET,
            SettingsJsonKeys.ACTIVE_PRESET_LEGACY,
            ApiResponseKeys.PREVIEW,
        }
        raw_params = payload.get(SettingsJsonKeys.PARAMS)
        source_map = raw_params if isinstance(raw_params, dict) else payload
        filtered_params: dict[str, object] = {
            str(key): val for key, val in source_map.items() if str(key) not in excluded_keys
        }
        apply_res = self._executor.execute(
            lambda: self._apply_node_update(node, next_enabled, parsed_mode, filtered_params)
        )
        param_updates = apply_res.m_get_data()
        if apply_res.m_is_err() or param_updates is None:
            return ServiceResult.s_Err(apply_res.m_get_message(), code=apply_res.m_get_code())

        is_preview = payload.get(ApiResponseKeys.PREVIEW, False) is True
        if self._state_store is not None and not is_preview:
            preset_val: str | None = None
            clear_preset = False
            if SettingsJsonKeys.ACTIVE_PRESET in payload:
                raw_p = payload[SettingsJsonKeys.ACTIVE_PRESET]
                if isinstance(raw_p, str) and raw_p.strip():
                    preset_val = raw_p.strip()
                else:
                    clear_preset = True
            elif (
                isinstance(raw_params, dict) and SettingsJsonKeys.ACTIVE_PRESET_LEGACY in raw_params
            ):
                raw_lp = raw_params[SettingsJsonKeys.ACTIVE_PRESET_LEGACY]
                if isinstance(raw_lp, str) and raw_lp.strip():
                    preset_val = raw_lp.strip()
                else:
                    clear_preset = True

            store_res = self._state_store.m_update_node_settings(
                node_id=node_id,
                enabled=node.m_is_enabled(),
                mode=parsed_mode,
                params=param_updates,
                active_preset=preset_val,
                clear_active_preset=clear_preset,
            )
            if store_res.m_is_err():
                return ServiceResult.s_Err(store_res.m_get_message(), code=store_res.m_get_code())

        if node_id == NodeIds.AEC:
            self._sync_aec_loopback()

        return self.get_node(params, {})

    def calibrate_gate(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Trigger non-blocking 1.5 s Noise Gate room-floor calibration on audio thread."""
        env_res = self._env_policy.m_validate_node_id(NodeIds.GATE, self._graph)
        if env_res.m_is_err():
            return ServiceResult.s_Err(env_res.m_get_message(), code=env_res.m_get_code())

        node_res = self._graph.m_get_node(NodeIds.GATE)
        node = node_res.m_get_data()
        if node_res.m_is_err() or not isinstance(node, ICalibratable):
            return ServiceResult.s_Err(
                ControllerConstants.MSG_GATE_CAL_NOT_FOUND,
                code=StatusCode.INVALID_PARAMETER,
            )

        raw_value = payload.get(ApiResponseKeys.DURATION_MS, GateConstants.CAL_DEFAULT_MS)
        if isinstance(raw_value, bool) or not isinstance(raw_value, (int, float)):
            return ServiceResult.s_Err(
                GateConstants.MSG_INVALID_CAL_DURATION,
                code=StatusCode.INVALID_PARAMETER,
            )
        raw_dur = float(raw_value)
        calibratable: ICalibratable = node
        start_res = self._executor.execute(
            lambda: calibratable.m_start_calibration(duration_ms=raw_dur)
        )
        if start_res.m_is_err():
            return ServiceResult.s_Err(start_res.m_get_message(), code=start_res.m_get_code())

        return ServiceResult.s_Ok(
            {
                ApiResponseKeys.NODE_ID: NodeIds.GATE,
                ApiResponseKeys.CALIBRATING: True,
                ApiResponseKeys.DURATION_MS: raw_dur,
            },
            start_res.m_get_message(),
        )


class TelemetryController(BaseApiController):
    """Exposes GET /api/telemetry/snapshot for live browser meter and latency polling."""

    def __init__(self, telemetry: TelemetryCollectorService) -> None:
        self.m_telemetry: TelemetryCollectorService = telemetry

    def register_routes(self, router: ApiRouter) -> bool:
        """Register telemetry snapshot route."""
        return router.register_route(
            ApiRoute(
                HttpMethod.GET,
                ApiRouteConstants.ROUTE_TELEMETRY_SNAPSHOT,
                self.get_snapshot,
            )
        )

    def get_snapshot(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Return latest pipeline Peak/RMS dBFS, per-node ns metrics, and headroom."""
        return ServiceResult.s_Ok(
            self.m_telemetry.m_get_snapshot_dict(),
            ControllerConstants.MSG_TELEMETRY_SNAPSHOT,
        )


class RecordingController(BaseApiController):
    """Exposes dual-track A/B recording controls with automatic live-monitor mute interlock."""

    def __init__(
        self,
        recorder: DualTrackRecorderService,
        engine: AudioEngineService,
        pipeline: AudioPipelineService,
        browser_stream: BrowserAudioStreamService,
        discovery: DeviceDiscoveryService | None = None,
    ) -> None:
        self._recorder: DualTrackRecorderService = recorder
        self._engine: AudioEngineService = engine
        self._pipeline: AudioPipelineService = pipeline
        self._browser_stream: BrowserAudioStreamService = browser_stream
        self._discovery: DeviceDiscoveryService | None = discovery

    def _resolve_active_input_device(self) -> tuple[str, int | None]:
        """Resolve the actual active hardware microphone name and index for manifest metadata."""
        dev_idx = self._engine.get_config().get_input_device_index()
        if self._discovery is not None:
            if not self._discovery.get_cached_devices():
                self._discovery.scan_devices(force_refresh=False)
            if dev_idx is not None:
                found = self._discovery.find_device_by_index(dev_idx).m_get_data()
                if found is not None:
                    return (found.get_name(), found.get_index())
            def_in = self._discovery.get_default_input().m_get_data()
            if def_in is not None:
                return (def_in.get_name(), def_in.get_index())
        in_res = self._pipeline.m_get_graph().m_get_node(GraphConstants.INPUT_NODE_ID)
        in_node = in_res.m_get_data()
        if in_res.m_is_ok() and in_node is not None:
            raw_dev = in_node.m_get_all_parameters().get(IoNodeParamKeys.DEV)
            if isinstance(raw_dev, str) and raw_dev.strip():
                return (raw_dev.strip(), dev_idx)
        return ("", dev_idx)

    def register_routes(self, router: ApiRouter) -> bool:
        """Register recording lifecycle & catalog endpoints."""
        router.register_route(
            ApiRoute(HttpMethod.GET, ApiRouteConstants.ROUTE_RECORDINGS, self.list_recordings)
        )
        router.register_route(
            ApiRoute(
                HttpMethod.POST,
                ApiRouteConstants.ROUTE_RECORDINGS_START,
                self.start_recording,
            )
        )
        router.register_route(
            ApiRoute(
                HttpMethod.POST,
                ApiRouteConstants.ROUTE_RECORDINGS_STOP,
                self.stop_recording,
            )
        )
        router.register_route(
            ApiRoute(
                HttpMethod.DELETE,
                ApiRouteConstants.ROUTE_RECORDING_ITEM,
                self.delete_recording,
            )
        )
        return True

    def start_recording(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Suppress live page monitoring, ensure mic engine runs, and capture Raw+Selected."""
        if not self._engine.is_running():
            start_eng = self._engine.start()
            if start_eng.m_is_err():
                return ServiceResult.s_Err(start_eng.m_get_message(), code=start_eng.m_get_code())

        mic_name, mic_idx = self._resolve_active_input_device()
        params_snapshot: dict[str, object] = {}
        for node in self._pipeline.m_get_graph().m_get_all_nodes():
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

        self._browser_stream.set_recording_mute(True)
        audition = self._pipeline.m_get_audition_selection()
        res = self._recorder.start_recording(
            audition=audition,
            node_params_snapshot=params_snapshot,
            input_device_name=mic_name,
            input_device_index=mic_idx,
        )
        rec_id = res.m_get_data()
        if res.m_is_err() or rec_id is None:
            self._browser_stream.set_recording_mute(False)
            return ServiceResult.s_Err(res.m_get_message(), code=res.m_get_code())

        return ServiceResult.s_Ok(
            {
                ApiResponseKeys.RECORDING_ID: rec_id,
                ApiResponseKeys.AUDITION: audition.m_to_dict(),
                ApiResponseKeys.MONITOR_MUTED_FOR_RECORDING: True,
            },
            res.m_get_message(),
        )

    def stop_recording(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Stop dual-track capture, finalize WAV files, and release recording mute."""
        aec_erle: float | None = None
        loopback_name = ""
        aec_res = self._pipeline.m_get_graph().m_get_node(NodeIds.AEC)
        aec_node = aec_res.m_get_data()
        if aec_res.m_is_ok() and aec_node is not None and aec_node.m_is_enabled():
            custom = aec_node.m_get_telemetry().m_to_dict().get(TelemetryKeys.CUSTOM_METRICS)
            if isinstance(custom, dict) and isinstance(
                custom.get(AecTelemetryKeys.ERLE_DB), (int, float)
            ):
                aec_erle = float(custom[AecTelemetryKeys.ERLE_DB])
            loopback_name = self._engine.get_loopback_service().get_active_device_name()

        res = self._recorder.stop_recording(
            aec_avg_erle_db=aec_erle,
            loopback_device_name=loopback_name,
        )
        self._browser_stream.set_recording_mute(False)
        manifest = res.m_get_data()
        if res.m_is_err() or manifest is None:
            return ServiceResult.s_Err(res.m_get_message(), code=res.m_get_code())
        return ServiceResult.s_Ok(manifest.to_dict(), res.m_get_message())

    def list_recordings(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Return newest-first list of saved dual-track recording manifests."""
        manifests = [m.to_dict() for m in self._recorder.list_recordings()]
        return ServiceResult.s_Ok(
            {
                ApiResponseKeys.RECORDINGS: manifests,
                ApiResponseKeys.COUNT: len(manifests),
            },
            ControllerConstants.MSG_RECORDINGS_LISTED,
        )

    def delete_recording(
        self,
        params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Delete WAV files and manifest for rec_id."""
        rec_id = params.get("rec_id", "")
        res = self._recorder.delete_recording(rec_id)
        if res.m_is_err():
            return ServiceResult.s_Err(res.m_get_message(), code=res.m_get_code())
        return ServiceResult.s_Ok({ApiResponseKeys.DELETED_ID: rec_id}, res.m_get_message())

    def resolve_audio_file(self, rec_id: str, track_name: str) -> ServiceResult[Path]:
        """Resolve validated WAV file path for GET /api/recordings/<rec_id>/audio/<track>."""
        if track_name == TrackKind.RAW_INPUT.value:
            track = TrackKind.RAW_INPUT
        elif track_name == TrackKind.PROCESSED_MONITOR.value:
            track = TrackKind.PROCESSED_MONITOR
        else:
            return ServiceResult.s_Err(
                f"Track '{track_name}' not found",
                code=StatusCode.INVALID_PARAMETER,
            )
        return self._recorder.get_audio_file_path(recording_id=rec_id, track=track)


class SettingsController(BaseApiController):
    """Exposes /api/settings* and /api/layout for full local settings persistence and reset."""

    def __init__(
        self,
        state_store: PipelineStateStoreService,
        hydrator: SettingsRuntimeHydrator,
        graph: AudioGraphService | None = None,
        env_policy: RuntimeEnvironmentPolicy | None = None,
        exporter: SettingsExportService | None = None,
        importer: SettingsImportService | None = None,
    ) -> None:
        self._state_store: PipelineStateStoreService = state_store
        self._hydrator: SettingsRuntimeHydrator = hydrator
        self._graph: AudioGraphService | None = graph
        self._env_policy: RuntimeEnvironmentPolicy = (
            env_policy if env_policy is not None else RuntimeEnvironmentPolicy()
        )
        self._exporter: SettingsExportService = (
            exporter if exporter is not None else SettingsExportService()
        )
        self._importer: SettingsImportService = (
            importer
            if importer is not None
            else SettingsImportService(
                TolerantSettingsLoader(graph=graph, env_policy=self._env_policy)
            )
        )

    def register_routes(self, router: ApiRouter) -> bool:
        """Register settings and layout endpoints onto ApiRouter."""
        router.register_route(
            ApiRoute(HttpMethod.GET, ApiRouteConstants.ROUTE_SETTINGS, self.get_settings)
        )
        router.register_route(
            ApiRoute(HttpMethod.PUT, ApiRouteConstants.ROUTE_SETTINGS, self.replace_settings)
        )
        router.register_route(
            ApiRoute(
                HttpMethod.POST,
                ApiRouteConstants.ROUTE_SETTINGS_SAVE,
                self.save_settings,
            )
        )
        router.register_route(
            ApiRoute(
                HttpMethod.POST,
                ApiRouteConstants.ROUTE_SETTINGS_RESET,
                self.reset_settings,
            )
        )
        router.register_route(
            ApiRoute(
                HttpMethod.GET,
                ApiRouteConstants.ROUTE_SETTINGS_EXPORT,
                self.export_settings,
            )
        )
        router.register_route(
            ApiRoute(
                HttpMethod.POST,
                ApiRouteConstants.ROUTE_SETTINGS_IMPORT,
                self.import_settings,
            )
        )
        router.register_route(
            ApiRoute(HttpMethod.PUT, ApiRouteConstants.ROUTE_LAYOUT, self.update_layout)
        )
        return True

    def get_settings(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Return full serialized UserSettingsDocument and persistence status."""
        return ServiceResult.s_Ok(
            {
                ApiResponseKeys.SETTINGS: self._state_store.m_get_state_dict(),
                ApiResponseKeys.SETTINGS_STATUS: (
                    self._state_store.m_get_sync_status().m_to_dict()
                ),
            },
            ControllerConstants.MSG_SETTINGS_RETRIEVED,
        )

    def _validate_document_against_graph(
        self,
        raw_doc: dict[str, object],
    ) -> ServiceResult[bool]:
        """Validate graph edges (unknown nodes, self-loops, cycles) and audition targets."""
        if self._graph is None:
            return ServiceResult.s_Ok(True)

        doc_res = UserSettingsDocument.s_FromDict(raw_doc, strict=True)
        doc = doc_res.m_get_data()
        if doc_res.m_is_err() or doc is None:
            return ServiceResult.s_Err(doc_res.m_get_message(), code=StatusCode.INVALID_PARAMETER)

        for edge in doc.m_get_edges():
            src = edge.m_get_source_id()
            dst = edge.m_get_target_id()
            if src == dst:
                return ServiceResult.s_Err(
                    f"{ControllerConstants.MSG_SELF_LOOP_IN_SETTINGS}: '{src}'",
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            if self._graph.m_get_node(src).m_is_err() or self._graph.m_get_node(dst).m_is_err():
                return ServiceResult.s_Err(
                    f"Unknown node in settings edge '{src}' -> '{dst}'",
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )

        if self._graph.m_has_cycle(doc.m_get_edges()):
            return ServiceResult.s_Err(
                ControllerConstants.MSG_GRAPH_CYCLE_IN_SETTINGS,
                code=StatusCode.INVALID_PARAMETER,
                data=False,
            )

        for nid in doc.m_get_audition().m_get_selected_ids():
            if self._graph.m_get_node(nid).m_is_err():
                return ServiceResult.s_Err(
                    f"Unknown node '{nid}' in audition selection",
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )

        if self._env_policy.m_is_implemented_only():
            edge_res = self._env_policy.m_validate_edges(doc.m_get_edges(), self._graph)
            if edge_res.m_is_err():
                return edge_res
            aud_res = self._env_policy.m_validate_audition_ids(
                doc.m_get_audition().m_get_selected_ids(),
                self._graph,
            )
            if aud_res.m_is_err():
                return aud_res
            for nid in doc.m_get_active_nodes():
                node_res = self._env_policy.m_validate_node_id(nid, self._graph)
                if node_res.m_is_err():
                    return node_res

        return ServiceResult.s_Ok(True)

    def replace_settings(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Validate strictly, replace document, re-hydrate runtime, and persist immediately."""
        raw_doc = (
            payload[ApiResponseKeys.SETTINGS]
            if ApiResponseKeys.SETTINGS in payload
            and isinstance(payload[ApiResponseKeys.SETTINGS], dict)
            else payload
        )
        if not isinstance(raw_doc, dict):
            return ServiceResult.s_Err(
                SettingsSchemaConstants.MSG_INVALID_ROOT,
                code=StatusCode.INVALID_PARAMETER,
            )

        val_res = self._validate_document_against_graph(raw_doc)
        if val_res.m_is_err():
            return ServiceResult.s_Err(val_res.m_get_message(), code=val_res.m_get_code())

        rep_res = self._state_store.m_replace_document(raw_doc, strict=True)
        doc = rep_res.m_get_data()
        if rep_res.m_is_err() or doc is None:
            return ServiceResult.s_Err(rep_res.m_get_message(), code=rep_res.m_get_code())

        hyd_res = self._hydrator.m_hydrate_runtime(doc, preserve_monitor=True)
        replace_data: dict[str, object] = {
            ApiResponseKeys.SETTINGS: doc.m_to_dict(),
            ApiResponseKeys.SETTINGS_STATUS: (self._state_store.m_get_sync_status().m_to_dict()),
            ApiResponseKeys.HYDRATION: hyd_res.m_get_data(),
        }
        if hyd_res.m_is_err():
            return ServiceResult.s_Err(
                hyd_res.m_get_message(),
                code=hyd_res.m_get_code(),
                data=replace_data,
            )
        return ServiceResult.s_Ok(replace_data, rep_res.m_get_message())

    def save_settings(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Force immediate flush of any pending debounced writes to disk."""
        flush_res = self._state_store.m_flush_now()
        if flush_res.m_is_err():
            return ServiceResult.s_Err(flush_res.m_get_message(), code=flush_res.m_get_code())
        return ServiceResult.s_Ok(
            {
                ApiResponseKeys.SETTINGS_STATUS: (
                    self._state_store.m_get_sync_status().m_to_dict()
                ),
            },
            flush_res.m_get_message(),
        )

    def reset_settings(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Restore factory default settings, re-hydrate runtime, and persist immediately."""
        reset_res = self._state_store.m_reset_to_defaults(persist=True)
        fresh_doc = reset_res.m_get_data()
        if reset_res.m_is_err() or fresh_doc is None:
            return ServiceResult.s_Err(reset_res.m_get_message(), code=reset_res.m_get_code())

        hyd_res = self._hydrator.m_hydrate_runtime(fresh_doc, preserve_monitor=False)
        reset_data: dict[str, object] = {
            ApiResponseKeys.SETTINGS: fresh_doc.m_to_dict(),
            ApiResponseKeys.SETTINGS_STATUS: (self._state_store.m_get_sync_status().m_to_dict()),
            ApiResponseKeys.HYDRATION: hyd_res.m_get_data(),
        }
        if hyd_res.m_is_err():
            return ServiceResult.s_Err(
                hyd_res.m_get_message(),
                code=hyd_res.m_get_code(),
                data=reset_data,
            )
        return ServiceResult.s_Ok(reset_data, reset_res.m_get_message())

    def export_settings(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Return the audio-only export document plus the server-built download filename.

        ``ApiRouter.dispatch`` answers through ``send_json_response``, which emits a fixed header
        set, so a controller cannot attach Content-Disposition today. The filename and the header
        value are therefore returned as DATA and the browser performs the Blob download.
        """
        build_res = self._exporter.m_build_export_document(
            self._state_store.m_get_document_snapshot(),
            SettingsExportConstants.ALL_SECTIONS,
        )
        document = build_res.m_get_data()
        if build_res.m_is_err() or document is None:
            return ServiceResult.s_Err(build_res.m_get_message(), code=build_res.m_get_code())
        exported_at = datetime.now(timezone.utc)
        return ServiceResult.s_Ok(
            {
                ApiResponseKeys.DOCUMENT: document,
                ApiResponseKeys.FILENAME: self._exporter.m_build_filename(exported_at),
                ApiResponseKeys.DOWNLOAD_HEADERS: {
                    SettingsExportConstants.HEADER_CONTENT_DISPOSITION: (
                        self._exporter.m_build_content_disposition(exported_at)
                    ),
                },
                ApiResponseKeys.SECTIONS: SettingsExportSections.s_GetNames(
                    SettingsExportConstants.ALL_SECTIONS
                ),
                ApiResponseKeys.SCHEMA_VERSION: SettingsSchemaConstants.CURRENT_SCHEMA_VERSION,
            },
            build_res.m_get_message(),
        )

    def import_settings(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Tolerantly merge an exported or hand-edited file onto the current settings document."""
        return self._importer.m_import_payload(
            payload,
            self._state_store.m_get_document_snapshot(),
            self.apply_imported_document,
        )

    def apply_imported_document(
        self,
        document: UserSettingsDocument,
    ) -> ServiceResult[dict[str, object]]:
        """Apply a merged document to the live runtime first, persist to disk second (KD-004-6)."""
        hydration_res = self._hydrator.m_hydrate_runtime(document, preserve_monitor=True)
        hydration = hydration_res.m_get_data()
        if hydration_res.m_is_err():
            return ServiceResult.s_Err(
                hydration_res.m_get_message(),
                code=hydration_res.m_get_code(),
                data={
                    ApiResponseKeys.HYDRATION: hydration,
                    ApiResponseKeys.LIVE_APPLIED: False,
                    ApiResponseKeys.PERSISTED: False,
                },
            )
        replace_res = self._state_store.m_replace_document(document.m_to_dict(), strict=True)
        stored = replace_res.m_get_data()
        if replace_res.m_is_err() or stored is None:
            return ServiceResult.s_Err(
                replace_res.m_get_message(),
                code=replace_res.m_get_code(),
                data={
                    ApiResponseKeys.SETTINGS: document.m_to_dict(),
                    ApiResponseKeys.HYDRATION: hydration,
                    ApiResponseKeys.LIVE_APPLIED: True,
                    ApiResponseKeys.PERSISTED: False,
                },
            )
        return ServiceResult.s_Ok(
            {
                ApiResponseKeys.SETTINGS: stored.m_to_dict(),
                ApiResponseKeys.SETTINGS_STATUS: (
                    self._state_store.m_get_sync_status().m_to_dict()
                ),
                ApiResponseKeys.HYDRATION: hydration,
                ApiResponseKeys.LIVE_APPLIED: True,
                ApiResponseKeys.PERSISTED: True,
            },
            replace_res.m_get_message(),
        )

    def update_layout(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Update 2D node positions, active node set, and/or UI window bounds."""
        updated_fields: dict[str, object] = {}

        if SettingsJsonKeys.NODE_POSITIONS in payload:
            raw_pos = payload[SettingsJsonKeys.NODE_POSITIONS]
            if not isinstance(raw_pos, dict):
                return ServiceResult.s_Err(
                    ControllerConstants.MSG_INVALID_POSITIONS,
                    code=StatusCode.INVALID_PARAMETER,
                )
            pos_res = self._state_store.m_update_node_positions(raw_pos)
            if pos_res.m_is_err():
                return ServiceResult.s_Err(pos_res.m_get_message(), code=pos_res.m_get_code())
            updated_fields[SettingsJsonKeys.NODE_POSITIONS] = pos_res.m_get_data()

        if SettingsJsonKeys.ACTIVE_NODES in payload:
            raw_active = payload[SettingsJsonKeys.ACTIVE_NODES]
            if not isinstance(raw_active, list):
                return ServiceResult.s_Err(
                    ControllerConstants.MSG_INVALID_ACTIVE_NODES,
                    code=StatusCode.INVALID_PARAMETER,
                )
            act_res = self._state_store.m_update_active_nodes([str(nid) for nid in raw_active])
            if act_res.m_is_err():
                return ServiceResult.s_Err(act_res.m_get_message(), code=act_res.m_get_code())
            updated_fields[SettingsJsonKeys.ACTIVE_NODES] = act_res.m_get_data()

        if SettingsJsonKeys.UI in payload:
            raw_ui = payload[SettingsJsonKeys.UI]
            if not isinstance(raw_ui, dict):
                return ServiceResult.s_Err(
                    ControllerConstants.MSG_INVALID_UI_OBJ,
                    code=StatusCode.INVALID_PARAMETER,
                )
            cur_ui = self._state_store.m_get_document_snapshot().m_get_ui()
            has_w = (
                SettingsJsonKeys.WINDOW_WIDTH in raw_ui or SettingsJsonKeys.WIDTH_ALIAS in raw_ui
            )
            has_h = (
                SettingsJsonKeys.WINDOW_HEIGHT in raw_ui or SettingsJsonKeys.HEIGHT_ALIAS in raw_ui
            )
            raw_w = (
                raw_ui[SettingsJsonKeys.WINDOW_WIDTH]
                if SettingsJsonKeys.WINDOW_WIDTH in raw_ui
                else raw_ui.get(SettingsJsonKeys.WIDTH_ALIAS)
            )
            raw_h = (
                raw_ui[SettingsJsonKeys.WINDOW_HEIGHT]
                if SettingsJsonKeys.WINDOW_HEIGHT in raw_ui
                else raw_ui.get(SettingsJsonKeys.HEIGHT_ALIAS)
            )

            parsed_w = NumericClampHelper.s_ParseInt(raw_w) if has_w else None
            parsed_h = NumericClampHelper.s_ParseInt(raw_h) if has_h else None
            if (has_w and parsed_w is None) or (has_h and parsed_h is None):
                return ServiceResult.s_Err(
                    ControllerConstants.MSG_INVALID_UI_NUMS,
                    code=StatusCode.INVALID_PARAMETER,
                )

            ui_res = self._state_store.m_update_ui_window(
                width=parsed_w if parsed_w is not None else cur_ui.m_get_width(),
                height=parsed_h if parsed_h is not None else cur_ui.m_get_height(),
            )
            ui_obj = ui_res.m_get_data()
            if ui_obj is not None:
                updated_fields[SettingsJsonKeys.UI] = ui_obj.m_to_dict()

        if not updated_fields:
            return ServiceResult.s_Err(
                ControllerConstants.MSG_LAYOUT_EMPTY,
                code=StatusCode.INVALID_PARAMETER,
            )

        updated_fields[ApiResponseKeys.SETTINGS_STATUS] = (
            self._state_store.m_get_sync_status().m_to_dict()
        )
        return ServiceResult.s_Ok(updated_fields, ControllerConstants.MSG_LAYOUT_UPDATED)


__all__ = [
    "ApiResponseKeys",
    "ControllerConstants",
    "BaseApiController",
    "HealthController",
    "DeviceController",
    "EngineControlController",
    "GraphController",
    "TelemetryController",
    "RecordingController",
    "SettingsController",
]
