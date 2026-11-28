"""SOLID REST API controllers connecting the browser workstation to Phase 2 audio services."""

from abc import ABC, abstractmethod
from pathlib import Path
import time

from src import AppMetadata
from src.api.audio_stream import AudioStreamConstants, BrowserAudioStreamService
from src.api.routes import ApiRoute, ApiRouteConstants, ApiRouter, HttpMethod
from src.audio.devices import AudioDeviceDirection, DeviceDiscoveryService
from src.audio.engine import (
    AudioEngineConfig,
    AudioEngineService,
    BufferSizePreset,
    MonitorOutputTarget,
)
from src.audio.recorder import DualTrackRecorderService, TrackKind
from src.dsp.base import NodeConfigMode, ServiceResult, StatusCode
from src.dsp.graph import AudioGraphService, GraphEdge, GraphJsonKeys
from src.dsp.pipeline import AuditionSelection, AudioPipelineService
from src.visualizer.telemetry import TelemetryCollectorService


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
        return ServiceResult.ok(
            {
                "name": AppMetadata.NAME,
                "version": AppMetadata.VERSION,
                "uptime_sec": round(time.monotonic() - self._boot_monotonic, 2),
                "engine_status": self._engine.get_status().value,
            },
            "Healthy",
        )


class DeviceController(BaseApiController):
    """Exposes GET /api/devices and POST /api/devices/refresh for hardware mic discovery."""

    def __init__(self, discovery: DeviceDiscoveryService) -> None:
        self._discovery: DeviceDiscoveryService = discovery

    def register_routes(self, router: ApiRouter) -> bool:
        """Register hardware device endpoints."""
        router.register_route(
            ApiRoute(HttpMethod.GET, ApiRouteConstants.ROUTE_DEVICES, self.get_devices)
        )
        router.register_route(
            ApiRoute(HttpMethod.POST, ApiRouteConstants.ROUTE_DEVICES_REFRESH, self.refresh_devices)
        )
        return True

    def get_devices(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Scan devices if cache is empty and return API payload."""
        if not self._discovery.get_cached_devices():
            self._discovery.scan_devices(force_refresh=False)
        return ServiceResult.ok(self._discovery.build_api_payload(), "Devices listed")

    def refresh_devices(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Force PortAudio refresh and return updated endpoint list."""
        self._discovery.scan_devices(force_refresh=True)
        return ServiceResult.ok(self._discovery.build_api_payload(), "Devices refreshed")


class EngineControlController(BaseApiController):
    """Exposes GET /api/state, PUT /api/global, and POST /api/monitor."""

    def __init__(
        self,
        engine: AudioEngineService,
        discovery: DeviceDiscoveryService,
        pipeline: AudioPipelineService,
        recorder: DualTrackRecorderService,
        browser_stream: BrowserAudioStreamService,
    ) -> None:
        self._engine: AudioEngineService = engine
        self._discovery: DeviceDiscoveryService = discovery
        self._pipeline: AudioPipelineService = pipeline
        self._recorder: DualTrackRecorderService = recorder
        self._browser_stream: BrowserAudioStreamService = browser_stream

    def register_routes(self, router: ApiRouter) -> bool:
        """Register state, global settings, and monitoring toggle endpoints."""
        router.register_route(ApiRoute(HttpMethod.GET, ApiRouteConstants.ROUTE_STATE, self.get_state))
        router.register_route(
            ApiRoute(HttpMethod.PUT, ApiRouteConstants.ROUTE_GLOBAL, self.update_global)
        )
        router.register_route(
            ApiRoute(HttpMethod.POST, ApiRouteConstants.ROUTE_MONITOR, self.set_monitor)
        )
        return True

    def get_state(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Return unified engine, graph, audition, monitor stream, and recorder state."""
        return ServiceResult.ok(
            {
                "engine_status": self._engine.get_status().value,
                "engine_config": self._engine.get_config().to_dict(),
                "monitor_stream_url": AudioStreamConstants.ROUTE_MONITOR_STREAM,
                "monitor_muted_for_recording": self._browser_stream.is_muted_for_recording(),
                "recorder_status": self._recorder.get_status().value,
                "is_recording": self._recorder.is_recording(),
                "audition": self._pipeline.get_audition_selection().to_dict(),
                "graph": self._pipeline.get_graph().to_topology_dict(),
            },
            "State retrieved",
        )

    def _resolve_input_device(self, payload: dict[str, object]) -> tuple[int | None, int]:
        """Resolve input device index and preferred capture sample rate from global payload."""
        current_cfg = self._engine.get_config()
        dev_idx = current_cfg.get_input_device_index()
        in_rate = current_cfg.get_input_sample_rate()

        raw_idx = payload.get("input_device_index")
        raw_mic_name = payload.get("mic")

        if isinstance(raw_idx, int):
            dev_idx = raw_idx
            found = self._discovery.find_device_by_index(raw_idx).get_data()
            if found is not None and found.get_supported_rates():
                in_rate = (
                    48000 if found.supports_rate(48000) else found.get_supported_rates()[0]
                )
        elif isinstance(raw_mic_name, str) and raw_mic_name.strip():
            found = self._discovery.find_device_by_name(
                raw_mic_name, AudioDeviceDirection.INPUT
            ).get_data()
            if found is not None:
                dev_idx = found.get_index()
                if found.get_supported_rates():
                    in_rate = (
                        48000 if found.supports_rate(48000) else found.get_supported_rates()[0]
                    )

        return (dev_idx, in_rate)

    def update_global(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Reconfigure microphone device, buffer size (64/128/256), and monitor state."""
        cur = self._engine.get_config()
        buffer_preset = cur.get_buffer_size_preset()

        raw_buf = payload.get("buffer") or payload.get("buffer_size")
        if raw_buf is not None:
            try:
                parsed_buf = int(str(raw_buf))
            except ValueError:
                return ServiceResult.err(
                    f"Invalid buffer size '{raw_buf}'",
                    code=StatusCode.INVALID_PARAMETER,
                )
            preset = BufferSizePreset.from_int(parsed_buf)
            if preset is None:
                return ServiceResult.err(
                    f"Unsupported buffer size {parsed_buf}; expected 64, 128, or 256",
                    code=StatusCode.INVALID_PARAMETER,
                )
            buffer_preset = preset

        dev_idx, in_rate = self._resolve_input_device(payload)
        mon_enabled = (
            bool(payload["monitor_enabled"])
            if "monitor_enabled" in payload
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
        reconf_res = self._engine.reconfigure(new_cfg)
        if reconf_res.is_err():
            return ServiceResult.err(reconf_res.get_message(), code=reconf_res.get_code())

        return ServiceResult.ok(
            {
                "engine_status": self._engine.get_status().value,
                "engine_config": self._engine.get_config().to_dict(),
            },
            reconf_res.get_message(),
        )

    def set_monitor(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Enable or disable live in-browser monitoring; boots audio engine if needed."""
        if "enabled" not in payload or not isinstance(payload["enabled"], bool):
            return ServiceResult.err(
                "Boolean field 'enabled' is required",
                code=StatusCode.INVALID_PARAMETER,
            )
        enabled = bool(payload["enabled"])
        self._engine.set_monitoring_enabled(enabled)

        if enabled and not self._engine.is_running():
            start_res = self._engine.start()
            if start_res.is_err():
                self._engine.set_monitoring_enabled(False)
                return ServiceResult.err(start_res.get_message(), code=start_res.get_code())

        return ServiceResult.ok(
            {
                "monitor_enabled": self._engine.get_config().is_monitor_enabled(),
                "engine_status": self._engine.get_status().value,
                "stream_url": AudioStreamConstants.ROUTE_MONITOR_STREAM,
            },
            "Browser monitoring updated",
        )


class GraphController(BaseApiController):
    """Exposes DAG rewiring, node parameter updates, and 4-mode Click-to-Audition endpoints."""

    def __init__(
        self,
        graph: AudioGraphService,
        pipeline: AudioPipelineService,
    ) -> None:
        self._graph: AudioGraphService = graph
        self._pipeline: AudioPipelineService = pipeline

    def register_routes(self, router: ApiRouter) -> bool:
        """Register graph topology, audition, and node parameter endpoints."""
        router.register_route(ApiRoute(HttpMethod.GET, ApiRouteConstants.ROUTE_GRAPH, self.get_graph))
        router.register_route(
            ApiRoute(HttpMethod.POST, ApiRouteConstants.ROUTE_GRAPH_EDGES, self.update_edges)
        )
        router.register_route(
            ApiRoute(HttpMethod.GET, ApiRouteConstants.ROUTE_AUDITION, self.get_audition)
        )
        router.register_route(
            ApiRoute(HttpMethod.POST, ApiRouteConstants.ROUTE_AUDITION, self.set_audition)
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
        """Return full DAG topology and compiled execution order."""
        return ServiceResult.ok(self._graph.to_topology_dict(), "Graph retrieved")

    def update_edges(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Parse edge list from browser canvas, reject cycles, and compile execution plan."""
        raw_edges = payload.get(GraphJsonKeys.EDGES)
        if not isinstance(raw_edges, list):
            return ServiceResult.err(
                "Field 'edges' must be a list of edge objects",
                code=StatusCode.INVALID_PARAMETER,
            )

        parsed: list[GraphEdge] = []
        for item in raw_edges:
            if not isinstance(item, dict):
                return ServiceResult.err(
                    "Each edge entry must be a JSON object",
                    code=StatusCode.INVALID_PARAMETER,
                )
            edge_res = GraphEdge.from_dict(item)
            edge = edge_res.get_data()
            if edge_res.is_err() or edge is None:
                return ServiceResult.err(edge_res.get_message(), code=StatusCode.INVALID_PARAMETER)
            parsed.append(edge)

        replace_res = self._graph.replace_edges(parsed)
        plan = replace_res.get_data()
        if replace_res.is_err() or plan is None:
            return ServiceResult.err(replace_res.get_message(), code=replace_res.get_code())
        return ServiceResult.ok(plan.to_dict(), replace_res.get_message())

    def get_audition(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Return active audition mode and selected node IDs."""
        return ServiceResult.ok(self._pipeline.get_audition_selection().to_dict(), "Audition state")

    def set_audition(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Switch audition selection and trigger 5 ms raised-cosine crossfade."""
        raw_ids = payload.get("selected_node_ids")
        if raw_ids is None and isinstance(payload.get("node_id"), str):
            raw_ids = [payload["node_id"]]
        if not isinstance(raw_ids, list):
            return ServiceResult.err(
                "Provide 'selected_node_ids' (list) or 'node_id' (str)",
                code=StatusCode.INVALID_PARAMETER,
            )

        normalized = [GraphEdge.normalize_node_id(str(nid)) for nid in raw_ids]
        for nid in normalized:
            if self._graph.get_node(nid).is_err():
                return ServiceResult.err(
                    f"Node '{nid}' not found in graph",
                    code=StatusCode.INVALID_PARAMETER,
                )

        selection = AuditionSelection.from_node_ids(normalized)
        self._pipeline.set_audition_selection(selection)
        return ServiceResult.ok(selection.to_dict(), "Audition selection updated")

    def get_node(
        self,
        params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Return single AudioNode parameters, enabled state, and telemetry."""
        node_id = GraphEdge.normalize_node_id(params.get("node_id", ""))
        res = self._graph.get_node(node_id)
        node = res.get_data()
        if res.is_err() or node is None:
            return ServiceResult.err(f"Node '{node_id}' not found", code=StatusCode.INVALID_PARAMETER)
        return ServiceResult.ok(
            {
                "node_id": node.get_node_id(),
                "name": node.get_name(),
                "enabled": node.is_enabled(),
                "mode": node.get_config_mode().value,
                "params": node.get_all_parameters(),
                "telemetry": node.get_telemetry().to_dict(),
            },
            "Node retrieved",
        )

    def update_node(
        self,
        params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Update AudioNode bypass/enabled state, config mode, and parameter values."""
        node_id = GraphEdge.normalize_node_id(params.get("node_id", ""))
        res = self._graph.get_node(node_id)
        node = res.get_data()
        if res.is_err() or node is None:
            return ServiceResult.err(f"Node '{node_id}' not found", code=StatusCode.INVALID_PARAMETER)

        if "bypassed" in payload and isinstance(payload["bypassed"], bool):
            node.set_enabled(not payload["bypassed"])
        if "enabled" in payload and isinstance(payload["enabled"], bool):
            node.set_enabled(payload["enabled"])
        if "mode" in payload and isinstance(payload["mode"], str):
            raw_mode = payload["mode"].lower()
            node.set_config_mode(
                NodeConfigMode.ADVANCED if raw_mode == NodeConfigMode.ADVANCED.value else NodeConfigMode.BASIC
            )

        raw_params = payload.get("params")
        if isinstance(raw_params, dict):
            for key, val in raw_params.items():
                node.set_parameter(str(key), val)
        else:
            for key, val in payload.items():
                if key not in ("bypassed", "enabled", "mode"):
                    node.set_parameter(str(key), val)

        return self.get_node(params, {})


class TelemetryController(BaseApiController):
    """Exposes GET /api/telemetry/snapshot for live browser meter and latency polling."""

    def __init__(self, telemetry: TelemetryCollectorService) -> None:
        self._telemetry: TelemetryCollectorService = telemetry

    def register_routes(self, router: ApiRouter) -> bool:
        """Register telemetry snapshot route."""
        return router.register_route(
            ApiRoute(HttpMethod.GET, ApiRouteConstants.ROUTE_TELEMETRY_SNAPSHOT, self.get_snapshot)
        )

    def get_snapshot(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Return latest pipeline Peak/RMS dBFS, per-node ns metrics, and headroom."""
        return ServiceResult.ok(self._telemetry.get_snapshot_dict(), "Telemetry snapshot")


class RecordingController(BaseApiController):
    """Exposes dual-track A/B recording controls with automatic live-monitor mute interlock."""

    def __init__(
        self,
        recorder: DualTrackRecorderService,
        engine: AudioEngineService,
        pipeline: AudioPipelineService,
        browser_stream: BrowserAudioStreamService,
    ) -> None:
        self._recorder: DualTrackRecorderService = recorder
        self._engine: AudioEngineService = engine
        self._pipeline: AudioPipelineService = pipeline
        self._browser_stream: BrowserAudioStreamService = browser_stream

    def register_routes(self, router: ApiRouter) -> bool:
        """Register recording lifecycle & catalog endpoints."""
        router.register_route(
            ApiRoute(HttpMethod.GET, ApiRouteConstants.ROUTE_RECORDINGS, self.list_recordings)
        )
        router.register_route(
            ApiRoute(HttpMethod.POST, ApiRouteConstants.ROUTE_RECORDINGS_START, self.start_recording)
        )
        router.register_route(
            ApiRoute(HttpMethod.POST, ApiRouteConstants.ROUTE_RECORDINGS_STOP, self.stop_recording)
        )
        router.register_route(
            ApiRoute(HttpMethod.DELETE, ApiRouteConstants.ROUTE_RECORDING_ITEM, self.delete_recording)
        )
        return True

    def start_recording(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Suppress live page monitoring, ensure mic engine runs, and start Raw+Selected capture."""
        if not self._engine.is_running():
            start_eng = self._engine.start()
            if start_eng.is_err():
                return ServiceResult.err(start_eng.get_message(), code=start_eng.get_code())

        # Capture current parameter snapshot for filter review context
        params_snapshot: dict[str, object] = {}
        for node in self._pipeline.get_graph().get_all_nodes():
            params_snapshot[node.get_node_id()] = {
                "enabled": node.is_enabled(),
                "mode": node.get_config_mode().value,
                "params": node.get_all_parameters(),
            }
        if isinstance(payload.get("note"), str):
            params_snapshot["user_note"] = payload["note"]

        # Automatically suppress live browser monitor while recording
        self._browser_stream.set_recording_mute(True)
        audition = self._pipeline.get_audition_selection()
        res = self._recorder.start_recording(
            audition=audition,
            node_params_snapshot=params_snapshot,
        )
        rec_id = res.get_data()
        if res.is_err() or rec_id is None:
            self._browser_stream.set_recording_mute(False)
            return ServiceResult.err(res.get_message(), code=res.get_code())

        return ServiceResult.ok(
            {
                "recording_id": rec_id,
                "audition": audition.to_dict(),
                "monitor_muted_for_recording": True,
            },
            res.get_message(),
        )

    def stop_recording(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Stop dual-track capture, finalize WAV files, and release recording mute."""
        res = self._recorder.stop_recording()
        self._browser_stream.set_recording_mute(False)
        manifest = res.get_data()
        if res.is_err() or manifest is None:
            return ServiceResult.err(res.get_message(), code=res.get_code())
        return ServiceResult.ok(manifest.to_dict(), res.get_message())

    def list_recordings(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Return newest-first list of saved dual-track recording manifests."""
        manifests = [m.to_dict() for m in self._recorder.list_recordings()]
        return ServiceResult.ok({"recordings": manifests, "count": len(manifests)}, "Recordings listed")

    def delete_recording(
        self,
        params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Delete WAV files and manifest for rec_id."""
        rec_id = params.get("rec_id", "")
        res = self._recorder.delete_recording(rec_id)
        if res.is_err():
            return ServiceResult.err(res.get_message(), code=res.get_code())
        return ServiceResult.ok({"deleted_id": rec_id}, res.get_message())

    def resolve_audio_file(self, rec_id: str, track_name: str) -> ServiceResult[Path]:
        """Resolve validated WAV file path for GET /api/recordings/<rec_id>/audio/<track>."""
        if track_name == TrackKind.RAW_INPUT.value:
            track = TrackKind.RAW_INPUT
        elif track_name == TrackKind.PROCESSED_MONITOR.value:
            track = TrackKind.PROCESSED_MONITOR
        else:
            return ServiceResult.err(
                f"Track '{track_name}' not found",
                code=StatusCode.INVALID_PARAMETER,
            )
        return self._recorder.get_audio_file_path(recording_id=rec_id, track=track)


__all__ = [
    "BaseApiController",
    "HealthController",
    "DeviceController",
    "EngineControlController",
    "GraphController",
    "TelemetryController",
    "RecordingController",
]
