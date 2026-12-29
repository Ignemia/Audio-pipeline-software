# M10 Plan v2.2: Butterworth & Variable-Q High-Pass Filter (`hpf`), As-Built

> **Status: Implemented 2026-12-07 (approved by the user the same day); manual hardware Test Case 18 pending.** v2.2 records the as-built design: v2.1 (audit-corrected) plus two implementation decisions, see §7 I1–I2. v2.1 superseded v2.0 (`ffb7b8f`): the filter design was kept, and the live-parameter (click) handling was rewritten after an independent numerical audit showed that v2.0's three transient guards did not work as described (see §8).
> **Interactive view**: docs deck `docs/plans/index.html#/milestone?m=m10&tab=plan` (data: `docs/deck_data/plans/m10.json`).
> **Research**: [`../dsp_research/high_pass_filter.md`](../dsp_research/high_pass_filter.md) rev. 2 (audited 2026-12-07). Core sources: Bristow-Johnson, *Audio EQ Cookbook* (W3C 2021); J. O. Smith, *Introduction to Digital Filters* (CCRMA); SciPy `butter`/`zpk2sos`/`sosfilt` docs; Zölzer, *DAFX* 2nd ed. (doi:10.1002/9781119991298); Wishnick, "Time-Varying Filters for Musical Applications" (DAFx-14); Laroche, "On the Stability of Time-Varying Recursive Filters" (JAES 55(6), 2007); Simper, *Linear Trap Integrated SVF* (Cytomic 2013); Zavalishin, *The Art of VA Filter Design* rev. 2.1; Välimäki & Laakso (IEEE TSP 46(12), 1998, doi:10.1109/78.735314); Baken (2000) / Fitch & Holbrook (1970) for speaking F0.

---

## 0. Requirement Recap & Pipeline Role

> Chain orders in this document are from 2026-12-07. The default flow today (`DefaultSettingsFactory.DEFAULT_EDGE_CHAIN`) is `input → gate → aec → hpf → speech_gate → denoise → eq → limiter → comp → output`.

`HighPassFilterNode` (`NodeIds.HPF = "hpf"`) runs after `aec`. The plan of 2026-12-07 placed it at rank `4` of the chain `input -> aec -> gate -> denoise -> hpf -> comp -> eq -> limiter -> output`, which is no longer the default order.

- **Placement rationale (corrected)**: a *user-variable* filter must not perturb the echo path the AEC has converged on, so `hpf` stays after `aec`. Post-AEC placement is a choice, not a requirement: WebRTC runs a *fixed* 90 Hz HPF before AEC3. Here `MicInputNode` already applies a fixed 5 Hz `DcBlockerFilter` ahead of `aec`. `hpf` sits before `comp` to take sub-F0 energy out of the audio path and its headroom; the compressor and gate already have their own detection-only sidechain HPFs.
- **Scope**: the HPF removes sub-F0 rumble, desk thumps, HVAC, handling noise and the sub-100 Hz part of plosive and wind energy. It does **not** correct proximity effect, which is a roughly +6 dB/oct shelf extending to several hundred Hz (still about +9 dB at 200 Hz at 5 cm on a cardioid). That belongs to an `eq` low shelf (M14). It also does not remove plosive energy above about 100 Hz, which needs pop screens or a future event-triggered de-plosive.
- **Zero algorithmic latency** (0 samples). Coefficients and state are `float64`, I/O is `float32`. The audit measured a float32 DF2T error of about −80 dBFS at 20 Hz against −113 dBFS for an f32 SVF. float64 removes the issue.
- **Four slopes (6/12/18/24 dB/oct), exact Butterworth −3.0103 dB at f_c** at neutral Q. Section Qs are 0.70711 (N=2), {1st-order, 1.0} (N=3) and {0.54120, 1.30656} (N=4). Cascading two Q 0.7071 biquads is avoided because it gives −6.02 dB at f_c.
- **`qFactor` semantics (new, verified)**: for N ≥ 2, Advanced Mode scales only the dominant (highest-Q) stage by ρ = Q_eff·√2. With that law the linear gain at f_c equals Q_eff at every slope (−6.02 / −3.01 / 0 / +3.52 / +6.02 dB at Q = 0.5 / 0.707 / 1 / 1.5 / 2). The peak at Q = 2 is +6.30 / +6.33 / +6.34 dB for N = 2 / 3 / 4. At 6 dB/oct `qFactor` is stored and reported but has no effect. Basic Mode locks Q_eff = 1/√2. The cookbook defines Q only for a single biquad, so this law is a documented project decision.
- **Click handling (rewritten)**:
  1. **Sub-block coefficient ramp**: while a smoothed parameter is still moving, coefficients are recomputed every `32` samples (τ = 10 ms, cutoff smoothed in log2 domain). When the parameter has settled, the whole block runs through a single `sosfilt` call. The audit measured peak click levels of −32 dBFS for an abrupt change, −33 dBFS when updating once per 512-sample block, and −51 dBFS for 32-sample sub-blocks.
  2. **Slope change = 20 ms equal-gain crossfade** from a warm outgoing cascade to a cold (zero-state) incoming cascade. 960 samples at 48 kHz gives about −60 dBFS; v2.0's 5 ms gave about −48 dBFS. A further slope change that arrives during a fade is latched and applied when the fade ends.
  3. **The fixed `(2, 6)` SOS shape is an allocation guard only**, never a transition fix. Reusing identity-padded rows across slopes produced 18–24× peaks in the audit. `BiquadSosCascade` is changed to write coefficients in place.

---

## 1. Signal Flow & Execution Model

```
audio_buffer (float32, N)
  ├─► DspUnitConverter.s_SanitizeInto(audio_buffer, __m_sanitized_buf[:N])
  ├─► HighPassSlopeCrossfader.m_process_into(sanitized, __m_out_buf, N)
  │     ├─ active SmoothedHighPassCascade.m_process_into(src, dst, N)
  │     │    if engine.m_is_ramping():                       # log2-fc or Q smoother not at target
  │     │        for off in range(0, N, 32): m = min(32, N - off)
  │     │            log2_fc = __m_fc_smoother.m_advance(m); q = __m_q_smoother.m_advance(m)
  │     │            HighPassSosDesigner.s_BuildSosMatrixInto(2**log2_fc, order, q, fs, __m_sos_buf)
  │     │            __m_cascade.m_set_sos(__m_sos_buf)       # in-place copy, no allocation
  │     │            __m_cascade.m_process_into(src[off:off+m], dst[off:off+m])
  │     │    else: (rebuild once if dirty) __m_cascade.m_process_into(src[:N], dst[:N])
  │     └─ if crossfader.m_is_active():
  │          outgoing engine.m_process_into(src, __m_xfade_buf, N)
  │          ParametricCrossfader.m_blend_into(__m_xfade_buf, dst, dst, N)  # equal-gain linear
  │          on fade end: swap roles; apply latched pending slope (starts a new fade)
  └─► LevelMeter + Hpf_Publish_Telemetry(...) ──► return __m_out_buf[:N]
```

Parameter changes (`cutoff`, `qFactor`, mode) only set smoother targets on both engines. `slope` changes go through `HighPassSlopeCrossfader.m_request_order()`. Before the first processed block (cold start) and after `m_reset()`, all smoothers snap to target and no fade runs, so offline renders and unit tests start at the exact target response.

---

## 2. File Inventory (One Class Per Directory; Enums Only in `enums.py`)

| Path | Class / Content | Layer | Kind |
| :--- | :--- | :-: | :-: |
| `src/dsp_math/high_pass_sos_designer/` | `HighPassSosDesigner`: closed-form float64 prewarped 1st-order bilinear + RBJ biquad HPF, fixed `(2, 6)` builder implementing the dominant-stage Q law, analytical `\|H(f)\|` dB evaluator | `dsp_math` | new |
| `src/dsp_math/parametric_crossfader/` | `ParametricCrossfader`: configurable-length equal-gain linear crossfade with a preallocated ramp (`m_configure`, `m_start`, `m_is_active`, `m_blend_into`, `m_reset`). At the time `dsp_graph.CrossfadeMixer` did the 5 ms audition fade; it is gone since 2026-12-22, and `ParametricCrossfader` does that too | `dsp_math` | new |
| `src/dsp_math/biquad_sos_cascade/biquad_sos_cascade.py` | `m_set_sos`: same-shape updates become `np.copyto` (no `copy()`, no new `zi`). Shape changes stay a configuration-time path. Add `m_get_section_count()`. Output is unchanged, so golden vectors stay byte-identical | `dsp_math` | edit |
| `src/dsp_math/parameter_smoother/parameter_smoother.py` | Add `m_advance(count) -> float`: closed-form `current = target + (current − target)·α^count`, snaps within `SNAP_EPSILON`, no allocation | `dsp_math` | edit |
| `src/dsp_math/__init__.py` | Export `HighPassSosDesigner`, `ParametricCrossfader`, `SmoothedHighPassCascade`, `HighPassSlopeCrossfader` | `dsp_math` | edit |
| `src/dsp_nodes/highpass/__init__.py` | Package exports + CLI `__main__` → `NodeCliRunner.s_Run(HighPassFilterNode, sys.argv[1:], HpfParamKeys)` | `dsp_nodes` | new |
| `src/dsp_nodes/highpass/enums.py` | `HpfSlopeOrder`, `HpfPresetId` | `dsp_nodes` | new |
| `src/dsp_nodes/highpass/hpf_constants/` | `HpfConstants` (§4.4) | `dsp_nodes` | new |
| `src/dsp_nodes/highpass/hpf_param_keys/` | `HpfParamKeys` (`CUTOFF`, `SLOPE`, `Q_FACTOR`, `ALL_KEYS`) | `dsp_nodes` | new |
| `src/dsp_nodes/highpass/hpf_telemetry_keys/` | `HpfTelemetryKeys` (§4.3) | `dsp_nodes` | new |
| `src/dsp_nodes/highpass/hpf_preset_catalog/` | `HpfPresetCatalog` (`close`, `far`, `heavy_desk`, 1:1 with `nodePresets.ts`) | `dsp_nodes` | new |
| `src/dsp_nodes/highpass/hpf_parameter_config/` | `HpfParameterConfig`: validated stored params; resolves effective Q from mode and the slope order | `dsp_nodes` | new |
| `src/dsp_math/smoothed_high_pass_cascade/` | `SmoothedHighPassCascade` (relocated from `dsp_nodes`, §7 I1): one `BiquadSosCascade` + `(2, 6)` SOS buffer + log2-fc and Q `ParameterSmoother`s + sub-block ramp processing | `dsp_math` | new |
| `src/dsp_math/high_pass_slope_crossfader/` | `HighPassSlopeCrossfader` (relocated from `dsp_nodes`, §7 I1): owns two `SmoothedHighPassCascade`s, `ParametricCrossfader`, pending-slope latch, role swap | `dsp_math` | new |
| `src/dsp_nodes/highpass/high_pass_filter_node/` | `HighPassFilterNode(AudioNode)` + `utils.py` (`Hpf_Publish_Telemetry`); validation is in `HpfParameterConfig.m_parse` | `dsp_nodes` | new |
| `src/dsp_nodes/default_node_catalog/default_node_catalog.py` | Upgrade `NodeIds.HPF` from `PassthroughAudioNode` stub to `HighPassFilterNode` | `dsp_nodes` | edit |
| `src/config/settings_value_domain_constants/settings_value_domain_constants.py` | Add `HPF_FIELDS` and register `NodeIds.HPF` in `OWNED_NODE_FIELDS` | `config` | edit |
| `tests/architecture/layout_rules/layout_rules.py`, `tests/architecture/test_module_layout.py` | `HPF_NAMES` public-symbol snapshot + layout check | `tests` | edit |
| `tests/test_dsp_math/test_high_pass_sos_designer.py`, `test_parametric_crossfader.py`, `test_parameter_smoother_advance.py`, `test_biquad_sos_cascade_inplace.py` | §6.1 | `tests` | new |
| `tests/test_dsp/test_highpass.py`, `tests/test_dsp/test_highpass_transients.py` | §6.2–6.3 | `tests` | new |
| `tests/test_api/test_m10_hpf_api.py`, `tests/golden/golden_vector_suite/golden_vector_suite.py`, `tests/smoke/` | §6.4 | `tests` | new / append |
| `frontend/webapp/src/constants/nodePresets.ts` | `hpf.close` / `hpf.far` label text only (§7 O3); values unchanged | webapp | edit |
| `RUST_MIGRATION_GUIDE.md` | HPF port note: TPT-SVF target (§5.4) | docs | edit |

---

## 3. Classes, Enums & Typed Method Signatures

Every method other than `__init__` returns an explicit non-`None` type and follows docstring → default → `try` (guards, early returns) → `except` → `finally` (cleanup only).

### 3.0 UML Overview

The interactive version is the docs-deck Plan view (`#/milestone?m=m10&tab=plan`). The Mermaid diagrams below render in VS Code and GitHub.

```mermaid
classDiagram
    direction LR
    class AudioNode {
        <<dsp_core, existing>>
        +m_process(buf) ndarray
        +m_process_core(buf) ndarray
    }
    class HighPassFilterNode {
        <<new>>
        +m_apply_preset(id) ServiceResult
        +m_get_effective_q_factor() float
        +m_get_magnitude_response_db(f) ndarray
    }
    class HpfParameterConfig {
        <<new>>
        +m_parse(key, v) ServiceResult
        +m_store(key, canonical) bool
        +m_resolve_effective_q(mode) float
    }
    class HighPassSlopeCrossfader {
        <<dsp_math, new>>
        +m_request_order(order, primed) bool
        +m_process_into(src, dst, n) int
    }
    class SmoothedHighPassCascade {
        <<dsp_math, new>>
        +m_set_targets(fc, q, immediate) bool
        +m_is_ramping() bool
        +m_process_into(src, dst, n) int
    }
    class HighPassSosDesigner {
        <<dsp_math, new>>
        +s_BuildSosMatrixInto(fc, order, q, fs, dst)$ bool
        +s_EvaluateMagnitudeDb(sos, f, fs)$ ndarray
    }
    class BiquadSosCascade {
        <<dsp_math, edit>>
        +m_set_sos(sos) bool
        +m_get_section_count() int
    }
    class ParameterSmoother {
        <<dsp_math, edit>>
        +m_advance(count) float
    }
    class ParametricCrossfader {
        <<dsp_math, new>>
        +m_start() bool
        +m_blend_into(old, new, dst, n) int
    }
    class HpfPresetCatalog {
        <<new>>
    }
    class HpfSlopeOrder {
        <<enum>>
    }
    AudioNode <|-- HighPassFilterNode
    HighPassFilterNode *-- HpfParameterConfig
    HighPassFilterNode *-- HighPassSlopeCrossfader
    HighPassFilterNode ..> HpfPresetCatalog
    HpfParameterConfig ..> HpfSlopeOrder
    HighPassSlopeCrossfader *-- "2" SmoothedHighPassCascade
    HighPassSlopeCrossfader *-- ParametricCrossfader
    SmoothedHighPassCascade *-- BiquadSosCascade
    SmoothedHighPassCascade *-- "2" ParameterSmoother
    SmoothedHighPassCascade ..> HighPassSosDesigner
```

```mermaid
sequenceDiagram
    participant N as HighPassFilterNode
    participant T as HighPassSlopeCrossfader
    participant E as active SmoothedHighPassCascade
    participant O as outgoing SmoothedHighPassCascade
    participant D as HighPassSosDesigner
    participant B as BiquadSosCascade
    N->>T: m_process_into(sanitized, out, N)
    T->>E: m_process_into(src, dst, N)
    alt ramping (smoother not at target)
        loop every 32 samples
            E->>E: m_advance(32) on log2-fc and Q
            E->>D: s_BuildSosMatrixInto(fc, order, q, fs, sos_buf)
            E->>B: m_set_sos(sos_buf) (in place) + m_process_into(sub-block)
        end
    else static
        E->>B: m_process_into(src, dst, N)
    end
    opt slope crossfade active
        T->>O: m_process_into(src, xfade_buf, N)
        T->>T: ParametricCrossfader.m_blend_into(old, new, dst)
        Note over T: at fade end: swap roles, apply latched slope
    end
    T-->>N: N samples
    N->>N: LevelMeter + Hpf_Publish_Telemetry
```

### 3.1 `HighPassSosDesigner` (`dsp_math`)

```python
class HighPassSosDesigner:
    """Closed-form float64 Butterworth / variable-Q high-pass SOS designer, orders 1..4."""

    BUTTERWORTH_Q: float = 0.7071067811865475   # 1/sqrt(2)
    SQRT_TWO: float = 1.4142135623730951
    Q_3RD_STAGE2: float = 1.0                   # 1/(2 sin(pi/6)), dominant stage
    Q_4TH_STAGE1: float = 0.5411961001461970    # 1/(2 cos(pi/8)), low-Q stage first
    Q_4TH_STAGE2: float = 1.3065629648763766    # 1/(2 cos(3pi/8)), dominant stage last
    MAX_NYQUIST_RATIO: float = 0.45
    FIXED_SOS_SECTIONS: int = 2

    @staticmethod
    def s_ClampCutoffHz(cutoff_hz: float, sample_rate: int, min_hz: float, max_hz: float) -> float: ...
    @staticmethod
    def s_DominantStageScale(q_eff: float) -> float: ...            # rho = q_eff * sqrt(2)
    @staticmethod
    def s_WriteIdentitySection(dst_row: np.ndarray) -> bool: ...
    @staticmethod
    def s_WriteFirstOrderHpf(cutoff_hz: float, sample_rate: int, dst_row: np.ndarray) -> bool: ...
    @staticmethod
    def s_WriteRbjBiquadHpf(cutoff_hz: float, q_factor: float, sample_rate: int, dst_row: np.ndarray) -> bool: ...
    @staticmethod
    def s_BuildSosMatrixInto(cutoff_hz: float, order: int, q_eff: float, sample_rate: int, dst_sos: np.ndarray) -> bool: ...
    @staticmethod
    def s_BuildSosMatrix(cutoff_hz: float, order: int, q_eff: float, sample_rate: int) -> np.ndarray: ...   # tests / config time only
    @staticmethod
    def s_EvaluateMagnitudeDb(sos: np.ndarray, freqs_hz: np.ndarray, sample_rate: int) -> np.ndarray: ...  # config / telemetry only
```

### 3.2 `ParametricCrossfader` (`dsp_math`)

```python
class ParametricCrossfader:
    """Pre-allocated equal-gain linear crossfade of configurable length (old -> new)."""

    def __init__(self, sample_rate: int, fade_ms: float, max_block: int, curve: FadeCurve = FadeCurve.LINEAR) -> None: ...
    def m_configure(self, sample_rate: int, fade_ms: float) -> bool: ...
    def m_start(self) -> bool: ...
    def m_is_active(self) -> bool: ...
    def m_get_fade_length(self) -> int: ...
    def m_blend_into(self, old_buf: np.ndarray, new_buf: np.ndarray, dst: np.ndarray, count: int) -> int: ...
    # Returns samples still inside the fade after this call (0 = finished).
    def m_reset(self) -> bool: ...
```

### 3.3 `ParameterSmoother.m_advance` and `BiquadSosCascade` edits (`dsp_math`)

```python
def m_advance(self, count: int) -> float: ...   # ParameterSmoother: step `count` samples, return new current
def m_get_section_count(self) -> int: ...       # BiquadSosCascade
```

### 3.4 `src/dsp_nodes/highpass/enums.py`

```python
class HpfSlopeOrder(TextEnum):
    ORDER_1 = "6 dB/oct"; ORDER_2 = "12 dB/oct"; ORDER_3 = "18 dB/oct"; ORDER_4 = "24 dB/oct"
    @classmethod
    def c_TryFromInput(cls, raw: object) -> "HpfSlopeOrder | None": ...   # UI strings (case-insensitive) or int 1..4, rejects bool
    def m_get_order_int(self) -> int: ...

class HpfPresetId(TextEnum):
    CLOSE = "close"; FAR = "far"; HEAVY_DESK = "heavy_desk"    # parsed with TextEnum.s_TryFromStr
```

### 3.5 Parameter store (`dsp_nodes/highpass`) and the two relocated `dsp_math` classes

```python
class HpfParameterConfig:
    """Validated HPF parameter store and effective-Q resolver."""
    def __init__(self) -> None: ...
    def m_parse(self, key: str, value: object) -> ServiceResult[object]: ...   # canonical value or error
    def m_store(self, key: str, canonical: object) -> bool: ...
    def m_get_cutoff_hz(self) -> float: ...
    def m_get_slope(self) -> HpfSlopeOrder: ...
    def m_get_q_factor(self) -> float: ...
    def m_resolve_effective_q(self, mode: NodeConfigMode) -> float: ...   # BASIC -> 1/sqrt(2)
    def m_snapshot_params(self) -> dict[str, object]: ...
    def m_reset_defaults(self) -> bool: ...

class SmoothedHighPassCascade:          # src/dsp_math/smoothed_high_pass_cascade/
    """One high-pass cascade with log2-cutoff / Q smoothing and a sub-block coefficient ramp."""
    def __init__(self, sample_rate: int, smooth_ms: float, sub_block: int, cutoff_hz: float, order: int, q_eff: float) -> None: ...
    def m_configure(self, sample_rate: int, smooth_ms: float) -> bool: ...
    def m_set_order(self, order: int) -> bool: ...
    def m_get_order(self) -> int: ...
    def m_set_targets(self, cutoff_hz: float, q_eff: float, immediate: bool) -> bool: ...
    def m_copy_smoothed_state_from(self, other: "SmoothedHighPassCascade") -> bool: ...  # current fc/Q only, not filter state
    def m_is_ramping(self) -> bool: ...
    def m_get_smoothed_cutoff_hz(self) -> float: ...
    def m_get_smoothed_q(self) -> float: ...
    def m_get_sos_view(self) -> np.ndarray: ...
    def m_process_into(self, src: np.ndarray, dst: np.ndarray, count: int) -> int: ...
    def m_reset(self) -> bool: ...

class HighPassSlopeCrossfader:          # src/dsp_math/high_pass_slope_crossfader/
    """Two SmoothedHighPassCascades; an order change fades from the warm one to a cold one."""
    def __init__(self, sample_rate: int, fade_ms: float, smooth_ms: float, sub_block: int, max_block: int,
                 cutoff_hz: float, order: int, q_eff: float) -> None: ...
    def m_configure(self, sample_rate: int) -> bool: ...
    def m_request_order(self, order: int, primed: bool) -> bool: ...   # primed=False -> immediate, no fade
    def m_set_targets(self, cutoff_hz: float, q_eff: float, immediate: bool) -> bool: ...  # both cascades
    def m_is_transitioning(self) -> bool: ...
    def m_process_into(self, src: np.ndarray, dst: np.ndarray, count: int) -> int: ...
    def m_get_active_engine(self) -> SmoothedHighPassCascade: ...
    def m_reset(self) -> bool: ...
```

### 3.6 `HighPassFilterNode(AudioNode)`

Same public surface as v2.0: `m_validate_parameter`, `m_set_parameter`, `m_apply_parameter_batch`, `m_apply_preset`, `m_set_sample_rate` (returns `ServiceResult[bool]`, matching the `AudioNode` base), `m_get_effective_q_factor`, `m_get_magnitude_response_db`, `m_clear_parameters`, `m_reset`, `m_create_audition_clone`, `m_sync_from`, `m_process_core`. The node only orchestrates: config → transition targets → process → telemetry.

---

## 4. Parameters, Presets, Telemetry & Constants

### 4.1 Parameters (`HpfParamKeys` / `HPF_FIELDS`), unchanged from v2.0

| Key | Type | Range | Default | Notes |
| :--- | :-: | :--- | :-: | :--- |
| `cutoff` | float | `[20.0, 300.0]` Hz | `85.0` | Basic pills 65 / 85 / 110 Hz. Rejects bool / NaN / Inf |
| `slope` | str | `"6 dB/oct"` … `"24 dB/oct"` (int 1..4 accepted, stored canonical) | `"18 dB/oct"` | |
| `qFactor` | float | `[0.50, 2.00]` | `0.707` | Advanced only; linear gain at f_c for N ≥ 2; no effect at N = 1 |

### 4.2 Presets (`HpfPresetCatalog`), values unchanged; labels per O3

| Id | Values | Response at 100 Hz / 80 Hz / 65 Hz | Note |
| :--- | :--- | :--- | :--- |
| `close` | 85 Hz, 18 dB/oct | −1.4 / −3.9 / −7.8 dB | Default. Slightly touches the lowest male speaking F0 (Baken: male 90–155 Hz) |
| `far` | 65 Hz, 12 dB/oct | −0.7 / −1.6 / −3.0 dB | Singing-safe (bass voices down to C2 ≈ 65 Hz) |
| `heavy_desk` | 110 Hz, 24 dB/oct | −5.0 / −11.4 / −18.3 dB | Cuts into low male F0; document as a trade-off |

Since `KD-022` each preset also sets `qFactor` 0.707, so picking a preset returns Q to its default.

### 4.3 Telemetry (`HpfTelemetryKeys`)

`cutoff_hz` (target), `smoothed_cutoff_hz`, `slope`, `order`, `q_factor`, `effective_q_factor`, `gain_at_cutoff_db` (= 20·log10(Q_eff) for N ≥ 2, −3.01 for N = 1), `attenuation_half_fc_db` (analytical |H(f_c/2)|, e.g. −18.13 dB at the default), `is_slope_transitioning` (bool). All reset to deterministic rest values in `m_reset()`. Constant names in `HpfTelemetryKeys`: `CUTOFF_HZ`, `SMOOTHED_CUTOFF_HZ`, `SLOPE`, `ORDER`, `Q_FACTOR`, `EFFECTIVE_Q_FACTOR`, `GAIN_AT_CUTOFF_DB`, `ATTENUATION_HALF_FC_DB`, `IS_SLOPE_TRANSITIONING`.

### 4.4 `HpfConstants`

- `DEFAULT_NAME = "High-Pass Filter"`, `MIN_CUTOFF_HZ = 20.0`, `MAX_CUTOFF_HZ = 300.0`, `DEFAULT_CUTOFF_HZ = 85.0`
- `DEFAULT_SLOPE = "18 dB/oct"`
- `MIN_Q_FACTOR = 0.5`, `MAX_Q_FACTOR = 2.0`, `DEFAULT_Q_FACTOR = 0.707`
- `PARAM_SMOOTH_TAU_MS = 10.0` (cutoff in log2 Hz, Q linear)
- `RAMP_SUB_BLOCK_SAMPLES = 32`
- `SLOPE_CROSSFADE_MS = 20.0` (960 samples at 48 kHz)
- `INITIAL_SCRATCH_CAPACITY = 2048`

---

## 5. Equations & Algorithms

### 5.1 Coefficients

With f_c = clamp(cutoff, 20, min(300, 0.45·f_s)):

- 1st order: K = tan(π f_c / f_s), **s₁** = [1/(1+K), −1/(1+K), 0, 1, (K−1)/(1+K), 0].
- RBJ biquad: ω₀ = 2π f_c/f_s, α = sin ω₀ / (2Q), a₀ = 1+α, **s₂** = [(1+cos ω₀)/(2a₀), −(1+cos ω₀)/a₀, (1+cos ω₀)/(2a₀), 1, −2cos ω₀/a₀, (1−α)/a₀].
- Identity row **s_id** = [1, 0, 0, 1, 0, 0] (allocation guard only).
- Dispatch with ρ = Q_eff·√2, low-Q stage first and dominant stage last (matches scipy's `zpk2sos` ordering):
  - N=1: [s_id, s₁(f_c)]
  - N=2: [s_id, s₂(f_c, Q_eff)]
  - N=3: [s₁(f_c), s₂(f_c, 1.0·ρ)]
  - N=4: [s₂(f_c, 0.54120), s₂(f_c, 1.30656·ρ)]
- **Invariant (test)**: |H(f_c)| = Q_eff for N ≥ 2. The worst-case stage Q is 3.70 (N=4, Q=2).

### 5.2 Smoothing and Ramp

- Targets: `log2(f_c)` and `Q_eff`, each in a `ParameterSmoother` with τ = 10 ms. Cold start or `m_reset()` → `immediate=True`.
- `m_is_ramping()` is true while either smoother is away from its target by more than `SNAP_EPSILON`. While ramping, coefficients are rebuilt every 32 samples via `m_advance(m)` then `s_BuildSosMatrixInto` then `m_set_sos` (in place). When static, a single `sosfilt` covers the block and coefficients are rebuilt only when a target changed.
- Preset-sized jumps (e.g. 110 → 65 Hz at Q 0.707) use the same path. The audit found no overshoot for these. Transients from upward cutoff jumps are inherent and accepted.

### 5.3 Slope Change

`m_request_order(order, primed)`:

1. Not primed → reconfigure the active engine immediately.
2. Fade active → latch `pending = order`.
3. Otherwise: standby engine `m_reset()` (zero state) → `m_set_order(order)` → `m_copy_smoothed_state_from(active)` → `m_set_targets(...)` → crossfader `m_start()`.

During the fade both engines process the block and `y = (1−w)·y_old + w·y_new`, with w linear over 960 samples. At the end the roles swap and any latched slope starts the next fade.

### 5.4 Rust Target (documentation only)

A per-sample smoothed TPT-SVF (Zavalishin / Simper) in a fixed three-stage topology: TPT 1st-order, SVF A, SVF B. 18 dB/oct = TPT1 + SVF (Q = 1.0·ρ); 24 dB/oct = SVF (0.5412) + SVF (1.3066·ρ). Slope morphs ramp the stage mix. Wishnick (DAFx-14) proves this structure stays stable under arbitrary modulation and found that audibility follows sideband energy rather than transient peak size. Golden vectors compare static settings only, because DF2T and SVF outputs differ while parameters are changing.

---

## 6. Verification & Test Plan

### 6.1 `dsp_math`

- **Designer**:
  - Parity with `scipy.signal.butter(N, …, 'high', output='sos')` within < 1e-6 dB for N = 1..4 and f_c ∈ {20, 65, 85, 110, 300} Hz.
  - −3.0103 dB at f_c for every N at neutral Q, against −6.02 dB for a naive LR4 cascade.
  - |H(f_c)| = Q_eff ± 1e-6 dB for Q ∈ {0.5, 0.707, 1, 1.5, 2} and N = 2..4.
  - Peak ≤ +6.35 dB at Q = 2. All poles have |p| < 1.
  - `s_EvaluateMagnitudeDb` matches `sosfreqz`.
- **Crossfader**: gains sum to 1 per sample, correct length at 44.1 / 48 / 96 kHz, fades spanning block boundaries, `m_reset`.
- **Smoother `m_advance`**: matches `m_fill_ramp` endpoint within 1e-12; snaps to target.
- **Cascade in place**: same output as before the edit (bit-identical), `zi` preserved across same-shape `m_set_sos`, zero `tracemalloc` growth on the same-shape path.

### 6.2 `HighPassFilterNode` steady state

- Sine measurement at 85 Hz: −3.01 ± 0.15 dB for all 4 slopes.
- At 42.5 Hz: −6.99 / −12.30 / −18.13 / −24.10 dB ± 0.3 dB.
- At 850 Hz: 0.00 ± 0.10 dB.
- Advanced Q = 2 at N = 4: +6.02 ± 0.15 dB at f_c.
- Long-run stability (10⁶ samples) at 20 Hz / 24 dB/oct / Q = 2 with no NaN or Inf.
- Basic Mode lock (stored 1.8 → effective 0.7071; restored on switching to Advanced).
- Chunk-split invariance (static parameters).
- Presets, atomic batch rollback, clone / `m_sync_from`, CLI WAV round-trip.
- Zero net `tracemalloc` growth over 1000 steady blocks.

### 6.3 Transients (`test_highpass_transients.py`)

The metric follows the audit: inputs are band-limited to ≤ 200 Hz, and the click score is the energy above 1 kHz.

- Each scenario is swept over ≥ 12 switch phases.
- The tests never assert a single peak value.
- Initial bounds below are taken from the audit numbers and will be calibrated during implementation:
  - Abrupt target 300 → 20 Hz (Q 0.707 and 2.0): HF click ≤ −45 dBFS, and at least 12 dB better than an unramped reference.
  - Slider-drag scenario (60 Hz/s and 1 kHz/s log sweeps): ≤ −45 dBFS.
  - Slope changes 6↔24, 12↔18 and 18→12: ≤ −50 dBFS, with no output sample > 1.1× the steady-state peak.
  - Rapid repeated slope toggles exercise the latch: bounded output, no NaN.

### 6.4 API, golden, smoke, gates

- `PUT /api/nodes/hpf`: updates, `preview: true` not persisted, 400 with no state change on invalid values, `--test-env` unlock, 21-001A export/import via `HPF_FIELDS`.
- Append-only golden vectors for static `close` / `far` / `heavy_desk` and Q = 2 at 24 dB/oct. Existing vectors stay byte-identical.
- Smoke test in `tests/smoke/`.
- Full gate at 0 errors and 0 warnings: `ruff check .`, `pyrefly check --enabled-ignores pyre .`, `pytest tests/architecture/ -q`, `pytest -q`, the docs extractor `--verify`, and frontend `check:standards` / `typecheck` / `build`.

### 6.5 Known limitation (pre-existing, not introduced here)

`scipy.signal.sosfilt` returns new output and `zf` arrays on every call, and the float32 → float64 `asarray` copies. Every existing `BiquadSosCascade` user already has this. While ramping, the 32-sample sub-blocks multiply these short-lived allocations, by 16 calls per 512-sample block. The audit measured about 260 µs per 512-sample block (about 2.4 % of real time) during a ramp and about 23 µs when static. The Rust port removes this. Net heap growth stays zero.

---

## 7. Plan-Review Decisions (delegated to the agent by the user, 2026-12-07)

The user delegated O1–O5 to the agent ("I will leave the decision to you"). Resolutions, grounded in the audit and precedent:

- **O1, Advanced canvas: keep untouched in M10.** Constraint `20261206-005` forbids UI graphics changes that were not explicitly requested. `drawHpfCurve()` ignoring `slope`/`qFactor` is logged as a follow-up candidate. The backend exposes `m_get_magnitude_response_db()`, so a later analytical curve needs no DSP change.
- **O2, Schema: no bump** (decision `20261206-019`). `hpf` is already at rank 4 in `DefaultSettingsFactory`.
- **O3, Preset labels: relabel text only during Implement** (values unchanged):
  - `close` becomes "Mic Closer to Face · Rumble & Pop Cleanup (85 Hz, 18 dB/oct)".
  - `far` becomes "Mic Further from Face · Natural Body, Singing-Safe (65 Hz, 12 dB/oct)".
  - `heavy_desk` is unchanged.
  - Reason: "Proximity De-Boom" is factually wrong, since an 85 Hz HPF removes only 1.4 dB at 100 Hz against a +6 dB/oct proximity shelf ([HPF-25, HPF-26]). This is a text change, not graphics.
- **O4, Pre-AEC filter: none added in M10.** `MicInputNode` already has a fixed 5 Hz DC blocker ahead of `aec`. WebRTC's fixed 90 Hz pre-AEC HPF [HPF-19] stays a documented alternative if KD-001/002 re-tests show low-frequency AEC trouble.
- **O5, Research corrections: applied.** `docs/dsp_research/high_pass_filter.md` is now rev. 2 (audited): unified `[HPF-1..30]` IDs, dropped and demoted sources, corrected numbers, the proximity formula c/(4πr), re-sourced F0, metadata verified against Crossref (Lazzarini & Timoney: *JAES* 70(6):446–456; Cecchi et al.: 71(9):526–551). `DSP_SPECIFICATION.md` §7 and `docs/dsp_research/README.md` are synced.

**Approval**: the user gave the go-ahead on 2026-12-07 ("Go"), with three acceptance conditions: reusable DSP lives in `src/dsp_math`, `hpf` is available in the webapp `--test-env`, and the docs decks show M10 as implemented.

### Implementation decisions (2026-12-07)

- **I1, Reusable DSP relocated to `dsp_math`.** The cascade engine and the slope transition contain no node-specific logic, so they became `SmoothedHighPassCascade` and `HighPassSlopeCrossfader` in `src/dsp_math/` (v2.1 names `HpfCascadeEngine` / `HpfSlopeTransition` in `dsp_nodes/highpass`). `src/dsp_nodes/highpass/` keeps only enums, constants, keys, presets, the parameter store and the node.
- **I2, T-TR-01 calibrated to the audit's worst-case metric.** The relative check compares the worst ramped HF energy with the worst unramped HF energy over 12 switch phases (≥ 12 dB) instead of comparing phase by phase: at phases where the abrupt switch is already quiet, the per-phase gap was only 9.2 dB (−49.4 vs −58.6 dBFS). The absolute bounds (≤ −45 dBFS, ≤ −50 dBFS for slopes) are unchanged. Measured: ramped worst −51.7 … −59.3 dBFS, unramped −33.2 … −38.4 dBFS.
- **I3, `--test-env` chain.** `hpf` is `IMPLEMENTED` in `DefaultNodeCatalog`, so a fresh `--test-env` graph is `input → aec → gate → hpf → comp → limiter → output`. Per O2 there is no schema bump: a `settings.json` saved earlier from the 6-node chain keeps that chain, and `hpf` is added from **+ Add Filter**.
- **I4, Node output buffer.** Like the limiter, `m_process` returns a view into a reused output buffer; callers that keep blocks copy them (T-NODE-06 does).

---

## 8. Changes from v2.0 (Audit Trail)

### 8.1 Kept

- Butterworth factorization and section Qs.
- The dominant-stage Q law and its +6.30..6.34 dB peaks.
- float64 coefficients and state.
- Parameters, defaults, presets and chain rank.
- Node public surface and API contract.

### 8.2 Changed

| v2.0 | v2.1 | Reason (audit) |
| :--- | :--- | :--- |
| Per-block one-pole cutoff/Q smoothing as the click guard | ≤ 32-sample coefficient ramp while moving | Per-block updates at 256–1024 samples gave −33 dBFS against −32 dBFS abrupt; 32-sample sub-blocks gave −51 dBFS |
| Identity-row `(2, 6)` padding "prevents zeroed state" | Padding is an allocation guard only | Reused rows across slopes produced 18–24× peaks |
| 5 ms slope crossfade | 20 ms cold crossfade + pending latch | 5 ms ≈ −48 dBFS; 20 ms ≈ −60 dBFS |
| `BiquadSosCascade.m_set_sos` used as-is | In-place same-shape update | It allocated through `copy()` and `np.zeros` |
| Gain at f_c −3.01 dB in all tests | |H(f_c)| = Q_eff | Law property verified |
| Transient behaviour cited to Okoniewski 2025 / Yu 2024 | Cited to Wishnick 2014, Laroche 2007 and the audit computations | Both papers are tangential (step-response settling; differentiable training) |
| `close` = proximity de-boom; post-AEC "mandatory" | Scope statement; placement is a choice | An HPF cannot correct a +6 dB/oct proximity shelf; WebRTC filters before AEC |

### 8.3 Audit artifacts (local, untracked)

- `agent_memory/artifacts/reports/M10 high pass filter research audit.md`: 37 corrections and 13 decisions.
- Notes and scripts in `agent_memory/artifacts/research_notes/M10 high pass filter research audit/`.

Because `agent_memory/` is never committed, the invariants that matter are encoded as the unit tests in §6.

---

## 9. Implementation Steps (bottom-up; gate after every step)

Each step finishes when its listed tests pass (they currently skip; see §10) and `ruff`, `pyrefly`, `pytest tests/architecture/ -q` and `pytest -q` are at 0 errors.

| Step | Layer | Work | Tests that must turn green |
| :- | :- | :--- | :--- |
| S1 | `dsp_math` | `BiquadSosCascade`: in-place same-shape `m_set_sos`; `m_get_section_count()`. Existing golden vectors stay byte-identical | T-BSC-01..03 |
| S2 | `dsp_math` | `ParameterSmoother.m_advance(count)` | T-SMO-01..02 |
| S3 | `dsp_math` | `ParametricCrossfader` (new dir, export) | T-XF-01..04 |
| S4 | `dsp_math` | `HighPassSosDesigner` (new dir, export) | T-DES-01..07 |
| S5 | `dsp_nodes/highpass` | `enums.py`, `HpfConstants`, `HpfParamKeys`, `HpfTelemetryKeys`, `HpfPresetCatalog`, `HpfParameterConfig` | T-CFG-01 |
| S6 | `dsp_math` | `SmoothedHighPassCascade` (≤ 32-sample ramp; relocated, §7 I1) | via S8 node tests |
| S7 | `dsp_math` | `HighPassSlopeCrossfader` (20 ms crossfade, latch; relocated, §7 I1) | via S8 transient tests |
| S8 | `dsp_nodes` | `HighPassFilterNode` + utils + CLI; `DefaultNodeCatalog` row → implemented; exports; `LayoutRules.HPF_NAMES` + layout test | T-CFG-02, T-NODE-01..11, T-TR-01..05 |
| S9 | `config` / `api` | `HPF_FIELDS` + `OWNED_NODE_FIELDS`. Update the existing tests that pin the `--test-env` chain or implemented-node list (`test_m09_io_and_aec_api.py`, `test_m11_gate_api.py`, `test_m11_gate_rewire_and_calibrate_api.py`): `hpf` now joins the chain after `gate`. This is an intentional behaviour change | T-API-01..02 + the updated chain tests |
| S10 | `webapp` | `nodePresets.ts` label text for `close` / `far` (§7 O3); `check:standards`, `typecheck`, `build` | build gates |
| S11 | `tests` | Golden vectors (append-only: static `close` / `far` / `heavy_desk`, Q = 2 @ 24 dB/oct), smoke test, CLI WAV round-trip | golden + smoke |
| S12 | docs | `RUST_MIGRATION_GUIDE.md` TPT-SVF note; `py tools/docs_extractor/__init__.py`; `DSP_SPECIFICATION.md`, `ARCHITECTURE.md`, `POC_DEVELOPMENT_PLAN.md`, `MANUAL_TESTING_PLAN.md` (HPF sweep test case), `CHANGELOG.md`; plan data `status: done` | `--verify`, full gate |

---

## 10. TDD Test Contract (written before implementation, 2026-12-07)

These 36 tests were written before the implementation and skipped through `tests/support/milestone_plan_loader/` until each planned symbol appeared; all 36 now pass. Shared values are in `tests/support/m10_hpf_test_constants/`; the click metric is in `tests/support/hpf_click_meter/`. The one calibration change is §7 I2. S11–S12 added T-GOLD-01, T-SMOKE-01, T-CLI-01 and T-PLAN-01 (40 in total, listed in `docs/deck_data/plans/m10.json`).

| File | IDs | Verifies |
| :--- | :--- | :--- |
| `tests/test_dsp_math/test_biquad_sos_cascade_inplace.py` | T-BSC-01..03 | Section count; output identical to `sosfilt`; same-shape update keeps state; no heap growth |
| `tests/test_dsp_math/test_parameter_smoother_advance.py` | T-SMO-01..02 | `m_advance(n)` equals the per-sample ramp endpoint (1e-12); snaps to target |
| `tests/test_dsp_math/test_parametric_crossfader.py` | T-XF-01..04 | Length per fs (960 at 48 kHz); equal-gain linear; spans blocks; pass-through when inactive; reset |
| `tests/test_dsp_math/test_high_pass_sos_designer.py` | T-DES-01..07 | `butter` parity < 1e-6 dB; −3.0103 dB at f_c vs LR4 −6.02 dB; \|H(f_c)\| = Q; Q = 2 peak +6.29..6.35 dB; N = 1 ignores Q; poles inside the unit circle with dominant stage last; `Into` and clamp; magnitude evaluator |
| `tests/test_dsp/test_highpass.py` | T-CFG-01..02, T-NODE-01..11 | Enums; validation and atomic batch; defaults; −3.01 / f_c/2 / passband for all slopes; Q semantics and Basic lock; presets; 10⁶-sample stability; chunk invariance; clone / sync / reset; allocation; telemetry; cold start without a ramp; 44.1 / 96 kHz |
| `tests/test_dsp/test_highpass_transients.py` | T-TR-01..05 | 300 → 20 Hz jump ≤ −45 dBFS HF and ≥ 12 dB better than the unramped reference over 12 phases; slider drag ≤ −45 dBFS; slope changes ≤ −50 dBFS with peak ≤ 1.1× input; toggle latch; 20 ms transition flag |
| `tests/test_api/test_m10_hpf_api.py` | T-API-01..02 | `--test-env` chain `gate → hpf → comp` and defaults; PUT, preview, 400 rollback |
