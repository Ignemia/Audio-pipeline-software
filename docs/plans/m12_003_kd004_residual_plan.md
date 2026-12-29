# M12 Plan v1.1: KD-004 Residual Hardening: Atomic Batches for Gate and AEC, Engine Race Audit

> **Status: Implemented 2026-12-12** (approved by the user 2026-12-12, agent_memory 20261212-008; automated gate green; no manual test needed). See Deviations. New task created by the Phase 1-3 gap-closure review; closes the residual items listed under KD-004 in KNOWN_DEFECTS.md.
> **Interactive view**: docs deck `docs/plans/index.html#/milestone?m=m12&tab=plan` (data: `docs/deck_data/plans/m12_t12003.json`).
> **Research**: no literature applies to these items (engineering design decisions); inputs are in `KNOWN_DEFECTS.md` KD-004 and the local m12 dossier section 5.

## 0. Requirement Recap
KD-004 (live parameter changes race the DSP worker) is resolved by the single-writer `INodeCommandExecutor`. Its follow-up list still names residuals: (1) gate and AEC do not pre-validate batches, (2) limiter reactionMode echo heuristic, (3) `AudioEngineService.reconfigure`, `update_sample_rate`, `consume_calibration_result` and loopback arming were not audited, (4) reads still happen on HTTP threads.
This task closes (1) with code, (3) and (4) with an audit plus conditional fixes, and records (2) as an explicit decision.

## 1. Execution & Threading Model
- HTTP threads submit commands; `WorkerCommandExecutor` drains them on the DSP worker before every block (single writer).
- `AudioNode.m_apply_parameter_batch` validates the whole batch first via `m_validate_parameter_batch`; with the new overrides, gate and AEC reject a bad batch before touching state.
- No allocation or blocking is added to `m_process`; validation runs on the command path, not per block.

## 2. File Inventory (one class per directory)
| Class | Kind | Change | Layer | File |
|---|---|---|---|---|
| `AudioNode` | class | **existing** | dsp_core | `src/dsp_core/audio_node/audio_node.py` |
| `NoiseGateNode` | class | **edit** | dsp_nodes | `src/dsp_nodes/gate/noise_gate_node/noise_gate_node.py` |
| `EchoCancellationNode` | class | **edit** | dsp_nodes | `src/dsp_nodes/aec/echo_cancellation_node/echo_cancellation_node.py` |
| `GateParameterConfig` | class | **existing** | dsp_nodes | `src/dsp_nodes/gate/gate_parameter_config/gate_parameter_config.py` |
| `AecParameterConfig` | class | **existing** | dsp_nodes | `src/dsp_nodes/aec/aec_parameter_config/aec_parameter_config.py` |
| `PeakLimiterNode` | class | **existing** | dsp_nodes | `src/dsp_nodes/limiter/peak_limiter_node/peak_limiter_node.py` |
| `AudioEngineService` | class | **edit** | audio | `src/audio/audio_engine_service/audio_engine_service.py` |
| `LoopbackReferenceService` | class | **edit** | audio | `src/audio/loopback_reference_service/loopback_reference_service.py` |
| `AudioPipelineService` | class | **existing** | dsp_graph | `src/dsp_graph/audio_pipeline_service/audio_pipeline_service.py` |
| `INodeCommandExecutor` | interface | **existing** | audio | `src/audio/i_node_command_executor/i_node_command_executor.py` |
| `WorkerCommandExecutor` | class | **existing** | audio | `src/audio/worker_command_executor/worker_command_executor.py` |

## 3. Class Diagram
```mermaid
classDiagram
  class AudioNode
  class NoiseGateNode
  class EchoCancellationNode
  class GateParameterConfig
  class AecParameterConfig
  class PeakLimiterNode
  class AudioEngineService
  class LoopbackReferenceService
  class AudioPipelineService
  class INodeCommandExecutor
  class WorkerCommandExecutor
  AudioNode <|-- NoiseGateNode
  AudioNode <|-- EchoCancellationNode
  AudioNode <|-- PeakLimiterNode
  NoiseGateNode ..> GateParameterConfig
  EchoCancellationNode ..> AecParameterConfig
  AudioEngineService ..> INodeCommandExecutor
  INodeCommandExecutor <|.. WorkerCommandExecutor
  AudioEngineService ..> LoopbackReferenceService
  AudioEngineService ..> AudioPipelineService
```

## 4. Signatures

### `NoiseGateNode` (edit, dsp_nodes)
Adds a side-effect-free `m_validate_parameter` mirroring `m_set_parameter` so a rejected batch applies nothing (KD-004 residual 1).

- `m_validate_parameter(param_name: str, value: object) -> ServiceResult[bool]`: Key known, type/range per GateParameterConfig, no mutation.

### `EchoCancellationNode` (edit, dsp_nodes)
Same for AEC (tailMs, stepSize, DTD sensitivity, RES depth, strengths, reference device).

- `m_validate_parameter(param_name: str, value: object) -> ServiceResult[bool]`: Key known, type/range per AecParameterConfig, no mutation.

### `AudioEngineService` (edit, audio)
Audit targets: `m_reconfigure`, loopback arming (`m_arm_loopback_target`, `m_set_loopback_target`); fixes only if the stress probe proves a race.

- `m_reconfigure(new_config: AudioEngineConfig, is_saved: bool = False) -> ServiceResult[bool]`: Audited for races against the DSP worker; routed through the command executor if needed.

### `LoopbackReferenceService` (edit, audio)
Audit target `m_update_sample_rate` and arming state transitions.

- `m_update_sample_rate(sample_rate: int, block_size: int) -> bool`: Audited; thread-safety documented or fixed.

## 5. Constants & Parameters
No new constants: ranges come from `GateParameterConfig` / `AecParameterConfig`.

## 6. Sequence: Atomic batch with pre-validation
```mermaid
sequenceDiagram
  participant AudioNode
  participant NoiseGateNode
  participant GateParameterConfig
  AudioNode->>NoiseGateNode: m_validate_parameter_batch(params)
  NoiseGateNode->>GateParameterConfig: bounds(key)
  AudioNode->>NoiseGateNode: m_set_parameter(k, v)
```

## 7. Implementation Steps (bottom-up; gate after every step)
| Step | Title | Layer | Files | Gate |
|---|---|---|---|---|
| S1 | Audit report: static read of the five audit targets, recorded in KNOWN_DEFECTS.md KD-004 (no code) | docs | `KNOWN_DEFECTS.md` | `manual review` |
| S2 | Cross-node atomicity contract test (all registered nodes) written first | tests | `tests/test_dsp/test_parameter_batch_atomicity_contract.py` | `pytest tests/test_dsp/test_parameter_batch_atomicity_contract.py -q` |
| S3 | NoiseGateNode.m_validate_parameter | dsp_nodes | `src/dsp_nodes/gate/noise_gate_node/noise_gate_node.py` | `pytest tests/test_dsp/test_gate.py tests/test_dsp/test_atomic_parameter_updates.py -q` |
| S4 | EchoCancellationNode.m_validate_parameter | dsp_nodes | `src/dsp_nodes/aec/echo_cancellation_node/echo_cancellation_node.py` | `pytest tests/test_dsp/test_aec.py tests/test_dsp/test_atomic_parameter_updates.py -q` |
| S5 | Live race probes for the audit targets; fix only confirmed races via INodeCommandExecutor | audio | `src/audio/audio_engine_service/audio_engine_service.py`, `src/audio/loopback_reference_service/loopback_reference_service.py` | `pytest tests/test_api/test_live_engine_reconfigure_race_api.py tests/test_audio/test_command_executors.py -q` |
| S6 | Docs sync: KD-004 final status, CHANGELOG, MANUAL_TESTING_PLAN | docs | `KNOWN_DEFECTS.md`, `CHANGELOG.md` | `py tools/docs_extractor/__init__.py --verify` |

## 8. TDD Test Contract (all written; T-M12-003-04 moved, see D5)
| Id | File | Test | Verifies | Threshold |
|---|---|---|---|---|
| T-M12-003-01 | `tests/test_dsp/test_parameter_batch_atomicity_contract.py` | `test_gate_rejected_batch_applies_nothing` | A batch whose last key is invalid leaves every gate parameter unchanged and does not reset DSP state. |  |
| T-M12-003-02 | `tests/test_dsp/test_parameter_batch_atomicity_contract.py` | `test_aec_rejected_batch_applies_nothing` | Same for AEC (including tailMs, which resizes partitions). |  |
| T-M12-003-03 | `tests/test_api/test_live_engine_reconfigure_race_api.py` | `test_reconfigure_under_live_audio_keeps_processing_without_errors` | Repeated reconfigure while audio flows: dsp_error_count stays 0, no worker death. | 0 DSP errors |
| T-M12-003-04 | `tests/test_audio/test_loopback_rearm_race.py` | `test_loopback_arming_and_sample_rate_update_are_single_writer` | Arm/disarm and update_sample_rate during processing never raise in the worker. |  |
| T-M12-003-05 | `tests/test_dsp/test_parameter_batch_atomicity_contract.py` | `test_all_registered_nodes_follow_the_contract` | Parametrized over NodeRegistry: every implemented node rejects an invalid batch atomically. | all nodes |

## 9. Decisions & Open Questions
- **D1**: Root cause of residual 1: base `AudioNode.m_validate_parameter` accepts every key, so gate and AEC (which do not override it) get no pre-validation and a rejected batch briefly applies earlier keys before the value-only restore. Fix = implement side-effect-free `m_validate_parameter` in both nodes using their existing parameter configs; compressor, limiter, hpf and speech_gate already do this.
- **D2**: Reads (`get_node`, telemetry) staying on HTTP threads is accepted if they only read immutable or snapshot values; the audit must record each read path and its justification instead of moving all reads onto the worker.
- **D3**: Audit-first: S5 fixes are made only where a live probe reproduces a failure (same method that exposed KD-004).
- **O1**: DECIDED 2026-12-10 (user): keep the limiter `reactionMode` echo heuristic as a documented limitation. *(Was open: limiter `reactionMode` echo heuristic (a mode change carrying timing identical to the current timing is treated as an echo). Recommendation: keep as a documented limitation (very rare; only affects saved custom timing equal to the previous mode's defaults). Alternative: pass an explicit update source (UI vs hydrate/import) through `m_apply_parameter_batch`, which touches every node signature; not recommended now.)*
- **O2**: DECIDED 2026-12-10 (user): yes: T-M12-003-05 becomes a standing gate for every new node. *(Was open: should the contract test (T-M12-003-05) become a standing architecture-level gate for every new node (recommended yes).)*

## 10. Risks
- A validator that drifts from `m_set_parameter` would accept values the setter rejects; mitigated by the shared parameter configs and the parametrized contract test.
- Moving engine calls onto the worker can deadlock if a command waits on the worker (existing NODE_APPLY_TIMEOUT_S = 2.0 bounds it).
- The audit may find no reproducible race for some targets; the plan then records 'no change' with the probe as evidence.

## 11. Sync After Implementation
Regenerate deck bundles (`py tools/docs_extractor/__init__.py`), set this plan's status to `done`, flip the tests to `written`, update `DSP_SPECIFICATION.md`, `ARCHITECTURE.md`, `GUI_SPECIFICATION.md`, `POC_DEVELOPMENT_PLAN.md`, `MANUAL_TESTING_PLAN.md` and `CHANGELOG.md`.

## Deviations (implementation 2026-12-12)
- **D4 — input and output nodes**: the contract test (T-M12-003-05) failed for `MicInputNode` and `VirtualOutputNode` too; both now pre-validate. To keep them side-effect free, `GainStage` gained `m_validate_gain_db` / `m_validate_smooth_ms` and `CeilingCap` gained `m_validate_cap_db` (their setters reuse them). In every validator, unknown keys still pass through, exactly as each setter stores them, so hydration of extra keys is unchanged.
- **Shared parsers instead of mirrored code**: gate and AEC validation lives in side-effect-free `Gate_Parse_Param` / `Aec_Parse_Param` (`utils.py` next to each node); the setters call the same parser before applying, so the validator cannot drift from the setter (Risk 1). `AecParameterConfig` gained `s_BoolParamAttrs` / `s_PostFilterKeys`.
- **D5 — T-M12-003-04 file**: own file `tests/test_audio/test_loopback_rearm_race.py` (one class per test file). New helpers `tests/support/tone_loopback_stream`, `tone_loopback_factory`, `reconfigure_race_constants`, `batch_contract_constants`.
- **D6 — audit result, no engine change**: neither probe reproduced a failure, so `AudioEngineService` and `LoopbackReferenceService` are unchanged (D3). The per-target findings are in `KNOWN_DEFECTS.md` KD-004.
- `GUI_SPECIFICATION.md`, `DSP_SPECIFICATION.md` and `ARCHITECTURE.md`: no behaviour or layout change beyond the contract note in `ARCHITECTURE.md`.
