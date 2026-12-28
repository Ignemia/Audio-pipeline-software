# M11 Plan v1.0: 5-State Noise Gate (As-Built)

> **Status**: As-built (documentation of existing code; no approval gate). Generated from the code at commit 6f78316 (branch docs/phase1-3-gap-closure) on 2026-12-09 and cross-checked with the legacy deck [`docs/plans/_legacy/m11_noise_gate_plan.html`](./_legacy/m11_noise_gate_plan.html) (left unedited) and git history (see git log (m11)). Deck data: `docs/deck_data/plans/m11.json` (Plan tab `#/milestone?m=m11&tab=plan`).

## 0. Recap
Five-state hysteresis/hold noise gate with level detector, sidechain filter, ambient floor tracking and Basic/Advanced presets; since 13-001c an optional 0-50 ms lookahead (node default 0, chain default 20 ms). Research: docs/dsp_research/noise_gate.md.

Tasks covered: `11-001`.

## 1. File Inventory (one class per directory)
| Class | Layer | File |
|---|---|---|
| `NoiseGateNode` | dsp_nodes | `src/dsp_nodes/gate/noise_gate_node/noise_gate_node.py` |
| `NoiseGateStateMachine` | dsp_nodes | `src/dsp_nodes/gate/noise_gate_state_machine/noise_gate_state_machine.py` |
| `GateLevelDetector` | dsp_nodes | `src/dsp_nodes/gate/gate_level_detector/gate_level_detector.py` |
| `GateSidechainFilter` | dsp_nodes | `src/dsp_nodes/gate/gate_sidechain_filter/gate_sidechain_filter.py` |
| `AmbientNoiseFloorTracker` | dsp_nodes | `src/dsp_nodes/gate/ambient_noise_floor_tracker/ambient_noise_floor_tracker.py` |
| `GatePresetCatalog` | dsp_nodes | `src/dsp_nodes/gate/gate_preset_catalog/gate_preset_catalog.py` |
| `GateParameterConfig` | dsp_nodes | `src/dsp_nodes/gate/gate_parameter_config/gate_parameter_config.py` |

## 2. Class Diagram
```mermaid
classDiagram
  class NoiseGateNode
  class NoiseGateStateMachine
  class GateLevelDetector
  class GateSidechainFilter
  class AmbientNoiseFloorTracker
  class GatePresetCatalog
  class GateParameterConfig
  NoiseGateNode *-- NoiseGateStateMachine
  NoiseGateNode *-- GateLevelDetector
  NoiseGateNode *-- GateSidechainFilter
  NoiseGateNode *-- AmbientNoiseFloorTracker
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

### `GateLevelDetector` (dsp_nodes)
Zero-allocation Peak and one-pole exponential RMS sidechain level detector.

- `m_configure(sample_rate: int, mode: GateDetectMode, rms_window_ms: float=GateConstants.RMS_WINDOW_MS) -> bool` — Configure sample rate, detector mode, and one-pole RMS averaging coefficients.
- `m_get_mode() -> GateDetectMode` — Return currently configured level detection mode.
- `m_get_last_mean_dbfs() -> float` — Return mean sidechain envelope level in dBFS from the latest processed block.
- `m_reset() -> bool` — Clear RMS power integrator state.
- `m_detect_dbfs_into(samples: np.ndarray, out_db: np.ndarray, count: int) -> float` — Compute per-sample level in dBFS into out_db[:count] and return block peak dBFS.

### `GateSidechainFilter` (dsp_nodes)
Configurable 4th-order HPF + 2nd-order LPF Butterworth bandpass on detection path only. Subclass of `SwitchableSosFilter` (dsp_math, `src/dsp_math/switchable_sos_filter/`).

- `m_configure(sample_rate: int, enabled: bool, hpf_hz: float, lpf_hz: float) -> bool` — Design float64 Butterworth SOS cascade for vocal sidechain detection.

Inherited from `SwitchableSosFilter`:

- `m_switch(active: bool, sos: np.ndarray | None=None) -> bool` — Take over new coefficients (None keeps the present ones), then switch on or off.
- `m_reset() -> bool` — Zero out internal DF2T biquad delay registers cleanly.
- `m_process_into(src: np.ndarray, dst: np.ndarray, count: int) -> int` — Filter src[:count] into dst[:count] for detection (or pass raw when disabled).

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

### `GatePresetCatalog` (dsp_nodes)
Five literature-backed Noise Gate presets matching docs/dsp_research/noise_gate.md.

- (constants / data only)

### `GateParameterConfig` (dsp_nodes)
Mutable Noise Gate parameter configuration state.

- `m_restore_defaults(target_params: dict[str, object]) -> bool` — Reset all fields to factory defaults and write them to target_params.
- `m_active_detect_mode(config_mode: NodeConfigMode) -> GateDetectMode` — Return RMS in BASIC mode or configured detect_mode in ADVANCED mode.
- `m_get_effective_close_thresh_db() -> float` — Return close threshold clamped so close_thresh <= thresh_db.
- `m_apply_float_param(param_name: str, numeric: float, config_mode: NodeConfigMode, batch_preserves_close: bool, target_params: dict[str, object]) -> bool` — Store validated float parameter and return True when engines need reconfigure.
- `m_get_lookahead_samples(sample_rate: int) -> int` — Return the lookahead D in samples (0 disables the delay line).
- `m_get_effective_hold_ms() -> float` — Return hold + lookahead so the delayed tail is not released early (plan 13-001c).

## 4. Sequence
```mermaid
sequenceDiagram
  participant NoiseGateNode
  participant GateSidechainFilter
  participant GateLevelDetector
  participant NoiseGateStateMachine
  NoiseGateNode->>GateSidechainFilter: filter detector input
  NoiseGateNode->>GateLevelDetector: level_db
  NoiseGateNode->>NoiseGateStateMachine: step(level)
```

## 5. Implementation Steps (bottom-up, as built)
| Step | Title | Layer | Gate |
|---|---|---|---|
| S1 | Level detector and sidechain filter | dsp_nodes | `pytest tests/test_dsp/test_gate_level_detector.py -q` |
| S2 | 5-state machine and noise gate node | dsp_nodes | `pytest tests/test_dsp/test_gate.py tests/test_dsp/test_gate_contracts.py -q` |
| S3 | Presets/config and API | dsp_nodes | `pytest tests/test_api/test_m11_gate_api.py -q` |

## 6. Tests (existing)
| Id | File | Verifies |
|---|---|---|
| T-M11-01 | `tests/test_dsp/test_gate.py` | Gate behaviour |
| T-M11-02 | `tests/test_dsp/test_gate_level_detector.py` | Level detector |
| T-M11-03 | `tests/test_dsp/test_gate_contracts.py` | Gate contracts |
| T-M11-04 | `tests/test_api/test_m11_gate_api.py` | Gate API |
| T-M11-05 | `tests/test_dsp/test_noise_gate_lookahead.py` | Lookahead (13-001c) |

## 7. Decisions & Deviations from the Legacy Deck
- **D1**: Gate precedes AEC in the default chain (user decision 20261208-003; KD-001/002 rationale noted, not re-litigated).
- **D2**: Lookahead 0-50 ms: node default 0 (golden vectors unchanged), chain default 20 ms.
- **D3**: Open: manual TC14 (noise gate) pending the user.

## 8. Research & References
- [FF-1] FabFilter Pro-G Help: <https://www.fabfilter.com/help/pro-g/>
- [MS-1] Martin 2001 minimum statistics: <https://doi.org/10.1109/89.928915>
