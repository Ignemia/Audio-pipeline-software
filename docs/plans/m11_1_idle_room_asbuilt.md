# M11 Plan v1.0: Idle-Room Gate Hardening, KD-001 & KD-002 (As-Built, Tasks 11-002A..D)

> **Status**: As-built (documentation of existing code; no approval gate). Generated from the code at commit 6f78316 (branch docs/phase1-3-gap-closure) on 2026-12-09 and cross-checked with the legacy deck [`docs/plans/_legacy/m11_1_idle_room_fix_plan.html`](./_legacy/m11_1_idle_room_fix_plan.html) (left unedited) and git history (see git log (M11.1)). Deck data: `docs/deck_data/plans/m11_t11002.json` (Plan tab `#/milestone?m=m11&tab=plan`).

## 0. Recap
Idle-room calibration (1.5 s), adaptive floor with autoFloorMargin, hysteresis hardening and recording behaviour fixes for open-speaker use. KD-001/KD-002 are resolved since 2026-12-12 (with M11.2); only the live 0 / +10 dB speaker check is left ([`BACKLOG.md`](../../BACKLOG.md)).

Tasks covered: `11-002`.

## 1. File Inventory (one class per directory)
| Class | Layer | File |
|---|---|---|
| `NoiseGateNode` | dsp_nodes | `src/dsp_nodes/gate/noise_gate_node/noise_gate_node.py` |
| `AmbientNoiseFloorTracker` | dsp_nodes | `src/dsp_nodes/gate/ambient_noise_floor_tracker/ambient_noise_floor_tracker.py` |
| `GateParameterConfig` | dsp_nodes | `src/dsp_nodes/gate/gate_parameter_config/gate_parameter_config.py` |
| `GatePresetCatalog` | dsp_nodes | `src/dsp_nodes/gate/gate_preset_catalog/gate_preset_catalog.py` |
| `NoiseGateStateMachine` | dsp_nodes | `src/dsp_nodes/gate/noise_gate_state_machine/noise_gate_state_machine.py` |

## 2. Class Diagram
```mermaid
classDiagram
  class NoiseGateNode
  class AmbientNoiseFloorTracker
  class GateParameterConfig
  class GatePresetCatalog
  class NoiseGateStateMachine
  NoiseGateNode *-- AmbientNoiseFloorTracker
  NoiseGateNode *-- NoiseGateStateMachine
  NoiseGateNode ..> GateParameterConfig
  GatePresetCatalog ..> GateParameterConfig
```

## 3. Public Surface (first methods per class)

### `NoiseGateNode` (dsp_nodes)
Real-time vocal Noise Gate with voice-band sidechain, floor guard, and 5-state FSM.

- `m_get_latency_samples() -> int` — Return the look-ahead delay D added to the audio path in samples.
- `m_get_sidechain_filter() -> GateSidechainFilter` — Return backing GateSidechainFilter instance.
- `m_get_floor_tracker() -> AmbientNoiseFloorTracker` — Return backing AmbientNoiseFloorTracker instance.
- `m_get_detector() -> GateLevelDetector` — Return backing GateLevelDetector instance.
- `m_get_state_machine() -> NoiseGateStateMachine` — Return backing NoiseGateStateMachine instance.
- `m_get_effective_close_thresh_db() -> float` — Return active close threshold clamped so close_thresh <= open_thresh.
- `m_get_effective_thresholds_db() -> tuple[float, float]` — Return active open/close thresholds with optional stationarity floor guard.
- `m_get_gate_state() -> GateState` — Return current 5-state machine phase.

### `AmbientNoiseFloorTracker` (dsp_nodes)
Stationarity-gated Minimum Statistics floor estimator & 1.5 s room calibrator.

- `m_configure(sample_rate: int) -> bool` — Update sub-window lengths and startup guard cleanly for sample_rate.
- `m_reset() -> bool` — Reset minimum-statistics ring, ambient floor estimate, and pending calibration.
- `m_start_calibration(duration_ms: float=GateConstants.CAL_DEFAULT_MS) -> bool` — Begin non-blocking room-floor P95 calibration over duration_ms on audio thread.
- `m_is_calibrating() -> bool` — Return True while audio-thread room calibration window is collecting samples.
- `m_consume_calibrated_thresholds() -> tuple[float, float] | None` — Return and clear calibrated (open_db, close_db) pair once calibration finishes.
- `m_get_floor_dbfs() -> float` — Return currently tracked stationary ambient noise floor in dBFS.
- `m_update_block(env_db: np.ndarray, count: int) -> float` — Track stationary ambient noise floor and advance optional calibration.
- `m_compute_effective_thresholds(user_open_db: float, user_close_db: float, auto_margin: bool) -> tuple[float, float]` — Compute hysteresis thresholds guarded against stationary noise latch-up.

### `GateParameterConfig` (dsp_nodes)
Mutable Noise Gate parameter configuration state.

- `m_restore_defaults(target_params: dict[str, object]) -> bool` — Reset all fields to factory defaults and write them to target_params.
- `m_active_detect_mode(config_mode: NodeConfigMode) -> GateDetectMode` — Return RMS in BASIC mode or configured detect_mode in ADVANCED mode.
- `m_get_effective_close_thresh_db() -> float` — Return close threshold clamped so close_thresh <= thresh_db.
- `m_apply_float_param(param_name: str, numeric: float, config_mode: NodeConfigMode, batch_preserves_close: bool, target_params: dict[str, object]) -> bool` — Store validated float parameter and return True when engines need reconfigure.
- `m_get_lookahead_samples(sample_rate: int) -> int` — Return the lookahead D in samples (0 disables the delay line).
- `m_get_effective_hold_ms() -> float` — Return hold + lookahead so the delayed tail is not released early (plan 13-001c).

### `GatePresetCatalog` (dsp_nodes)
Five literature-backed Noise Gate presets matching docs/dsp_research/noise_gate.md.

- (constants / data only)

### `NoiseGateStateMachine` (dsp_nodes)
Sample-accurate 5-state hysteresis Noise Gate envelope generator.

- `m_configure_ballistics(sample_rate: int, attack_ms: float, hold_ms: float, release_ms: float, floor_db: float) -> bool` — Update attack/release coefficients, hold sample count, and attenuation floor.
- `m_compute_gain_envelope(env_db: np.ndarray, open_db: float, close_db: float, out_gain: np.ndarray, count: int) -> GateState` — Generate per-sample linear gain envelope into out_gain[:count] and return end state.
- `m_get_state() -> GateState` — Return current gate state.
- `m_get_current_gain() -> float` — Return current linear gain scalar.
- `m_get_floor_linear() -> float` — Return configured linear attenuation floor.
- `m_get_hold_remaining_samples() -> int` — Return remaining hold countdown in samples.
- `m_is_open() -> bool` — Return True when gate is in ATTACK, OPEN, or HOLD.
- `m_reset() -> bool` — Reset state machine cleanly to CLOSED at configured floor.

## 4. Sequence
```mermaid
sequenceDiagram
  participant NoiseGateNode
  participant AmbientNoiseFloorTracker
  NoiseGateNode->>AmbientNoiseFloorTracker: start calibration (1.5 s)
  AmbientNoiseFloorTracker->>NoiseGateNode: floor_db
```

## 5. Implementation Steps (bottom-up, as built)
| Step | Title | Layer | Gate |
|---|---|---|---|
| S1 | Floor tracker and calibration | dsp_nodes | `pytest tests/test_dsp/test_gate_m111_upgrades.py -q` |
| S2 | Gate upgrades and rewire/calibrate API | api | `pytest tests/test_api/test_m11_gate_rewire_and_calibrate_api.py -q` |

## 6. Tests (existing)
| Id | File | Verifies |
|---|---|---|
| T-M111-01 | `tests/test_dsp/test_gate_m111_upgrades.py` | M11.1 gate upgrades |
| T-M111-02 | `tests/test_api/test_m11_gate_rewire_and_calibrate_api.py` | Rewire and calibrate API |

## 7. Decisions & Deviations from the Legacy Deck
- **D1**: Calibration window 1.5 s; adaptive floor via autoFloorMargin (research: noise_gate.md, Martin 2001 / MCRA).
- **D2**: KD-001 and KD-002 are resolved (2026-12-12); only the live 0 / +10 dB speaker check is left (`BACKLOG.md`).

## 8. Research & References
- [MS-1] Martin 2001 minimum statistics: <https://doi.org/10.1109/89.928915>
