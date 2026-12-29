# DSP & System Research Dossier: Per-Node dBFS Metering, Shadow Pool Lifecycle & Schema V3 Topology Isomorphism

> **Target Simply Voice Subsystems**: `LevelMeter` (`src/dsp_math/level_meter/level_meter.py`), `MeterBallisticsCalculator` (`src/visualizer/meter_ballistics_calculator/meter_ballistics_calculator.py`), `AudioNode` (`src/dsp_core/audio_node/audio_node.py`), `AudioPipelineService` (`src/dsp_graph/audio_pipeline_service/audio_pipeline_service.py`), and `SettingsSchemaMigrator` (`src/config/settings_schema_migrator/settings_schema_migrator.py`) — Milestone M11.2 (Step 4)  
> **Status**: Complete · Imperative Reference for Implementation, Standards & Architectural Compliance

---

## 1. Verified Standards & Architectural Authorities

| # | Authority / Standard | Scope & Title | Verified Canonical URL |
| :- | :--- | :--- | :--- |
| **[PML-1]** | Audio Engineering Society | **AES17-2020**: *AES Standard Method for Digital Audio Engineering — Measurement of Digital Audio Equipment* (Full-Scale sine & dBFS digital peak/RMS definitions) | [aes.org/publications/standards](https://www.aes.org/publications/standards/) (home page only; no direct link recorded) |
| **[PML-2]** | International Telecommunication Union | **ITU-R BS.1770-5**: *Algorithms to Measure Audio Programme Loudness and True-Peak Audio Level* (dBFS digital headroom & silence floor conventions) | [itu.int/rec/R-REC-BS.1770](https://www.itu.int/rec/R-REC-BS.1770) |
| **[PML-3]** | International Electrotechnical Commission | **IEC 61606**: *Audio and Audiovisual Equipment — Digital Audio Parts — Basic Measurement Methods of Audio Characteristics* | [webstore.iec.ch](https://webstore.iec.ch/) (home page only; no direct link recorded) |
| **[PML-4]** | Simply Voice Architecture Specification | **DSP Library Dependency Hierarchy & Single-Home Formula Rule** (`dsp_core` zero dependencies; formulas reside strictly in `dsp_math`; [`ARCHITECTURE.md`](../../ARCHITECTURE.md) §10) | Local Contract (`tests/architecture/`) |

---

## 2. Mathematical, Algorithmic & Architectural Foundations

### 2.1 AES17 / IEC 61606 Per-Node Digital Full-Scale (`dBFS`) Metering — **[PML-1, PML-2, PML-3]**
- **Instantaneous Block Peak & RMS in dBFS**: Per AES17 **[PML-1]** and ITU-R BS.1770 **[PML-2]**, relative to `1.0` floating-point full scale (`0.0 dBFS` = normalized full-scale magnitude) clamped at `DspBaseConstants.SILENCE_DBFS = -120.0 dBFS`:
  $$L_{\text{peak, dBFS}}(y) = \max\!\left(-120.0, \; 20 \log_{10} \max_i |y[i]|\right), \qquad L_{\text{RMS, dBFS}}(y) = \max\!\left(-120.0, \; 20 \log_{10} \sqrt{\frac{1}{N}\sum_{i=0}^{N-1} y[i]^2}\right)$$
- **Zero-Allocation Single-Home Rule (`LevelMeter` + Dependency Inversion `[PML-4]`)**:
  - `tests/architecture/test_dependencies.py::test_all_edges_allowed` enforces the library layer order, so `src/dsp_core` cannot import `src/dsp_math`, while `AGENTS.md` forbids duplicating `math.log10` or RMS math outside `src/dsp_math`.
  - `LevelMeter.s_PeakDbfs(samples) -> float` sits next to `LevelMeter.s_RmsDbfs()` in `src/dsp_math/level_meter/level_meter.py`, and `Pipeline_Evaluate_Chain()` (`src/dsp_graph/audio_pipeline_service/utils.py`, above both `dsp_core` and `dsp_math`) calls `node.m_get_telemetry().m_update_levels(...)`. This keeps `src/dsp_core/audio_node/audio_node.py` dependency-free, avoids formula duplication in `dsp_core`, and populates `peak_dbfs` / `rms_dbfs` for **every** master and audition shadow node automatically!
  - `AudioNode.m_reset()` calls `self.m_telemetry.m_update_levels(DspBaseConstants.SILENCE_DBFS, DspBaseConstants.SILENCE_DBFS)`, which uses only constants already inside `src/dsp_core`.

### 2.2 `KD-003` Audition Shadow Clone Lifecycle & Reset Invariant
- **Defect Summary (resolved in M11.2 Step 4)**: the reset of all nodes reset the crossfader and every graph node, but not the audition shadow pool.
- **Consequence**: During Solo/Multi audition transitions, pooled clones of the `AuditionShadowPool` (active and previous) retained stale filter states (IIR memory, PBFDAF weights, noise gate envelopes, STFT ring buffers) across pipeline sample-rate changes or reset actions.
- **Fix**: `AudioPipelineService.m_reset_all_nodes() -> bool` also calls `m_reset_all()` of the shadow pool; `tests/test_dsp_graph/test_reset_all_nodes.py::TestResetAllNodes` verifies that the shadow clones are reset.

### 2.3 Set-Based DAG Isomorphism Guard in `SettingsSchemaMigrator`
- **Defect Summary (resolved)**: the V1-to-V2 and V2-to-V3 steps of `SettingsSchemaMigrator` compared `norm_active` and `edge_pairs` using ordered tuple equality (`norm_active == cls.V2_TEST_ENV_NODES and edge_pairs == cls.V2_TEST_ENV_EDGES`).
- **Real-World Failure Mode**: When users enabled AEC or Gate via `+ Add Filter` in earlier sessions, `active_nodes` was appended (`["input", "output", "aec", "gate"]`) or edges were serialized in creation order rather than topological order. Even when the graph represented the exact uncustomized legacy `gate -> aec` chain, ordered tuple equality silently failed and left V2 users stranded with `gate -> aec` instead of migrating to canonical `aec -> gate`.
- **Canonical Set-Isomorphism Predicate (`Config_Matches_Topology`, `src/config/settings_schema_migrator/utils.py`)**:
  Two finite simple DAG configurations `(V, E)` and `(V_exp, E_exp)` match uncustomized defaults iff:
  $$|V| = |V_{\text{exp}}| \;\land\; \operatorname{frozenset}(V) = \operatorname{frozenset}(V_{\text{exp}}) \;\land\; |E| = |E_{\text{exp}}| \;\land\; \operatorname{frozenset}(E) = \operatorname{frozenset}(E_{\text{exp}})$$
  Checking cardinality + set equality repairs permutation differences without misclassifying genuinely custom graphs (e.g. removed nodes, added custom edges, or bypassed AEC).

---

## 3. Failure Modes & Stability Guards

1. **Golden Vector Telemetry Isolation**: `GoldenVectorSuite.c_TelemetryArrays()` only extracts `custom_metrics` (not `peak_dbfs` / `rms_dbfs`), and standalone unit runs invoke `node.m_process()` rather than `AudioPipelineService`, guaranteeing zero impact on `tests/test_golden/test_golden_vectors.py`.
2. **Empty-Buffer & Bypass Guard on `LevelMeter.s_PeakDbfs()`**: an empty block gives `DspBaseConstants.SILENCE_DBFS` (`-120.0`) instead of raising `ValueError: zero-size array to reduction operation maximum`. When a node is bypassed inside `AudioNode.m_process()`, `Pipeline_Evaluate_Chain()` passes the passthrough buffer cleanly so its telemetry meter still reflects live pass-through signal amplitude alongside `is_bypassed=True`.
3. **Architecture Dependency & Layout Integrity**: `LevelMeter.s_PeakDbfs()` keeps `src/dsp_math/level_meter/level_meter.py` strictly single-class and lets `MeterBallisticsCalculator.s_ComputeInstantDbfs()` reuse `LevelMeter.s_PeakDbfs()` & `LevelMeter.s_RmsDbfs()` directly (one home per formula!).

---

## 4. Constants & Schema Invariants Matrix

| Item / Module | Value / Contract | Standard / Rationale |
| :--- | :---: | :--- |
| `LevelMeter.s_PeakDbfs()` floor | `DspBaseConstants.SILENCE_DBFS` (`-120.0 dBFS`) | Full-scale digital clamp + empty-array guard **[PML-1, PML-2]** |
| `Pipeline_Evaluate_Chain()` | Updates `node.m_get_telemetry().m_update_levels(...)` | Keeps `src/dsp_core` below `src/dsp_math` per `test_all_edges_allowed` **[PML-4]** |
| `AudioPipelineService.m_reset_all_nodes()` | Calls `m_reset_all()` of the shadow pool | Resolves `KD-003` stale shadow clone memory across resets |
| `Config_Matches_Topology()` | Cardinality + `frozenset` equality on nodes & edges | Upgrades permuted legacy V1/V2 graphs to V3 while protecting custom topologies |

---

## 5. Direct Mapping to Simply Voice Classes

- [`LevelMeter`](../../src/dsp_math/level_meter/level_meter.py): `s_PeakDbfs(samples: np.ndarray) -> float` with empty-buffer safety and single-source clamp (`-120.0 dBFS`).
- [`MeterBallisticsCalculator`](../../src/visualizer/meter_ballistics_calculator/meter_ballistics_calculator.py): Reuses `LevelMeter.s_PeakDbfs()` directly inside `s_ComputeInstantDbfs()`.
- [`AudioNode`](../../src/dsp_core/audio_node/audio_node.py): `m_reset()` resets telemetry `peak_dbfs` / `rms_dbfs` to `DspBaseConstants.SILENCE_DBFS` without adding external imports.
- [`AudioPipelineService`](../../src/dsp_graph/audio_pipeline_service/audio_pipeline_service.py): `m_reset_all_nodes()` also resets the shadow pool (`KD-003`, resolved); the node levels are set by `Pipeline_Evaluate_Chain()` (`utils.py` beside it).
- [`SettingsSchemaMigrator`](../../src/config/settings_schema_migrator/settings_schema_migrator.py): its V1-to-V2 and V2-to-V3 steps use the set-based check `Config_Matches_Topology()` (`utils.py` beside it).
- [`TestResetAllNodes`](../../tests/test_dsp_graph/test_reset_all_nodes.py) & [`KNOWN_DEFECTS.md`](../../KNOWN_DEFECTS.md): pinned shadow reset assertion; `KD-003` is resolved.
