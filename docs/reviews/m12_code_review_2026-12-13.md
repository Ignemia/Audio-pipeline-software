# Milestone 12 code review and fix plan (2026-12-13)

Two review passes over the Milestone 12 work. Both were single-reviewer passes, not the cloud multi-agent review.

## Pass 1 (fixed in `664dc64`)

Eight findings: swallowed safety-limiter failure, saved settings silently dropped by one bad value, inline-command race
with the engine lifecycle, fault breaker never cleared by AEC / mic input / virtual output reset, wrong health tooltip
wording, audition clone faults missing from DSP health, audio-thread allocations, race test cleanup.

## Pass 2 (review of `664dc64`)

| # | Sev | Where | Finding | Origin |
|---|---|---|---|---|
| F1 | important | `virtual_output_node.py`, `mic_input_node.py` | A gain/cap stage failure now falls back to the raw input: no sanitise, no `outputCap`, no ±1.0 guard | regression from pass 1 |
| F2 | important | `settings_runtime_hydrator.py` | A dropped bad value stays in the stored document, so every later full `PUT /api/settings` is refused (400) | regression |
| F3 | important | `settings_runtime_hydrator.py` | The retry re-runs the same batch when a key passes validation but fails on apply (speech gate `backend`, stubs) | regression |
| F4 | important | `worker_command_executor.py` | A self-detaching worker can drain the next worker's queue after waiting for the inline lock | regression |
| F5 | important | `audio_engine_service.py` | If the worker outlives the 2 s stop join, inline commands, reallocation and a second worker can overlap its block | pre-existing |
| F6 | important | `audio_engine_service.py` | `m_stop_async_workers` mutates node state outside the inline lock | pre-existing |
| F7 | nit | `pipeline_fault_summary.py` | A tripped node removed from the chain keeps health degraded for good | pre-existing |
| F8 | nit | `audio_pipeline_service.py` | Audition clone faults stay listed after the selection changes while no blocks flow | regression |
| F9 | nit | `audio_engine_service.py` | `dsp_errors.count` drops when audition ends (clone failures counted only while auditioned) | regression |
| F10 | nit | `pipeline_fault_summary.py`, webapp | A disabled tripped node shows as "Recovered" | regression |
| F11 | nit | `peak_limiter_node.py` | Fault fallback returns newly allocated silence when the block exceeds the scratch buffer | regression |
| F12 | nit | `settings_runtime_hydrator.py` | One node's exception aborts hydration of the rest and loses the collected warnings | regression |

## Fix plan

No public API, parameter or settings-schema change except one additive field (`faulted_nodes[].active`).

1. **F1**: `VirtualOutputNode.m_fault_fallback` sanitises into the preallocated scratch, applies `min(1, gain)` (never
   louder than configured) and clips to `min(outputCap, ±1.0)`. `MicInputNode` does the same with its trim and ±1.0.
2. **F11**: the limiter fallback grows its scratch with `ScratchBuffer.s_Ensure` and always clamps.
3. **F3, F12**: on a rejected batch the hydrator applies key by key with `m_set_parameter` and records each failure; an
   exception in one node is recorded and the loop continues.
4. **F2**: the hydrator exposes `m_find_invalid_params(document)` (validation only, side-effect free);
   `PipelineStateStoreService.m_drop_node_params` removes those keys and persists. Startup and import call both.
   Keys that fail only on apply (for example a missing model) are kept, so the preference survives.
5. **F4**: `m_detach_worker` drains only if no new worker attached while it waited for the inline lock.
6. **F5**: if the worker is still alive after the join, `m_stop` keeps it attached, sets `ERROR` and returns an error.
   `m_start` and `m_reconfigure` refuse until it has exited. The `m_start` failure path joins before detaching.
7. **F6**: `m_stop_async_workers` runs through `m_run_exclusive`.
8. **F7, F10**: `PipelineFaultSummary` receives the ids of the nodes in the active chain. Disabled or unchained nodes
   are never bypassed/failing and their `faulted_nodes` entry carries `active: false`; the webapp shows no
   "Recovered" badge for them.
9. **F8, F9**: changing the audition selection clears the clone list. Clone failures appear in the node lists but not
   in `dsp_errors.count`, which stays monotonic.
10. Regression test per finding, full gate, docs (`KNOWN_DEFECTS.md` `KD-019`, specs, changelog, deck).

## Status

Implemented 2026-12-14, all twelve findings, each with a regression test.

Deviations from the plan:

- F2: the keys are removed by `SettingsRuntimeHydrator.m_strip_invalid_params` and stored through the existing
  `m_replace_document`; the state store got no new method.
- F5: the two tests in `test_engine_stale_worker_handoff.py` asserted that the engine could restart beside a
  stalled worker. They were rewritten to assert the refusal. Trade-off: a worker that never returns from a block
  needs an app restart.
