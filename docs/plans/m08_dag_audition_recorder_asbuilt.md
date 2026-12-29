# M08 Plan v1.0: Topological DAG, Solo Audition & Dual-Track Recorder (As-Built)

> **Status**: As-built (documentation of existing code; no approval gate). Generated from the code at commit 6f78316 (branch docs/phase1-3-gap-closure) on 2026-12-09 and cross-checked with the legacy deck [`docs/plans/_legacy/phase2_plan.html`](./_legacy/phase2_plan.html) (left unedited) and git history (5d2df7b). Deck data: `docs/deck_data/plans/m08.json` (Plan tab `#/milestone?m=m08&tab=plan`).

## 0. Recap
Kahn-ordered execution plan with cycle rejection, live edge rewiring, 4-mode 5 ms crossfaded solo audition (shadow-slot pool) and the dual-track Raw vs Filtered WAV recorder feeding the review page. Research: docs/dsp_research/dag_and_audition_crossfade.md.

Tasks covered: `8-001..8-003`.

## 1. File Inventory (one class per directory)
| Class | Layer | File |
|---|---|---|
| `AudioGraphService` | dsp_graph | `src/dsp_graph/audio_graph_service/audio_graph_service.py` |
| `CompiledExecutionPlan` | dsp_graph | `src/dsp_graph/compiled_execution_plan/compiled_execution_plan.py` |
| `AudioPipelineService` | dsp_graph | `src/dsp_graph/audio_pipeline_service/audio_pipeline_service.py` |
| `AuditionShadowPool` | dsp_graph | `src/dsp_graph/audition_shadow_pool/audition_shadow_pool.py` |
| `ParametricCrossfader` | dsp_math | `src/dsp_math/parametric_crossfader/parametric_crossfader.py` |
| `AuditionSelection` | dsp_graph | `src/dsp_graph/audition_selection/audition_selection.py` |
| `GraphEdge` | dsp_graph | `src/dsp_graph/graph_edge/graph_edge.py` |
| `DualTrackRecorderService` | audio | `src/audio/dual_track_recorder_service/dual_track_recorder_service.py` |
| `WavTrackWriter` | audio | `src/audio/wav_track_writer/wav_track_writer.py` |
| `RecordingController` | api | `src/api/recording_controller/recording_controller.py` |
| `GraphController` | api | `src/api/graph_controller/graph_controller.py` |

## 2. Class Diagram
```mermaid
classDiagram
  class AudioGraphService
  class CompiledExecutionPlan
  class AudioPipelineService
  class AuditionShadowPool
  class ParametricCrossfader
  class AuditionSelection
  class GraphEdge
  class DualTrackRecorderService
  class WavTrackWriter
  class RecordingController
  class GraphController
  AudioGraphService *-- CompiledExecutionPlan
  AudioGraphService ..> GraphEdge
  AudioPipelineService ..> AudioGraphService
  AudioPipelineService ..> AuditionShadowPool
  AudioPipelineService *-- ParametricCrossfader
  AudioPipelineService ..> AuditionSelection
  DualTrackRecorderService ..> WavTrackWriter
  RecordingController ..> DualTrackRecorderService
  GraphController ..> AudioPipelineService
```

## 3. Public Surface (first methods per class)

### `AudioGraphService` (dsp_graph)
Manages audio node topology, cycle rejection, and Kahn's compilation.

- `m_register_node(node: AudioNode) -> ServiceResult[bool]` — Register a unique AudioNode instance in the graph.
- `m_remove_node(node_id: str) -> ServiceResult[bool]` — Remove a node and attached edges, recompiling the active plan.
- `m_get_node(node_id: str) -> ServiceResult[AudioNode]` — Look up a registered AudioNode by ID.
- `m_get_all_nodes() -> list[AudioNode]` — Return shallow list of all registered AudioNode instances.
- `m_get_edges() -> list[GraphEdge]` — Return shallow copy of active directed edges.
- `m_get_active_plan() -> CompiledExecutionPlan` — Lock-free atomic read of the current frozen execution plan.
- `m_add_edge(edge: GraphEdge) -> ServiceResult[CompiledExecutionPlan]` — Add one edge transactionally; rolls back if it introduces a cycle.
- `m_remove_edge(source_id: str, target_id: str, target_port: InputPortRole=InputPortRole.MAIN) -> ServiceResult[CompiledExecutionPlan]` — Remove matching edge and recompile topology.

### `CompiledExecutionPlan` (dsp_graph)
Frozen immutable topological execution plan safe for lock-free DSP reads.

- `m_get_version() -> int` — Return monotonic compilation revision number.
- `m_get_ordered_nodes() -> tuple[AudioNode, ...]` — Return active AudioNode instances in topological execution order.
- `m_get_ordered_ids() -> tuple[str, ...]` — Return active node IDs in topological execution order.
- `m_get_inputs_for_node(node_id: str) -> tuple[GraphEdge, ...]` — Return incoming edges targeting node_id.
- `m_is_reachable(node_id: str) -> bool` — Return True if node_id participates in an active input -> output path.
- `m_has_complete_path() -> bool` — Return True when input connects to output along a valid path.
- `m_get_subchain(selected_ids: tuple[str, ...]) -> tuple[AudioNode, ...]` — Return selected nodes filtered in canonical topological graph order.
- `m_to_dict() -> dict[str, object]` — Serialize active execution order metadata.

### `AudioPipelineService` (dsp_graph)
Evaluates Master DAG chain and dynamic 4-mode Audition monitor output.

- `m_get_graph() -> AudioGraphService` — Return underlying AudioGraphService.
- `m_get_shadow_pool() -> AuditionShadowPool` — Return underlying AuditionShadowPool.
- `m_get_audition_selection() -> AuditionSelection` — Return currently active AuditionSelection.
- `m_set_audition_selection(selection: AuditionSelection) -> ServiceResult[bool]` — Switch audition target and arm a 5 ms crossfade if target changed.
- `m_update_sample_rate(sample_rate: int) -> ServiceResult[bool]` — Propagate new sample rate to crossfader and every registered node.
- `m_reset_all_nodes() -> bool` — Reset all registered nodes, audition shadow clones, and crossfade state.
- `m_start_async_workers() -> int` — Start the worker thread of every IAsyncWorkerNode in the graph (engine start).
- `m_stop_async_workers() -> int` — Join every graph and shadow-clone worker thread (engine stop); returns the count.

### `AuditionShadowPool` (dsp_graph)
Maintains isolated stateful shadow clones for active and crossfade audition slots.

- `m_resolve_shadow_node(primary: AudioNode, is_previous: bool=False) -> AudioNode` — Return an isolated shadow clone synced via O(1) param_version check.
- `m_reset_all() -> bool` — Reset all cached shadow nodes (called on sample-rate change or full reset).
- `m_stop_async_workers() -> int` — Join every clone's background worker thread; returns how many were stopped.
- `m_clear() -> bool` — Stop clone workers (no thread leak, G4) and discard all cached shadow clones.

### `ParametricCrossfader` (dsp_math)
Equal-gain crossfade; the monitor uses a 5 ms raised cosine (it replaced CrossfadeMixer on 2026-12-22).

- `m_configure(sample_rate: int, fade_ms: float) -> bool` — Rebuild the ramp for sample_rate and fade_ms; cancels any running fade.
- `m_get_fade_length() -> int` — Return the fade length in samples.
- `m_start() -> bool` — Arm a fresh fade starting at its first sample.
- `m_is_active() -> bool` — Return True while a fade is in progress.
- `m_blend_into(old_buf: np.ndarray, new_buf: np.ndarray, dst: np.ndarray, count: int) -> int` — Write the blend into dst[:count]; return the samples left in the fade.
- `m_reset() -> bool` — Cancel any running fade.

### `AuditionSelection` (dsp_graph)
Immutable descriptor of the user's currently selected audition target(s).

- `s_TryParseMode(raw: object) -> AuditionMode | None` — Parse an optional explicit audition mode string into AuditionMode.
- `s_FromNodeIds(node_ids: list[str] | tuple[str, ...], explicit_mode: AuditionMode | None=None) -> 'AuditionSelection'` — Construct canonical AuditionSelection from node IDs.
- `m_get_mode() -> AuditionMode` — Return active audition mode enum.
- `m_get_selected_ids() -> tuple[str, ...]` — Return tuple of selected node IDs.
- `m_get_display_label() -> str` — Return human-readable monitoring label for top bar and manifests.
- `m_to_dict() -> dict[str, object]` — Serialize selection for REST API responses.

### `GraphEdge` (dsp_graph)
Immutable directed edge connecting a source node output to a target port.

- `m_get_source_id() -> str` — Return upstream source node ID.
- `m_get_target_id() -> str` — Return downstream target node ID.
- `m_get_target_port() -> InputPortRole` — Return input port role (MAIN or ANC_REF).
- `m_to_dict() -> dict[str, str]` — Serialize edge to canonical JSON dictionary.

### `DualTrackRecorderService` (audio)
Lock-free dual SPSC recorder capturing Raw Mic and Selected Monitor tracks.

- `m_get_storage_dir() -> Path` — Return resolved directory where recordings are saved.
- `m_get_status() -> RecorderStatus` — Return current recorder lifecycle status.
- `m_is_recording() -> bool` — Return True when dual-track capture is actively accepting frames.
- `m_get_environment_mode() -> str` — Return runtime environment mode recorded into new manifests.
- `m_set_environment_mode(mode: str) -> bool` — Set runtime environment mode label stored in recording manifests.
- `m_set_sample_rate(sample_rate: int) -> bool` — Update sample rate used for future recordings.
- `m_start_recording(audition: AuditionSelection, node_params_snapshot: dict[str, object] | None=None, input_device_name: str='', input_device_index: int | None=None) -> ServiceResult[str]` — Open dual WAV files and start background writer thread; returns recording_id.
- `m_push_aligned_pair(raw_samples: np.ndarray, processed_samples: np.ndarray) -> int` — Lock-free real-time push of identical-length (raw, processed) sample blocks.

### `WavTrackWriter` (audio)
Streams synchronized mono 16-bit PCM WAV pairs strictly on background writer thread.

- `m_open_pair(raw_path: Path, proc_path: Path, sample_rate: int) -> ServiceResult[bool]` — Create and initialize headers for both Raw and Processed WAV files.
- `m_write_frames(raw_chunk: np.ndarray, proc_chunk: np.ndarray) -> int` — Write identical sample count to both WAV files; returns frames written.
- `m_get_frames_written() -> int` — Return cumulative synchronized frames flushed to disk.
- `m_close_pair() -> ServiceResult[int]` — Finalize WAV headers and close both file handles.

### `RecordingController` (api)
Exposes dual-track A/B recording controls; the live monitor is not muted.

- `m_register_routes(router: ApiRouter) -> bool` — Register recording lifecycle and catalog endpoints.
- `m_start_recording(_params: dict[str, str], payload: dict[str, object]) -> ServiceResult[dict[str, object]]` — Ensure the mic engine runs and capture Raw+Selected; the live monitor keeps playing.
- `m_stop_recording(_params: dict[str, str], _payload: dict[str, object]) -> ServiceResult[dict[str, object]]` — Stop dual-track capture and finalize the WAV files.
- `m_list_recordings(_params: dict[str, str], _payload: dict[str, object]) -> ServiceResult[dict[str, object]]` — Return newest-first list of saved dual-track recording manifests.
- `m_delete_recording(params: dict[str, str], _payload: dict[str, object]) -> ServiceResult[dict[str, object]]` — Delete WAV files and manifest for rec_id.
- `m_resolve_audio_file(rec_id: str, track_name: str) -> ServiceResult[Path]` — Resolve validated WAV file path for GET /api/recordings/<rec_id>/audio/<track>.

### `GraphController` (api)
Exposes DAG rewiring, node parameter updates, and 4-mode Click-to-Audition endpoints.

- `s_RestoreNodeSnapshot(node: AudioNode, enabled: bool, mode: NodeConfigMode, params: dict[str, object]) -> bool` — Restore prior parameter values after a rejected mutation without resetting DSP state.
- `m_register_routes(router: ApiRouter) -> bool` — Register graph topology, audition, and node parameter endpoints.
- `m_get_graph(_params: dict[str, str], _payload: dict[str, object]) -> ServiceResult[dict[str, object]]` — Return full DAG topology, compiled execution order, and environment gate metadata.
- `m_update_edges(_params: dict[str, str], payload: dict[str, object]) -> ServiceResult[dict[str, object]]` — Parse edge list from browser canvas, reject cycles, and compile execution plan.
- `m_get_audition(_params: dict[str, str], _payload: dict[str, object]) -> ServiceResult[dict[str, object]]` — Return active audition mode and selected node IDs.
- `m_set_audition(_params: dict[str, str], payload: dict[str, object]) -> ServiceResult[dict[str, object]]` — Switch audition selection and trigger 5 ms raised-cosine crossfade.
- `m_apply_node_update(node: AudioNode, enabled: bool | None, mode: NodeConfigMode | None, filtered_params: dict[str, object]) -> ServiceResult[dict[str, object]]` — Snapshot, apply, and on failure roll back one node update (runs on DSP worker).
- `m_get_node(params: dict[str, str], _payload: dict[str, object]) -> ServiceResult[dict[str, object]]` — Return single AudioNode parameters, enabled state, readiness, and telemetry.

## 4. Sequence
```mermaid
sequenceDiagram
  participant GraphController
  participant AudioPipelineService
  participant AuditionShadowPool
  participant ParametricCrossfader
  GraphController->>AudioPipelineService: set audition selection
  AudioPipelineService->>AuditionShadowPool: select slot
  AudioPipelineService->>ParametricCrossfader: m_blend_into(old, new), 5 ms
```

## 5. Implementation Steps (bottom-up, as built)
| Step | Title | Layer | Gate |
|---|---|---|---|
| S1 | Graph topology: edges, compiled execution plan, Kahn order with cycle guard | dsp_graph | `pytest tests/test_dsp_graph/test_graph.py -q` |
| S2 | Audition: shadow pool, selection, 5 ms crossfade (`ParametricCrossfader`) | dsp_graph | `pytest tests/test_dsp_graph/test_audition_shadow_pool.py tests/test_dsp_math/test_crossfade_mixer.py -q` |
| S3 | Dual-track recorder and WAV writer | audio | `pytest tests/test_audio/test_recorder.py -q` |
| S4 | Graph and recording API | api | `pytest tests/test_api/test_live_graph_commands_api.py tests/test_api/test_phase3_audition_and_ui_api.py -q` |

## 6. Tests (existing)
| Id | File | Verifies |
|---|---|---|
| T-M08-01 | `tests/test_dsp_graph/test_graph.py` | Graph ordering and cycle guard |
| T-M08-02 | `tests/test_dsp_graph/test_audition_shadow_pool.py` | Shadow pool |
| T-M08-03 | `tests/test_dsp_math/test_crossfade_mixer.py` | Crossfade (`ParametricCrossfader`) |
| T-M08-04 | `tests/test_audio/test_recorder.py` | Dual-track recorder |
| T-M08-05 | `tests/test_api/test_live_graph_commands_api.py` | Live graph commands |
| T-M08-06 | `tests/test_api/test_phase3_audition_and_ui_api.py` | Audition API |

## 7. Decisions & Deviations from the Legacy Deck
- **D1**: Execution order is a deterministic Kahn topological sort; cycles are rejected before apply.
- **D2**: Audition crossfade is 5 ms (at least 1 sample). Equal-gain vs equal-power is not source-cited (see research doc).
- **D3**: Since Task 21-002A (D6) the browser monitor keeps playing during recording; older docs saying 'MUTED (REC)' are obsolete.
- **D4**: Open: whether the review page level-matches Raw vs Filtered (BS.1116/1534 practice) is undecided; manual TC8-TC10 are verified per MTP.

## 8. Research & References
- [W3C-WA] W3C Web Audio API (graph rendering): <https://www.w3.org/TR/webaudio/>
- [BS1116] ITU-R BS.1116: <https://www.itu.int/rec/R-REC-BS.1116>
