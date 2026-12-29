# M03 Plan v1.0: Local Settings Storage, State Store & UI Sync (As-Built)

> **Status**: As-built (documentation of existing code; no approval gate). Generated from the code at commit 6f78316 (branch docs/phase1-3-gap-closure) on 2026-12-09 and cross-checked with the legacy deck [`docs/plans/_legacy/settings_storage_plan.html`](./_legacy/settings_storage_plan.html) (left unedited) and git history (e4bec9e, b1bdcc5, 26a096f, f5db113). Deck data: `docs/deck_data/plans/m03.json` (Plan tab `#/milestone?m=m03&tab=plan`).

## 0. Recap
Versioned settings schema (the current version is `SettingsSchemaConstants.CURRENT_SCHEMA_VERSION`) with migrator, factory defaults, atomic local JSON repository with crash recovery, thread-safe PipelineStateStoreService, runtime hydrator and REST settings API. Task 3-004 manual restart-persistence check is still pending.

Tasks covered: `3-001..3-004`.

## 1. File Inventory (one class per directory)
| Class | Layer | File |
|---|---|---|
| `SettingsSchemaConstants` | config | `src/config/settings_schema_constants/settings_schema_constants.py` |
| `SettingsSchemaMigrator` | config | `src/config/settings_schema_migrator/settings_schema_migrator.py` |
| `DefaultSettingsFactory` | config | `src/config/default_settings_factory/default_settings_factory.py` |
| `GlobalSettingsModel` | config | `src/config/global_settings_model/global_settings_model.py` |
| `NodeSettingsModel` | config | `src/config/node_settings_model/node_settings_model.py` |
| `UserSettingsDocument` | config | `src/config/user_settings_document/user_settings_document.py` |
| `ISettingsRepository` | config | `src/config/i_settings_repository/i_settings_repository.py` |
| `LocalJsonSettingsRepository` | config | `src/config/local_json_settings_repository/local_json_settings_repository.py` |
| `InMemorySettingsRepository` | config | `src/config/in_memory_settings_repository/in_memory_settings_repository.py` |
| `SettingsPathResolver` | config | `src/config/settings_path_resolver/settings_path_resolver.py` |
| `PipelineStateStoreService` | config | `src/config/pipeline_state_store_service/pipeline_state_store_service.py` |
| `SettingsRuntimeHydrator` | config | `src/config/settings_runtime_hydrator/settings_runtime_hydrator.py` |
| `SettingsController` | api | `src/api/settings_controller/settings_controller.py` |

## 2. Class Diagram
```mermaid
classDiagram
  class SettingsSchemaConstants
  class SettingsSchemaMigrator
  class DefaultSettingsFactory
  class GlobalSettingsModel
  class NodeSettingsModel
  class UserSettingsDocument
  class ISettingsRepository
  class LocalJsonSettingsRepository
  class InMemorySettingsRepository
  class SettingsPathResolver
  class PipelineStateStoreService
  class SettingsRuntimeHydrator
  class SettingsController
  ISettingsRepository <|-- LocalJsonSettingsRepository
  ISettingsRepository <|-- InMemorySettingsRepository
  ISettingsRepository <|.. LocalJsonSettingsRepository
  ISettingsRepository <|.. InMemorySettingsRepository
  PipelineStateStoreService ..> ISettingsRepository
  PipelineStateStoreService *-- UserSettingsDocument
  UserSettingsDocument *-- GlobalSettingsModel
  UserSettingsDocument *-- NodeSettingsModel
  LocalJsonSettingsRepository ..> SettingsPathResolver
  LocalJsonSettingsRepository ..> SettingsSchemaMigrator
  SettingsController ..> SettingsRuntimeHydrator
  SettingsController ..> PipelineStateStoreService
```

## 3. Public Surface (first methods per class)

### `SettingsSchemaConstants` (config)
Centralized schema versions, filenames, bounds, defaults, and diagnostic messages.

- (constants / data only)

### `SettingsSchemaMigrator` (config)
Upgrades older settings dictionaries to CURRENT_SCHEMA_VERSION sequentially.

- `s_NeedsMigration(raw: dict[str, object]) -> bool` — Return True if raw payload has a schema_version older than current.
- `s_Migrate(raw: dict[str, object]) -> ServiceResult[dict[str, object]]` — Upgrade legacy schema payloads sequentially or reject invalid/future versions.

### `DefaultSettingsFactory` (config)
Single source of truth for factory-default node params, positions, and topology.

- `s_UtcNowIso() -> str` — Return current UTC ISO-8601 timestamp string.
- `s_ToDomNodeId(raw_id: str) -> str` — Convert canonical node_id (e.g. 'anc_input') into DOM ID ('node-anc-input').
- `s_CreateDefaultNodes() -> dict[str, NodeSettingsModel]` — Build all default NodeSettingsModel objects matching UI schema.
- `s_CreateDefaultActiveNodes() -> list[str]` — Return default active canvas node IDs.
- `s_CreateDefaultEdges() -> list[GraphEdge]` — Return default linear GraphEdge objects.
- `s_CreateDefaultPositions() -> dict[str, NodePosition2D]` — Return default 2D canvas positions for all nodes.
- `s_CreateDefaultDocument() -> 'UserSettingsDocument'` — Build complete factory-default UserSettingsDocument.

### `GlobalSettingsModel` (config)
Validated global workstation settings snapshot.

- `m_get_app_mode() -> NodeConfigMode` — Return primary workstation config mode (BASIC or ADVANCED).
- `m_get_active_overarching() -> OverarchingPresetId` — Return active overarching pipeline preset identifier.
- `m_get_hardware_tier() -> HardwareTier` — Return active PC hardware tier policy.
- `m_get_input_device_name() -> str` — Return saved hardware microphone name.
- `m_get_input_device_host_api() -> str` — Return saved host API name (e.g. Windows WASAPI).
- `m_get_input_device_index() -> int | None` — Return last known hardware device index or None.
- `m_get_monitor_device_name() -> str` — Return saved monitor output target label.
- `m_get_buffer_size() -> BufferSizePreset` — Return configured block buffer size preset.

### `NodeSettingsModel` (config)
Per-node configuration snapshot.

- `m_get_node_id() -> str` — Return canonical node identifier.
- `m_is_enabled() -> bool` — Return True if node is active (not bypassed).
- `m_is_bypassed() -> bool` — Return True if node is bypassed.
- `m_get_mode() -> NodeConfigMode` — Return node configuration mode (BASIC or ADVANCED).
- `m_get_active_preset() -> str | None` — Return active per-node preset key or None.
- `m_get_params() -> dict[str, object]` — Return deep copy of node parameter dictionary.
- `m_clone() -> 'NodeSettingsModel'` — Return an independent copy of this NodeSettingsModel.
- `m_with_updates(enabled: bool | None=None, mode: NodeConfigMode | None=None, params: dict[str, object] | None=None, active_preset: str | None=None, clear_active_preset: bool=False) -> 'NodeSettingsModel'` — Return updated NodeSettingsModel merging supplied fields.

### `UserSettingsDocument` (config)
Aggregate root holding the complete serializable workstation configuration.

- `m_get_schema_version() -> int` — Return settings schema version.
- `m_get_app_version() -> str` — Return application SemVer string.
- `m_get_saved_at_iso() -> str` — Return UTC ISO-8601 timestamp of last persistence.
- `m_get_global_settings() -> GlobalSettingsModel` — Return global settings snapshot.
- `m_get_nodes() -> dict[str, NodeSettingsModel]` — Return cloned map of node_id -> NodeSettingsModel.
- `m_get_active_nodes() -> list[str]` — Return ordered list of active canvas node IDs.
- `m_get_edges() -> list[GraphEdge]` — Return list of directed graph edges.
- `m_get_node_positions() -> dict[str, NodePosition2D]` — Return copy of 2D canvas positions keyed by DOM node ID.

### `ISettingsRepository` (config)
Abstract repository contract decoupling state store from storage medium.

- `m_load() -> ServiceResult[SettingsLoadOutcome]` — Load settings document from storage, recovering or defaulting safely.
- `m_save(document: UserSettingsDocument) -> ServiceResult[Path | None]` — Persist settings document cleanly and atomically.
- `m_exists() -> bool` — Return True if a persisted settings payload currently exists.
- `m_delete() -> ServiceResult[bool]` — Delete persisted settings payload from storage.
- `m_get_location_descriptor() -> str` — Return human-readable storage path or URI.

### `LocalJsonSettingsRepository` (config)
Crash-safe local JSON repository using atomic .tmp + fsync + .bak rotation.

- `m_get_settings_path() -> Path` — Return primary settings.json path.
- `m_get_backup_path() -> Path` — Return backup settings.json.bak path.
- `m_get_location_descriptor() -> str` — Return string representation of primary settings.json path.
- `m_exists() -> bool` — Return True if primary settings.json exists on disk.
- `m_load() -> ServiceResult[SettingsLoadOutcome]` — Load primary settings.json, quarantining corruption and recovering from .bak.
- `m_save(document: UserSettingsDocument) -> ServiceResult[Path | None]` — Atomically persist document to settings.json while rotating valid prior to .bak.
- `m_delete() -> ServiceResult[bool]` — Remove primary, backup, and temporary settings files from disk.

### `InMemorySettingsRepository` (config)
Ephemeral thread-safe in-memory repository for unit tests and --no-persist runs.

- `m_load() -> ServiceResult[SettingsLoadOutcome]` — Return saved in-memory clone or factory defaults.
- `m_save(document: UserSettingsDocument) -> ServiceResult[Path | None]` — Store a cloned snapshot in memory.
- `m_exists() -> bool` — Return True if an in-memory settings snapshot has been saved.
- `m_delete() -> ServiceResult[bool]` — Clear saved in-memory snapshot.
- `m_get_location_descriptor() -> str` — Return memory URI descriptor.

### `SettingsPathResolver` (config)
Resolves OS-appropriate local user configuration paths with CLI & env overrides.

- `s_ResolveConfigDir(override_dir: Path | None=None) -> Path` — Resolve config directory: override_dir > SIMPLY_VOICE_CONFIG_DIR > RESONANT_AUDIO_CONFIG_DIR (the former name) > OS AppData.
- `s_ResolveSettingsFile(override_dir: Path | None=None) -> Path` — Resolve full path to settings.json.
- `s_EnsureDirectoryExists(config_dir: Path) -> ServiceResult[Path]` — Create configuration directory tree if missing.

### `PipelineStateStoreService` (config)
Thread-safe workstation state store with debounced layout persistence (zero RT locks).

- `m_initialize() -> ServiceResult[SettingsLoadOutcome]` — Load persisted settings, healing primary disk file on migration or .bak recovery.
- `m_add_warning(message: str) -> bool` — Append a non-fatal startup warning if not already recorded.
- `m_get_document_snapshot() -> UserSettingsDocument` — Return an isolated deep copy of the active UserSettingsDocument.
- `m_get_state_dict() -> dict[str, object]` — Return serialized settings dictionary.
- `m_get_sync_status() -> SettingsSyncStatus` — Return current persistence status and counters.
- `m_on_debounce_timer(expected_gen: int) -> bool` — Flush pending changes only if generation matches and store is not shut down.
- `m_update_global_settings(patch: dict[str, object], propagate_mode: bool=True) -> ServiceResult[GlobalSettingsModel]` — Update global settings, optionally propagate app_mode to all nodes, and flush.
- `m_update_node_settings(node_id: str, enabled: bool | None=None, mode: NodeConfigMode | None=None, params: dict[str, object] | None=None, active_preset: str | None=None, clear_active_preset: bool=False) -> ServiceResult[NodeSettingsModel]` — Update a single node's local settings (never affects siblings) and flush.

### `SettingsRuntimeHydrator` (config)
Applies a UserSettingsDocument onto live discovery, graph, pipeline, and engine.

- `m_apply_node_settings(doc_nodes: dict[str, NodeSettingsModel], app_mode: NodeConfigMode) -> ServiceResult[list[str]]` — Reset and re-apply every live node from the document (runs on the DSP worker).
- `m_hydrate_runtime(document: UserSettingsDocument, preserve_monitor: bool=False) -> ServiceResult[dict[str, object]]` — Apply graph edges, node params/modes/bypass, audition, and engine config safely.

### `SettingsController` (api)
Exposes /api/settings* and /api/layout for full local settings persistence and reset.

- `m_register_routes(router: ApiRouter) -> bool` — Register settings and layout endpoints onto ApiRouter.
- `m_get_settings(_params: dict[str, str], _payload: dict[str, object]) -> ServiceResult[dict[str, object]]` — Return full serialized UserSettingsDocument and persistence status.
- `m_replace_settings(params: dict[str, str], payload: dict[str, object]) -> ServiceResult[dict[str, object]]` — Validate strictly, replace document, re-hydrate runtime, and persist immediately.
- `m_save_settings(_params: dict[str, str], _payload: dict[str, object]) -> ServiceResult[dict[str, object]]` — Force immediate flush of any pending debounced writes to disk.
- `m_reset_settings(params: dict[str, str], _payload: dict[str, object]) -> ServiceResult[dict[str, object]]` — Restore factory default settings, re-hydrate runtime, and persist immediately.
- `m_export_settings(_params: dict[str, str], _payload: dict[str, object]) -> ServiceResult[dict[str, object]]` — Return the audio-only export document plus server-built download metadata.
- `m_import_settings(params: dict[str, str], payload: dict[str, object]) -> ServiceResult[dict[str, object]]` — Tolerantly merge an exported or hand-edited file onto current settings.
- `m_apply_imported_document(document: UserSettingsDocument) -> ServiceResult[dict[str, object]]` — Apply a merged document to the live runtime first, persist to disk second (KD-004-6).

## 4. Sequence
```mermaid
sequenceDiagram
  participant SettingsPathResolver
  participant LocalJsonSettingsRepository
  participant SettingsSchemaMigrator
  participant PipelineStateStoreService
  participant SettingsController
  participant SettingsRuntimeHydrator
  LocalJsonSettingsRepository->>SettingsPathResolver: resolve path
  LocalJsonSettingsRepository->>SettingsSchemaMigrator: migrate(document)
  PipelineStateStoreService->>LocalJsonSettingsRepository: load()
  SettingsController->>SettingsRuntimeHydrator: m_hydrate_runtime(document)
```

## 5. Implementation Steps (bottom-up, as built)
| Step | Title | Layer | Gate |
|---|---|---|---|
| S1 | Schema constants, models, factory defaults, migrator | config | `pytest tests/test_config/test_schema.py -q` |
| S2 | Atomic JSON repository + path resolver (+ in-memory test double) | config | `pytest tests/test_config/test_storage.py -q` |
| S3 | PipelineStateStoreService and SettingsRuntimeHydrator | config | `pytest tests/test_config/test_state_store.py -q` |
| S4 | REST settings API and browser hydration | api | `pytest tests/test_api/test_settings_api.py -q` |

## 6. Tests (existing)
| Id | File | Verifies |
|---|---|---|
| T-M03-01 | `tests/test_config/test_schema.py` | Schema and migration |
| T-M03-02 | `tests/test_config/test_storage.py` | Atomic storage and recovery |
| T-M03-03 | `tests/test_config/test_state_store.py` | State store |
| T-M03-04 | `tests/test_api/test_settings_api.py` | Settings REST API |
| T-M03-05 | `tests/test_config/test_environment.py` | Environment policy |

## 7. Decisions & Deviations from the Legacy Deck
- **D1**: Atomic write via temp file + os.replace; corrupt files are backed up and defaults restored.
- **D2**: The schema version is `SettingsSchemaConstants.CURRENT_SCHEMA_VERSION` (raised by later milestones); older versions migrate forward only.
- **D3**: Open: manual persistence-across-restart check (Task 3-004) is pending the user (hardware checklist).

## 8. Research & References
- [PY-4] Python os.replace (atomic rename): <https://docs.python.org/3/library/os.html#os.replace>
- [PY-5] Python json module: <https://docs.python.org/3/library/json.html>
