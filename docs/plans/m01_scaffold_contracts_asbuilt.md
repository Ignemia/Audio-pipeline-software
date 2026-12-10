# M01 Plan v1.0: Project Scaffolding, Toolchain & Base Contracts (As-Built)

> **Status**: As-built (documentation of existing code; no approval gate). Generated from the code at commit 6f78316 (branch docs/phase1-3-gap-closure) on 2026-12-09 and cross-checked with the legacy deck [`docs/plans/_legacy/phase1_implemented.html`](./_legacy/phase1_implemented.html) (left unedited) and git history (376d271, ee52db8, 54acb37). Deck data: `docs/deck_data/plans/m01.json` (Plan tab `#/milestone?m=m01&tab=plan`).

## 0. Recap
Repository package layout, Ruff + Pyrefly + pytest toolchain and the base DSP contracts: AudioNode lifecycle/parameters, ServiceResult[T], node telemetry and fault state, NodeRegistry/INodeFactory.

Tasks covered: `1-001/1-002`.

## 1. File Inventory (one class per directory)
| Class | Layer | File |
|---|---|---|
| `AudioNode` | dsp_core | `src/dsp_core/audio_node/audio_node.py` |
| `ServiceResult` | dsp_core | `src/dsp_core/service_result/service_result.py` |
| `NodeRegistry` | dsp_core | `src/dsp_core/node_registry/node_registry.py` |
| `NodeTelemetry` | dsp_core | `src/dsp_core/node_telemetry/node_telemetry.py` |
| `NodeFaultState` | dsp_core | `src/dsp_core/node_fault_state/node_fault_state.py` |
| `INodeFactory` | dsp_core | `src/dsp_core/i_node_factory/i_node_factory.py` |
| `DspBaseConstants` | dsp_core | `src/dsp_core/dsp_base_constants/dsp_base_constants.py` |

## 2. Class Diagram
```mermaid
classDiagram
  class AudioNode
  class ServiceResult
  class NodeRegistry
  class NodeTelemetry
  class NodeFaultState
  class INodeFactory
  class DspBaseConstants
  NodeRegistry ..> INodeFactory
  NodeRegistry ..> AudioNode
  AudioNode *-- NodeTelemetry
  AudioNode *-- NodeFaultState
  AudioNode ..> ServiceResult
```

## 3. Public Surface (first methods per class)

### `AudioNode` (dsp_core)
Base contract and lifecycle management for all DSP audio processing nodes.

- `m_get_node_id() -> str` — Return unique node instance identifier.
- `m_get_name() -> str` — Return human-readable node name.
- `m_get_implementation_status() -> NodeImplementationStatus` — Return implementation status classification for this node.
- `m_is_implemented() -> bool` — Return True if this node has a real implemented DSP processor.
- `m_set_implementation_status(status: NodeImplementationStatus) -> bool` — Update node implementation status classification.
- `m_get_param_version() -> int` — Return monotonic parameter version used for O(1) shadow clone sync.
- `m_bump_param_version() -> int` — Increment and return parameter version counter after any observable mutation.
- `m_apply_parameter_batch(params: dict[str, object], enabled: bool | None=None, mode: NodeConfigMode | None=None) -> ServiceResult[bool]` — Atomically apply enabled, mode, and params with a single final version bump.

### `ServiceResult` (dsp_core)
Encapsulates operation outcome, payload, message, and status code.

- `s_Ok(data: T, message: str='') -> 'ServiceResult[T]'` — Factory for successful service operations.
- `s_Err(message: str, code: StatusCode=StatusCode.ERROR, data: T | None=None) -> 'ServiceResult[T]'` — Factory for failed service operations.
- `m_is_ok() -> bool` — Return True if operation succeeded.
- `m_is_err() -> bool` — Return True if operation failed.
- `m_get_data() -> T | None` — Return encapsulated payload or None.
- `m_get_message() -> str` — Return result message or error description.
- `m_get_code() -> StatusCode` — Return status code enum.
- `m_to_dict() -> dict[str, object]` — Serialize result to a dictionary.

### `NodeRegistry` (dsp_core)
Open/closed node catalog: new nodes register themselves, nothing else changes.

- `m_register(meta: NodeMeta, factory: INodeFactory) -> ServiceResult[bool]` — Add a node kind; duplicate ids are rejected.
- `m_has(node_id: str) -> bool` — Return True when node_id is registered.
- `m_get_meta(node_id: str) -> ServiceResult[NodeMeta]` — Return metadata for node_id or an error.
- `m_list_meta() -> tuple[NodeMeta, ...]` — Return all metadata in registration order.
- `m_create(node_id: str, sample_rate: int) -> ServiceResult[AudioNode]` — Build a new node instance for node_id.

### `NodeTelemetry` (dsp_core)
Thread-safe storage and calculation of per-node micro-benchmarks.

- `m_update_timing(execution_time_ns: int) -> bool` — Update last execution time in nanoseconds.
- `m_update_levels(peak_dbfs: float, rms_dbfs: float) -> bool` — Update signal amplitude levels in dBFS.
- `m_set_bypassed(bypassed: bool) -> bool` — Set whether the node is currently in bypass.
- `m_set_custom_metric(key: str, value: float | str | bool) -> bool` — Add or update an algorithm-specific custom metric.
- `m_get_execution_time_ns() -> int` — Return last execution time in nanoseconds.
- `m_get_execution_time_us() -> float` — Return last execution time in microseconds.
- `m_get_execution_time_ms() -> float` — Return last execution time in milliseconds.
- `m_is_bypassed() -> bool` — Return True if node was bypassed on the last processing cycle.

### `NodeFaultState` (dsp_core)
Counts consecutive process failures of one node and trips it at the limit.

- `m_is_bypassing(param_version: int) -> bool` — Return True while tripped; a changed param_version re-arms to half-open.
- `m_record_failure(exc: BaseException, param_version: int) -> bool` — Count one failed block; return True when this failure tripped the breaker.
- `m_record_success() -> bool` — Reset the consecutive-failure run after a clean block.
- `m_clear() -> bool` — Close the breaker on explicit reset; totals and last error are preserved.
- `m_is_tripped() -> bool` — Return True if the node is currently auto-bypassed.
- `m_get_consecutive_failures() -> int` — Return the current run of consecutive failed blocks.
- `m_get_total_failures() -> int` — Return cumulative failed blocks since construction.
- `m_get_last_error() -> str` — Return the newest bounded error line (empty if none).

### `INodeFactory` (dsp_core)
Creates AudioNode instances for one registered node kind.

- `m_create(meta: NodeMeta, sample_rate: int) -> AudioNode` — Build a fresh node from metadata at the given sample rate.

### `DspBaseConstants` (dsp_core)
Centralized repository of default DSP audio settings and conversion factors.

- (constants / data only)

## 4. Sequence
```mermaid
sequenceDiagram
  participant NodeRegistry
  participant INodeFactory
  participant AudioNode
  NodeRegistry->>INodeFactory: create(node_id)
  INodeFactory->>AudioNode: construct
  NodeRegistry->>AudioNode: m_set_parameter(...)
```

## 5. Implementation Steps (bottom-up, as built)
| Step | Title | Layer | Gate |
|---|---|---|---|
| S1 | Package skeleton and toolchain config (pyproject, ruff, pyrefly, pytest) | scaffold | `pytest tests/test_toolchain.py -q` |
| S2 | ServiceResult[T] and StatusCode contract | dsp_core | `pytest tests/test_dsp_core/test_service_result.py -q` |
| S3 | AudioNode base contract, node telemetry and fault state | dsp_core | `pytest tests/test_dsp_core -q` |
| S4 | NodeRegistry and INodeFactory | dsp_core | `pytest tests/test_dsp_core/test_registry.py -q` |

## 6. Tests (existing)
| Id | File | Verifies |
|---|---|---|
| T-M01-01 | `tests/test_toolchain.py` | Toolchain sanity |
| T-M01-02 | `tests/test_dsp_core/test_service_result.py` | ServiceResult ok/err semantics |
| T-M01-03 | `tests/test_dsp_core/test_base.py` | AudioNode base contract |
| T-M01-04 | `tests/test_dsp_core/test_node_telemetry.py` | NodeTelemetry |
| T-M01-05 | `tests/test_dsp_core/test_registry.py` | NodeRegistry |
| T-M01-06 | `tests/test_packages.py` | Package import smoke |

## 7. Decisions & Deviations from the Legacy Deck
- **D1**: Every method returns a typed non-None value (ServiceResult[T] at service boundaries); enforced later by tests/architecture.
- **D2**: Toolchain moved from the planned mypy/black to Ruff + Pyrefly (see CHANGELOG baseline).
- **D3**: Original flat files (src/audio/*.py, src/dsp/*.py) were later split to one class per directory; this document describes the current layout.

## 8. Research & References
- [PY-1] Python abc module: <https://docs.python.org/3/library/abc.html>
- [PY-2] Python typing module: <https://docs.python.org/3/library/typing.html>
