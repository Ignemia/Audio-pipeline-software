# M11 Plan v1.0: Loopback Sync, Delay Re-Unlock, Howl/RES & Lifecycle Fixes (As-Built, M11.2 Steps 1-4)

> **Status**: As-built (documentation of existing code; no approval gate). Generated from the code at commit 6f78316 (branch docs/phase1-3-gap-closure) on 2026-12-09 and cross-checked with the legacy deck [`docs/plans/_legacy/m11_2_loopback_aec_fix_plan.html`](./_legacy/m11_2_loopback_aec_fix_plan.html) (left unedited) and git history (see git log (M11.2)). Deck data: `docs/deck_data/plans/m11_t11003.json` (Plan tab `#/milestone?m=m11&tab=plan`).

## 0. Recap
Step 1 clock-drift control and adaptive resampling for the loopback reference; Step 2 adaptive delay re-unlock; Step 3 DTD-independent howl override and render-envelope RES fallback; Step 4 per-node dBFS metering, KD-003 shadow reset and Schema V3. Live 0 dB / +10 dB speaker checks pending. (Task id 11-003 is introduced by this back-fill; the POC plan gets a matching block.)

Tasks covered: `11-003`.

## 1. File Inventory (one class per directory)
| Class | Layer | File |
|---|---|---|
| `ClockDriftController` | dsp_math | `src/dsp_math/clock_drift_controller/clock_drift_controller.py` |
| `PacketTimingDll` | dsp_math | `src/dsp_math/packet_timing_dll/packet_timing_dll.py` |
| `VariableRateResampler` | dsp_math | `src/dsp_math/variable_rate_resampler/variable_rate_resampler.py` |
| `DelayLockSupervisor` | dsp_nodes | `src/dsp_nodes/aec/delay_lock_supervisor/delay_lock_supervisor.py` |
| `ClosedLoopHowlSuppressor` | dsp_nodes | `src/dsp_nodes/aec/closed_loop_howl_suppressor/closed_loop_howl_suppressor.py` |
| `SpectralPostFilterService` | dsp_nodes | `src/dsp_nodes/aec/spectral_post_filter_service/spectral_post_filter_service.py` |
| `LoopbackReferenceService` | audio | `src/audio/loopback_reference_service/loopback_reference_service.py` |
| `AuditionShadowPool` | dsp_graph | `src/dsp_graph/audition_shadow_pool/audition_shadow_pool.py` |

## 2. Class Diagram
```mermaid
classDiagram
  class ClockDriftController
  class PacketTimingDll
  class VariableRateResampler
  class DelayLockSupervisor
  class ClosedLoopHowlSuppressor
  class SpectralPostFilterService
  class LoopbackReferenceService
  class AuditionShadowPool
  class BulkDelayEstimator
  LoopbackReferenceService *-- ClockDriftController
  LoopbackReferenceService *-- PacketTimingDll
  LoopbackReferenceService *-- VariableRateResampler
  BulkDelayEstimator *-- DelayLockSupervisor
  SpectralPostFilterService ..> ClosedLoopHowlSuppressor
```

## 3. Public Surface (first methods per class)

### `ClockDriftController` (dsp_math)
Computes continuous resampling ratio correction keeping loopback zero-slip.

- `m_configure(src_rate: int, dst_rate: int, unit_frames: int, packet_frames: int) -> ServiceResult[bool]` — Configure sample rates, consumer unit size, and causal fill targets.
- `m_get_target_fill_dst() -> float` — Return sawtooth-free target buffer fill in destination samples.
- `m_get_prime_threshold_src() -> int` — Return minimum queued source samples required before continuous pull.
- `m_is_primed() -> bool` — Return True once initial buffer prime has completed.
- `m_mark_primed(now_s: float) -> bool` — Enter active PI drift tracking mode anchored at now_s.
- `m_clear_primed() -> bool` — Leave active control and freeze integrator until re-primed.
- `m_update(avail_src: int, resampler_queued_src: float, out_count: int, now_s: float, dll: PacketTimingDll) -> float` — Update critically-damped PI loop and return ratio correction (1 + delta_r).
- `m_get_drift_ppm() -> float` — Return tracked clock skew integral state in parts per million.

### `PacketTimingDll` (dsp_math)
Smooths noisy packet arrival times into a clean local clock model.

- `m_configure(sample_rate: int, packet_frames: int, bandwidth_hz: float=ClockDriftConstants.DLL_BANDWIDTH_HZ) -> bool` — Configure source sample rate, nominal packet size, and DLL bandwidth in Hz.
- `m_reset_phase(timestamp_s: float) -> bool` — Re-anchor DLL phase cleanly onto timestamp_s while keeping period model safe.
- `m_reset() -> bool` — Clear DLL initialization and restore nominal period estimate.
- `m_update(timestamp_s: float, packet_frames: int, discontinuity: bool=False) -> float` — Update DLL state on packet receipt and return filtered period estimate in s.
- `m_estimate_progress(now_s: float) -> float` — Return clamped fractional progress within active packet interval.
- `m_get_period_estimate_s() -> float` — Return filtered packet period duration in seconds.
- `m_get_packet_frames() -> int` — Return last observed producer packet size in source frames.
- `m_is_initialized() -> bool` — Return True after first packet timestamp has anchored the DLL.

### `VariableRateResampler` (dsp_math)
256-phase 16-tap polyphase sinc ASRC supporting sub-ppm clock-drift modulation.

- `m_configure(src_rate: int, dst_rate: int) -> ServiceResult[bool]` — Precompute normalized Kaiser-sinc polyphase table for src_rate -> dst_rate.
- `m_get_src_rate() -> int` — Return configured nominal source rate in Hz.
- `m_get_dst_rate() -> int` — Return configured destination rate in Hz.
- `m_get_queued_src_samples() -> float` — Return fractional unread source samples buffered inside history tail.
- `m_get_group_delay_src_samples() -> float` — Return linear-phase FIR interpolation half-span in source samples.
- `m_is_unity_passthrough_ready(ratio_corr: float=DspConstants.UNITY) -> bool` — Return True when integer-aligned unity rate allows zero-transient passthrough.
- `m_needed_source_samples(out_count: int, ratio_corr: float=DspConstants.UNITY) -> int` — Return exact integer source samples required to synthesize out_count samples.
- `m_passthrough_into(new_src: np.ndarray, out_dst: np.ndarray, out_count: int) -> int` — Exact sample-for-sample passthrough while keeping history valid.

### `DelayLockSupervisor` (dsp_nodes)
Monitors collapsed ERLE and divergence resets to gate DTD probing and delay unlock.

- `m_configure(sample_rate: int) -> bool` — Scale millisecond escalation budgets cleanly for sample_rate and reset counters.
- `m_reset() -> bool` — Clear escalation counters, cooldown timer, degraded flag, and divergence anchor.
- `m_on_lock_acquired(divergence_resets: int) -> bool` — Clear degraded state and re-anchor divergence counter when delay alignment locks.
- `m_on_in_tail_confirmed(divergence_resets: int) -> bool` — Confirm aligned echo peak sits in front causal tail cleanly.
- `m_observe(is_locked: bool, has_ref: bool, ref_energy: float, erle_db: float, divergence_resets: int) -> tuple[bool, bool]` — Return (allow_dtd_probe, trigger_unlock) from lock, reference, ERLE, and reset state.
- `m_is_degraded() -> bool` — Return True while supervisor suspects stale alignment pending re-confirmation.
- `m_get_unlock_count() -> int` — Return cumulative Tier-2 delay unlock transitions performed since reset.

### `ClosedLoopHowlSuppressor` (dsp_nodes)
PNPR + PAPR + IPMP narrowband feedback suppressor.

- `m_configure(bins: int) -> bool` — Pre-allocate cumulative-sum, harmonic PHPR index bounds, and persistence arrays.
- `m_get_howl_bins_attenuated() -> int` — Return count of spectral bins actively notched on the latest hop.
- `m_reset() -> bool` — Reset standard and emergency feedback persistence counters and previous PSD.
- `m_compute_gain(psd_raw: np.ndarray, has_ref: bool, dtd_active: bool, gain_floor: float, out_gain: np.ndarray) -> int` — Compute per-bin howl notch gain via standard and DTD-independent 5-criteria path.

### `SpectralPostFilterService` (dsp_nodes)
Combines WebRTC RES, MCRA Habets Dereverb & Howl Guard in one 512/128 STFT.

- `m_configure_sample_rate(sample_rate: int) -> bool` — Update sample rate used for RT60 and early-reflection frame delay math.
- `m_configure_post_params(res_depth_db: float, gain_floor_db: float, dereverb_enabled: bool, dereverb_strength: float, room_rt60_ms: float, early_reflect_ms: float) -> bool` — Update RES and Room Dereverberation spectral parameters cleanly.
- `m_get_dereverb_reduction_db() -> float` — Return smoothed Room Dereverb late-tail attenuation in positive dB.
- `m_get_howl_bins_attenuated() -> int` — Return count of narrowband howling bins notched on latest hop.
- `m_notify_linear_reset() -> bool` — Arm post-reset non-linear render-envelope RES hold after PBFDAF resets.
- `m_reset() -> bool` — Clear STFT analysis/synthesis histories, PSD smoothers, MCRA, howl, and reverb.
- `m_process_block(err_blk: np.ndarray, echo_est: np.ndarray, aec_active: bool, out_blk: np.ndarray, stft_required: bool | None=None, dtd_active: bool=False, aligned_ref: np.ndarray | None=None, linear_erle_db: float=DspConstants.ZERO) -> float` — Apply single-STFT post-filter (or passthrough if neither RES nor Dereverb needed).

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

### `AuditionShadowPool` (dsp_graph)
Maintains isolated stateful shadow clones for active and crossfade audition slots.

- `m_resolve_shadow_node(primary: AudioNode, is_previous: bool=False) -> AudioNode` — Return an isolated shadow clone synced via O(1) param_version check.
- `m_reset_all() -> bool` — Reset all cached shadow nodes (called on sample-rate change or full reset).
- `m_stop_async_workers() -> int` — Join every clone's background worker thread; returns how many were stopped.
- `m_clear() -> bool` — Stop clone workers (no thread leak, G4) and discard all cached shadow clones.

## 4. Sequence
```mermaid
sequenceDiagram
  participant LoopbackReferenceService
  participant PacketTimingDll
  participant ClockDriftController
  participant VariableRateResampler
  LoopbackReferenceService->>PacketTimingDll: packet timestamps
  LoopbackReferenceService->>ClockDriftController: m_update(fill, packet progress from the DLL)
  ClockDriftController->>LoopbackReferenceService: ratio correction
  LoopbackReferenceService->>VariableRateResampler: render at the corrected ratio
```

## 5. Implementation Steps (bottom-up, as built)
| Step | Title | Layer | Gate |
|---|---|---|---|
| S1 | Clock-drift control and resampling | dsp_math | `pytest tests/test_dsp_math/test_clock_drift.py tests/test_dsp_math/test_packet_timing_dll.py tests/test_dsp_math/test_variable_rate_resampler.py -q` |
| S2 | Delay re-unlock and lifecycle | dsp_nodes | `pytest tests/test_dsp/test_delay_lock_supervisor.py -q` |
| S3 | Howl override and RES fallback | dsp_nodes | `pytest tests/test_dsp/test_aec_recovery_and_howl.py -q` |
| S4 | Loopback periodic drift and shadow reset (KD-003) | audio | `pytest tests/test_audio/test_periodic_clock_drift_loopback.py tests/test_dsp_graph/test_audition_shadow_pool.py -q` |

## 6. Tests (existing)
| Id | File | Verifies |
|---|---|---|
| T-M112-01 | `tests/test_dsp_math/test_clock_drift.py` | Clock drift controller |
| T-M112-02 | `tests/test_dsp_math/test_packet_timing_dll.py` | Packet timing DLL |
| T-M112-03 | `tests/test_dsp_math/test_variable_rate_resampler.py` | Variable-rate resampler |
| T-M112-04 | `tests/test_dsp/test_delay_lock_supervisor.py` | Delay lock supervisor |
| T-M112-05 | `tests/test_dsp/test_aec_recovery_and_howl.py` | Recovery and howl |
| T-M112-06 | `tests/test_audio/test_periodic_clock_drift_loopback.py` | Periodic drift |
| T-M112-07 | `tests/test_dsp_graph/test_audition_shadow_pool.py` | Shadow pool reset |

## 7. Decisions & Deviations from the Legacy Deck
- **D1**: KD-003 resolved via Step 4; KD-001/KD-002 resolved 2026-12-12 (live `-6.0 dB` verified); only the live `0.0 dB` / `+10 dB` speaker check is left (`BACKLOG.md`).
- **D2**: Loop numbers (DLL/PI bandwidths, 0.5 % max drift) are project-tuned; method per Adriaensen (research: ring_buffer_and_resampling.md).
- **D3**: Open: 0 dB and +10 dB live speaker verification pending the user.

## 8. Research & References
- [AD-1] Adriaensen, Controlling adaptive resampling (LAC 2012): <https://kokkinizita.linuxaudio.org/papers/>
- [PW-1] Pawig, Enzner, Vary 2010: <https://doi.org/10.1109/TSP.2009.2028187>
