# M12 Plan v1.0: Compressor, Vocal Leveler & Lookahead True-Peak Limiter (As-Built, Tasks 12-000..12-002B)

> **Status**: As-built (documentation of existing code; no approval gate). Generated from the code at commit 6f78316 (branch docs/phase1-3-gap-closure) on 2026-12-09 and cross-checked with the legacy deck [`docs/plans/_legacy/m12_compressor_and_limiter_plan.html`](./_legacy/m12_compressor_and_limiter_plan.html) (left unedited) and git history (6b12047, 8433e63, 62800a3). Deck data: `docs/deck_data/plans/m12.json` (Plan tab `#/milestone?m=m12&tab=plan`).

## 0. Recap
Shared dynamics primitives and SafetyLimiter, soft-knee vocal compressor with whisper-boost/yell-tame leveler, lookahead true-peak limiter (fast/smooth reaction modes), KD-005 geometry fade, Schema V4 and the dsp_health UI. KD-004 residual items moved to Task 12-003 (done 2026-12-12).

Tasks covered: `12-000..12-002B`.

## 1. File Inventory (one class per directory)
| Class | Layer | File |
|---|---|---|
| `CompressorNode` | dsp_nodes | `src/dsp_nodes/compressor/compressor_node/compressor_node.py` |
| `SoftKneeGainComputer` | dsp_nodes | `src/dsp_nodes/compressor/soft_knee_gain_computer/soft_knee_gain_computer.py` |
| `CompressorLevelDetector` | dsp_nodes | `src/dsp_nodes/compressor/compressor_level_detector/compressor_level_detector.py` |
| `CompressorBallisticsSmoother` | dsp_nodes | `src/dsp_nodes/compressor/compressor_ballistics_smoother/compressor_ballistics_smoother.py` |
| `CompressorMacroMapper` | dsp_nodes | `src/dsp_nodes/compressor/compressor_macro_mapper/compressor_macro_mapper.py` |
| `PeakLimiterNode` | dsp_nodes | `src/dsp_nodes/limiter/peak_limiter_node/peak_limiter_node.py` |
| `SafetyLimiter` | dsp_output_controls | `src/dsp_output_controls/safety_limiter/safety_limiter.py` |
| `GeometryFadeSequencer` | dsp_output_controls | `src/dsp_output_controls/geometry_fade_sequencer/geometry_fade_sequencer.py` |
| `LimiterGeometryCoordinator` | dsp_output_controls | `src/dsp_output_controls/limiter_geometry_coordinator/limiter_geometry_coordinator.py` |
| `CeilingCap` | dsp_output_controls | `src/dsp_output_controls/ceiling_cap/ceiling_cap.py` |
| `TruePeakOversampler` | dsp_math | `src/dsp_math/true_peak_oversampler/true_peak_oversampler.py` |
| `SlidingWindowMin` | dsp_math | `src/dsp_math/sliding_window_min/sliding_window_min.py` |
| `CascadedBoxSmoother` | dsp_math | `src/dsp_math/cascaded_box_smoother/cascaded_box_smoother.py` |

## 2. Class Diagram
```mermaid
classDiagram
  class CompressorNode
  class SoftKneeGainComputer
  class CompressorLevelDetector
  class CompressorBallisticsSmoother
  class CompressorMacroMapper
  class CompressorParameterConfig
  class VirtualOutputNode
  class PeakLimiterNode
  class SafetyLimiter
  class GeometryFadeSequencer
  class LimiterGeometryCoordinator
  class CeilingCap
  class TruePeakOversampler
  class SlidingWindowMin
  class CascadedBoxSmoother
  CompressorNode *-- SoftKneeGainComputer
  CompressorNode *-- CompressorLevelDetector
  CompressorNode *-- CompressorBallisticsSmoother
  CompressorNode *-- CompressorParameterConfig
  CompressorParameterConfig ..> CompressorMacroMapper
  PeakLimiterNode *-- SafetyLimiter
  SafetyLimiter *-- TruePeakOversampler
  SafetyLimiter *-- LimiterGeometryCoordinator
  LimiterGeometryCoordinator *-- SlidingWindowMin
  LimiterGeometryCoordinator *-- CascadedBoxSmoother
  LimiterGeometryCoordinator *-- GeometryFadeSequencer
  VirtualOutputNode *-- CeilingCap
```

## 3. Public Surface (first methods per class)

### `CompressorNode` (dsp_nodes)
Log-domain feed-forward vocal compressor with SC-HPF, charge-form PDR, and upward lift.

- `m_get_ballistics() -> CompressorBallisticsSmoother` — Return backing CompressorBallisticsSmoother instance.
- `m_get_detector() -> CompressorLevelDetector` — Return backing CompressorLevelDetector instance.
- `m_get_delay() -> CircularDelayLine` — Return backing CircularDelayLine instance.
- `m_get_latency_samples() -> int` — Return integer lookahead delay latency in samples (0 at default 0.0 ms).
- `m_get_transfer_curve() -> list[list[float]]` — Return static [input_dbfs, output_dbfs] transfer curve for active mode.
- `m_set_config_mode(mode: NodeConfigMode) -> bool` — Switch between BASIC (decoupled macros + upward lift) and ADVANCED (pure downward).
- `m_set_sample_rate(sample_rate: int) -> ServiceResult[bool]` — Update sample rate across sidechain, detector, ballistics, makeup smoother, and LUFS.
- `m_validate_parameter(param_name: str, value: object) -> ServiceResult[bool]` — Side-effect-free validation mirroring m_set_parameter.

### `SoftKneeGainComputer` (dsp_nodes)
Stateless vectorized C1 soft-knee downward gain computer & 3-zone upward booster.

- `s_ComputeDownwardGrInto(x_db: np.ndarray, out_gr: np.ndarray, n: int, thresh_db: float, ratio: float, knee_db: float) -> int` — Compute non-negative downward gain reduction demand x_L[n] >= 0 into out_gr[:n].
- `s_ComputeUpwardBoostInto(rms_db: np.ndarray, out_up: np.ndarray, n: int, max_boost_db: float, ratio_up: float, thresh_up_db: float, floor_db: float=CompressorConstants.UPWARD_FLOOR_DB, cutoff_db: float=CompressorConstants.UPWARD_CUTOFF_DB) -> int` — Compute 3-zone noise-safe raised-cosine upward boost (>= 0 dB) into out_up[:n].
- `s_ComputeNominalGrDb(thresh_db: float, ratio: float, knee_db: float, ref_db: float=CompressorConstants.NOMINAL_SPEECH_REF_DBFS) -> float` — Compute exact scalar downward gain reduction (dB >= 0) at reference level.
- `s_SampleTransferCurve(profile: EffectiveCompressorProfile, num_points: int=CompressorConstants.CURVE_POINTS) -> list[list[float]]` — Sample static input->output transfer curve in dBFS for UI visualization.

### `CompressorLevelDetector` (dsp_nodes)
C-speed lfilter RMS/Peak downward detector paired with 28 ms slow-RMS upward detector.

- `m_configure(sample_rate: int, mode: CompressorDetectMode, rms_window_ms: float) -> bool` — Update downward RMS/Peak and upward 28 ms RMS one-pole filter coefficients.
- `m_detect_downward_db_into(sc: np.ndarray, out_db: np.ndarray, count: int) -> int` — Compute per-sample downward level (dBFS) into out_db[:count] via RMS or Peak.
- `m_detect_upward_rms_db_into(sc: np.ndarray, out_db: np.ndarray, count: int) -> int` — Compute independent 28 ms slow-RMS level (dBFS) into out_db[:count].
- `m_reset() -> bool` — Zero out downward and upward IIR RMS energy states.

### `CompressorBallisticsSmoother` (dsp_nodes)
Dual-stage charge-form PDR downward smoother paired with 80/10 ms upward safety smoother.

- `m_configure(sample_rate: int, attack_ms: float, release_ms: float, auto_release: bool) -> bool` — Compute one-pole attack, fast/slow PDR, charge, and upward safety coefficients.
- `m_smooth_into(gr_target: np.ndarray, up_target: np.ndarray, out_gr: np.ndarray, out_up: np.ndarray, n: int) -> bool` — Smooth downward GR (>= 0) and upward boost (>= 0) into out_gr[:n] and out_up[:n].
- `m_reset() -> bool` — Zero out fast/slow release, attack, and upward boost envelope states.

### `CompressorMacroMapper` (dsp_nodes)
Maps decoupled Basic macros (whisperBoost, yellTame, targetVol) or Advanced params.

- `s_ResolveBasic(whisper_boost_db: float, yell_tame_pct: float, target_vol_db: float, knee_db: float=CompressorConstants.DEFAULT_KNEE_DB, release_ms: float=CompressorConstants.DEFAULT_RELEASE_MS) -> EffectiveCompressorProfile` — Resolve decoupled Basic-mode macros into a monotonic EffectiveCompressorProfile.
- `s_ResolveAdvanced(thresh_db: float, ratio: float, knee_db: float, attack_ms: float, release_ms: float, makeup_db: float) -> EffectiveCompressorProfile` — Resolve pure Advanced-mode downward compression profile (upward_max_db = 0.0).

### `PeakLimiterNode` (dsp_nodes)
Lookahead brickwall True-Peak limiter node delegating DSP to SafetyLimiter.

- `m_get_safety_limiter() -> SafetyLimiter` — Return backing SafetyLimiter engine instance.
- `m_get_latency_samples() -> int` — Return exact integer audio delay alignment in samples.
- `m_set_sample_rate(sample_rate: int) -> ServiceResult[bool]` — Reconfigure SafetyLimiter for updated sample rate.
- `m_apply_parameter_batch(params: dict[str, object], enabled: bool | None=None, mode: NodeConfigMode | None=None) -> ServiceResult[bool]` — Apply a parameter batch treating reactionMode as a macro preset.
- `m_validate_parameter(param_name: str, value: object) -> ServiceResult[bool]` — Side-effect-free validation mirroring m_set_parameter.
- `m_set_parameter(param_name: str, value: object) -> ServiceResult[bool]` — Validate and forward limiter parameter to SafetyLimiter.
- `m_clear_parameters() -> bool` — Restore calibrated default parameters and reset SafetyLimiter before hydration.
- `m_reset() -> bool` — Reset SafetyLimiter delay, detector, smoother, and telemetry states.

### `SafetyLimiter` (dsp_output_controls)
Signalsmith 4-stage lookahead brickwall limiter with optional 4x True-Peak guard.

- `s_ParseCeilingDb(value: object) -> ServiceResult[float]` — Validate ceiling_db within [-12.0, 0.0].
- `s_ParseReleaseMs(value: object) -> ServiceResult[float]` — Validate release_ms within [10.0, 500.0].
- `s_ParseLookaheadMs(value: object) -> ServiceResult[float]` — Validate lookahead_ms within [0.5, 5.0].
- `s_ParseHoldMs(value: object) -> ServiceResult[float]` — Validate hold_ms within [0.0, 5.0].
- `m_set_ceiling_db(value: object) -> ServiceResult[float]` — Validate and set ceiling target in dB within [-12.0, 0.0].
- `m_set_release_ms(value: object) -> ServiceResult[float]` — Validate and set primary release time constant in ms.
- `m_set_lookahead_ms(value: object) -> ServiceResult[float]` — Validate and set lookahead span in ms.
- `m_set_hold_ms(value: object) -> ServiceResult[float]` — Validate and set hold duration in ms.

### `GeometryFadeSequencer` (dsp_output_controls)
Pre-allocated linear ramp state machine for live geometry transitions.

- `m_configure(sample_rate: int, fade_ms: float) -> bool` — Rebuild ramp tables for rate or duration and cancel running transition.
- `m_request_transition() -> GeometryFadePhase` — Arm a descending ramp from current gain.
- `m_begin_refill(samples: int) -> GeometryFadePhase` — Hold restore ramp while emptied delay line refills with silence.
- `m_begin_restore() -> GeometryFadePhase` — Arm the ascending ramp once owner rebuilt state at the null.
- `m_finish() -> GeometryFadePhase` — Return to idle unity gain once ascending ramp is consumed.
- `m_apply_ramp_into(buf: np.ndarray, count: int) -> bool` — Scale buf[:count] by next ramp segment and advance cursor.
- `m_get_phase() -> GeometryFadePhase` — Return the current transition phase.
- `m_get_samples_remaining() -> int` — Return how many samples of current phase remain.

### `LimiterGeometryCoordinator` (dsp_output_controls)
Owns window sizing, delay alignment, and fade-out/refill/fade-in transitions.

- `m_compute_span() -> int` — Return box-smoother span for staged lookahead.
- `m_compute_min_len() -> int` — Return sliding-minimum length for staged lookahead, hold, and truePeak.
- `m_reconfigure_windows() -> bool` — Rebuild sliding-minimum and box-smoother windows for staged geometry.
- `m_configure(sample_rate: int) -> bool` — Reconfigure rate-dependent fade, windows, and delay line.
- `m_request_change(has_processed: bool, in_tp: TruePeakOversampler, out_tp: TruePeakOversampler) -> bool` — Rebuild immediately when cold; live, arm fade-out transition.
- `m_advance_phase(in_tp: TruePeakOversampler, out_tp: TruePeakOversampler) -> bool` — Advance fade-out -> refill -> fade-in -> idle phase machine.
- `m_get_latency_samples() -> int` — Return exact integer audio delay alignment in samples.
- `m_reset() -> bool` — Reset fade, windows, and delay line.

### `CeilingCap` (dsp_output_controls)
Clamps audio to a smoothed ceiling bounded by the safety limit.

- `m_configure(sample_rate: int) -> bool` — Reconfigure smoother coefficients and snap to current ceiling.
- `m_restore_defaults() -> bool` — Return to default ceiling/smoothing, clear counters, snap to safety limit.
- `m_set_cap_db(value: object) -> ServiceResult[float]` — Validate and apply ceiling in dBFS; return parsed value.
- `m_set_smooth_ms(ms: float) -> bool` — Apply validated smoothing time constant.
- `m_get_cap_db() -> float` — Return configured ceiling in dBFS.
- `m_get_last_clip_hits() -> int` — Samples over safety limit in the last block.
- `m_get_last_cap_hits() -> int` — Samples over smoothed cap in the last block.
- `m_get_total_clipped() -> int` — Cumulative samples over safety limit since last reset.

### `TruePeakOversampler` (dsp_math)
Unmodified BS.1770-4 Table 3 48-tap 4-phase FIR + aligned |x[n - 6]| guard.

- `m_detect_peaks_into(src: np.ndarray, out_peaks: np.ndarray, count: int) -> float` — Compute per-sample max(|x[n-6]|, |p0..p3[n]|) into out_peaks[:count].
- `m_get_group_delay_samples() -> int` — Return integer-sample alignment group delay (6 samples).
- `m_reset() -> bool` — Clear polyphase filter states and 6-sample integer history.

### `SlidingWindowMin` (dsp_math)
Exact causal sliding minimum over W samples via C block path and O(1) deque.

- `m_configure(window_len: int) -> bool` — Configure window length W >= 1, pre-allocate storage, and reset state.
- `m_push_and_min(value: float) -> float` — Push one scalar sample and return causal minimum over last W samples.
- `m_process_block_into(src: np.ndarray, dst: np.ndarray, count: int) -> int` — Compute exact causal sliding minimum of src[:count] into dst[:count].
- `m_get_window_len() -> int` — Return configured causal window length W.
- `m_reset() -> bool` — Clear carried history and monotonic deque back to +inf sentinel state.

### `CascadedBoxSmoother` (dsp_math)
Cascaded K-stage uniform box FIR smoother (C2 quadratic B-spline at K=3).

- `m_configure(span_samples: int, stages: int=DEFAULT_STAGES, initial_value: float=DspConstants.ZERO) -> bool` — Partition span S across K box stages (L_i = s_i + 1) and reset history.
- `m_process_block_into(src: np.ndarray, dst: np.ndarray, count: int) -> int` — Smooth src[:count] into dst[:count] via drift-free int64 prefix sums.
- `m_get_span_samples() -> int` — Return smoothing span S = L_sm - 1 in samples.
- `m_get_kernel_length() -> int` — Return total cascaded FIR kernel length L_sm = S + 1 in samples.
- `m_reset(initial_value: float=DspConstants.ZERO) -> bool` — Fill every stage delay history with clamped finite quantized initial_value.

## 4. Sequence
```mermaid
sequenceDiagram
  participant PeakLimiterNode
  participant SafetyLimiter
  participant TruePeakOversampler
  participant SlidingWindowMin
  participant CascadedBoxSmoother
  PeakLimiterNode->>SafetyLimiter: process(block)
  SafetyLimiter->>TruePeakOversampler: true peak
  SafetyLimiter->>SlidingWindowMin: min gain over lookahead (window held by LimiterGeometryCoordinator)
  SafetyLimiter->>CascadedBoxSmoother: smooth gain (smoother held by LimiterGeometryCoordinator)
```

## 5. Implementation Steps (bottom-up, as built)
| Step | Title | Layer | Gate |
|---|---|---|---|
| S1 | Dynamics primitives (true-peak, sliding min, box smoother) | dsp_math | `pytest tests/test_dsp_output_controls -q` |
| S2 | SafetyLimiter, ceiling cap, geometry fade (KD-005) | dsp_output_controls | `pytest tests/test_dsp_output_controls -q` |
| S3 | Compressor node and parts | dsp_nodes | `pytest tests/test_dsp/test_compressor.py -q` |
| S4 | Peak limiter node | dsp_nodes | `pytest tests/test_dsp/test_limiter.py -q` |
| S5 | API contract tests (comp + limiter) | api | `pytest tests/test_api/test_m12_comp_and_limiter_api.py -q` |

## 6. Tests (existing)
| Id | File | Verifies |
|---|---|---|
| T-M12-01 | `tests/test_dsp/test_compressor.py` | Compressor |
| T-M12-02 | `tests/test_dsp/test_limiter.py` | Limiter |
| T-M12-03 | `tests/test_dsp_output_controls/test_safety_limiter.py` | SafetyLimiter |
| T-M12-04 | `tests/test_dsp_output_controls/test_geometry_fade.py` | Geometry fade |
| T-M12-05 | `tests/test_dsp_output_controls/test_safety_limiter_live_geometry.py` | Live geometry change (KD-005) |
| T-M12-06 | `tests/test_api/test_m12_comp_and_limiter_api.py` | Comp/limiter API |
| T-M12-07 | `tests/test_api/test_m12_limiter_contract_api.py` | Limiter contract API |
| T-M12-08 | `tests/test_dsp/test_limiter_fail_safe.py` | Limiter fail-safe |

## 7. Decisions & Deviations from the Legacy Deck
- **D1**: KD-005 resolved (Part 3b, 6b12047); KD-004 resolved with residuals resolved by Task 12-003 (done 2026-12-12).
- **D2**: Giannoulis 2012 DOI in older docs was wrong; cite AES e-lib 16354 (research audit 2026-12-09).
- **D3**: Open: manual A/B captures on review.html and KD-005 live re-test (hardware checklist).

## 8. Research & References
- [BS1770] ITU-R BS.1770: <https://www.itu.int/rec/R-REC-BS.1770>
- [R128] EBU R 128: <https://tech.ebu.ch/docs/r/r128.pdf>
- [T3342] EBU Tech 3342: <https://tech.ebu.ch/docs/tech/tech3342.pdf>
