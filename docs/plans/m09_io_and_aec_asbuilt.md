# M09 Plan v1.0: Mic Input, Virtual Output, Loopback & Speaker AEC + Dereverb (As-Built, incl. Task 9-000 test env)

> **Status**: As-built (documentation of existing code; no approval gate). Generated from the code at commit 6f78316 (branch docs/phase1-3-gap-closure) on 2026-12-09 and cross-checked with the legacy deck [`docs/plans/_legacy/m09_io_and_aec_plan.html`](./_legacy/m09_io_and_aec_plan.html) (left unedited) and git history (f0c154b, c4ca952, bc3fea7). Deck data: `docs/deck_data/plans/m09.json` (Plan tab `#/milestone?m=m09&tab=plan`).

## 0. Recap
I/O conditioning nodes (DC blocker, smoothed trim/gain, outputCap), pure-ctypes WASAPI loopback reference, dual-filter PBFDAF AEC with GCC-PHAT delay lock, double-talk detection, shared-STFT Wiener dereverb and howl/RES guards, plus the --test-env implemented-only environment (Task 9-000). KD-001 (open-speaker residual echo) is resolved since 2026-12-12 (M11.2); only the live 0 / +10 dB speaker check is left ([`BACKLOG.md`](../../BACKLOG.md)).

Tasks covered: `9-000..9-003`.

## 1. File Inventory (one class per directory)
| Class | Layer | File |
|---|---|---|
| `MicInputNode` | dsp_nodes | `src/dsp_nodes/mic_input/mic_input_node/mic_input_node.py` |
| `VirtualOutputNode` | dsp_nodes | `src/dsp_nodes/virtual_output/virtual_output_node/virtual_output_node.py` |
| `EchoCancellationNode` | dsp_nodes | `src/dsp_nodes/aec/echo_cancellation_node/echo_cancellation_node.py` |
| `PbfdafEchoCanceller` | dsp_nodes | `src/dsp_nodes/aec/pbfdaf_echo_canceller/pbfdaf_echo_canceller.py` |
| `DoubleTalkDetector` | dsp_nodes | `src/dsp_nodes/aec/double_talk_detector/double_talk_detector.py` |
| `BulkDelayEstimator` | dsp_nodes | `src/dsp_nodes/aec/bulk_delay_estimator/bulk_delay_estimator.py` |
| `SpectralPostFilterService` | dsp_nodes | `src/dsp_nodes/aec/spectral_post_filter_service/spectral_post_filter_service.py` |
| `ClosedLoopHowlSuppressor` | dsp_nodes | `src/dsp_nodes/aec/closed_loop_howl_suppressor/closed_loop_howl_suppressor.py` |
| `DcBlockerFilter` | dsp_math | `src/dsp_math/dc_blocker_filter/dc_blocker_filter.py` |
| `ParameterSmoother` | dsp_math | `src/dsp_math/parameter_smoother/parameter_smoother.py` |
| `LoopbackReferenceService` | audio | `src/audio/loopback_reference_service/loopback_reference_service.py` |
| `WasapiLoopbackStream` | audio | `src/audio/wasapi_loopback_stream/wasapi_loopback_stream.py` |
| `DefaultPipelineCatalog` | app | `src/app/default_pipeline_catalog/default_pipeline_catalog.py` |
| `RuntimeEnvironmentPolicy` | config | `src/config/runtime_environment_policy/runtime_environment_policy.py` |

## 2. Class Diagram
```mermaid
classDiagram
  class MicInputNode
  class VirtualOutputNode
  class EchoCancellationNode
  class PbfdafEchoCanceller
  class DoubleTalkDetector
  class BulkDelayEstimator
  class SpectralPostFilterService
  class ClosedLoopHowlSuppressor
  class DcBlockerFilter
  class ParameterSmoother
  class GainStage
  class CeilingCap
  class SmoothedLevelTarget
  class WasapiLoopbackStreamFactory
  class LoopbackReferenceService
  class WasapiLoopbackStream
  class DefaultPipelineCatalog
  class RuntimeEnvironmentPolicy
  class AudioEngineService
  class AudioPipelineService
  class IReferenceAwareNode
  EchoCancellationNode *-- PbfdafEchoCanceller
  EchoCancellationNode *-- DoubleTalkDetector
  EchoCancellationNode *-- BulkDelayEstimator
  EchoCancellationNode *-- SpectralPostFilterService
  SpectralPostFilterService *-- ClosedLoopHowlSuppressor
  MicInputNode *-- DcBlockerFilter
  MicInputNode *-- GainStage
  VirtualOutputNode *-- GainStage
  VirtualOutputNode *-- CeilingCap
  GainStage *-- SmoothedLevelTarget
  CeilingCap *-- SmoothedLevelTarget
  SmoothedLevelTarget *-- ParameterSmoother
  LoopbackReferenceService ..> WasapiLoopbackStreamFactory
  WasapiLoopbackStreamFactory ..> WasapiLoopbackStream
  AudioEngineService ..> LoopbackReferenceService
  AudioEngineService ..> AudioPipelineService
  AudioPipelineService ..> IReferenceAwareNode
  IReferenceAwareNode <|.. EchoCancellationNode
  DefaultPipelineCatalog ..> RuntimeEnvironmentPolicy
```

## 3. Public Surface (first methods per class)

### `MicInputNode` (dsp_nodes)
Pre-chain vocal conditioning: 5 Hz DC blocker, smoothed +-24 dB trim, and 180 deg invert.

- `m_get_dc_filter() -> DcBlockerFilter` — Return backing DcBlockerFilter instance.
- `m_get_last_output_buffer() -> np.ndarray` — Return backing output scratch buffer holding the last processed block.
- `m_set_sample_rate(sample_rate: int) -> ServiceResult[bool]` — Reconfigure DC blocker and smoother coefficients on sample rate change.
- `m_clear_parameters() -> bool` — Reset cached conditioning fields and parameter map back to defaults before hydration.
- `m_set_parameter(param_name: str, value: object) -> ServiceResult[bool]` — Validate and apply trim, dcBlock, phaseInvert, gainSmoothMs, or device label.
- `m_reset() -> bool` — Reset DC blocker state and snap gain smoother cleanly to target.
- `m_create_audition_clone() -> AudioNode` — Create an isolated stateful clone for AuditionShadowPool.
- `m_process_core(audio_buffer: np.ndarray) -> np.ndarray` — Scrub NaN/Inf, apply 5 Hz DC blocker, multiply by smoothed signed gain ramp.

### `VirtualOutputNode` (dsp_nodes)
Post-chain master gain (+-24 dB) with smoothed outputCap and hard [-1, +1] guard.

- `m_get_gain_stage() -> GainStage` — Return backing GainStage instance.
- `m_get_clipped_samples() -> int` — Return cumulative sample count clipped at +-1.0 hardware boundary.
- `m_set_sample_rate(sample_rate: int) -> ServiceResult[bool]` — Reconfigure gain and ceiling smoothers on sample rate change.
- `m_clear_parameters() -> bool` — Restore factory defaults cleanly prior to hydration or rollback.
- `m_set_parameter(param_name: str, value: object) -> ServiceResult[bool]` — Validate and apply master gain, outputCap ceiling, gainSmoothMs, or dest.
- `m_reset() -> bool` — Reset clip counter and snap smoothers cleanly.
- `m_create_audition_clone() -> AudioNode` — Create an independent clone for AuditionShadowPool.
- `m_process_core(audio_buffer: np.ndarray) -> np.ndarray` — Apply smoothed master gain, enforce outputCap & +-1.0 guard, emit telemetry.

### `EchoCancellationNode` (dsp_nodes)
Combined Speaker-to-Mic AEC (WASAPI Loopback PBFDAF) and toggleable Room Dereverb node.

- `m_get_delay_estimator() -> BulkDelayEstimator` — Return backing BulkDelayEstimator instance.
- `m_set_reference_buffer(ref_buffer: np.ndarray, has_signal: bool) -> bool` — Bind single-popped speaker loopback buffer without allocating on RT path.
- `m_has_reference_signal() -> bool` — Return True when active speaker loopback audio was supplied for current block.
- `m_set_sample_rate(sample_rate: int) -> ServiceResult[bool]` — Propagate sample rate updates to delay estimator, PBFDAF, and STFT post-filter.
- `m_clear_parameters() -> bool` — Reset all AEC fields and adaptive buffers before re-hydration or rollback.
- `m_is_aec_effective() -> bool` — Return True when speaker cancellation is enabled and Basic strength > 0%.
- `m_is_dereverb_effective() -> bool` — Return True when Room Dereverb is enabled with non-zero strength.
- `m_get_reference_device() -> str` — Return the loopback endpoint identifier this node wants to capture.

### `PbfdafEchoCanceller` (dsp_nodes)
Dual-filter (shadow/foreground) 50% overlap-save PBFDAF NLMS with non-amplifying guard.

- `m_configure(sample_rate: int, tail_ms: float) -> bool` — Compute partition count P for tail_ms cleanly and preserve compatible partitions.
- `m_get_partitions() -> int` — Return active partition count P.
- `m_get_erle_db() -> float` — Return smoothed Echo Return Loss Enhancement in dB.
- `m_get_divergence_resets() -> int` — Return cumulative divergence guard recovery count.
- `m_reset() -> bool` — Clear frequency-domain histories, dual adaptive weights, and ERLE telemetry.
- `m_process_block(mic_blk: np.ndarray, aligned_ref: np.ndarray, step_size: float, alpha_dtd: float, divergence_guard: bool, err_out: np.ndarray, echo_out: np.ndarray, dtd: DoubleTalkDetector | None=None, has_ref: bool=True) -> float` — Run PBFDAF across arbitrary multiples/sub-multiples of 128 samples cleanly.

### `DoubleTalkDetector` (dsp_nodes)
Combines Geigel tail-max ratio and echo/ref coherence to protect near-end speech.

- `m_set_sensitivity(sensitivity: float) -> bool` — Set double-talk protection sensitivity in [0.10, 0.90].
- `m_is_double_talk() -> bool` — Return True when near-end vocal talk was detected over speaker echo.
- `m_get_path_gain_estimate() -> float` — Return tracked acoustic + input-trim echo-path power gain (>= 1.0).
- `m_reset() -> bool` — Reset energy trackers, adaptive path gain, and hold counter.
- `m_evaluate(mic_blk: np.ndarray, ref_blk: np.ndarray, echo_est_blk: np.ndarray, has_ref: bool, erle_db: float=DspConstants.ZERO) -> float` — Compute adaptation scaling alpha_dtd in [0.0, 1.0] with gain-invariant echo tracking.

### `BulkDelayEstimator` (dsp_nodes)
GCC-PHAT cross-correlator estimating speaker-to-mic delay with lock hysteresis.

- `m_configure(sample_rate: int) -> bool` — Resize circular delay bounds cleanly for sample_rate.
- `m_reset() -> bool` — Clear correlation history, lock supervisor, and delay estimate.
- `m_consume_delay_jump() -> bool` — Return True once if auto delay jumped > 1 block on lock acquisition.
- `m_get_estimated_delay_ms() -> float` — Return raw GCC-PHAT estimated bulk delay in milliseconds.
- `m_get_applied_delay_samples() -> int` — Return delay currently applied to reference before PBFDAF.
- `m_is_locked() -> bool` — Return True once consecutive GCC-PHAT peaks agree cleanly.
- `m_get_unlock_count() -> int` — Return cumulative adaptive Tier-2 delay unlock transitions.
- `m_get_psr_score() -> float` — Return latest GCC-PHAT peak-to-sidelobe ratio.

### `SpectralPostFilterService` (dsp_nodes)
Combines WebRTC RES, MCRA Habets Dereverb & Howl Guard in one 512/128 STFT.

- `m_configure_sample_rate(sample_rate: int) -> bool` — Update sample rate used for RT60 and early-reflection frame delay math.
- `m_configure_post_params(res_depth_db: float, gain_floor_db: float, dereverb_enabled: bool, dereverb_strength: float, room_rt60_ms: float, early_reflect_ms: float) -> bool` — Update RES and Room Dereverberation spectral parameters cleanly.
- `m_get_dereverb_reduction_db() -> float` — Return smoothed Room Dereverb late-tail attenuation in positive dB.
- `m_get_howl_bins_attenuated() -> int` — Return count of narrowband howling bins notched on latest hop.
- `m_notify_linear_reset() -> bool` — Arm post-reset non-linear render-envelope RES hold after PBFDAF resets.
- `m_reset() -> bool` — Clear STFT analysis/synthesis histories, PSD smoothers, MCRA, howl, and reverb.
- `m_process_block(err_blk: np.ndarray, echo_est: np.ndarray, aec_active: bool, out_blk: np.ndarray, stft_required: bool | None=None, dtd_active: bool=False, aligned_ref: np.ndarray | None=None, linear_erle_db: float=DspConstants.ZERO) -> float` — Apply single-STFT post-filter (or passthrough if neither RES nor Dereverb needed).

### `ClosedLoopHowlSuppressor` (dsp_nodes)
PNPR + PAPR + IPMP narrowband feedback suppressor.

- `m_configure(bins: int) -> bool` — Pre-allocate cumulative-sum, harmonic PHPR index bounds, and persistence arrays.
- `m_get_howl_bins_attenuated() -> int` — Return count of spectral bins actively notched on the latest hop.
- `m_reset() -> bool` — Reset standard and emergency feedback persistence counters and previous PSD.
- `m_compute_gain(psd_raw: np.ndarray, has_ref: bool, dtd_active: bool, gain_floor: float, out_gain: np.ndarray) -> int` — Compute per-bin howl notch gain via standard and DTD-independent 5-criteria path.

### `DcBlockerFilter` (dsp_math)
Reusable 1st-order Smith 5 Hz DC blocker maintaining float64 IIR state.

- `m_configure(sample_rate: int, cutoff_hz: float=DspPrimitiveConstants.DC_BLOCK_DEFAULT_HZ) -> bool` — Compute float64 Smith DC-blocker coefficients for sample_rate and cutoff_hz.
- `m_get_dc_estimate() -> float` — Return estimated removed DC offset from the most recent block.
- `m_reset() -> bool` — Zero out IIR delay register.
- `m_process_into(src: np.ndarray, dst: np.ndarray) -> int` — Filter src[:n] in float64 precision and store float32 output into dst[:n].

### `ParameterSmoother` (dsp_math)
Zipper-free per-sample exponential smoother using vectorized C-level lfilter.

- `m_configure(sample_rate: int, smooth_ms: float) -> bool` — Update sample rate and smoothing time constant cleanly.
- `m_set_target(target: float, immediate: bool=False) -> bool` — Set target scalar value, optionally snapping current state immediately.
- `m_get_current() -> float` — Return most recent smoothed output sample value.
- `m_get_target() -> float` — Return target scalar value.
- `m_get_smooth_ms() -> float` — Return configured smoothing time constant in milliseconds.
- `m_reset(value: float=DspConstants.UNITY) -> bool` — Reset current and target state immediately to value.
- `m_advance(count: int) -> float` — Advance the smoother by count samples in closed form and return the new current value.
- `m_fill_ramp(dst: np.ndarray, count: int) -> bool` — Populate dst[:count] with smoothed per-sample gain/ceiling trajectory.

### `LoopbackReferenceService` (audio)
Manages event-driven WASAPI loopback capture and lock-free consumer-pull ASRC sync.

- `m_list_devices() -> list[LoopbackDeviceInfo]` — Return render endpoints eligible for loopback reference.
- `m_is_enabled() -> bool` — Return True when loopback capture is armed.
- `m_get_active_endpoint_id() -> str` — Return currently configured speaker endpoint ID or 'default'.
- `m_get_active_device_name() -> str` — Return friendly name of active loopback speaker device.
- `m_get_loopback_level_dbfs() -> float` — Return most recent loopback RMS level in dBFS.
- `m_has_live_signal() -> bool` — Return True if non-silent speaker audio was recently captured.
- `m_update_sample_rate(sample_rate: int, block_size: int) -> bool` — Update DSP sample rate and block size cleanly without racing capture thread.
- `m_set_target_device(endpoint_id: str=WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID, enabled: bool=True) -> ServiceResult[bool]` — Start, retarget, or stop WASAPI loopback capture safely.

### `WasapiLoopbackStream` (audio)
Shared-mode WASAPI loopback capture stream with event wakeups and silent keeper.

- `s_DecodePcmBytes(raw: bytes, frames: int, channels: int, bits_per_sample: int, is_float: bool) -> np.ndarray` — Decode raw interleaved PCM/float bytes into normalized mono float32 frames.
- `m_open() -> ServiceResult[bool]` — Initialize shared-mode WASAPI loopback with fallback and QPC period probe.
- `m_start() -> bool` — Start IAudioClient capture and companion silent render keeper.
- `m_stop() -> bool` — Stop IAudioClient capture and silent render keeper.
- `m_close() -> bool` — Stop and release all Core Audio COM handles, silent keeper, and OS event handle.
- `m_get_native_sample_rate() -> int` — Return native playback endpoint mix sample rate.
- `m_get_device_period_frames() -> int` — Return queried hardware mix period in source frames.
- `m_is_event_driven() -> bool` — Return True when WAIT_OBJECT_0 event signaling is active.

### `DefaultPipelineCatalog` (app)
Builds the default audio graph from the node registry and runtime environment policy.

- `s_BuildRegistry() -> NodeRegistry` — Create a registry populated with every default node kind.
- `s_BuildGraph(env_mode: RuntimeEnvironmentMode=RuntimeEnvironmentMode.FULL_WORKSTATION, env_policy: RuntimeEnvironmentPolicy | None=None) -> AudioGraphService` — Instantiate an AudioGraphService for full workstation or implemented-only testing.
- `s_BuildDefaultGraph() -> AudioGraphService` — Instantiate an AudioGraphService populated with the full default linear vocal chain.

### `RuntimeEnvironmentPolicy` (config)
Enforces implemented-only usability rules across graph, API, audition, and UI.

- `m_get_mode() -> RuntimeEnvironmentMode` — Return active RuntimeEnvironmentMode.
- `m_is_implemented_only() -> bool` — Return True when unimplemented passthrough stubs are locked out.
- `m_clear_catalog_tracking() -> bool` — Reset tracked catalog and locked-node metadata prior to catalog build.
- `m_register_catalog_node(node_id: str, name: str, implementation_status: NodeImplementationStatus) -> bool` — Record a workstation catalog entry and mark it locked when omitted in test mode.
- `m_is_node_usable(node: AudioNode) -> bool` — Return True if node is permitted to operate in the current environment.
- `m_is_node_id_usable(node_id: str, graph: AudioGraphService) -> bool` — Return True if node_id is registered and permitted in the active environment.
- `m_validate_node_id(node_id: str, graph: AudioGraphService) -> ServiceResult[bool]` — Validate single node access for API endpoints.
- `m_validate_edges(edges: list[GraphEdge], graph: AudioGraphService) -> ServiceResult[bool]` — Validate every edge endpoint against active environment rules.

## 4. Sequence
```mermaid
sequenceDiagram
  participant LoopbackReferenceService
  participant AudioEngineService
  participant AudioPipelineService
  participant EchoCancellationNode
  participant BulkDelayEstimator
  participant PbfdafEchoCanceller
  participant SpectralPostFilterService
  AudioEngineService->>LoopbackReferenceService: m_read_aligned_block
  AudioEngineService->>AudioPipelineService: m_process_block(raw, far_end_reference)
  AudioPipelineService->>EchoCancellationNode: m_set_reference_buffer (Pipeline_Inject_Reference)
  EchoCancellationNode->>BulkDelayEstimator: estimate delay
  EchoCancellationNode->>PbfdafEchoCanceller: filter block
  EchoCancellationNode->>SpectralPostFilterService: residual suppression + dereverb
```

## 5. Implementation Steps (bottom-up, as built)
| Step | Title | Layer | Gate |
|---|---|---|---|
| S1 | Shared primitives: DC blocker, parameter smoother | dsp_math | `pytest tests/test_dsp/test_io_nodes.py -q` |
| S2 | MicInputNode and VirtualOutputNode | dsp_nodes | `pytest tests/test_dsp/test_io_nodes.py -q` |
| S3 | WASAPI loopback reference | audio | `pytest tests/test_audio/test_loopback.py -q` |
| S4 | AEC node and its parts | dsp_nodes | `pytest tests/test_dsp/test_aec.py -q` |
| S5 | Test environment (Task 9-000) and API | api | `pytest tests/test_api/test_m09_io_and_aec_api.py tests/test_api/test_phase3_env_and_recording.py -q` |

## 6. Tests (existing)
| Id | File | Verifies |
|---|---|---|
| T-M09-01 | `tests/test_dsp/test_io_nodes.py` | Mic input / virtual output nodes |
| T-M09-02 | `tests/test_dsp/test_aec.py` | AEC node |
| T-M09-03 | `tests/test_api/test_m09_io_and_aec_api.py` | I/O and AEC API |
| T-M09-04 | `tests/test_audio/test_loopback.py` | Loopback reference |
| T-M09-05 | `tests/test_api/test_phase3_env_and_recording.py` | Test env and recording |
| T-M09-06 | `tests/test_api/test_m09_aec_lifecycle_api.py` | AEC lifecycle API |

## 7. Decisions & Deviations from the Legacy Deck
- **D1**: DC blocker 5 Hz and 5 ms gain smoothing are project defaults (research: mic_input_virtual_output_conditioning.md).
- **D2**: AEC: block 128, FFT 256, tail 128 ms, step 0.45, DTD 0.55, RES depth 18 dB (AecConstants).
- **D3**: Default chain order is the user's decision (entries 20261208-002/003): input > gate > aec > hpf > speech_gate > limiter > comp > output; not re-litigated. That is the chain of that date; today `DefaultSettingsFactory.DEFAULT_EDGE_CHAIN` also has `denoise` and `eq`: input > gate > aec > hpf > speech_gate > denoise > eq > limiter > comp > output.
- **D4**: KD-001 is resolved (2026-12-12); the live 0 / +10 dB speaker check is in `BACKLOG.md`. TC13 verified with KD-001 notes.

## 8. Research & References
- [SP-1] Speex manual (MDF echo canceller): <https://www.speex.org/docs/manual/speex-manual/node7.html>
- [WASAPI-1] Microsoft Learn: Loopback Recording: <https://learn.microsoft.com/en-us/windows/win32/coreaudio/loopback-recording>
- [DC-1] J. O. Smith, DC Blocker: <https://ccrma.stanford.edu/~jos/fp/DC_Blocker.html>
