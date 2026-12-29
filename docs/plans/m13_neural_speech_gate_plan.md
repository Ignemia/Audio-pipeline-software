# M13 Plan v3.0: Neural Speech Gate (`speech_gate`): Refactored-Codebase Edition (13-001/13-001b/13-001c As-Built)

> **Status (v3.0, 2026-12-09): Tasks 13-001 core, 13-001b (level gate) and 13-001c (onset protection) are IMPLEMENTED and approved** (commits 17d8359, 6a858fb, 585e8b3; user approvals 2026-12-06 entry 025, 2026-12-08 entries 006 and 015). O1 is resolved: `speech_gate` is in the default chain after `hpf` (entry 20261208-002). Deck data (as-built): `docs/deck_data/plans/m13.json` (Plan tab `#/milestone?m=m13&tab=plan`). **Later tasks:** 13-001d (health/model API) and 13-003 (multi-client hook) are done (as-built v2.0), and O2 is decided: no `PttKeySender` is built. 13-002 (causal CNN) is done as infrastructure; its training run is deferred. 13-004 (speaker recognition) and 13-005 (push-to-talk scanner) are deferred. The v2.1 text below is kept as written for history; where it says "plan review" it predates implementation.
>
> **Original v2.1 status: Plan review (not approved for implementation).** This plan supersedes [`_legacy/m13_neural_speech_gate_plan.html`](./_legacy/m13_neural_speech_gate_plan.html) (v1, 2026-12-06). It keeps the v1 design and decisions, rewrites every path and signature for the refactored repo, and applies the gaps G1–G11 found in [`../reviews/m13_plan_validation_review.md`](../reviews/m13_plan_validation_review.md).
> Research: [`../dsp_research/neural_vad_gate.md`](../dsp_research/neural_vad_gate.md) (dossier) · [`../dsp_research/voice_activity_hook.md`](../dsp_research/voice_activity_hook.md) (FSM/hangover/heuristic heritage).
> **v2.1 (2026-12-06): user answers applied** (review §7): Q1 relocate `SpscRingBuffer` ✅ · Q2 **do not redistribute Silero weights** (pinned fetch, git-ignored) · Q3 keep `tools/vad_training` type-checked, exclude sample data (Git LFS later) · Q4 **latency ≤ 250 ms acceptable, "just make it work"** → default lookahead 150 ms · Q5 singing is **not** speaking by default, but it is **not excluded** from data and is a **very obvious UI toggle** · D8 only if needed · D9 ❌ → manually placeable, default location **after `aec` and `gate`** · D10 ✅ · D11 ❌ → **push broadcast hook** for virtual PTT / Discord / games.
> D1–D4, D6, D7 stand; D5 relaxed by Q4.

## 0. Requirement recap
A user-placeable DAG node decides **speaking / not speaking** with a neural detector and **hard-gates** everything after it, with click-free fades and a lookahead so word onsets are not clipped. `OBSERVE` mode is a unity pass-through that only publishes decisions. The live status is a **push broadcast hook**: external tools map it to actions such as a virtual push-to-talk key press for Discord or games, so edges must reach clients immediately and PTT must never stick. A prominent **"Singing opens gate"** toggle decides whether singing counts (default: off). It must stay open to NN-2: speaker recognition, 7-style enrolment and conditional muting (13-004).

## 1. Execution model (grounded in the current engine)

```
PortAudio callback ──SpscRingBuffer──▶ AudioEngineService DSP worker thread ──▶ AudioPipelineService.m_process_block
                                                                                  └─ SpeechGateNode.m_process_core(buf)   (0 alloc, 0 locks)
                                                                                        ├─ CircularDelayLine (lookahead L)
                                                                                        ├─ ring.m_write(raw host-rate buf) ─────────▶ VadInferenceWorker thread
                                                                                        │                                                ├─ StreamingResampler (host → 16 kHz)
                                                                                        │                                                ├─ MonoHopFramer (hop = runner hop)
                                                                                        │                                                ├─ VadModelRunner.m_infer(hop) → p
                                                                                        ├─ slot.m_read() ◀── LatestValueSlot ◀───────────┘  m_publish(p, seq)
                                                                                        ├─ SpeechProbabilitySmoother → SpeechGateStateMachine (per new seq)
                                                                                        └─ GateFadeEnvelope.m_fill_gain → out = delayed · g
```
- **SYNCHRONOUS** (`VadExecutionMode`, default for a standalone node: CLI, golden vectors, unit tests): the worker's `m_step_sync(buf)` runs inline, so behaviour is bit-exact and no threads are created.
- **ASYNC_WORKER**: `AudioEngineService.m_start()` → `AudioPipelineService.m_start_async_workers()` calls `m_start_async_worker()` on every `IAsyncWorkerNode` in `graph.m_get_all_nodes()` (all catalog nodes exist from startup, wired or not). `m_stop()` mirrors it. An idle worker sleeps `WORKER_IDLE_SLEEP_MS` (G4).
- **Shadow clones** (audition, D10 ✅): start their worker lazily on first `m_process`, never broadcast, and warm up for 10 hops. `AuditionShadowPool.m_clear()` / `m_reset_all()` stop clone workers (D10 + G4).

## 2. File inventory (one class per directory; Enums only in `enums.py`)

### 2.1 Task 13-001: contracts, primitives, node (Track A + fallback)

| Path | Class / content | Layer | Kind |
| :--- | :--- | :-: | :-: |
| `src/dsp_core/enums.py` | `VoiceActivityState` {SILENT, ONSET_DEBOUNCE, ACTIVE, HANGOVER}, `VoiceActivityReason` {DECISION, BYPASS, FAULT, STOP, TEST} | core | edit |
| `src/dsp_core/voice_activity_event/` | `VoiceActivityEvent` (immutable: active, probability, state, reason, backend, seq, timestamp_ns, node_id, speaker_id: `str \| None`) | core | new |
| `src/dsp_core/i_voice_activity_source/` | `IVoiceActivitySource` | core | new |
| `src/dsp_core/i_async_worker_node/` | `IAsyncWorkerNode` | core | new |
| `src/dsp_core/node_ids/node_ids.py` | `SPEECH_GATE = "speech_gate"` | core | edit |
| `src/dsp_core/__init__.py` | exports | core | edit |
| `src/dsp_math/mono_hop_framer/` | `MonoHopFramer` (C5) | math | new |
| `src/dsp_math/latest_value_slot/` | `LatestValueSlot` (p, seq; seqlock-style, Rust → atomics) | math | new |
| `src/dsp_math/spsc_ring_buffer/` | `SpscRingBuffer` **relocated** from `src/audio/spsc_ring_buffer/` (Q1 ✅; `RingBufferConstants` capacity default moves with it or becomes a ctor arg; `src.audio` keeps a re-export so engine/tests are unchanged; drop-newest + overrun counter, G5) | math | move |
| `src/dsp_nodes/speech_gate/__init__.py` | exports + guarded `__main__` → `NodeCliRunner.s_Run(SpeechGateNode, argv, SpeechGateParamKeys)` | nodes | new |
| `src/dsp_nodes/speech_gate/enums.py` | `FailPolicy`, `GateOutputMode`, `VadBackendId`, `VadExecutionMode`, `SpeechGatePresetId` (each with `try_from_str` like `GateDetectMode`) | nodes | new |
| `…/speech_gate_constants/` | `SpeechGateConstants` (§4) | nodes | new |
| `…/speech_gate_param_keys/` | `SpeechGateParamKeys` (§4) | nodes | new |
| `…/speech_gate_telemetry_keys/` | `SpeechGateTelemetryKeys` (§4) | nodes | new |
| `…/speech_gate_preset_catalog/` | `SpeechGatePresetCatalog` | nodes | new |
| `…/vad_model_runner/` | `VadModelRunner` (ABC) | nodes | new |
| `src/dsp_inference/onnx_session_host/` | `OnnxSessionHost` (lazy `importlib.import_module("onnxruntime")`, C8) | inference | new |
| `src/dsp_inference/model_asset_locator/` | `ModelAssetLocator` (resolve path, verify SHA-256; never downloads) | inference | new |
| `tools/model_fetcher/` (+ `__main__` CLI) | `SileroModelFetcher`: explicit user action only (setup step or panel button via API), downloads `silero_vad.onnx` + `LICENSE` from the pinned upstream commit, verifies SHA-256, writes to git-ignored `assets/models/` (Q2: **never committed or bundled**) | tools | new |
| `…/silero_vad_runner/` | `SileroVadRunner` | nodes | new |
| `…/heuristic_vad_runner/` | `HeuristicVadRunner` | nodes | new |
| `…/vad_runner_factory/` | `VadRunnerFactory` (G6) | nodes | new |
| `…/vad_inference_worker/` | `VadInferenceWorker` | nodes | new |
| `…/speech_probability_smoother/` | `SpeechProbabilitySmoother` | nodes | new |
| `…/speech_gate_state_machine/` | `SpeechGateStateMachine` | nodes | new |
| `…/gate_fade_envelope/` | `GateFadeEnvelope` (G2) | nodes | new |
| `…/speech_gate_event_ring/` | `SpeechGateEventRing` (G7) | nodes | new |
| `…/speech_gate_node/` | `SpeechGateNode` (+ `utils.py` telemetry helpers, like `compressor_node/utils.py`) | nodes | new |
| `src/dsp_nodes/default_node_catalog/default_node_catalog.py` | `CatalogEntry(NodeMeta(NodeIds.SPEECH_GATE, "Speech Gate", impl, None, True, SpeechGateParamKeys), SpeechGateNode)`; default location **after `aec` → `gate`** (D9 decision; see open item O1 for default-chain vs add-filter insertion) | nodes | edit |
| `src/dsp_graph/audio_pipeline_service/` | `m_start_async_workers() -> int`, `m_stop_async_workers() -> int` | graph | edit |
| `src/dsp_graph/audition_shadow_pool/` | stop `IAsyncWorkerNode` clones on `m_clear` / `m_reset_all` | graph | edit |
| `src/audio/audio_engine_service/` | call the pipeline start/stop in `m_start` / `m_stop` | audio | edit |
| `src/config/default_settings_factory/` | `DEFAULT_NODE_PARAMS["speech_gate"]`, `DEFAULT_NODE_POSITIONS["node-speech-gate"]` next to `node-gate` (C9; membership in `DEFAULT_ACTIVE_NODE_IDS` per O1) | config | edit |
| `src/config/settings_value_domain_constants/` | `SPEECH_GATE_FIELDS` + `OWNED_NODE_FIELDS[NodeIds.SPEECH_GATE]` (D8 ✅: schema stays V4 unless implementation proves a bump necessary) | config | edit |
| `src/api/health_controller/` (+ engine `m_get_dsp_health`) | surface `vad_fault`, `model_loaded` | api | edit |
| `.gitignore` | `assets/models/*.onnx`, `assets/models/LICENSE-*` (fetched, not redistributed, Q2); (the planned `assets/models/MODEL_CARD.md` was not written; URL, commit and SHA-256 are pinned in the code) | repo | edit |
| `frontend/webapp/src/constants/pipelineDefaults.ts` · `nodePresets.ts` · `clarifications.ts` | node def (`domId: 'node-speech-gate'`, removable), presets, help text | ui | edit |
| `frontend/webapp/src/components/AddNodeDropup.vue` · `NodeModal.vue` · `panels/liveTelemetry.ts` | "+ Add Filter" entry, panel routing, telemetry binding | ui | edit |
| `frontend/webapp/src/components/panels/PanelSpeechGate.vue`, `SpeechGateLiveCard.vue` | popup (Basic/Advanced), **prominent "Singing opens gate" toggle at the top of Basic mode** (Q5), probability meter, state chip, hook-client count, fault banner, **"Download Silero model" action when the model is missing** (Q2); no placement warnings (D9 ❌); reuse the existing panel visual language (no new graphics; memory 005) | ui | new |
| `tests/support/scripted_vad_runner/` | `ScriptedVadRunner` (test double) | tests | new |

### 2.2 Task 13-002: ResonantVAD-CNN (training; never imported by `src/`, D7)
`src/dsp_math/mel_filterbank/` `MelFilterbank`; `src/dsp_nodes/speech_gate/streaming_cmvn/` `StreamingCmvn`; `…/resonant_cnn_runner/` `ResonantCnnRunner` (moved here from 13-001, G10). **Two-head output** P(speech), P(singing) so the Q5 toggle is honoured (§5). Training labels (Q5, supersedes C-R3's exclusion idea): MUSAN music `vocals = Y` and FSD50K *Singing* clips are **kept** and labelled **singing**, not dropped; speech-like FSD50K voice classes (Speech, Shout, Whispering, …) are labelled speech or excluded, never used as negatives.
`tools/vad_training/<class>/` dirs: `dataset_manifest/` `DatasetManifest`, `vad_dataset/` `VadDataset`, `vad_augmenter/` `VadAugmenter`, `teacher_labeler/` `TeacherLabeler`, `separable_conv_block/` `SeparableConvBlock`, `resonant_vad_cnn/` `ResonantVadCnn`, `vad_trainer/` `VadTrainer`, `onnx_exporter/` `OnnxExporter`, `vad_benchmark/` `VadBenchmark`. Q3: the code **stays type-checked** (pyrefly, ruff, architecture rules). `torch`/`torchaudio` are reached only through one lazy-import facade class `tools/vad_training/torch_module_host/` (`importlib.import_module`, same pattern as C8), so CI needs no torch. **Sample data** (`data/vad/**`, `tests/samples/vad/**`) is excluded from ruff/pyrefly/architecture/extractor scans and is destined for **Git LFS** (`.gitattributes` later; licence rule: only CC0/CC-BY clips with an `ATTRIBUTION.md`, never NC/NC-SA sources such as EARS or LibriVAD in the repo). Our own `assets/models/resonant_vad_cnn.onnx` may be committed (project licence).

### 2.3 Task 13-003: SSE / PTT hook
**Push broadcast hook (D11 ❌ → push model, v1 design restored):** `src/api/api_route_constants/` (+ `ROUTE_VAD_STREAM = "/api/hooks/vad/stream"`, `ROUTE_VAD_STATUS`, `ROUTE_VAD_TEST`) · `src/api/vad_hook_broadcaster_service/` `VadHookBroadcasterService`: **own broadcaster thread** drains every primary node's `SpeechGateEventRing` (≤ 2 ms poll) and **fans each edge out to all clients at once**; heartbeat; `force_inactive` on disable/bypass/fault/stop/shutdown/client-reconnect so a virtual PTT key never sticks · one `SseClientChannel` per client (`src/api/sse_client_channel/`: bounded, drop-oldest, a slow client never delays others; the planned `VadHookClientQueue` was not built) · `src/api/vad_hook_controller/` `VadHookController` (status, test) · SSE branch in `src/api/simply_voice_http_request_handler/` (blocks on its client queue, writes immediately, `TCP_NODELAY`) · `src/api/api_router/` registration.
- **PTT timing vs lookahead:** `active:true` is published at decision time, **L ms before the delayed audio**, which gives a free PTT pre-roll. `active:false` is **held back by L + releaseMs** so the external PTT key is not released while the gated tail is still playing (`pttReleaseAlign`, default on).
- Target: edge → client socket < 20 ms (broadcaster poll + queue + write), independent of L.
- Future (not M13, open item O2): built-in action mapper that presses a virtual key (Windows `SendInput`) directly from the hook.

## 3. Interfaces & key signatures (all return non-`None`; `try/except/finally`)

```python
class IVoiceActivitySource(ABC):
    def m_get_vad_snapshot(self) -> VoiceActivityEvent: ...                 # latest decision (status polling)
    def m_consume_vad_events(self, out: list[VoiceActivityEvent], max_n: int) -> int: ...  # edge events, broadcaster thread
    def m_is_vad_broadcast_enabled(self) -> bool: ...                       # False for shadow clones

class IAsyncWorkerNode(ABC):
    def m_start_async_worker(self) -> ServiceResult[bool]: ...              # switches node to ASYNC_WORKER
    def m_stop_async_worker(self) -> ServiceResult[bool]: ...               # joins thread, back to SYNCHRONOUS
    def m_is_async_worker_running(self) -> bool: ...

class VadModelRunner(ABC):
    def m_get_backend_id(self) -> VadBackendId: ...
    def m_get_model_sample_rate(self) -> int: ...                            # 16000
    def m_get_hop_samples(self) -> int: ...                                  # Silero 512, heuristic 320
    def m_get_hop_ms(self) -> float: ...
    def m_is_ready(self) -> bool: ...
    def m_infer_into(self, hop: np.ndarray, out: np.ndarray) -> bool: ...    # out[0]=P(speech), out[1]=P(singing) or NaN; NaN-guarded
    def m_supports_singing(self) -> bool: ...                                # True only for resonant_cnn (13-002)
    def m_reset(self) -> bool: ...

class VadRunnerFactory:
    @staticmethod
    def s_Create(backend: VadBackendId, model_path: str) -> ServiceResult[VadModelRunner]: ...  # err → caller keeps old runner
    @staticmethod
    def s_CreateWithFallback(backend: VadBackendId, model_path: str) -> VadModelRunner: ...      # silero → heuristic

class VadInferenceWorker:
    def m_configure(self, host_rate: int, runner: VadModelRunner) -> ServiceResult[bool]: ...
    def m_push(self, buf: np.ndarray, n: int) -> int: ...                    # DSP thread, ring write only
    def m_step_sync(self, buf: np.ndarray, n: int) -> int: ...               # SYNCHRONOUS: inline, returns hops run
    def m_start(self) -> ServiceResult[bool]: ...
    def m_stop(self) -> ServiceResult[bool]: ...
    def m_get_slot(self) -> LatestValueSlot: ...
    def m_has_fault(self) -> bool: ...
    def m_get_last_inference_us(self) -> float: ...
    def m_get_dropped_samples(self) -> int: ...

class SpeechGateStateMachine:
    def m_configure(self, on: float, off: float, onset_ms: float, min_hold_ms: float, hangover_ms: float) -> bool: ...
    def m_step(self, p_hat: float, hop_ms: float) -> VoiceActivityState: ...
    def m_is_open(self) -> bool: ...
    def m_reset(self) -> bool: ...

class SpeechProbabilitySmoother:
    def m_configure(self, smooth_ms: float, hop_ms: float) -> bool: ...      # α = 1 − exp(−hop_ms/smooth_ms)
    def m_step(self, p_raw: float) -> float: ...
    def m_reset(self, p0: float) -> bool: ...

class GateFadeEnvelope:
    def m_configure(self, sample_rate: int, attack_ms: float, release_ms: float, floor_db: float) -> bool: ...
    def m_fill_gain(self, gain: np.ndarray, n: int, target_open: bool) -> int: ...
    def m_force(self, open_: bool) -> bool: ...                              # geometry changes: fade, never step
    def m_reset(self, open_: bool) -> bool: ...

class SpeechGateNode(AudioNode, IVoiceActivitySource, IAsyncWorkerNode):
    # overrides: m_process_core, m_set_sample_rate, m_apply_parameter_batch, m_validate_parameter,
    # m_set_parameter, m_clear_parameters, m_reset, m_create_audition_clone, m_sync_from,
    # m_fault_fallback (G8), m_get_latency_samples (L in GATE, 0 in OBSERVE)
```

## 4. Parameters, presets, telemetry, constants

| Key | Type | Range | Default | Mode | Notes |
| :--- | :--- | :--- | :--- | :-: | :--- |
| `preset` | str | conversation / noisy_desk / whisper_sensitive / fast_ptt / custom | conversation | Basic | editing any key → custom |
| `sensitivity` | float | 0–100 | 50 | Basic | θ_on = 0.80 − 0.60·s/100; θ_off = max(0.01, θ_on − 0.15) (C-R1) |
| `gateMode` | str | gate / observe | gate | Basic | geometry change |
| `failPolicy` | str | fail_open / fail_closed | fail_open | Basic | D3 |
| `backend` | str | silero_onnx / heuristic (/ resonant_cnn after 13-002) | silero_onnx | Adv | geometry change |
| `onThresh` | float | 0.06–0.95 | 0.50 | Adv | G11 |
| `offThresh` | float | 0.01–0.90 | 0.35 | Adv | effective = clamp(off, 0.01, on − 0.05) |
| `onsetMs` | float | 0–3000 | 40 | Basic + Adv | Minimum Speech Time (section 4b); v2.1 had 0–200 with 0 for the neural detector (C3) |
| `hangoverMs` | float | 0–1500 | 300 | Adv | P.340 200 ms + margin |
| `minHoldMs` | float | 0–1000 | 150 | Adv | |
| `singingOpensGate` | bool | true / false | **false** | **Basic (top, prominent)** | Q5; honoured exactly only by backends with `m_supports_singing()` (13-002 CNN); with Silero/heuristic the panel shows "singing detection needs ResonantVAD-CNN" (Silero tends to treat singing as speech) |
| `pttReleaseAlign` | bool | true / false | true | Adv | delay `active:false` by L + releaseMs (§2.3) |
| `lookaheadMs` | int | 20–4000 ms (plan 13-001c) | **120** (was 150, then 60) | Basic + Adv log slider | Q4: ≤ 250 ms acceptable; superseded 2026-12-08 by the 80–160 ms end-to-end budget (fastest lookaheads ≤ 80 ms); geometry change |
| `attackMs` / `releaseMs` | float | 1–20 / 5–300 | 5 / 40 | Adv | |
| `smoothMs` | float | 0–100 | 20 | Adv | per-hop α (G1) |
| `floorDb` | float | −120–0 | −120 | Adv | |
| `modelPath` | str | '' or abs path | '' | Adv | |

Presets (hypotheses calibrated by the 13-002 benchmark): conversation 0.50/0.35, hang 300, hold 150, L 120, rel 40 · noisy_desk 0.65/0.45, 350, 200, 120, 40 · whisper_sensitive 0.35/0.22, 450, 200, 200, 60 (**neural backends only**, C-R6) · fast_ptt 0.50/0.35, 150, 100, 60, 25.

Telemetry (`SpeechGateTelemetryKeys`): `speech_probability`, `speech_active`, `vad_state`, `vad_backend`, `vad_decision_latency_ms`, `vad_inference_us`, `vad_fault`, `latency_samples` (shared key), `gain_linear`, `onset_clip_risk`, `frames_dropped`, `model_loaded`, `warmup_remaining`.

Constants (`SpeechGateConstants`): `MODEL_SAMPLE_RATE = 16000`, `SILERO_HOP_SAMPLES = 512`, `SILERO_CONTEXT_SAMPLES = 64`, `SILERO_STATE_SHAPE = (2, 1, 128)`, `SILERO_SHA256 = "F6F4407B…09B31"`, `HEURISTIC_HOP_SAMPLES = 320`, `SAMPLE_RING_CAPACITY = 16384` (power of two, ≈ 341 ms @ 48 kHz), `MIN_LOOKAHEAD_MS = 20`, `MAX_LOOKAHEAD_MS = 4000`, `DEFAULT_LOOKAHEAD_MS = 120` (plan 13-001c), `SILERO_UPSTREAM_URL` / `SILERO_UPSTREAM_COMMIT` (fetch pin), `WARMUP_HOPS = 10`, `STALL_MS = 500`, `WORKER_IDLE_SLEEP_MS = 2`, `EVENT_RING_CAPACITY = 64`, `ONSET_SAFETY_MS = 5`, `THRESH_GAP_MIN = 0.05`, `OFF_THRESH_FLOOR = 0.01`, `MSG_*`.

## 4b. Amendment 13-001b: minimum voice level + Basic close delay (approved 2026-12-08)

User report: the gate opened on a voice call heard from another room and closed again at once. Approved plan (default **−50 dBFS**):

| Item | Detail |
|---|---|
| `SpeechLevelGate` (`src/dsp_nodes/speech_gate/speech_level_gate/`) | `m_configure(sample_rate, min_level_db)`, `m_set_threshold`, `m_update(buf, n) -> float` (dBFS), `m_is_level_open(gate_open)`, `m_apply(p, gate_open) -> float`, `m_get_level_db`, `m_reset` |
| `LevelMeter.s_MeanSquare(samples, n)` | allocation-free `dot(x, x) / n` in `dsp_math` |
| Parameter `minLevelDb` | −80 (Off) … −10 dBFS, default −50; not owned by presets (depends on mic gain) |
| Constants | `LEVEL_HYSTERESIS_DB = 6`, `LEVEL_ATTACK_MS = 5`, `LEVEL_RELEASE_MS = 120`, `LEVEL_FLOOR_DB = −120` |
| Algorithm | power envelope `e = a^n·e + (1 − a^n)·ms` (attack/release coefficient by direction); `p' = p` if `level ≥ minLevelDb − (6 dB if open)` else `0`, applied before the smoother/FSM |
| Telemetry | `input_level_dbfs`, `level_gate_open` |
| UI | Basic: Minimum Voice Level, Close Delay (`hangoverMs` 100–1500 ms); popup second meter "Live Input Level" |
| Tests | `tests/test_dsp/test_speech_gate_level.py`, API test extended |
| Follow-up (approved 2026-12-08) | Basic **Minimum Speech Time** = `onsetMs`, range `0–3000 ms` (UI 20 ms – 3 s), default `40 ms`; `Sgate_Onset_Clip_Risk` includes `onsetMs`; card shows the active detector. Silero installed locally (`onnxruntime` + `tools/model_fetcher`) |
| Latency (user requirement 2026-12-08) | End-to-end delay `80–160 ms`; fastest lookaheads ≤ `80 ms`. `DEFAULT_LOOKAHEAD_MS` 150 → `60`, presets 60/60/100/40 ms, Basic choices 40/60/100 ms, browser monitor worklet queue target 1024 → 768 samples, cap 3072 → 1536 |
| Onset protection (plan 13-001c, approved 2026-12-08) | Noise Gate look-ahead `lookaheadMs` 0–50 ms (chain default 20); speech gate lookahead any 20–4000 ms, default `120`, presets 120/120/200/60. See `docs/plans/m13_001c_onset_protection_plan.md` |

## 5. Algorithms (corrected)

**Silero step** (mirrors `utils_vad.py` `OnnxWrapper`, verified): `x[0,:64] = context; x[0,64:] = hop512` → `run({input: x[1,576], state[2,1,128], sr: int64 16000})` → `context = x[0,-64:]`; `p = clamp(out[0,0], 0, 1)`; reset zeroes state and context. ORT session: 1 intra-op / 1 inter-op thread, SEQUENTIAL, CPU EP, `enable_cpu_mem_arena = False`; I/O names validated at load.

**Latency budget (G1, hop-quantised):** `T_det = T_align + (k − 1)·T_hop + T_res + T_inf + T_poll + T_block`, with T_align ~ U(0, T_hop], k = hops until p̂ ≥ θ_on (typically 1–2, **to be measured**), T_res ≈ 0.32 ms (48→16 kHz, 32-tap polyphase, group delay 15.5 input samples), T_inf ≤ 1–3 ms, T_poll ≤ 2 ms, T_block ≤ one DSP block (2.7 ms @ 128/48 kHz). Silero: k = 1 → ≤ 40 ms, k = 2 → ≤ 72 ms, k = 4 → ≤ 136 ms, so k = 1 and 2 are inside the **120 ms default** lookahead (section 4b) and k = 4 is not (Q4: ≤ 250 ms acceptable). The guard `L ≥ T_det + ONSET_SAFETY_MS` is still measured online → `onset_clip_risk` (diagnostic only). T-LAT-1 is informative, not gating.

**FSM** (per new `seq`): SILENT→ONSET when p̂ ≥ θ_on · ONSET→ACTIVE when held ≥ onsetMs (0 ⇒ immediate) · ONSET→SILENT when p̂ < θ_on · ACTIVE→HANGOVER when p̂ < θ_off ∧ held ≥ minHoldMs · HANGOVER→ACTIVE when p̂ ≥ θ_on · HANGOVER→SILENT after hangoverMs.

**Fade (G2):** phase φ ∈ [0,1]; per sample φ += 1/(attack·fs) toward open, −1/(release·fs) toward closed; `g = g_floor + (1 − g_floor)·½(1 − cos πφ)`, `g_floor = 10^(floorDb/20)`.

**Node block:** `delayed = delay.m_write_and_read(buf, scratch, L)`; ASYNC: `worker.m_push(buf)` and read `slot`; SYNC: `worker.m_step_sync(buf)`; on new seq: smoother → FSM; `fault = worker.m_has_fault() ∨ ¬runner.m_is_ready() ∨ stalled > STALL_MS` ⇒ failPolicy state; `fade.m_fill_gain`; publish an edge into `SpeechGateEventRing`; `out = (buf if OBSERVE else delayed) · gain` written in place on scratch.

**Geometry change** (lookahead, backend, gateMode; KD-005 pattern): `fade.m_force(False)` → reconfigure delay → `VadRunnerFactory.s_Create` (on error keep the old runner and return `ServiceResult` err) → worker restart (if running) → reset smoother/FSM/framer/resampler → warm-up → `m_bump_param_version()`.

**Singing gate (Q5):** `p_eff = max(p_speech, p_singing)` if `singingOpensGate` else `p_speech`; for runners without singing support `p_eff = p_speech` and the UI states the limitation.

**Heuristic runner:** unchanged from v1 (300–3400 Hz `BiquadSosCascade` band, `SubWindowMinimum` floor, SBR, 512-pt SFM → pseudo-probability; constants from `voice_activity_hook.md`). Whisper limitation documented.

## 6. Tests (baseline **519**, must not regress; golden vectors append-only)
- `tests/test_dsp/test_speech_gate_fsm.py`, `test_speech_gate_smoother.py`, `test_gate_fade_envelope.py` (G2 bound), `test_speech_gate_node.py` (closed < −90 dBFS; open unity ±0.1 dB after delay; OBSERVE bit-exact; `m_get_latency_samples` L / 0), `test_speech_gate_latency.py` (ScriptedVadRunner: L = 150 keeps ≥ 95 % first-20 ms energy at T_det 136 ms; L = 20 flags risk), `test_speech_gate_singing.py` (toggle off/on with a scripted two-head runner), `test_speech_gate_fault.py` (fail-open/closed, stall, G8 delayed fallback), `test_speech_gate_shadow.py` (no broadcast, lazy worker, **stop on pool clear**), `test_speech_gate_realtime.py` (tracemalloc 0 steady-state allocations in `m_process_core`; ring overflow counted), `test_vad_runner_contract.py` (Scripted / Heuristic / Silero skip-if-absent), `test_silero_vad_runner.py` (context roll, state shape, speech > 0.5, click < 0.2), **T-LAT-1** `test_silero_onset_latency.py` (skip-if-absent; records p50/p95 into telemetry docs), `test_speech_gate_lifecycle.py` (pipeline start/stop workers over all graph nodes, no thread leak).
- `tests/test_dsp_math/`: `MonoHopFramer`, `LatestValueSlot`; existing ring tests follow `SpscRingBuffer` to `dsp_math` (behaviour unchanged). `tests/test_tools/test_silero_model_fetcher.py` (offline: SHA mismatch rejected, no network in CI).
- `tests/architecture/test_module_layout.py`: SpeechGate public-name snapshot.
- `tests/golden/golden_vector_suite` (Scripted + Heuristic, SYNC), `tests/smoke/test_smoke_nodes.py`, `tests/integration/` (speech_gate after denoise/aec mid-chain), `tests/test_dsp_cli/` (offline render), `tests/test_config/` + `tests/test_api/test_settings_transfer_api.py` (domains, round trip), `tests/test_api/test_m13_vad_hook_api.py` (13-003: N clients receive identical edge sequences, slow-client isolation, `active:false` on every stop path, release held by L + releaseMs, edge→socket latency bound).
- Gates: ruff, `pyrefly check --enabled-ignores pyre .`, `pytest tests/architecture/ -q`, `pytest -q`, `py tools/docs_extractor/__init__.py` (no drift), and frontend `check:standards` + `typecheck` + `build`.
- Manual (add to `MANUAL_TESTING_PLAN.md`): add Speech Gate after Noise Gate; sing with the toggle off/on; talk / type / whisper / clap; the first word is not clipped; the gate closes ≈ 300 ms after speech; renaming the model file ⇒ fault banner, audio still flows; `curl -N http://127.0.0.1:8765/api/hooks/vad/stream`; map the hook to a virtual PTT key in Discord and confirm press precedes voice and release does not cut the last word.

## 7. Risks
GIL jitter (ORT releases the GIL, 1 thread, measured `vad_inference_us`) · ONNX state after xrun or rate change (`m_reset`) · model missing or bad hash (heuristic + `vad_fault`, fail-open) · whisper/far-field under-detection (`whisper_sensitive`, Track B) · added monitoring latency (selectable L, OBSERVE = 0) · **residual AEC echo false-opens the gate** (mitigated by AEC, measured in manual test) · **closed gate starves downstream noise trackers** such as `denoise` (G3; documented only, no warning per D9 decision) · **upstream noise gate (default position) may cut soft/whispered onsets before the VAD sees them** (tune `gate` thresholds; documented) · Silero cannot separate singing (toggle exact only with 13-002 CNN) · no model until the user fetches it (heuristic fallback, Q2) · `onnxruntime` absent from `.venv` (`model_loaded=false` visible; dev setup note).

## 8. Order of work
1. Resolve open items O1–O2 (review §7), then explicit approval of this plan recorded → Implement.
2. 13-001 bottom-up by layer: `dsp_core` → `dsp_math` → `dsp_nodes/speech_gate` → `dsp_graph` → `config` → `audio` → `api` (health) → frontend; gates after each layer.
3. 13-003 (SSE hook) on top of `IVoiceActivitySource`.
4. 13-002 (training, separate venv) → benchmark → ship `resonant_cnn` only if it meets acceptance (dossier §6).
5. Docs sync: deck extractor, `DSP_SPECIFICATION.md` §13, `ARCHITECTURE.md`, `POC_DEVELOPMENT_PLAN.md`, `MANUAL_TESTING_PLAN.md`.

## 9. Test contract (tests written before implementation, 2026-12-06)

The M13 tests exist ahead of the code and **skip** (`M13PlanLoader`) until the classes appear; the timing validation helpers run now. Implementation must satisfy these assumptions (adjust in `tests/support/speech_gate_harness/` if the API changes by decision):
- `SpeechGateNode(sample_rate, runner=None, execution_mode=VadExecutionMode.SYNCHRONOUS)`; `runner` injection is used by `ScriptedVadRunner` (duck-typed until `VadModelRunner` exists). Default `runner=None` builds the backend from `backend`/`modelPath` via `VadRunnerFactory`.
- Runner contract: `m_infer_into(hop, out)` writes `out[0]=P(speech)`, `out[1]=P(singing)` or NaN; `m_supports_singing()`; `VadRunnerFactory.s_Create(VadBackendId, model_path) -> ServiceResult`; `VadBackendId.try_from_str`.
- Node API: `m_get_latency_samples`, `m_is_async_worker_running`, `m_start/stop_async_worker -> ServiceResult`, `m_is_vad_broadcast_enabled`, `m_consume_vad_events(out, max_n) -> int`; telemetry custom metrics use the keys in section 4; `AudioPipelineService.m_start/stop_async_workers() -> int`.
- Components: `SpeechGateStateMachine`, `SpeechProbabilitySmoother`, `GateFadeEnvelope`, `SpeechGateEventRing` (`m_push`, `m_pop_into`, `m_get_dropped`, `m_get_capacity`), `MonoHopFramer(hop)`, `LatestValueSlot`, `ModelAssetLocator.m_resolve(path) -> ServiceResult`, `OnnxSessionHost.m_load`, `SileroModelFetcher(url, expected_sha256, opener).m_fetch(dest_dir)`, `VoiceActivityEvent(active, probability, seq)` with `m_*` attributes.
- **Gate-timing validation** (`tests/validation/`, marker `validation`): gate-open segments are measured from the output audio (windowed RMS vs delayed input), mapped to input time (minus lookahead) and compared with labels. Strict mode: ±20 ms both edges (needs L ≈ one detector hop, hangover 0). Product mode: onset never later than +20 ms, pre-roll up to L, tail up to hangover + release + 20 ms. Real recordings: put `<name>.wav` + `<name>.labels.json|.labels.txt` (Audacity export) in `tests/samples/vad/` (Git LFS later; CC0/CC-BY only).
- Verified: the oracle-timing and unit tests were run against a throwaway reference implementation (not committed): all pass; strict ±20 ms holds.

## 13-004 research-scoping note (unscheduled, added 2026-12-09)
Speaker-aware gating (mute non-target speakers) needs a speaker embedding or a Personal-VAD style conditioned model. Candidates verified as existing papers (abstract pages archived locally, PDFs not downloaded): ECAPA-TDNN (arXiv 2005.07143), TitaNet (arXiv 2110.04410); Personal VAD (arXiv 1908.04284, ~130 K params, 3-class) is already in the research folder. `VoiceActivityEvent.speaker_id` is reserved for it. Real-time compute cost has not been measured; enrollment design (7 vocal styles per `neural_vad_gate.md` section 9) is unchanged. No plan or JSON exists for 13-004; it needs its own research and plan review once 13-002/13-003 are decided.

## Task plans (written 2026-12-09)
- 13-001d health/model API: [`m13_001d_health_model_api_plan.md`](./m13_001d_health_model_api_plan.md)
- 13-002 causal CNN: [`m13_002_causal_cnn_plan.md`](./m13_002_causal_cnn_plan.md)
- 13-003 multi-client hook: [`m13_003_vad_hook_plan.md`](./m13_003_vad_hook_plan.md)
- 13-005 push-to-talk scanner (deferred): [`m13_005_ptt_scanner_plan.md`](./m13_005_ptt_scanner_plan.md)
