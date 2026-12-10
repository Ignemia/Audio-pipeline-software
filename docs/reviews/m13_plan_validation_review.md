# M13 Neural Speech Gate: Plan & Research Validation Review (2026-12-06)

> **HISTORICAL (2026-12-09)**: this review validated plan v2 before implementation. Tasks 13-001, 13-001b and 13-001c are now implemented (plan v3.0 header in [`docs/plans/m13_neural_speech_gate_plan.md`](../plans/m13_neural_speech_gate_plan.md)); open items O1 (resolved) and O2 (open) are tracked there. Several source citations were re-audited in the 2026-12-09 research pass.

> Scope: audit of the M13 plan deck ([`../plans/_legacy/m13_neural_speech_gate_plan.html`](../plans/_legacy/m13_neural_speech_gate_plan.html)), the research dossier ([`../dsp_research/neural_vad_gate.md`](../dsp_research/neural_vad_gate.md)) and the `POC_DEVELOPMENT_PLAN.md` M13 block against
> (1) the primary sources (PDFs, licences, model cards, Silero source and the ONNX file, downloaded locally 2026-12-06), and
> (2) the refactored codebase (one class per directory, Extended Hungarian notation, Vue webapp).
> Result: the revised plan is [`../plans/m13_neural_speech_gate_plan.md`](../plans/m13_neural_speech_gate_plan.md) (**v2, supersedes the legacy HTML deck**). The plan is still in **Plan review**: nothing here approves implementation.

## 1. Verdict

- **Research conclusions hold.** The two-track strategy is right: Silero v5 (MIT) now, our own causal CNN later. So are the licence triage, the decisions D1–D7, the thresholds, the Silero I/O and the parameter counts. All were re-checked against primary sources. There are six factual corrections and four additions (section 2), and none changes a decision.
- **The plan's design is sound but the plan is stale.** About 60 % of the file paths and every method name predate the refactor. Five design gaps need fixing before implementation (section 3, items G1–G5).
- **Open questions for the user** are in section 5 (Q1–Q5).

## 2. Research verification (primary sources)

| # | Claim | Source checked | Result |
| :-: | :--- | :--- | :--- |
| V1 | Silero I/O `input f32[?,?]`, `state f32[2,?,128]`, `sr i64[]` → `output f32[?,1]`, `stateN f32[2,?,128]`; IR v8, opset 16 | protobuf walk of `silero_vad.onnx` | ✅ exact |
| V2 | SHA-256 `F6F4407B…0B448E09B31`, 2,204,103 B | downloaded file | ✅ exact |
| V3 | 309,633 params (243,585 excl. STFT) | `tinygrad_model.py` layer sums (66,048 + 49,664 + 24,640 + 12,352 + 24,704 + 132,096 + 129) | ✅ exact |
| V4 | 16 kHz: 512-sample hop + 64-sample context; 8 kHz: 256 + 32; state reset on sr/batch change | `utils_vad.py` `OnnxWrapper.__call__` | ✅ |
| V5 | `threshold = 0.5`, `neg_threshold = threshold − 0.15` | `utils_vad.py` | ✅, **refinement:** the code is `max(threshold − 0.15, 0.01)`. The 0.01 floor must be mirrored (plan used 0.02). |
| V6 | `min_silence 100 ms`, `speech_pad 30 ms` | `utils_vad.py` | ✅, but they are parameters of the **offline** `get_speech_timestamps`, not streaming. Cite them only as heritage, not as streaming defaults. |
| V7 | Silero: MIT, < 1 ms per 30+ ms chunk on 1 CPU thread, 6000+ languages, 8/16 kHz | `LICENSE`, `README.md` | ✅ |
| V8 | MarbleNet-3x2x64 ≈ 88 K params; 64 MFCC beats mel spectrogram on AVA-speech | arXiv:2010.13886 PDF, Table 2/3 | ✅ (TPR +0.03 at FPR 0.315) |
| V9 | MarbleNet features: 25 ms window, 10 ms stride | PDF §3.1 | ✅, **addition:** MarbleNet classifies **0.63 s segments** with 87.5 % overlap and median smoothing, so it is **not causal or streaming**. Our causal adaptation will not automatically inherit its accuracy. Acceptance vs Silero (dossier §6) remains the real gate. |
| V10 | MarbleNet v2.0: 91.5 K params, 20 ms frames, NVIDIA Open Model License | HF model card | ✅ |
| V11 | Personal VAD 130 K params, 3-class | arXiv:1908.04284 PDF | ✅ |
| V12 | Zazo 2016: > 78 % relative FA reduction at 2 % FR | ISCA PDF | ✅, **clarify:** the comparison is against their **DNN log-mel baseline**. Also: the CLDNN delays its output label by **5 future frames**, i.e. it uses lookahead. That is independent support for our lookahead design. |
| V13 | MUSAN ≈ 109 h: 60 h speech, 42 h music, **7 h** noise | arXiv:1510.08484 PDF | ⚠️ **Correction: noise ≈ 6 h** (929 files). Music has a **vocals yes/no annotation**, and the noise set includes **crowd babble with indistinct voices** (affects labels, see C-R3). Every file is commercially usable (CC or US PD). |
| V14 | FSD50K: 51,197 clips, 108.3 h, 200 classes; per-clip licences | PDF + HF card | ✅, **correction:** per-clip licences are **CC0, CC-BY, CC-BY-NC and CC Sampling+**. The shippable filter must keep **CC0 + CC-BY only** (drop Sampling+ too, not just NC). The vocabulary includes **Human-voice classes**, which must be excluded from negatives (see C-R2). |
| V15 | EARS: 100 h, 107 speakers, 48 kHz anechoic, 7 reading styles, 22 emotions, CC BY-NC 4.0 | PDF + `README.md` + `LICENSE` | ✅ (styles: regular, loud, whisper, fast, slow, high pitch, low pitch). |
| V16 | BERSt CC BY 4.0, 48 kHz, 1K–10K clips, shouted/distanced | HF card | ✅ |
| V17 | TEN VAD: Apache-2.0 + Agora no-compete | `LICENSE` | ✅ rejection stands |
| V18 | pyannote seg-3.0 MIT + gated; SpeechBrain CRDNN no licence tag | HF cards | ✅ |
| V19 | LibriVAD: HF dataset CC BY-NC-SA; code MIT | HF card + GitHub README | ✅, **addition:** the generator **code is MIT**, but its setup downloads `Forced_alignments` and `Noises` from the NC-SA HF repo. Our shippable path (our own alignment on LibriSpeech + CC0/CC-BY noise) is still required. The README cites the LibriVAD paper (Stylianou et al., *Computer Speech & Language* vol. 102). Add it as a benchmark reference, DOI not yet fetched. |
| V20 | DNS: repo CC BY 4.0, code MIT | `LICENSE`, `LICENSE-CODE` | ✅ |
| V21 | Tong, Gu, Yu ICASSP 2016 | DOI only (IEEE paywall) | ⚪ title/DOI only, not full-text verified; keep as `[S]`. |

**Research-level corrections carried into the dossier (§10b):**
- **C-R1:** Mirror Silero's 0.01 floor for `offThresh`.
- **C-R2:** FSD50K negatives: CC0/CC-BY only, and exclude AudioSet *Human voice* classes (Speech, Shout, Yell, Whispering, Singing, Conversation, Narration, Babbling, Laughter, etc.).
- **C-R3:** MUSAN music: use only the `vocals = N` tracks as negatives. Babble is labelled non-speech (product = the user's voice). This is consistent with NN-2.
- **C-R4:** MarbleNet is a segment classifier. Track B's accuracy target is empirical, not inherited.
- **C-R5:** MUSAN noise is ≈ 6 h.
- **C-R6:** Heuristic runner limitation: its 300–3400 Hz band under-detects whispers, so `whisper_sensitive` is a neural-backend preset only.

## 3. Design gaps found (plan was internally inconsistent or unsafe)

| ID | Gap | Fix in v2 |
| :-: | :--- | :--- |
| **G1** | **Latency budget is optimistic.** The budget assumes one hop and a continuous one-pole smoother. In reality, decisions update once per 32 ms hop. A one-pole with τ = 20 ms at a 32 ms update rate has α = 1 − e^(−32/20) ≈ 0.80, so it is effectively a no-op. Silero usually needs **1–2 hops** before p > 0.5 at an onset. Realistic T_det ≈ U(0, 32) + (k−1)·32 + ~4 ms, so 36–100 ms worst case and **above the 60 ms default lookahead when k = 2**. | Recompute the budget as hop-quantised. Add test T-LAT-1: measure real-Silero onset latency on speech fixtures (p50/p95). Raise `onset_clip_risk` from that measurement. If p95 > L − 5 ms, re-open D5 with data (Q4). |
| **G2** | **Fade formula mixes domains.** Δ for closing is `−(1−g_floor)/(releaseMs·fs)` but is applied to the cosine *phase*. The test bound `\|Δg\| ≤ 0.1` is about 15× looser than the actual raised-cosine slope (π/2 / 240 ≈ 0.0065 per sample at 5 ms / 48 kHz). | Phase φ ∈ [0, 1], Δφ = ±1/(t·fs), g = g_floor + (1 − g_floor)·½(1 − cos πφ). Test: max\|Δg\| ≤ 1.05·(1 − g_floor)·π/(2·N_t). |
| **G3** | **Placement D9 was incomplete.** A closed gate feeds −120 dB to every node downstream. That **starves noise-tracking stages**: `gate.autoFloorMargin` (`AmbientNoiseFloorTracker`), future `denoise` noise estimation, and AEC adaptation (AEC converges best during far-end-only periods, which are exactly the periods the gate closes). | Revised D9 (still *proposed*): recommended order is `input → aec → denoise → speech_gate → hpf → comp → eq → limiter → output`. The UI warns when `speech_gate` precedes `aec`, `denoise`, or a `gate` with `autoFloorMargin`. Placement **after** AEC also means residual echo can false-open the gate (new risk-register row). |
| **G4** | **Worker lifecycle missed two real code paths.** (a) `DefaultPipelineCatalog.s_BuildGraph` instantiates **every** catalog node at startup whether wired or not, and edges can be rewired while the engine runs, so "start on engine start" must cover all graph nodes. (b) `AuditionShadowPool.m_clear()` discards clones without any stop hook, so clone workers would **leak threads**. | `AudioPipelineService.m_start_async_workers()` / `m_stop_async_workers()` iterate `graph.m_get_all_nodes()`; `AudioEngineService.m_start/m_stop` call them. `AuditionShadowPool` stops `IAsyncWorkerNode` clones on `m_clear`/`m_reset_all`. An idle worker sleeps `WORKER_IDLE_SLEEP_MS` when its ring is empty. |
| **G5** | **"Ring overflow drops oldest" is not SPSC-safe**: the producer cannot advance the consumer's read index. Also, the repo already has `SpscRingBuffer` (`src/audio/spsc_ring_buffer/`): lock-free, zero-alloc, drop-**newest** with an overrun counter. | Use drop-newest plus a counter. Reuse `SpscRingBuffer` by relocating it to `dsp_math` (Q1), or add `SpscSampleRing` with identical semantics. |
| G6 | `factory.create(backend)` is referenced, but no factory class exists in the inventory | New `VadRunnerFactory` (fallback chain silero → heuristic). |
| G7 | Event queue `deque.append` allocates on the DSP thread at every edge | Preallocated SPSC `SpeechGateEventRing` (DSP thread produces, broadcaster consumes; fixed slots of primitive fields, drop-newest + counter on overflow like G5; the latest state is always also readable via the snapshot slot, so a dropped edge never leaves PTT stuck). |
| G8 | `m_fault_fallback` (inherited) returns the **undelayed** input, so a fault in `GATE` mode jumps the timeline by L ms | Override: return the delay-line output when healthy, otherwise the raw input. Bypass jump documented (same as comp/limiter lookahead). |
| G9 | Internal inconsistencies in the 13-002 view: "≈ 57×" vs "≈ 125×" compute saving; conv-state "5,376 floats" underived; C = 128 estimated at 105 K (computes to ≈ 93 K) | Marked as *recompute at 13-002*; numbers removed from constants. |
| G10 | `MelFilterbank`, `StreamingCmvn`, `ResonantCnnRunner` sit in 13-001, but no CNN asset can exist before 13-002 | Moved to 13-002 (no dead code in 13-001). |
| G11 | Threshold ranges conflict: `onThresh` min 0.05 with a forced gap of 0.05 gives `offThresh` ≤ 0 < its min 0.02 | `onThresh` 0.06–0.95, `offThresh` 0.01–0.90, effective off = clamp(off, 0.01, on − 0.05). |

## 4. Codebase drift (plan → refactored repo)

| Plan said | Repo now | Action |
| :--- | :--- | :--- |
| `src/dsp_nodes/speech_gate/node.py`, `keys.py`, `modes.py` bundles via `LayoutRules.ALLOWED_MULTI_CLASS` | `ALLOWED_MULTI_CLASS = frozenset()` (empty); every class in `<pkg>/<class_snake>/<class_snake>.py`; Enums only in `enums.py` | One directory per class; enums in `speech_gate/enums.py` |
| `_process_core`, `reset`, `sync_from`, `create_audition_clone`, `_fault_fallback`, `get_latency_samples` | `m_process_core`, `m_reset`, `m_sync_from`, `m_create_audition_clone`, `m_fault_fallback`, `m_get_latency_samples`, `m_set_sample_rate → ServiceResult[bool]` | Hungarian names; no `-> None`; try/except/finally |
| `src/dsp_core/voice_activity_*.py`, `async_worker_node.py` | contracts live in `src/dsp_core/i_<name>/` (e.g. `i_loopback_consumer/`) | `i_voice_activity_source/`, `i_async_worker_node/`, `voice_activity_event/`; enums into `dsp_core/enums.py` |
| `src/dsp_math/*.py` flat files | `src/dsp_math/<class>/` | `mono_hop_framer/`, `latest_value_slot/` (+ ring, Q1) |
| `OnePoleSmoother.blend`, `FftEngine.rfft`, `WindowFactory.hann_periodic` | `s_Blend`, `s_Rfft`, `s_HannPeriodic` | renamed |
| `src/config/schema.py`, `import_domains.py` | `src/config/default_settings_factory/`, `settings_value_domain_constants/` (`OWNED_NODE_FIELDS`) | `SPEECH_GATE_FIELDS` table |
| `src/api/routes.py · controllers.py · server.py · vad_hook_stream.py` | `api_route_constants/`, `api_router/`, `<name>_controller/`, `resonant_http_request_handler/` (monitor-stream pattern), `health_controller/` | new `vad_hook_controller/`, `vad_hook_broadcaster_service/`, SSE branch in the handler |
| `src/audio/engine.py` | `src/audio/audio_engine_service/` | edit `m_start`/`m_stop` |
| `dsp_cli NODE_FLAGS` | no such table; the CLI uses `NodeCliRunner.s_Run(NodeClass, argv, ParamKeys)` plus a JSON settings file | guarded `__main__` in `speech_gate/__init__.py` only |
| `design/mockup/{index.html,mockup.js,style.css}`, `node --check` | archived; UI is Vue in `frontend/webapp/` | `pipelineDefaults.ts`, `AddNodeDropup.vue`, `panels/PanelSpeechGate.vue`, `panels/SpeechGateLiveCard.vue`, `nodePresets.ts`, `clarifications.ts`, `liveTelemetry.ts`; gates `check:standards`/`typecheck`/`build` |
| "audio thread" runs `_process_core` | PortAudio callback only writes `SpscRingBuffer`; nodes run on the **`AudioEngineService` DSP worker thread** | wording fixed; the zero-alloc rule still applies to `m_process` (AGENTS). Pre-existing: the engine's own `StreamingResampler.m_process` allocates on that thread (out of M13 scope; candidate KNOWN_DEFECTS entry). |
| `tools/vad_training/model.py, blocks.py, …` | `tools` is a STRICT root (one class per dir); `[tool.pyrefly]` has no excludes, so `import torch` fails CI | class directories + `project-excludes` for `tools/vad_training` (Q3) |
| Baseline 522 tests | **519 collected** | updated |
| Links to `docs/plans/m13_neural_speech_gate_plan.html` | moved to `docs/plans/_legacy/` | links repointed to v2 plan |
| `### Task 13-001 (re-scoped):` heading | `PlanMarkdownParser.__RE_TASK` does not match it, so 13-001 is merged into 13-000 in `milestones.json` | headings normalised |
| `onnxruntime` "already in requirements.txt" | true, but **not installed in `.venv`** | live runs fall back to heuristic until `pip install onnxruntime`; telemetry `model_loaded=false` makes it visible |
| `assets/models/` | directory does not exist | created at 13-001 (Q2) |

## 5. Open questions for the user

- **Q1:** Relocate `SpscRingBuffer` from `src/audio` to `src/dsp_math` (re-exported from `src.audio`, zero behaviour change), or add a second ring class in `dsp_math`? *Recommendation: relocate (one home per primitive).*
- **Q2:** Commit `silero_vad.onnx` (2.2 MB binary, MIT) into `assets/models/`, or fetch it with a pinned-SHA script? *Recommendation: commit. It is small, the pin is verified, and the app must work offline.*
- **Q3:** Exclude `tools/vad_training/` from `pyrefly` (torch is not in CI), or keep it type-checked by lazy-importing torch everywhere? *Recommendation: exclude from pyrefly only; ruff and architecture rules still apply.*
- **Q4:** D5 (60 ms default lookahead) stays approved. Should 13-001 automatically raise the default to 100 ms if the measured Silero onset latency p95 exceeds 55 ms, or bring the data back for a decision? *Recommendation: bring it back.*
- **Q5:** Is singing "speaking" for this gate? It affects MUSAN-vocal and FSD50K *Singing* labelling in 13-002. *Recommendation: no (non-speech).*

## 6. Proposals still awaiting approval

D8 (no schema bump: still valid, `CURRENT_SCHEMA_VERSION = 4` and generic node settings), **D9 revised (G3)**, D10 (shadow clones: lazy worker, no broadcast, 10-hop warm-up, **plus explicit stop on pool clear**), and the new D11 (pull-model SSE: each SSE handler thread pulls from the broadcaster, so there is no extra pump thread).

## 7. Resolution (user answers, 2026-12-06), applied in plan v2.1

| Item | User decision | Plan effect |
| :-: | :--- | :--- |
| Q1 | Move `SpscRingBuffer` | Relocated to `src/dsp_math/spsc_ring_buffer/`, re-exported by `src.audio` |
| Q2 | "We should not redistribute it" | Silero weights are **never committed or bundled**. `SileroModelFetcher` (explicit user action) downloads from the pinned upstream commit, verifies SHA-256, stores git-ignored. Heuristic fallback until fetched. D1 (Silero is the default backend) stands; only delivery changes. |
| Q3 | Keep training code checked; exclude the samples (Git LFS later) | `tools/vad_training` stays under pyrefly/ruff/architecture via a lazy `TorchModuleHost` facade; `data/vad/**` + sample dirs are excluded from scans, LFS later (only CC0/CC-BY samples with attribution, never NC/NC-SA) |
| Q4 | Delay ≤ 250 ms is acceptable; "I just want it to work" | Default lookahead **150 ms**, choices up to 250; T-LAT-1 informative. Relaxes D5. |
| Q5 | Singing is not speaking, but it must not be excluded: a very obvious UI toggle | `singingOpensGate` (default off) at the top of Basic mode; CNN gets a singing head; singing data kept and labelled **singing**. Silero cannot separate singing, so the toggle is exact only with ResonantVAD-CNN (shown in UI). |
| D8 | Only if needed | Schema stays V4 unless implementation proves otherwise |
| D9 | Rejected: manually placeable, default location after AEC and Noise Gate | No placement warnings; default location `aec → gate → speech_gate`; G3/upstream-gate risks documented only |
| D10 | Approved | as proposed + stop on pool clear |
| D11 | Rejected: the live status is a **push broadcast hook** for mapping actions (virtual PTT key for Discord / games) | Dedicated broadcaster thread fans each edge out immediately to all clients; per-client queues; press published L ms early (pre-roll), release held back by L + releaseMs so PTT never cuts the tail or sticks |

**Remaining open items**
- **O1:** "Default location after AEC and Noise Gate": should `speech_gate` be **in the default chain** (`input → aec → gate → speech_gate → denoise → …`, active out of the box), or stay **optional**, with "+ Add Filter" inserting it after `gate` by default?
- **O2:** Should ResonantAudio itself press the virtual PTT key (built-in action mapper, e.g. Windows `SendInput`, a new task), or is the SSE hook plus external tools enough for M13?
