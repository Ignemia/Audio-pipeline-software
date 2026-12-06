"""Centralized thread-safe pipeline state store and startup runtime hydrator."""

import threading

from src.api.graph_edge_parser import NodeIdNormalizer
from src.audio.command_executor import INodeCommandExecutor
from src.audio.devices import AudioDeviceDirection, AudioDeviceInfo, DeviceDiscoveryService
from src.audio.engine import AudioEngineConfig, AudioEngineService, MonitorOutputTarget
from src.audio.loopback_target_resolver import LoopbackTargetResolver
from src.config.environment import RuntimeEnvironmentPolicy
from src.config.schema import (
    DefaultSettingsFactory,
    GlobalSettingsModel,
    NodePosition2D,
    NodeSettingsModel,
    SettingsJsonKeys,
    SettingsSchemaConstants,
    SettingsSchemaMigrator,
    UiWindowSettings,
    UserSettingsDocument,
)
from src.config.storage import ISettingsRepository, SettingsLoadOutcome, StorageOrigin
from src.dsp_core import NodeConfigMode, NodeIds, ServiceResult, StatusCode
from src.dsp_graph import (
    AudioGraphService,
    AudioPipelineService,
    AuditionMode,
    AuditionSelection,
    GraphConstants,
    GraphEdge,
)
from src.dsp_nodes.io_common import IoNodeParamKeys


class StateStoreJsonKeys:
    """Canonical dictionary keys for sync status and hydration result payloads."""

    STORAGE_LOCATION: str = "storage_location"
    ORIGIN: str = "origin"
    DIRTY: str = "dirty"
    LAST_SAVED_ISO: str = "last_saved_iso"
    REVISION: str = "revision"
    SAVE_COUNT: str = "save_count"
    WARNINGS: str = "warnings"
    RESOLVED_INPUT_INDEX: str = "resolved_input_device_index"
    INPUT_SAMPLE_RATE: str = "input_sample_rate"
    NODES_APPLIED: str = "nodes_applied"


class StateStoreConstants:
    """Thread timer naming, debounce bounds, and state store diagnostic messages."""

    DEBOUNCE_TIMER_NAME: str = "ResonantAudioSettingsAutosave"
    MIN_DEBOUNCE_SEC: float = 0.01
    MSG_INITIALIZED: str = "Pipeline state store initialized"
    MSG_GLOBAL_UPDATED: str = "Global settings updated"
    MSG_NODE_UPDATED: str = "Node settings updated"
    MSG_GRAPH_UPDATED: str = "Graph topology updated"
    MSG_LAYOUT_UPDATED: str = "Canvas layout updated"
    MSG_AUDITION_UPDATED: str = "Audition selection persisted"
    MSG_REPLACED: str = "Settings document replaced and persisted"
    MSG_RESET_OK: str = "Settings reset to factory defaults"
    MSG_NODE_PARAMS_NOT_APPLIED: str = "Node settings could not be applied on the DSP worker"
    MSG_RUNTIME_NOT_APPLIED: str = (
        "Settings were saved but could not be applied to the live audio runtime; retry the request"
    )
    # Bound for the whole-document node apply (clear + reset + batch of every node) handed to the
    # DSP worker. Measured on the POC: worst block 4.2 ms (64/128/256-sample presets, 48 kHz, so
    # 1.3-5.3 ms cadence; 16 ms at 16 kHz) and the full apply 3.6-5.8 ms. The worker only drains
    # commands between blocks, so 2.0 s is ~300x the worst block + apply and 8x the 0.25 s default
    # meant for single-node edits. Worst caller wait is this plus CLAIMED_GRACE_S (2.0 s).
    NODE_APPLY_TIMEOUT_S: float = 2.0
    MSG_AUDITION_NOT_APPLIED: str = "Audition selection could not be applied on the DSP worker"
    MSG_FLUSHED: str = "Settings flushed to storage"
    MSG_SHUTDOWN_OK: str = "Pipeline state store shut down cleanly"
    MSG_RUNTIME_HYDRATED: str = "Audio runtime hydrated from saved settings"
    MSG_INVALID_POSITIONS: str = "Field 'node_positions' must be an object mapping node IDs"
    MSG_SAVED_MIC_MISSING_PREFIX: str = "Saved microphone was not found"
    MSG_SAVED_MIC_FALLBACK_SUFFIX: str = "falling back to default input"
    MSG_SAVED_GRAPH_REJECTED_PREFIX: str = "Saved graph rejected"
    MSG_SAVED_GRAPH_RESTORED_SUFFIX: str = "restored default linear chain"
    MSG_ENGINE_RECONF_WARN_PREFIX: str = "Engine reconfigure warning"


class SettingsSyncStatus:
    """Immutable snapshot describing local settings persistence health and counters."""

    def __init__(
        self,
        storage_location: str,
        origin: StorageOrigin,
        dirty: bool,
        last_saved_iso: str,
        revision: int,
        save_count: int,
        warnings: tuple[str, ...] = (),
    ) -> None:
        self._storage_location: str = storage_location
        self._origin: StorageOrigin = origin
        self._dirty: bool = dirty
        self._last_saved_iso: str = last_saved_iso
        self._revision: int = revision
        self._save_count: int = save_count
        self._warnings: tuple[str, ...] = warnings

    def get_storage_location(self) -> str:
        """Return storage path or URI."""
        return self._storage_location

    def get_origin(self) -> StorageOrigin:
        """Return load origin enum."""
        return self._origin

    def is_dirty(self) -> bool:
        """Return True if un-flushed layout changes are pending."""
        return self._dirty

    def get_last_saved_iso(self) -> str:
        """Return ISO-8601 timestamp of last save."""
        return self._last_saved_iso

    def get_revision(self) -> int:
        """Return monotonic in-memory mutation counter."""
        return self._revision

    def get_save_count(self) -> int:
        """Return number of completed repository saves."""
        return self._save_count

    def get_warnings(self) -> tuple[str, ...]:
        """Return startup recovery or device fallback warnings."""
        return self._warnings

    def to_dict(self) -> dict[str, object]:
        """Serialize sync status for GET /api/settings and GET /api/state."""
        return {
            StateStoreJsonKeys.STORAGE_LOCATION: self._storage_location,
            StateStoreJsonKeys.ORIGIN: self._origin.value,
            StateStoreJsonKeys.DIRTY: self._dirty,
            StateStoreJsonKeys.LAST_SAVED_ISO: self._last_saved_iso,
            StateStoreJsonKeys.REVISION: self._revision,
            StateStoreJsonKeys.SAVE_COUNT: self._save_count,
            StateStoreJsonKeys.WARNINGS: list(self._warnings),
        }


class PipelineStateStoreService:
    """Thread-safe workstation state store with debounced layout persistence (zero RT locks)."""

    def __init__(
        self,
        repository: ISettingsRepository,
        defaults: DefaultSettingsFactory | None = None,
        debounce_sec: float = SettingsSchemaConstants.AUTOSAVE_DEBOUNCE_SEC,
        env_policy: RuntimeEnvironmentPolicy | None = None,
        graph: AudioGraphService | None = None,
    ) -> None:
        self._repository: ISettingsRepository = repository
        self._defaults: DefaultSettingsFactory = (
            defaults if defaults is not None else DefaultSettingsFactory()
        )
        self._env_policy: RuntimeEnvironmentPolicy | None = env_policy
        self._graph: AudioGraphService | None = graph
        self._debounce_sec: float = max(
            StateStoreConstants.MIN_DEBOUNCE_SEC,
            float(debounce_sec),
        )
        self._lock: threading.RLock = threading.RLock()
        self._document: UserSettingsDocument = self._create_environment_default_document()
        self._origin: StorageOrigin = StorageOrigin.FACTORY_DEFAULTS
        self._warnings: list[str] = []
        self._dirty: bool = False
        self._revision: int = 0
        self._save_count: int = 0
        self._last_saved_iso: str = self._document.get_saved_at_iso()
        self._debounce_timer: threading.Timer | None = None
        self._timer_generation: int = 0
        self._is_shutdown: bool = False

    def _create_environment_default_document(self) -> UserSettingsDocument:
        """Create factory defaults filtered to implemented nodes when in test env mode."""
        base_doc = self._defaults.create_default_document()
        if (
            self._env_policy is None
            or not self._env_policy.is_implemented_only()
            or self._graph is None
        ):
            return base_doc

        usable_ids = tuple(
            n.m_get_node_id()
            for n in self._graph.m_get_all_nodes()
            if self._env_policy.is_node_usable(n)
            and n.m_get_node_id() in DefaultSettingsFactory.DEFAULT_ACTIVE_NODE_IDS
        )
        edges = self._env_policy.build_default_edges(
            usable_ids,
            GraphConstants.INPUT_NODE_ID,
            GraphConstants.OUTPUT_NODE_ID,
        )
        raw = base_doc.to_dict()
        raw_graph = raw.get(SettingsJsonKeys.GRAPH)
        if isinstance(raw_graph, dict):
            raw_graph[SettingsJsonKeys.ACTIVE_NODES] = list(usable_ids)
            raw_graph[SettingsJsonKeys.EDGES] = [e.m_to_dict() for e in edges]
        parsed = UserSettingsDocument.from_dict(raw).m_get_data()
        return parsed if parsed is not None else base_doc

    def initialize(self) -> ServiceResult[SettingsLoadOutcome]:
        """Load persisted settings, healing primary disk file on migration or .bak recovery."""
        with self._lock:
            self._is_shutdown = False
            load_res = self._repository.load()
            outcome = load_res.m_get_data()
            if load_res.m_is_err() or outcome is None:
                return ServiceResult.s_Err(load_res.m_get_message(), code=load_res.m_get_code())

            if (
                outcome.get_origin() == StorageOrigin.FACTORY_DEFAULTS
                and self._env_policy is not None
                and self._env_policy.is_implemented_only()
            ):
                self._document = self._create_environment_default_document()
            else:
                self._document = outcome.get_document().clone()
            self._origin = outcome.get_origin()
            self._warnings = list(outcome.get_warnings())
            self._last_saved_iso = self._document.get_saved_at_iso()
            self._dirty = False

            if outcome.was_migrated() or outcome.get_origin() == StorageOrigin.DISK_BACKUP:
                self.flush_now()

            return ServiceResult.s_Ok(outcome, StateStoreConstants.MSG_INITIALIZED)

    def add_warning(self, message: str) -> bool:
        """Append a non-fatal startup warning if not already recorded."""
        with self._lock:
            if message and message not in self._warnings:
                self._warnings.append(message)
            return True

    def get_document_snapshot(self) -> UserSettingsDocument:
        """Return an isolated deep copy of the active UserSettingsDocument."""
        with self._lock:
            return self._document.clone()

    def get_state_dict(self) -> dict[str, object]:
        """Return serialized settings dictionary."""
        with self._lock:
            return self._document.to_dict()

    def get_sync_status(self) -> SettingsSyncStatus:
        """Return current persistence status and counters."""
        with self._lock:
            return SettingsSyncStatus(
                storage_location=self._repository.get_location_descriptor(),
                origin=self._origin,
                dirty=self._dirty,
                last_saved_iso=self._last_saved_iso,
                revision=self._revision,
                save_count=self._save_count,
                warnings=tuple(self._warnings),
            )

    def _cancel_timer_locked(self) -> bool:
        """Invalidate timer generation and cancel pending debounce timer while holding _lock."""
        self._timer_generation += 1
        if self._debounce_timer is not None:
            self._debounce_timer.cancel()
            self._debounce_timer = None
        return True

    def _schedule_debounced_flush_locked(self) -> bool:
        """Mark dirty and schedule a generation-guarded debounce timer while holding _lock."""
        self._dirty = True
        self._cancel_timer_locked()
        if self._is_shutdown:
            return False
        expected_gen = self._timer_generation
        timer = threading.Timer(
            self._debounce_sec,
            self._on_debounce_timer,
            args=(expected_gen,),
        )
        timer.daemon = True
        timer.name = StateStoreConstants.DEBOUNCE_TIMER_NAME
        self._debounce_timer = timer
        timer.start()
        return True

    def _on_debounce_timer(self, expected_gen: int) -> bool:
        """Flush pending changes only if generation matches and store is not shut down."""
        with self._lock:
            if self._is_shutdown or expected_gen != self._timer_generation or not self._dirty:
                return False
            return self.flush_now().m_is_ok()

    def _replace_internal_locked(self, next_doc: UserSettingsDocument) -> bool:
        """Update in-memory document snapshot, mark dirty, and bump monotonic revision."""
        self._document = next_doc
        self._dirty = True
        self._revision += 1
        return True

    def update_global_settings(
        self,
        patch: dict[str, object],
        propagate_mode: bool = True,
    ) -> ServiceResult[GlobalSettingsModel]:
        """Update global settings, optionally propagate app_mode to all nodes, and flush."""
        with self._lock:
            cur_global = self._document.get_global_settings()
            upd_res = cur_global.with_updates(patch)
            next_global = upd_res.m_get_data()
            if upd_res.m_is_err() or next_global is None:
                return ServiceResult.s_Err(upd_res.m_get_message(), code=upd_res.m_get_code())

            nodes = self._document.get_nodes()
            if propagate_mode and SettingsJsonKeys.APP_MODE in patch:
                target_mode = next_global.get_app_mode()
                nodes = {nid: model.with_updates(mode=target_mode) for nid, model in nodes.items()}

            next_doc = self._document.with_updates(
                global_settings=next_global,
                nodes=nodes,
            )
            self._replace_internal_locked(next_doc)
            flush_res = self.flush_now()
            if flush_res.m_is_err():
                return ServiceResult.s_Err(flush_res.m_get_message(), code=flush_res.m_get_code())
            return ServiceResult.s_Ok(next_global.clone(), StateStoreConstants.MSG_GLOBAL_UPDATED)

    def update_node_settings(
        self,
        node_id: str,
        enabled: bool | None = None,
        mode: NodeConfigMode | None = None,
        params: dict[str, object] | None = None,
        active_preset: str | None = None,
        clear_active_preset: bool = False,
    ) -> ServiceResult[NodeSettingsModel]:
        """Update a single node's local settings (never affects siblings) and flush."""
        with self._lock:
            norm_id = NodeIdNormalizer.normalize(node_id)
            nodes = self._document.get_nodes()
            existing = nodes.get(norm_id)
            if existing is None:
                existing = NodeSettingsModel(node_id=norm_id)

            updated = existing.with_updates(
                enabled=enabled,
                mode=mode,
                params=params,
                active_preset=active_preset,
                clear_active_preset=clear_active_preset,
            )
            nodes[norm_id] = updated

            next_doc = self._document.with_updates(nodes=nodes)
            self._replace_internal_locked(next_doc)
            flush_res = self.flush_now()
            if flush_res.m_is_err():
                return ServiceResult.s_Err(flush_res.m_get_message(), code=flush_res.m_get_code())
            return ServiceResult.s_Ok(updated.clone(), StateStoreConstants.MSG_NODE_UPDATED)

    def update_graph_topology(
        self,
        edges: list[GraphEdge],
        active_nodes: list[str] | None = None,
    ) -> ServiceResult[bool]:
        """Persist updated DAG edges and optional active node visibility list."""
        with self._lock:
            next_active = self._document.get_active_nodes()
            if active_nodes is not None:
                cleaned = [NodeIdNormalizer.normalize(nid) for nid in active_nodes if nid.strip()]
                for required in (GraphConstants.INPUT_NODE_ID, GraphConstants.OUTPUT_NODE_ID):
                    if required not in cleaned:
                        cleaned.append(required)
                next_active = list(dict.fromkeys(cleaned))

            next_doc = self._document.with_updates(
                active_nodes=next_active,
                edges=list(edges),
            )
            self._replace_internal_locked(next_doc)
            flush_res = self.flush_now()
            if flush_res.m_is_err():
                return ServiceResult.s_Err(
                    flush_res.m_get_message(),
                    code=flush_res.m_get_code(),
                    data=False,
                )
            return ServiceResult.s_Ok(True, StateStoreConstants.MSG_GRAPH_UPDATED)

    def update_active_nodes(self, active_nodes: list[str]) -> ServiceResult[list[str]]:
        """Update active node visibility set and schedule debounced persistence."""
        with self._lock:
            cleaned = [NodeIdNormalizer.normalize(nid) for nid in active_nodes if nid.strip()]
            for required in (GraphConstants.INPUT_NODE_ID, GraphConstants.OUTPUT_NODE_ID):
                if required not in cleaned:
                    cleaned.append(required)
            deduped = list(dict.fromkeys(cleaned))

            next_doc = self._document.with_updates(active_nodes=deduped)
            self._replace_internal_locked(next_doc)
            self._schedule_debounced_flush_locked()
            return ServiceResult.s_Ok(deduped, StateStoreConstants.MSG_LAYOUT_UPDATED)

    def update_node_positions(
        self,
        positions: dict[str, dict[str, object]],
    ) -> ServiceResult[dict[str, dict[str, float]]]:
        """Validate/clamp 2D canvas positions and schedule debounced persistence."""
        if not isinstance(positions, dict):
            return ServiceResult.s_Err(
                StateStoreConstants.MSG_INVALID_POSITIONS,
                code=StatusCode.INVALID_PARAMETER,
            )

        with self._lock:
            merged = self._document.get_node_positions()
            for raw_key, raw_pos in positions.items():
                pos_res = NodePosition2D.from_dict(raw_pos)
                pos_obj = pos_res.m_get_data()
                if pos_res.m_is_err() or pos_obj is None:
                    return ServiceResult.s_Err(
                        pos_res.m_get_message(),
                        code=StatusCode.INVALID_PARAMETER,
                    )
                dom_key = DefaultSettingsFactory.to_dom_node_id(raw_key)
                merged[dom_key] = pos_obj

            next_doc = self._document.with_updates(node_positions=merged)
            self._replace_internal_locked(next_doc)
            self._schedule_debounced_flush_locked()
            return ServiceResult.s_Ok(
                {k: v.to_dict() for k, v in merged.items()},
                StateStoreConstants.MSG_LAYOUT_UPDATED,
            )

    def update_audition_selection(self, selection: AuditionSelection) -> ServiceResult[bool]:
        """Persist active audition selection immediately."""
        with self._lock:
            next_doc = self._document.with_updates(audition=selection)
            self._replace_internal_locked(next_doc)
            flush_res = self.flush_now()
            if flush_res.m_is_err():
                return ServiceResult.s_Err(
                    flush_res.m_get_message(),
                    code=flush_res.m_get_code(),
                    data=False,
                )
            return ServiceResult.s_Ok(True, StateStoreConstants.MSG_AUDITION_UPDATED)

    def update_ui_window(self, width: int, height: int) -> ServiceResult[UiWindowSettings]:
        """Clamp UI window bounds and schedule debounced persistence."""
        with self._lock:
            ui_cfg = UiWindowSettings(window_width=width, window_height=height)
            next_doc = self._document.with_updates(ui=ui_cfg)
            self._replace_internal_locked(next_doc)
            self._schedule_debounced_flush_locked()
            return ServiceResult.s_Ok(ui_cfg, StateStoreConstants.MSG_LAYOUT_UPDATED)

    def replace_document(
        self,
        raw_data: dict[str, object],
        strict: bool = True,
    ) -> ServiceResult[UserSettingsDocument]:
        """Migrate, strictly validate, and persist a full replacement settings payload."""
        if not isinstance(raw_data, dict):
            return ServiceResult.s_Err(
                SettingsSchemaConstants.MSG_INVALID_ROOT,
                code=StatusCode.INVALID_PARAMETER,
            )

        mig_res = SettingsSchemaMigrator.migrate(raw_data)
        mig_data = mig_res.m_get_data()
        if mig_res.m_is_err() or mig_data is None:
            return ServiceResult.s_Err(mig_res.m_get_message(), code=mig_res.m_get_code())

        doc_res = UserSettingsDocument.from_dict(mig_data, strict=strict)
        parsed_doc = doc_res.m_get_data()
        if doc_res.m_is_err() or parsed_doc is None:
            return ServiceResult.s_Err(doc_res.m_get_message(), code=doc_res.m_get_code())

        with self._lock:
            self._replace_internal_locked(parsed_doc)
            flush_res = self.flush_now()
            if flush_res.m_is_err():
                return ServiceResult.s_Err(flush_res.m_get_message(), code=flush_res.m_get_code())
            return ServiceResult.s_Ok(self._document.clone(), StateStoreConstants.MSG_REPLACED)

    def reset_to_defaults(self, persist: bool = True) -> ServiceResult[UserSettingsDocument]:
        """Restore factory defaults across all settings and optionally persist immediately."""
        with self._lock:
            fresh = self._create_environment_default_document()
            self._cancel_timer_locked()
            self._replace_internal_locked(fresh)
            self._warnings.clear()
            if persist:
                flush_res = self.flush_now()
                if flush_res.m_is_err():
                    return ServiceResult.s_Err(
                        flush_res.m_get_message(), code=flush_res.m_get_code()
                    )
            else:
                self._dirty = False
            return ServiceResult.s_Ok(self._document.clone(), StateStoreConstants.MSG_RESET_OK)

    def flush_now(self) -> ServiceResult[bool]:
        """Cancel any pending debounce timer, stamp timestamp, and save via repository."""
        with self._lock:
            self._cancel_timer_locked()
            now_iso = DefaultSettingsFactory.utc_now_iso()
            stamped = self._document.with_saved_timestamp(now_iso)
            save_res = self._repository.save(stamped)
            if save_res.m_is_err():
                return ServiceResult.s_Err(
                    save_res.m_get_message(),
                    code=save_res.m_get_code(),
                    data=False,
                )
            self._document = stamped
            self._dirty = False
            self._save_count += 1
            self._last_saved_iso = now_iso
            return ServiceResult.s_Ok(True, StateStoreConstants.MSG_FLUSHED)

    def shutdown(self) -> ServiceResult[bool]:
        """Mark store shut down, cancel pending timers, and flush dirty changes synchronously."""
        with self._lock:
            self._is_shutdown = True
            self._cancel_timer_locked()
            if self._dirty:
                return self.flush_now()
            return ServiceResult.s_Ok(True, StateStoreConstants.MSG_SHUTDOWN_OK)


class SettingsRuntimeHydrator:
    """Applies a UserSettingsDocument onto live discovery, graph, pipeline, and engine services."""

    def __init__(
        self,
        discovery: DeviceDiscoveryService,
        graph: AudioGraphService,
        pipeline: AudioPipelineService,
        engine: AudioEngineService,
        env_policy: RuntimeEnvironmentPolicy | None = None,
        command_executor: INodeCommandExecutor | None = None,
    ) -> None:
        self._discovery: DeviceDiscoveryService = discovery
        self._graph: AudioGraphService = graph
        self._pipeline: AudioPipelineService = pipeline
        self._engine: AudioEngineService = engine
        self._env_policy: RuntimeEnvironmentPolicy | None = env_policy
        self._executor: INodeCommandExecutor = (
            command_executor if command_executor is not None else engine.get_command_executor()
        )

    def _pick_device_rate(self, device: AudioDeviceInfo, target_rate: int) -> int:
        """Select target_rate if device supports it, else device's first probed rate."""
        if device.supports_rate(target_rate):
            return target_rate
        rates = device.get_supported_rates()
        return rates[0] if rates else target_rate

    def _resolve_saved_input_device(
        self,
        global_cfg: GlobalSettingsModel,
    ) -> tuple[int | None, int, str | None]:
        """Resolve mic by (1) Name+HostAPI, (2) Name, (3) Index if unnamed, (4) OS Default."""
        if not self._discovery.get_cached_devices():
            self._discovery.scan_devices(force_refresh=False)

        target_rate = global_cfg.get_sample_rate()
        saved_name = global_cfg.get_input_device_name().strip()
        saved_api = global_cfg.get_input_device_host_api().strip()
        saved_idx = global_cfg.get_input_device_index()
        inputs = self._discovery.get_input_devices()

        if saved_name:
            name_lower = saved_name.lower()
            api_lower = saved_api.lower()
            for dev in inputs:
                if dev.get_name().lower() == name_lower and (
                    not api_lower or dev.get_host_api().value.lower() == api_lower
                ):
                    return (dev.get_index(), self._pick_device_rate(dev, target_rate), None)
            by_name = self._discovery.find_device_by_name(
                saved_name,
                AudioDeviceDirection.INPUT,
            ).m_get_data()
            if by_name is not None:
                return (
                    by_name.get_index(),
                    self._pick_device_rate(by_name, target_rate),
                    None,
                )
        elif saved_idx is not None:
            by_idx = self._discovery.find_device_by_index(saved_idx).m_get_data()
            if by_idx is not None and by_idx.is_input_capable():
                return (
                    by_idx.get_index(),
                    self._pick_device_rate(by_idx, target_rate),
                    None,
                )

        warning: str | None = None
        if saved_name:
            warning = (
                f"{StateStoreConstants.MSG_SAVED_MIC_MISSING_PREFIX} '{saved_name}'; "
                f"{StateStoreConstants.MSG_SAVED_MIC_FALLBACK_SUFFIX}"
            )

        def_in = self._discovery.get_default_input().m_get_data()
        if def_in is not None:
            return (def_in.get_index(), self._pick_device_rate(def_in, target_rate), warning)
        return (None, target_rate, warning)

    def _apply_node_settings(
        self,
        doc_nodes: dict[str, NodeSettingsModel],
        app_mode: NodeConfigMode,
    ) -> ServiceResult[bool]:
        """Reset and re-apply every live node from the document (runs on the DSP worker)."""
        for live_node in self._graph.m_get_all_nodes():
            nid = live_node.m_get_node_id()
            node_cfg = doc_nodes.get(nid)
            live_node.m_clear_parameters()
            live_node.m_reset()
            if node_cfg is None:
                live_node.m_set_enabled(True)
                live_node.m_set_config_mode(app_mode)
                continue
            live_node.m_apply_parameter_batch(
                dict(node_cfg.get_params()),
                enabled=node_cfg.is_enabled(),
                mode=node_cfg.get_mode(),
            )
        return ServiceResult.s_Ok(True)

    def _apply_input_device_name(self, device_name: str) -> ServiceResult[bool]:
        """Store the resolved microphone name on the input node (runs on the DSP worker)."""
        in_node = self._graph.m_get_node(GraphConstants.INPUT_NODE_ID).m_get_data()
        if in_node is None:
            return ServiceResult.s_Ok(False)
        in_node.m_set_parameter(IoNodeParamKeys.DEV, device_name)
        return ServiceResult.s_Ok(True)

    def _apply_audition_selection(self, selection: AuditionSelection) -> ServiceResult[bool]:
        """Switch audition target and reset every shadow clone (runs on the DSP worker)."""
        select_res = self._pipeline.m_set_audition_selection(selection)
        reset_ok = self._pipeline.m_get_shadow_pool().m_reset_all()
        return ServiceResult.s_Ok(select_res.m_is_ok() and reset_ok)

    def hydrate_runtime(
        self,
        document: UserSettingsDocument,
        preserve_monitor: bool = False,
    ) -> ServiceResult[dict[str, object]]:
        """Apply graph edges, node params/modes/bypass, audition, and engine config safely."""
        warnings: list[str] = []

        edge_res = self._executor.execute(
            lambda: self._graph.m_replace_edges(document.get_edges()),
            timeout_s=StateStoreConstants.NODE_APPLY_TIMEOUT_S,
        )
        if edge_res.m_is_err():
            warnings.append(
                f"{StateStoreConstants.MSG_SAVED_GRAPH_REJECTED_PREFIX} "
                f"({edge_res.m_get_message()}); "
                f"{StateStoreConstants.MSG_SAVED_GRAPH_RESTORED_SUFFIX}"
            )
            if self._env_policy is not None and self._env_policy.is_implemented_only():
                usable_ids = tuple(
                    n.m_get_node_id()
                    for n in self._graph.m_get_all_nodes()
                    if self._env_policy.is_node_usable(n)
                )
                fallback_edges = self._env_policy.build_default_edges(
                    usable_ids,
                    GraphConstants.INPUT_NODE_ID,
                    GraphConstants.OUTPUT_NODE_ID,
                )
            else:
                fallback_edges = DefaultSettingsFactory.create_default_edges()
            self._executor.execute(
                lambda: self._graph.m_replace_edges(fallback_edges),
                timeout_s=StateStoreConstants.NODE_APPLY_TIMEOUT_S,
            )

        doc_nodes = document.get_nodes()
        app_mode = document.get_global_settings().get_app_mode()
        nodes_res = self._executor.execute(
            lambda: self._apply_node_settings(doc_nodes, app_mode),
            timeout_s=StateStoreConstants.NODE_APPLY_TIMEOUT_S,
        )
        nodes_applied = nodes_res.m_is_ok()
        if nodes_res.m_is_err():
            warnings.append(
                f"{StateStoreConstants.MSG_NODE_PARAMS_NOT_APPLIED}: {nodes_res.m_get_message()}"
            )

        saved_audition = document.get_audition()
        valid_aud_ids = [
            nid
            for nid in saved_audition.m_get_selected_ids()
            if self._graph.m_get_node(nid).m_is_ok()
            and (self._env_policy is None or self._env_policy.is_node_id_usable(nid, self._graph))
        ]
        if saved_audition.m_get_mode() == AuditionMode.MULTI_SUBCHAIN:
            selection = AuditionSelection.s_FromNodeIds(
                valid_aud_ids,
                explicit_mode=AuditionMode.MULTI_SUBCHAIN,
            )
        elif valid_aud_ids:
            selection = AuditionSelection.s_FromNodeIds(valid_aud_ids)
        else:
            selection = AuditionSelection.s_FromNodeIds([GraphConstants.OUTPUT_NODE_ID])
        audition_res = self._executor.execute(
            lambda: self._apply_audition_selection(selection),
            timeout_s=StateStoreConstants.NODE_APPLY_TIMEOUT_S,
        )
        if audition_res.m_is_err():
            nodes_applied = False
            warnings.append(
                f"{StateStoreConstants.MSG_AUDITION_NOT_APPLIED}: {audition_res.m_get_message()}"
            )

        global_cfg = document.get_global_settings()
        dev_idx, in_rate, dev_warning = self._resolve_saved_input_device(global_cfg)
        if dev_warning is not None:
            warnings.append(dev_warning)

        if dev_idx is not None:
            resolved_dev = self._discovery.find_device_by_index(dev_idx).m_get_data()
            if resolved_dev is not None:
                dev_name = resolved_dev.get_name()
                dev_res = self._executor.execute(
                    lambda: self._apply_input_device_name(dev_name),
                    timeout_s=StateStoreConstants.NODE_APPLY_TIMEOUT_S,
                )
                if dev_res.m_is_err():
                    nodes_applied = False
                    warnings.append(
                        f"{StateStoreConstants.MSG_NODE_PARAMS_NOT_APPLIED}: "
                        f"{dev_res.m_get_message()}"
                    )

        cur_engine_cfg = self._engine.get_config()
        target_monitor = cur_engine_cfg.is_monitor_enabled() if preserve_monitor else False
        engine_cfg = AudioEngineConfig(
            input_device_index=dev_idx,
            sample_rate=global_cfg.get_sample_rate(),
            input_sample_rate=in_rate,
            buffer_size=global_cfg.get_buffer_size(),
            monitor_target=MonitorOutputTarget.BROWSER_PAGE,
            monitor_enabled=target_monitor,
        )
        if not engine_cfg.equals_engine_settings(cur_engine_cfg):
            reconf_res = self._engine.reconfigure(engine_cfg)
            if reconf_res.m_is_err():
                warnings.append(
                    f"{StateStoreConstants.MSG_ENGINE_RECONF_WARN_PREFIX}: "
                    f"{reconf_res.m_get_message()}"
                )

        aec_active = (
            NodeIds.AEC in document.get_active_nodes()
            and NodeIds.AEC in self._graph.m_get_active_plan().m_get_ordered_ids()
        )
        aec_node = self._graph.m_get_node(NodeIds.AEC).m_get_data()
        target = LoopbackTargetResolver.resolve(aec_node, aec_active)
        self._engine.arm_loopback_target(target.device, target.should_run)

        hydration: dict[str, object] = {
            StateStoreJsonKeys.RESOLVED_INPUT_INDEX: dev_idx,
            StateStoreJsonKeys.INPUT_SAMPLE_RATE: in_rate,
            StateStoreJsonKeys.NODES_APPLIED: nodes_applied,
            StateStoreJsonKeys.WARNINGS: warnings,
        }
        if not nodes_applied:
            return ServiceResult.s_Err(
                StateStoreConstants.MSG_RUNTIME_NOT_APPLIED,
                code=StatusCode.ERROR,
                data=hydration,
            )
        return ServiceResult.s_Ok(hydration, StateStoreConstants.MSG_RUNTIME_HYDRATED)


__all__ = [
    "StateStoreJsonKeys",
    "StateStoreConstants",
    "SettingsSyncStatus",
    "PipelineStateStoreService",
    "SettingsRuntimeHydrator",
]
