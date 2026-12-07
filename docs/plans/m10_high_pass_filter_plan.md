# M10 Plan v2.0: Butterworth & Variable-Q High-Pass Filter (`hpf`) — Refactored-Codebase Edition

> **Status: Plan review (not approved for implementation).** This plan supersedes [`_legacy/phase3_plan.html#m10-highpass`](./_legacy/phase3_plan.html) (v1), rewrites every module path, class directory, and Extended Hungarian signature for the refactored one-class-per-directory repository, and incorporates the time-varying stability guards discovered during M10 literature & numerical verification.
> **Research Dossier**: [`../dsp_research/high_pass_filter.md`](../dsp_research/high_pass_filter.md) (`[HPF-1]` .. `[HPF-17]`: Butterworth 1930, Bristow-Johnson W3C Audio EQ Cookbook 2021, Välimäki & Reiss 2016, Linkwitz 1976, Okoniewski & Piskorowski 2025, Simper 2013/2016 TPT-SVF, Lazzarini & Timoney 2022, Cardarilli et al. 2023, Shiota et al. 2015/2016, Abkarian et al. 2020, Kim et al. 2022, Mirabilii & Habets 2018, Shure / DPA / FabFilter).

---

## 0. Requirement Recap & Pipeline Role

`HighPassFilterNode` (`NodeIds.HPF = "hpf"`) sits at rank `4` of the canonical vocal chain (`input -> aec -> gate -> denoise -> hpf -> comp -> eq -> limiter -> output`) — **downstream of `aec`** (so linear speaker echo cancellation sees an unrotated phase path) and **upstream of `comp`, `eq`, and `limiter`** (stripping sub-audible desk thumps, HVAC rumble, directional proximity boom, and `20–100 ms` sub-60 Hz vocal plosive breath jets before dynamics detection, while `PeakLimiterNode` catches any minimum-phase crest-factor peak rotation downstream).

- **Zero algorithmic buffering latency**: $0\text{ samples}$ (`0.00 ms`), zero heap allocations in `m_process_core()`, and `float64` internal coefficients + Direct Form II Transposed (DF2T) state registers (`BiquadSosCascade`) casting cleanly to `float32` mono output.
- **Four UI slopes (`6 / 12 / 18 / 24 dB/oct`) with exact `-3.0103 dB` Butterworth factorization** at neutral $Q = 1/\sqrt{2}$ (avoiding the `-6.02 dB` Linkwitz-Riley $LR_4$ droop caused by cascading two identical $Q = 0.7071$ biquads).
- **Mode-aware `qFactor` (`0.50–2.00`)**: Locked to exact $Q_{\text{BW}} = 1/\sqrt{2}$ in **Basic Mode**; scales only the dominant (highest-$Q$) complex pole stage in **Advanced Mode** so peak resonance at $Q = 2.0$ remains uniform and bounded (`+6.30 .. +6.34 dB` across orders 2–4).
- **Click-free live sweeps & slope switches**:
  1. **Fixed `(2, 6)` SOS matrix shape**: 1st- and 2nd-order slopes pad row 0 with unity identity `[1.0, 0.0, 0.0, 1.0, 0.0, 0.0]` so `BiquadSosCascade` never encounters a section-count change (`1 <-> 2`) that hard-zeros `__m_zi`.
  2. **Per-block exponential `cutoff` & `qFactor` smoothing (`10.0 ms`)**: Suppresses DF2T state-mismatch spikes on rapid downward slider sweeps (`300 -> 20 Hz`, `[HPF-9, HPF-10]`) while recomputing trig coefficients at most once per block only while converging.
  3. **Dual-cascade `5.0 ms` linear crossfade on `slope` order changes**: Smoothly crossfades from the outgoing cascade to a freshly primed incoming cascade over `round(0.005 * fs)` samples (`240` samples @ `48 kHz`), eliminating order-switch pops during Solo Audition or preset toggles.

---

## 1. Signal Flow & Execution Model

```
audio_buffer (float32, N)
   │
   ├─► ScratchBuffer.s_EnsureCapacity (pre-allocated __m_sanitized_buf, __m_out_buf, __m_xfade_buf)
   ├─► DspUnitConverter.s_SanitizeInto(audio_buffer, __m_sanitized_buf[:N])
   │
   ├─► Per-block parameter convergence check:
   │     target_fc = clamp(cutoff, 20.0, min(300.0, 0.45 * fs))
   │     target_q  = BUTTERWORTH_Q if config_mode == BASIC else clamp(qFactor, 0.5, 2.0)
   │     if |curr_fc - target_fc| > 1e-3 or |curr_q - target_q| > 1e-4:
   │         step curr_fc, curr_q via block one-pole α_blk = exp(-N / (fs * 0.010))
   │         HighPassSosDesigner.s_BuildSosMatrixInto(curr_fc, slope_order, curr_q, fs, __m_sos_buf)
   │         __m_active_cascade.m_set_sos(__m_sos_buf)
   │
   ├─► __m_active_cascade.m_process_into(__m_sanitized_buf[:N], __m_out_buf[:N])
   │
   ├─► [If __m_xfade_remaining > 0 after a slope order change]:
   │     __m_prev_cascade.m_process_into(__m_sanitized_buf[:M], __m_xfade_buf[:M])
   │     blend __m_prev_cascade -> __m_active_cascade linearly over M = min(N, __m_xfade_remaining)
   │
   └─► LevelMeter Peak/RMS + Hpf_Publish_Telemetry(...) ──► return __m_out_buf[:N]
```

---

## 2. File Inventory (Strict One Class Per Directory; Enums Only in `enums.py`)

| Path | Class / Content | Layer | Kind |
| :--- | :--- | :-: | :-: |
| `src/dsp_math/high_pass_sos_designer/__init__.py` | Re-export `HighPassSosDesigner` (0 classes) | `dsp_math` | new |
| `src/dsp_math/high_pass_sos_designer/high_pass_sos_designer.py` | `HighPassSosDesigner` — closed-form `float64` prewarped 1st-order bilinear + 2nd-order RBJ variable-$Q$ Butterworth `(2, 6)` SOS builder & analytical `\|H(f)\|_dB` evaluator ("one home per formula in `src/dsp_math`") | `dsp_math` | new |
| `src/dsp_math/__init__.py` | Export `HighPassSosDesigner` | `dsp_math` | edit |
| `src/dsp_nodes/highpass/__init__.py` | Package exports + CLI `__main__` → `NodeCliRunner.s_Run(HighPassFilterNode, sys.argv[1:], HpfParamKeys)` | `dsp_nodes` | new |
| `src/dsp_nodes/highpass/enums.py` | `HpfSlopeOrder` (`ORDER_1`..`ORDER_4` with `c_TryFromInput`, `m_get_order_int`) & `HpfPresetId` (`CLOSE`, `FAR`, `HEAVY_DESK` with `c_TryFromStr`) | `dsp_nodes` | new |
| `src/dsp_nodes/highpass/hpf_constants/` | `HpfConstants` (§4) | `dsp_nodes` | new |
| `src/dsp_nodes/highpass/hpf_param_keys/` | `HpfParamKeys` (`CUTOFF`, `SLOPE`, `Q_FACTOR`, `ALL_KEYS`) | `dsp_nodes` | new |
| `src/dsp_nodes/highpass/hpf_telemetry_keys/` | `HpfTelemetryKeys` (`CUTOFF_HZ`, `SLOPE`, `ORDER`, `Q_FACTOR`, `EFFECTIVE_Q_FACTOR`, `ATTENUATION_AT_HALF_FC_DB`) | `dsp_nodes` | new |
| `src/dsp_nodes/highpass/hpf_preset_catalog/` | `HpfPresetCatalog` (`close`, `far`, `heavy_desk` matching `frontend/webapp/src/constants/nodePresets.ts` 1:1) | `dsp_nodes` | new |
| `src/dsp_nodes/highpass/high_pass_filter_node/` | `HighPassFilterNode(AudioNode)` + `utils.py` (`Hpf_Validate_Param`, `Hpf_Publish_Telemetry`) | `dsp_nodes` | new |
| `src/dsp_nodes/default_node_catalog/default_node_catalog.py` | Upgrade `NodeIds.HPF` row from `PassthroughAudioNode` (`stub`) to `CatalogEntry(NodeMeta(NodeIds.HPF, HpfConstants.DEFAULT_NAME, impl, 4, False, HpfParamKeys), HighPassFilterNode)` | `dsp_nodes` | edit |
| `src/dsp_nodes/__init__.py` | Re-export `HighPassFilterNode` & HPF public symbols | `dsp_nodes` | edit |
| `src/config/settings_value_domain_constants/settings_value_domain_constants.py` | Add `HPF_FIELDS` (`cutoff`, `slope`, `qFactor`) and register `NodeIds.HPF: HPF_FIELDS` in `OWNED_NODE_FIELDS` | `config` | edit |
| `tests/architecture/layout_rules/layout_rules.py` | Add `HPF_NAMES` public-symbol snapshot (`HpfSlopeOrder`, `HpfPresetId`, `HpfConstants`, `HpfParamKeys`, `HpfTelemetryKeys`, `HpfPresetCatalog`, `HighPassFilterNode`) | `tests` | edit |
| `tests/architecture/test_module_layout.py` | Verify `src/dsp_nodes/highpass` against `LayoutRules.HPF_NAMES` | `tests` | edit |
| `tests/test_dsp_math/test_high_pass_sos_designer.py` | Unit tests for closed-form SOS parity vs. `scipy.signal.butter`, variable-$Q$ peak bounds, Nyquist guard, and analytical `\|H(f)\|_dB` | `tests` | new |
| `tests/test_dsp/test_highpass.py` | Unit tests for `HighPassFilterNode` (`-3.01 dB` cutoff accuracy across all 4 slopes, octave-below roll-off, `20 Hz / Q=2.0` stability, Basic vs. Advanced $Q$ lock, downward sweep & slope-switch click-free bounds, presets, clone/sync, CLI render) | `tests` | new |
| `tests/test_api/test_m10_hpf_api.py` | REST API contract (`PUT /api/nodes/hpf`, `preview: true`, 400 validation rollback, `--test-env` unlock, settings export/import domain roundtrip) | `tests` | new |

---

## 3. Classes, Enums & Typed Method Signatures

Every method (except `__init__`) declares and returns an explicit non-`None` type and wraps its body in `try ... except ... finally` with early guard returns (`AGENTS.md` §5–§7).

### 3.1 `src/dsp_math/high_pass_sos_designer/high_pass_sos_designer.py`

```python
class HighPassSosDesigner:
    """Closed-form float64 bilinear & RBJ High-Pass SOS designer for orders 1..4."""

    BUTTERWORTH_Q: float = 0.7071067811865475      # 1 / sqrt(2)
    Q_3RD_STAGE2: float = 1.0                      # 1 / (2 * sin(pi / 6))
    Q_4TH_STAGE1: float = 0.5411961001461970       # 1 / (2 * cos(pi / 8)) — damped first
    Q_4TH_STAGE2: float = 1.3065629648763766       # 1 / (2 * cos(3 * pi / 8)) — dominant second
    MAX_NYQUIST_RATIO: float = 0.45
    FIXED_SOS_SECTIONS: int = 2

    @staticmethod
    def s_ClampCutoffHz(cutoff_hz: float, sample_rate: int, min_hz: float, max_hz: float) -> float: ...

    @staticmethod
    def s_WriteIdentitySection(dst_row: np.ndarray) -> bool: ...

    @staticmethod
    def s_WriteFirstOrderHpf(cutoff_hz: float, sample_rate: int, dst_row: np.ndarray) -> bool: ...

    @staticmethod
    def s_WriteRbjBiquadHpf(cutoff_hz: float, q_factor: float, sample_rate: int, dst_row: np.ndarray) -> bool: ...

    @staticmethod
    def s_BuildSosMatrixInto(
        cutoff_hz: float,
        order: int,
        q_factor: float,
        sample_rate: int,
        dst_sos: np.ndarray,
    ) -> bool: ...

    @staticmethod
    def s_BuildSosMatrix(
        cutoff_hz: float,
        order: int,
        q_factor: float,
        sample_rate: int,
    ) -> np.ndarray: ...

    @staticmethod
    def s_EvaluateMagnitudeDb(
        sos: np.ndarray,
        freqs_hz: np.ndarray,
        sample_rate: int,
    ) -> np.ndarray: ...
```

### 3.2 `src/dsp_nodes/highpass/enums.py`

```python
class HpfSlopeOrder(Enum):
    """Supported High-Pass filter slope strings matching PanelHpf.vue 1:1."""

    ORDER_1 = "6 dB/oct"
    ORDER_2 = "12 dB/oct"
    ORDER_3 = "18 dB/oct"
    ORDER_4 = "24 dB/oct"

    @classmethod
    def c_TryFromInput(cls, raw: object) -> "HpfSlopeOrder | None": ...
    # Accepts canonical UI strings ("6 dB/oct".."24 dB/oct", case-insensitive) or int orders 1..4 (rejecting bool).

    def m_get_order_int(self) -> int: ...
    # Returns 1, 2, 3, or 4.


class HpfPresetId(Enum):
    """Built-in High-Pass Filter scenario preset identifiers."""

    CLOSE = "close"
    FAR = "far"
    HEAVY_DESK = "heavy_desk"

    @classmethod
    def c_TryFromStr(cls, raw: object) -> "HpfPresetId | None": ...
```

### 3.3 `src/dsp_nodes/highpass/high_pass_filter_node/high_pass_filter_node.py`

```python
class HighPassFilterNode(AudioNode):
    """Real-time 1st-to-4th order Butterworth / variable-Q RBJ High-Pass Filter node."""

    def __init__(
        self,
        node_id: str = NodeIds.HPF,
        name: str = HpfConstants.DEFAULT_NAME,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
    ) -> None: ...

    def m_validate_parameter(self, param_name: str, value: object) -> ServiceResult[bool]: ...
    def m_set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]: ...
    def m_apply_parameter_batch(
        self,
        params: dict[str, object],
        enabled: bool | None = None,
        mode: NodeConfigMode | None = None,
    ) -> ServiceResult[bool]: ...
    def m_apply_preset(self, preset_id: HpfPresetId | str) -> ServiceResult[bool]: ...
    def m_set_sample_rate(self, sample_rate: int) -> bool: ...
    def m_get_effective_q_factor(self) -> float: ...
    def m_get_magnitude_response_db(self, freqs_hz: np.ndarray) -> np.ndarray: ...
    def m_clear_parameters(self) -> bool: ...
    def m_reset(self) -> bool: ...
    def m_create_audition_clone(self) -> AudioNode: ...
    def m_sync_from(self, source: AudioNode) -> bool: ...
    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray: ...
```

---

## 4. Parameters, Presets, Telemetry & Constants

### 4.1 Parameter Contract (`HpfParamKeys` & `SettingsValueDomainConstants.HPF_FIELDS`)

| Key (`HpfParamKeys`) | Type | Valid Range / Domain | Default | Mode Scope | Notes |
| :--- | :---: | :--- | :---: | :---: | :--- |
| **`cutoff`** | `float` (`int \| float`) | `[20.0, 300.0] Hz` | **`85.0`** | Basic & Advanced | Basic pills select `65`, `85`, or `110 Hz`; Advanced slider sweeps `20..300 Hz`. Rejects `bool`/`NaN`/`Inf`. |
| **`slope`** | `str` (`HpfSlopeOrder`) | `"6 dB/oct"` \| `"12 dB/oct"` \| `"18 dB/oct"` \| `"24 dB/oct"` (also accepts `int` `1..4` via `m_set_parameter`, stored as canonical string) | **`"18 dB/oct"`** | Basic & Advanced | Matches `DefaultSettingsFactory.DEFAULT_NODE_PARAMS["hpf"]` and `PanelHpf.vue`. |
| **`qFactor`** | `float` (`int \| float`) | `[0.50, 2.00]` | **`0.707`** | Advanced (stored in both; Basic forces effective $1/\sqrt{2}$) | At `6 dB/oct`, validated and stored without altering the 1st-order real pole. |

### 4.2 Preset Catalog (`HpfPresetCatalog`)

Mirrors `frontend/webapp/src/constants/nodePresets.ts` (`NODE_PRESETS.hpf`) 1:1:
- **`close`**: `{"cutoff": 85.0, "slope": "18 dB/oct", "qFactor": 0.707}` — *Mic Closer to Face · Proximity De-Boom (85 Hz, 18 dB/oct)*.
- **`far`**: `{"cutoff": 65.0, "slope": "12 dB/oct", "qFactor": 0.707}` — *Mic Further from Face · Natural Body (65 Hz, 12 dB/oct)*.
- **`heavy_desk`**: `{"cutoff": 110.0, "slope": "24 dB/oct", "qFactor": 0.707}` — *Heavy Desk Vibrations / AC Rumble (110 Hz, 24 dB/oct)*.

### 4.3 Telemetry Metrics (`HpfTelemetryKeys`)

Published into `self.m_telemetry` on every active block and reset to deterministic rest values in `m_reset()`:
- `cutoff_hz` (`float`): target corner frequency in Hz.
- `slope` (`str`): active `HpfSlopeOrder.value` (`"6 dB/oct"` .. `"24 dB/oct"`).
- `order` (`int`): active integer filter order (`1..4`).
- `q_factor` (`float`): stored user `qFactor` parameter (`0.5..2.0`).
- `effective_q_factor` (`float`): `BUTTERWORTH_Q` in Basic Mode (or `1.0` real-pole convention note / stored effective $Q$), user `qFactor` in Advanced Mode.
- `attenuation_half_fc_db` (`float`): analytical magnitude response $|H(f_c / 2)|_{\text{dB}}$ (e.g. `-18.13 dB` at default `85 Hz, 18 dB/oct`).

### 4.4 Encapsulated Constants (`HpfConstants`)

- `DEFAULT_NAME = "High-Pass Filter"`
- `MIN_CUTOFF_HZ = 20.0`, `MAX_CUTOFF_HZ = 300.0`, `DEFAULT_CUTOFF_HZ = 85.0`
- `BASIC_GENTLE_HZ = 65.0`, `BASIC_STANDARD_HZ = 85.0`, `BASIC_HEAVY_HZ = 110.0`
- `DEFAULT_SLOPE = "18 dB/oct"`
- `MIN_Q_FACTOR = 0.5`, `MAX_Q_FACTOR = 2.0`, `DEFAULT_Q_FACTOR = 0.707`
- `BUTTERWORTH_Q = 0.7071067811865475`
- `PARAM_SMOOTH_TAU_MS = 10.0`, `CUTOFF_EPSILON_HZ = 1e-3`, `Q_EPSILON = 1e-4`
- `SLOPE_CROSSFADE_MS = 5.0`
- `INITIAL_SCRATCH_CAPACITY = 2048`

---

## 5. Mathematical Equations & Algorithms

### 5.1 Fixed `(2, 6)` SOS Construction (`HighPassSosDesigner.s_BuildSosMatrixInto`)

Let $f_c = \operatorname{clamp}(\text{cutoff\_hz}, 20.0, \min(300.0, 0.45 f_s))$ and $\rho_Q = Q_{\text{eff}} / Q_{\text{BW}}$ ($Q_{\text{BW}} = 1/\sqrt{2}$):

1. **Identity Row Helper**: $\mathbf{s}_{\text{id}} = [1, 0, 0, 1, 0, 0]$.
2. **1st-Order Bilinear Row (`s_WriteFirstOrderHpf`)**:
   $$K = \tan\!\left(\frac{\pi f_c}{f_s}\right), \qquad \mathbf{s}_1(f_c) = \left[\frac{1}{1+K}, \; -\frac{1}{1+K}, \; 0, \; 1, \; \frac{K-1}{1+K}, \; 0\right]$$
3. **2nd-Order RBJ Row (`s_WriteRbjBiquadHpf`)**:
   $$\omega_0 = \frac{2\pi f_c}{f_s}, \quad \alpha = \frac{\sin\omega_0}{2Q}, \quad a_0 = 1 + \alpha$$
   $$\mathbf{s}_2(f_c, Q) = \left[\frac{1+\cos\omega_0}{2a_0}, \; -\frac{1+\cos\omega_0}{a_0}, \; \frac{1+\cos\omega_0}{2a_0}, \; 1, \; \frac{-2\cos\omega_0}{a_0}, \; \frac{1-\alpha}{a_0}\right]$$
4. **Order Dispatch (Damped Stage Always First)**:
   - `order == 1` (`6 dB/oct`): `dst_sos[0] = s_id`, `dst_sos[1] = s_1(fc)`.
   - `order == 2` (`12 dB/oct`): `dst_sos[0] = s_id`, `dst_sos[1] = s_2(fc, Q_eff)`.
   - `order == 3` (`18 dB/oct`): `dst_sos[0] = s_1(fc)`, `dst_sos[1] = s_2(fc, 1.0 * ρ_Q)`.
   - `order == 4` (`24 dB/oct`): `dst_sos[0] = s_2(fc, 0.5411961001461970)`, `dst_sos[1] = s_2(fc, 1.3065629648763766 * ρ_Q)`.

### 5.2 Per-Block Parameter Smoothing & Slope-Order Crossfade

- **Cold-start snap**: Before the first audio block is processed (`__m_primed == False`) or immediately after `m_reset()`, `__m_curr_cutoff_hz` and `__m_curr_q` snap directly to target values with zero ramp lag so unit tests and offline CLI WAV renders start at exact target response from sample 0.
- **Live continuous sweep**: Once `__m_primed == True`, changes to `cutoff` or effective $Q$ converge per block via `OnePoleSmoother` factor $\alpha_{\text{blk}} = \exp(-N / (f_s \cdot \tau_{\text{param}}))$ ($\tau_{\text{param}} = 10.0\text{ ms}$), snapping to target once within `CUTOFF_EPSILON_HZ` / `Q_EPSILON`.
- **Live `slope` switch**: When `slope` changes while `__m_primed == True`, the current active cascade and `__m_curr_*` swap into `__m_prev_cascade`, `__m_active_cascade` is configured with the new slope's target SOS matrix (zero-initialized state), and `__m_xfade_total = __m_xfade_remaining = max(1, round(0.005 * fs))` linearly blends outgoing and incoming outputs across the next `5.0 ms` (`y[i] = (1 - w) * y_prev[i] + w * y_new[i]`).

---

## 6. Verification & Test Plan

1. **`tests/test_dsp_math/test_high_pass_sos_designer.py`**:
   - Parity within `< 1e-9 dB` against `scipy.signal.butter(N, fc / (fs/2), btype='high', output='sos')` for $N \in \{1, 2, 3, 4\}$ across $f_c \in \{20, 65, 85, 110, 300\}\text{ Hz}$ at neutral $Q = 1/\sqrt{2}$.
   - Proof that 4th-order holds `-3.0103 dB` at $f_c$ (vs. `-6.0206 dB` naive $LR_4$ cascade).
   - Variable `qFactor` $\in [0.5, 2.0]$ peak resonance bound (`+6.30 .. +6.35 dB` at $Q = 2.0$ across orders 2–4) and unit-disk pole stability ($|p_k| < 1$).
   - `s_EvaluateMagnitudeDb` accuracy vs. `scipy.signal.sosfreqz`.
2. **`tests/test_dsp/test_highpass.py`**:
   - Steady-state sine-wave measurement at $f_c = 85\text{ Hz}$ (`-3.01 dB ± 0.15 dB` for all 4 slopes), $f_c / 2 = 42.5\text{ Hz}$ (`-7.0 / -12.3 / -18.1 / -24.1 dB ± 0.3 dB`), and passband $10 f_c = 850\text{ Hz}$ (`0.00 dB ± 0.10 dB`).
   - Worst-case impulse & 1M-sample stability at `20 Hz, 24 dB/oct, Q = 2.0` (`float64` state, zero `NaN`/`Inf`, smooth decay `< 1e-5`).
   - Basic Mode lock (`config_mode = BASIC` forces effective Butterworth $Q = 1/\sqrt{2}$ even when `qFactor = 1.8` is stored; switching back to `ADVANCED` restores `1.8`).
   - Live sweep & slope-switch transient guard (rapid `300 <-> 20 Hz` sweeps and `12 <-> 24 dB/oct` toggles during active composite tones stay bounded with zero discontinuity clicks).
   - Chunk-split invariance, `HpfPresetCatalog` (`close`, `far`, `heavy_desk`), `m_validate_parameter` atomic batch rollback, `m_create_audition_clone` / `m_sync_from` state preservation, `tracemalloc` 0 steady-state heap allocations in `m_process_core`, and `NodeCliRunner` WAV round-trip.
3. **`tests/test_api/test_m10_hpf_api.py`, `tests/golden/`, `tests/smoke/` & CI Gates**:
   - `PUT /api/nodes/hpf` parameter updates, `preview: true` non-persistence, 400 rejection on invalid `cutoff`/`slope`/`qFactor` with zero state corruption, `--test-env` unlock of `hpf`, and 21-001A settings export/import validation via `HPF_FIELDS`.
   - Append-only golden vectors in `tests/golden/` (never re-recording existing 84 arrays).
   - Full SCA gate: `ruff check .`, `pyrefly check --enabled-ignores pyre .`, `pytest tests/architecture/ -q`, `pytest -q`, `py tools/docs_extractor/__init__.py --verify`, and frontend `check:standards` + `typecheck` + `build` (`0` errors, `0` warnings).

---

## 7. Open Questions for `Plan review`

- **O1 — Advanced HPF Popup Canvas (`PanelHpf.vue` / `eqCanvas.ts` `drawHpfCurve`)**:
  `drawHpfCurve()` in `frontend/webapp/src/workstation/eqCanvas.ts` currently draws the legacy schematic curve from `cutoff` alone (ignoring `slope` and `qFactor`). Per memory constraint `20261206-005` (*preserve original UI graphics unless explicitly asked*), this plan leaves `PanelHpf.vue` and `drawHpfCurve()` **visually untouched**. Should we keep the legacy schematic curve as-is, or update the Advanced canvas line to plot the true analytical `slope` + `qFactor` curve?
- **O2 — Settings Schema Version & `--test-env` Default Chain**:
  `DefaultSettingsFactory` already includes `"hpf"` at rank `4` (`cutoff: 85, slope: "18 dB/oct", qFactor: 0.707`). Per memory decision `20261206-019` (*no schema bump unless implementation proves one is needed*), this plan keeps `CURRENT_SCHEMA_VERSION = 4` (unlocking `NodeIds.HPF` in `DefaultNodeCatalog` makes `hpf` immediately usable and addable in `--test-env` without migrating existing on-disk `settings.json`). Confirm whether keeping Schema V4 is preferred, or if untouched `--test-env` V4 configs should auto-splice `hpf` between `gate` and `comp`.
