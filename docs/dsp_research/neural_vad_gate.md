# DSP Research Dossier: Neural Speech Gate (Speaking / Not Speaking) - Milestone 13

> **Target nodes**: `SpeechGateNode` (`speech_gate`, `src/dsp_nodes/speech_gate/`) implementing `IVoiceActivitySource` (`src/dsp_core/i_voice_activity_source/i_voice_activity_source.py`) and `IAsyncWorkerNode` (`src/dsp_core/i_async_worker_node/i_async_worker_node.py`), with the existing heuristic hook design ([`voice_activity_hook.md`](./voice_activity_hook.md)) retained as the **post-processor + no-ONNX fallback**.
> **Status**: Research complete & primary-source audited 2026-12-06 — **decisions D1-D7 approved by the user 2026-12-05 (section 10)**; engineering corrections **C1-C9** and proposals **D8-D10** logged (section 10a); **primary-source re-validation 2026-12-06** ([`../reviews/m13_plan_validation_review.md`](../reviews/m13_plan_validation_review.md)) → research corrections **C-R1..C-R6** (section 10b); plan: [`../plans/m13_neural_speech_gate_plan.md`](../plans/m13_neural_speech_gate_plan.md) (legacy v1 deck: [`../plans/_legacy/m13_neural_speech_gate_plan.html`](../plans/_legacy/m13_neural_speech_gate_plan.html)). **Built:** `speech_gate` is in the default chain (Tasks 13-001, 001b, 001c, 001d and 13-003; 13-002 runtime and training toolchain, with no trained weights yet); as built: [`DSP_SPECIFICATION.md` section 13](../../DSP_SPECIFICATION.md). Rendered copy: [`neural_vad_gate.html`](./neural_vad_gate.html). Raw log: [`logs/m13_neural_vad_research_log.md`](./logs/m13_neural_vad_research_log.md).
> **Verification tags**: **[P]** primary source fetched/inspected directly (repo file, ONNX protobuf, HF/arXiv API, OpenSLR page) · **[S]** web-search summary · **[K]** prior knowledge.

---

## 1. Product requirement (from user)

1. A node that outputs a boolean **speaking / not speaking** from a **convolutional network over frequency-band activations**.
2. It is the **main gate**: placed anywhere in the DAG, and whatever follows it only receives sound while it is "speaking" (hard gate with click-free fades; optional `OBSERVE` mode for unity pass-through hook broadcasting).
3. Later stages (not in this milestone): a second network for **speaker recognition**, vocal-profile storage, enrollment across 7 vocal styles (whisper, normal, yell, high normal, high yell, low normal, low yell), and conditional muting. The M13 design must not block these (section 9).

## 2. Survey of existing solutions

| Solution | Type & Verified Architecture | Weights licence | Streaming | Fit |
| :--- | :--- | :--- | :-: | :--- |
| **Silero VAD v5** [P] | 16 kHz (`tinygrad_model.py`): `n_fft=256`, `stride=128`, right reflect `pad=64`, STFT `Conv1d(1,258,k=256,s=128)` → mag (129) → 4 `Conv1d` (128, 64, 64, 128, k=3) → `LSTMCell(128,128)` → `Conv1d(128,1,1)` + sigmoid = **309,633 params** (243,585 excl. STFT). ONNX opset 16 (`silero_vad.onnx`, 2,204,103 B): inputs `input[?,?] f32`, `state[2,?,128] f32`, `sr[] i64`; outputs `output[?,1] f32`, `stateN[2,?,128] f32`; 512-spl (32 ms) hop + 64-spl context | **MIT** [P `LICENSE`], weights in repo (ONNX/JIT/safetensors) | yes (stateful) | **Use now as Track A pretrained baseline + teacher + benchmark.** Training data/code not published; uses LSTM (not purely conv). |
| **MarbleNet v2.0** (NVIDIA NeMo) [P] | 1-D time-channel separable conv residual blocks (`MarbleNet-3x2x64` in ICASSP 2021 paper; multilingual frame-VAD v2.0 = **91.5 K params**, 20 ms frames). Paper evaluated 64 MFCCs vs log-mel (25 ms window, 10 ms stride, 512 FFT) and found **64 MFCCs** superior for noise-robust VAD [S] | NeMo code **Apache 2.0** [P]; weights **NVIDIA Open Model License** [P HF card] (not MIT/Apache) | yes (frame-based) | **Architecture template for Track B.** Weights benchmark-only unless NVIDIA license accepted. |
| TEN VAD [P] | Neural, low-latency | Apache-2.0 **+ Agora no-compete clause** [P `LICENSE`] | yes | **Rejected** (restrictive non-standard licence). |
| pyannote segmentation-3.0 [P] | SincNet + LSTM powerset segmentation, 10 s chunks | MIT [P HF tag], **gated=auto** download [P] | no (10 s windows) | Not for real-time gate; revisit for NN-2 overlap/diarization. |
| SpeechBrain CRDNN libriparty [P] | CNN + RNN + DNN, double-windowing | Toolkit Apache 2.0 [S]; HF model card has **no license tag** [P] | no (chunked) | Benchmark only; ambiguous weight license. |
| WebRTC VAD [K] | GMM, 10/20/30 ms frames | BSD-style [K] | yes | Non-neural comparison row in benchmarks. |
| Personal VAD (arXiv 1908.04284v7) [P] | Speaker-conditioned 3-class frame-level VAD (non-speech / target / non-target), **130 K params** [P abstract] | Paper only | yes | Design reference for NN-2 (Task 13-004). |

**Conclusion**: No existing open-source model is simultaneously purely convolutional, permissively redistributable, and retrainable for whispers/yells. **Plan: two-track.**
- **Track A (Task 13-001, day one)**: wrap Silero VAD v5 (MIT) behind `VadModelRunner` + `IVoiceActivitySource` (with `HeuristicVadRunner` fallback when `onnxruntime` or the model file is absent, keeping CI green on `requirements-ci.txt`).
- **Track B (Task 13-002, primary neural deliverable; toolchain built 2026-12-17, weights not trained yet: see `docs/plans/m13_002_causal_cnn_plan.md` v2.0)**: our own **causal separable-conv net (`ResonantVAD-CNN`) in PyTorch**, trained on FOSS data (section 5), exported to stateful ONNX, and benchmarked against Silero v5 & WebRTC VAD.

## 3. Proposed network ("ResonantVAD-CNN") — derived from MarbleNet

**Input**: frequency-band frames at 16 kHz (resampled from host rate on the worker thread via `StreamingResampler`).

| Item | Proposed value | Rationale / source |
| :--- | :--- | :--- |
| Sample rate | 16 kHz | Silero [P] and MarbleNet [P] operate at 16 kHz; speech energy < 8 kHz |
| Frame hop / window | **20 ms** hop (320 spl), 32 ms window (512-pt Hann FFT) | MarbleNet v2.0 outputs per 20 ms [P]; 512 FFT matches existing `FftEngine` |
| Band features | **64 log-Mel** (50 Hz–8 kHz, primary) + **ablate vs 64 MFCC** in 13-002 | User asks for frequency-band activations; whisper energy sits mainly 1–8 kHz (must not stop at 3.4 kHz); MarbleNet paper [S] found 64 MFCCs outperformed log-mel in noise, so Task 13-002 ablates both |
| Normalisation | Streaming running mean/variance (`StreamingCmvn`), **no peak normalisation** | Whisper/yell loudness stays informative; loudness invariance learned via ±30 dB gain aug |
| Backbone | Input `Conv1d` + **4–5 causal residual blocks** of {depthwise 1-D conv (left-padded) → pointwise `1×1` conv → BN → ReLU → dropout} | MarbleNet [P arXiv:2010.13886v2]; strict causal left-padding for streaming |
| Context | ~0.6–1.2 s of left context via dilation (e.g., k=5, d=1,2,4,8 → 61 frames = 1.22 s) | Syllabic 4–8 Hz modulation separates speech from impulsive clicks without future lookahead |
| Head | `1×1` conv → sigmoid, **one P(speech) per frame** | Binary speaking / not-speaking requirement |
| Size | Target **≤ 100 K params** | MarbleNet v2.0 (91.5 K [P]) proves feasibility |
| Loss | BCE (+ optional focal term) on frame-level labels | Standard; handles silence class imbalance |

> **As built (2026-12-17):** 64 log-mel (HTK, 50 Hz-8 kHz, 512-pt Hann), 20 ms hop, input conv + 4 causal separable blocks (k=5, dilations 1,2,4,8; 22,978 parameters, 61-frame field), two sigmoid heads, streaming ONNX parity 1.2e-7. The log-mel vs MFCC ablation still needs the real training run.

> All numeric hyperparameters above are **initial hypotheses fixed by ablation in Task 13-002**, then transferred to `SpeechGateConstants` with the ablation results as rationale.

## 4. From probability to boolean gate

1. `P(t)` → one-pole smoothing (`OnePoleSmoother.blend`) → hysteretic threshold (**`on = 0.50`, `off = 0.35`** — Silero's own verified defaults: `threshold = 0.5`, `neg_threshold = max(threshold - 0.15, 0.01)`, from `silero_vad/utils_vad.py` [P]; mirror the 0.01 floor, C-R1).
2. Reuse the 4-state FSM (`SILENT → ONSET_DEBOUNCE → ACTIVE → HANGOVER`, `onsetMs`, `minHoldMs`, `hangoverMs`) from [`voice_activity_hook.md`](./voice_activity_hook.md) (Sohn et al. 1999 hangover, ITU-T P.340 200 ms tail). As built, no preset sets `onsetMs`: every preset and backend uses the default **`40 ms`** (the zero onset of C3 was not built, because loud clicks and finger snaps opened the gate; `onset_clip_risk` adds `onsetMs` to the detection-time estimate).
3. **Audio path**: `y[n] = x[n - L] * g[n]`, where `L` = lookahead delay via reused `CircularDelayLine` (default **120 ms**, selectable 20 ms–4 s, presets `conversation 120` / `noisy_desk 120` / `whisper_sensitive 200` / `fast_ptt 60 ms`; plan 13-001c, 2026-12-08) so word onsets are not clipped, and `g` is a raised-cosine fade (attack 5 ms, release 40 ms, `floorDb` default `-120 dB`) → click-free hard gate. `L` is reported via `m_get_latency_samples()` and telemetry key `latency_samples`. In `GateOutputMode.OBSERVE`, audio passes through at unity (0 added delay) while decisions still publish.
4. **Gating of downstream nodes**: when closed in `GATE` mode, downstream nodes (AI denoise, EQ, compressor) receive digital silence (or `floorDb`) and never adapt to non-speech room/keyboard noise.
5. **Fail policy (D3)**: model missing / worker exception / stall (> 500 ms) → default **`FAIL_OPEN`** (audio passes, `vad_fault = True`, surfaced in `dsp_health`), with `FAIL_CLOSED` selectable.
6. **Level condition (as built, plan 13-001b)**: `SpeechLevelGate` follows the undelayed input with a mean-square power envelope (`5 ms` attack, `120 ms` release). Below `minLevelDb` (default **`-50 dBFS`**, `-80` switches it off, up to `-10`) the hop probability is set to `0` before smoothing and the state machine; while the gate is open the threshold is `6 dB` lower (hysteresis, as in [`noise_gate.md`](./noise_gate.md)). It rejects real but distant speech, which a speech/non-speech classifier cannot. The level and time values are engineering choices; no literature source is recorded for them.

## 5. Training data (FOSS only) and labels

| Role | Dataset | Licence | Verified | Use |
| :--- | :--- | :--- | :-: | :--- |
| Speech (normal) | LibriSpeech (OpenSLR 12) | **CC BY 4.0** | [P] OpenSLR 12 | Main positives (~1,000 h @ 16 kHz) |
| Speech (multilingual) | Mozilla Common Voice | **CC0 1.0** | [S] (confirm terms on download) | Accents / languages / varied mics |
| Non-speech: noise / music | **MUSAN** (OpenSLR 17, arXiv:1510.08484v1) | **CC BY 4.0** (all files CC or US public domain, commercial use allowed [P]) | [P] OpenSLR 17 & arXiv PDF | **~109 h total** (60 h speech, 42.5 h music, **~6 h** noise / 929 files; `musan.tar.gz` 11 GB) [P]. Music tracks annotated **vocals = Y** are kept and labelled **singing**; noise includes crowd babble → labelled non-speech (C-R3, Q5) |
| Non-speech: hard events | **FSD50K** (arXiv:2010.00475v2) | **CC BY 4.0** dataset; per-clip **CC0 / CC-BY / CC-BY-NC / CC Sampling+** [P HF card] → shippable filter keeps **CC0 + CC-BY only** (C-R2) | [P] arXiv PDF & HF card | 51,197 clips / 108.3 h / 200 AudioSet classes (keyboard, mouse, fans, dishes); **exclude Human-voice classes** (Speech, Shout, Yell, Whispering, Singing, Conversation, Laughter…) from negatives (C-R2) |
| Noise / RIR | Microsoft DNS Challenge (`microsoft/DNS-Challenge`) | Code **MIT**, repo **CC BY 4.0**; upstream subsets mixed (Freesound CC0, AudioSet CC BY, **skip DEMAND CC BY-SA 3.0**) | [P] GitHub `LICENSE`/`LICENSE-CODE`, [S] subsets | Background noise & RIR augmentation (audit per subset) |
| Shouted / emotional speech | **BERSt** (`Rosie-Lab/BERSt`) | **CC BY 4.0** | [P] HF README | 1K–10K clips @ 48 kHz smartphone shouts / emotional / distanced speech |
| Whisper → yell & pitch styles | **EARS** (`facebookresearch/ears_dataset`, arXiv:2406.06185v2, Interspeech 2024) | **CC BY-NC 4.0** | [P] GitHub `LICENSE` & `README.md` | 100 h / 107 speakers @ 48 kHz anechoic, whispering→yelling, 7 reading styles (regular, loud, whisper, high/low pitch, fast/slow), 22 emotions. **Research/eval only; excluded from shippable weights (D4)** |
| Whisper (shippable) | Synthetic whisper augmentation of LibriSpeech (voicing removed, LPC residual → noise excitation) | n/a | Design | Covers open-data gap: no permissive real whisper corpus exists (wTIMIT & CHAINS are restricted [S]) |
| Benchmark only | **LibriVAD** (`zhenghuatan/librivad`, `LibriVAD/LibriVAD`; paper: Stylianou et al., *Computer Speech & Language* vol. 102 [S, README citation]) | **CC BY-NC-SA 4.0** (generator code MIT; its setup pulls NC-SA `Forced_alignments` + `Noises`) | [P] HF card & GitHub README | Evaluation benchmark only (never in shippable training); note its `Forced_alignments` are under LibriVAD's NC-SA repo, so shippable training runs MFA / `torchaudio` forced alignment directly on CC BY 4.0 LibriSpeech |

**Frame labels**: (a) teacher = Silero VAD v5 posteriors (MIT → licence-clean distillation, `on=0.5`, `off=0.35`) computed on **clean** speech *before* mixing noise so labels remain noise-free; (b) cross-check via MFA / `torchaudio` CTC forced alignment on CC BY 4.0 LibriSpeech; (c) shout/whisper clips labelled by teacher + manual spot-check.

**Augmentation**: SNR `-5..+30 dB`, RIR convolution (synthetic, direct-to-reverberant ratio `0..15 dB`, `KD-029`), random gain `±30 dB` (very quiet whispers to loud yells), overdrive/clipping up to `12 dB`, band-limiting (`3.4–8 kHz` cheap headsets), pitch shift `±4 semitones` (high/low pitch styles), `5–18 ms` click injection (hard negatives for keyboard/mouse), synthetic whisper.

**Split**: speaker-disjoint train/val/test; test reported per SNR and per vocal style (whisper, normal, yell, high, low).

## 6. Evaluation protocol
- Metrics: frame-level F1, **false-alarm rate @ 2% false-rejection** (Zazo et al., Interspeech 2016 convention [P]: their raw-waveform CLDNN achieved >78% relative FA reduction at 2% FR **vs their DNN log-mel baseline**; the CLDNN also delays its label by 5 future frames, i.e. lookahead, which independently supports our lookahead design), onset latency (ms), clipped-onset rate, hangover overrun; per-SNR and per-style tables.
- Baselines: Silero v5, WebRTC VAD, Heuristic runner (and MarbleNet v2.0 offline if run locally).
- Acceptance: within 2 F1 pts of Silero on LibriSpeech + MUSAN test, and **better** on whisper/yell subsets.
- Tooling: PyTorch in a separate training venv (`requirements-training.txt`, D7; never imported by `src/`), exported to stateful ONNX (`assets/models/resonant_vad_cnn.onnx`) with parity ≤ `1e-4`.

## 7. Real-time architecture notes (AGENTS rules)
- **Zero-allocation audio thread (C6)**: `StreamingResampler.process()` allocates (`np.concatenate` + `np.empty`), so **both `StreamingResampler` and `MonoHopFramer` live on `VadInferenceWorker`**, NOT the audio thread! The audio thread only does: `CircularDelayLine.write_and_read()` + `SpscSampleRing.try_push(raw_host_rate_buf)` (pure slice copy, 0 allocations) + `LatestValueSlot.read()` (since the KD-018 fix, 2026-12-14: a drain of the per-hop decision queue, one smoother/FSM step per hop) + `SpeechProbabilitySmoother` + `SpeechGateStateMachine` + `GateFadeEnvelope`.
- **Dual execution mode for deterministic offline/CI tests (C7)**: `VadExecutionMode.SYNCHRONOUS` (default when constructed standalone — used by `NodeCliRunner` / `OfflineBlockRenderer`, `GoldenVectorStore`, and unit tests; 100% bit-exact deterministic, zero thread leaks) vs `VadExecutionMode.ASYNC_WORKER` (started/stopped by `AudioEngineService` via `IAsyncWorkerNode` capability interface in `src/dsp_core/`).
- **Optional `onnxruntime` for CI compatibility (C8)**: `requirements-ci.txt` intentionally excludes `onnxruntime`. `OnnxSessionHost` imports `onnxruntime` dynamically via `importlib.import_module("onnxruntime")` so `pyrefly check` and `pytest` pass with 0 errors / 0 warnings in CI, falling back cleanly to `HeuristicVadRunner` when `onnxruntime` or the model file is absent.
- One class per file and folder (the `keys.py` / `modes.py` bundle exception that M13 was planned with no longer exists), every method returns a typed non-`None` value, all constants in `Enum`/constant classes.

## 8. How this reshapes M13
- **13-000** (this research & full plan deck) → **done**; 13-001 and 13-003 below are built, of 13-002 the toolchain (no trained weights yet).
- **13-001** `SpeechGateNode` + runners (Silero v5 MIT adapter, Heuristic fallback, `SpscSampleRing`, `LatestValueSlot`, `MonoHopFramer`, `MelFilterbank`, `VadInferenceWorker`, `IAsyncWorkerNode`, FSM, fade, catalog, `DefaultSettingsFactory`, `import_domains.py`, CLI, UI).
- **13-002** `ResonantVAD-CNN` training pipeline (`tools/vad_training/`), log-mel vs MFCC ablation, stateful ONNX export & benchmark report.
- **13-003** Multi-client SSE/PTT hook (`VadHookBroadcasterService`, `VadHookController`, 3 routes) on top of `IVoiceActivitySource`.

## 9. Forward compatibility: NN-2 (speaker recognition) and conditional muting (Task 13-004)
- Candidate embeddings: ECAPA-TDNN (SpeechBrain, Apache-2.0), WeSpeaker, Resemblyzer; **Personal VAD** (arXiv:1908.04284v7 [P]) demonstrates conditioning a 130 K-param frame VAD on target speaker embeddings for 3-class output (non-speech / target / non-target). Note VoxCeleb data is non-commercial.
- Enrollment matrix: **7 vocal styles** {whisper, normal, yell, high-pitch normal, high-pitch yell, low-pitch normal, low-pitch yell} with guided prompts, per-style quality check, and per-style centroids.
- Interface hook reserved now: `VoiceActivityEvent.speaker_id: str | None` (unused in M13) so conditional muting needs no contract break.

## 10. Decisions (APPROVED 2026-12-05 — open to revision at later Plan reviews)

| ID | Question | Decision |
| :-: | :--- | :--- |
| D1 | Ship Silero v5 (MIT) as default weights until Track B beats it? | **Approved: yes** as default *backend*; 2026-12-06 (Q2): weights are **not redistributed**, fetched by the user from the pinned upstream commit |
| D2 | Runtime: `onnxruntime` vs pre-allocated numpy forward? | **Approved: `onnxruntime` first** (in `requirements.txt`, lazy-imported for CI); numpy forward documented for Rust parity |
| D3 | Fail policy default | **Approved: `FAIL_OPEN`** with visible fault state; `FAIL_CLOSED` selectable |
| D4 | EARS (CC BY-NC 4.0) in shipped weights? | **Approved: research/eval only**; shipped weights trained without NC data |
| D5 | Lookahead / latency | ~~Approved: 60 ms default, selectable 20/40/60/100 ms~~ → **relaxed 2026-12-06 (Q4): ≤ 250 ms acceptable, default 150 ms**, selectable 20–250 ms → **as built (plan 13-001c, 2026-12-08): default 120 ms, selectable 20 ms–4 s** |
| D6 | Keep heuristic hook as fallback | **Approved: yes** |
| D7 | Training environment | **Approved: separate venv** (`requirements-training.txt`), `torch` never imported by `src/` |

## 10a. Engineering Corrections & Proposals from Code Audit (2026-12-06)

| ID | Finding | Consequence |
| :-: | :--- | :--- |
| **C1** | Silero v5 takes raw 16 kHz samples: `input[1,576]` (64 context + 512 hop), `state[2,1,128]`, `sr` int64 [P `utils_vad.py` + ONNX protobuf] | Mel/CMVN live inside `ResonantCnnRunner`, not the node |
| **C2** | Silero hop = 512 spl = 32 ms; CNN hop = 320 spl = 20 ms | Runner reports `get_hop_samples()`; FSM/smoother take `hop_ms` |
| **C3** | Silero (32 ms hop) + `onsetMs=40` ⇒ `T_det ≈ 91 ms > 60 ms` lookahead | Neural presets use `onsetMs = 0`; heuristic presets keep `40 ms`; telemetry flags `onset_clip_risk` if `T_det > L`. **As built: all presets and backends use `40 ms`; lookahead default `120 ms`** |
| **C4** | Silero verified defaults are `0.50` / `0.35` (`utils_vad.py` [P]) | Thresholds updated from earlier `0.55 / 0.40` draft |
| **C5** | Existing `AudioHopFramer` is stereo/pair-oriented (`push_pair`) | New `MonoHopFramer` in `src/dsp_math/` |
| **C6** | `StreamingResampler.process()` allocates (`np.concatenate` + `np.empty`) | Move `StreamingResampler` + `MonoHopFramer` to `VadInferenceWorker`; audio thread pushes raw host-rate samples into lock-free `SpscSampleRing` (0 allocations) |
| **C7** | `OfflineBlockRenderer` / `GoldenVectorStore` / unit tests pump blocks at 100% CPU speed (async worker would race/flake & leak threads) | Add `VadExecutionMode` (`SYNCHRONOUS` standalone default vs `ASYNC_WORKER` started/stopped by `AudioEngineService` via `IAsyncWorkerNode`) |
| **C8** | `requirements-ci.txt` & `.venv` do not install `onnxruntime`; CI runs `pyrefly check` | `OnnxSessionHost` imports `onnxruntime` lazily via `importlib.import_module`; graceful fallback to `HeuristicVadRunner` in CI; local dev installs `onnxruntime` for Silero live runs |
| **C9** | `DefaultSettingsFactory.to_dom_node_id('speech_gate')` produces `'node-speech-gate'` (hyphen) and optional nodes have entries in `DefaultSettingsFactory` | Use DOM ID `node-speech-gate`, add `DefaultSettingsFactory` defaults/position, and include guarded `if __name__ == "__main__":` CLI entry in `speech_gate/__init__.py` |
| **D8** | Settings schema stays V4 (generic `NodeSettingsModel`) — **approved 2026-12-06: bump only if needed** | Add param domains to `src/config/import_field_domain/import_field_domain.py` + `DefaultSettingsFactory`; no V5 migration needed |
| **D9** | ~~Placement after `aec` and `denoise` with UI warnings~~ — **rejected 2026-12-06** | Manually placeable; default location **after `aec` and `gate`**; no warnings (G3 risk documented only). **As built: the default chain places it after `hpf`** (`gate` → `aec` → `hpf` → `speech_gate`) |
| **D10** | Shadow audition clones: lazy worker, no broadcast, 10-hop warm-up (+ stop on pool clear) — **approved 2026-12-06** | Prevents double-firing external hooks during solo audition |

**Pinned Track A asset**: `assets/models/silero_vad.onnx`, **2,204,103 bytes**, opset 16 (IR v8), SHA-256 `F6F4407B41E05E277E7F5CFD9B9AE957B1DFE763C6076A934734C0B448E09B31` (`snakers4/silero-vad` master @ `446da2ad95fc90d67a3b12e12ea3f5410b9b3ec4`, 2026-11-26; ship with `LICENSE-silero-vad.txt`). Full plan: [`../plans/m13_neural_speech_gate_plan.md`](../plans/m13_neural_speech_gate_plan.md) (v2; legacy v1 deck in `../plans/_legacy/`).

## 10b. Primary-Source Re-Validation (2026-12-06, full texts downloaded)

All claims in sections 2-6 were re-checked against the downloaded PDFs, licences, model cards, Silero source and the ONNX protobuf (review: [`../reviews/m13_plan_validation_review.md`](../reviews/m13_plan_validation_review.md) §2, V1-V21). Conclusions and D1-D7 stand. Corrections:

| ID | Correction | Effect |
| :-: | :--- | :--- |
| **C-R1** | Silero `neg_threshold = max(threshold - 0.15, 0.01)` | `offThresh` floor 0.01; `onThresh` min 0.06 so the 0.05 gap stays feasible |
| **C-R2** | FSD50K per-clip licences include CC Sampling+ (not only NC); vocabulary contains Human-voice classes | Shippable = CC0 + CC-BY only; exclude Human-voice classes from negatives |
| **C-R3** | MUSAN music has a vocals annotation; noise set contains indistinct crowd babble | Vocal music is **kept and labelled singing** (Q5: singing ≠ speaking by default, user toggle `singingOpensGate`); babble labelled non-speech |
| **C-R4** | MarbleNet (paper) is a non-causal 0.63 s segment classifier with 87.5 % overlap + median smoothing | Track B accuracy is not inherited; acceptance vs Silero (section 6) is the only gate |
| **C-R5** | MUSAN noise is ~6 h (929 files), not 7 h | Table fixed |
| **C-R6** | Heuristic runner band 300-3400 Hz under-detects whisper | `whisper_sensitive` preset is neural-backend only |

Design gaps G1-G11 (hop-quantised latency budget, fade formula, placement vs noise trackers, worker lifecycle, SPSC drop policy, …) are fixed in plan v2.

## 11. Bibliography

1. F. Jia, S. Majumdar, B. Ginsburg, *"MarbleNet: Deep 1D Time-Channel Separable Convolutional Neural Network for Voice Activity Detection,"* IEEE ICASSP 2021. https://arxiv.org/abs/2010.13886 [P]
2. S. Ding, Q. Wang, S.-y. Chang, L. Wan, I. Lopez Moreno, *"Personal VAD: Speaker-Conditioned Voice Activity Detection,"* arXiv:1908.04284v7. https://arxiv.org/abs/1908.04284 [P]
3. R. Zazo, T. N. Sainath, G. Simko, C. Parada, *"Feature Learning with Raw-Waveform CLDNNs for Voice Activity Detection,"* Interspeech 2016. https://www.isca-archive.org/interspeech_2016/zazo16_interspeech.html [P]
4. S. Tong, H. Gu, K. Yu, *"A comparative study of robustness of deep learning approaches for VAD,"* IEEE ICASSP 2016. https://doi.org/10.1109/ICASSP.2016.7472768 [S]
5. Silero Team, *Silero VAD* (MIT License, `utils_vad.py`, `tinygrad_model.py`, `silero_vad.onnx`). https://github.com/snakers4/silero-vad · https://raw.githubusercontent.com/snakers4/silero-vad/master/LICENSE [P]
6. NVIDIA, *Frame-VAD Multilingual MarbleNet v2.0* (NVIDIA Open Model License) & NeMo Toolkit (Apache 2.0). https://huggingface.co/nvidia/Frame_VAD_Multilingual_MarbleNet_v2.0 · https://github.com/NVIDIA/NeMo [P]
7. J. Richter, Y.-C. Wu, S. Krenn, S. Welker, B. Lay, S. Watanabe, A. Richard, T. Gerkmann, *"EARS: An Anechoic Fullband Speech Dataset Benchmarked for Speech Enhancement and Dereverberation,"* Interspeech 2024 (CC BY-NC 4.0). https://arxiv.org/abs/2406.06185 · https://github.com/facebookresearch/ears_dataset [P]
8. V. Panayotov et al., *LibriSpeech* (CC BY 4.0) https://www.openslr.org/12 [P]; D. Snyder, G. Chen, D. Povey, *"MUSAN: A Music, Speech, and Noise Corpus,"* arXiv:1510.08484v1 (CC BY 4.0) https://arxiv.org/abs/1510.08484 · https://www.openslr.org/17 [P]
9. Rosie-Lab, *BERSt* (CC BY 4.0). https://huggingface.co/datasets/Rosie-Lab/BERSt [P]
10. E. Fonseca, X. Favory, J. Pons, F. Font, X. Serra, *"FSD50K: An Open Dataset of Human-Labeled Sound Events,"* arXiv:2010.00475v2 (CC BY 4.0 dataset). https://arxiv.org/abs/2010.00475 · https://huggingface.co/datasets/Fhrozen/FSD50k [P]
11. Microsoft *DNS Challenge* (MIT code / CC BY 4.0 repo, mixed upstream subsets) https://github.com/microsoft/DNS-Challenge [P]; *LibriVAD* (CC BY-NC-SA 4.0) https://github.com/zhenghuatan/librivad · https://huggingface.co/datasets/LibriVAD/LibriVAD [P]; *TEN VAD* (rejected: Apache-2.0 + Agora no-compete) https://github.com/TEN-framework/ten-vad/blob/main/LICENSE [P]; *pyannote/segmentation-3.0* (MIT, gated) https://huggingface.co/pyannote/segmentation-3.0 [P]; *SpeechBrain CRDNN* https://huggingface.co/speechbrain/vad-crdnn-libriparty [P].
12. Prior dossier references reused for FSM/hangover/fallback: Benyassine et al. 1997 (ITU-T G.729B), Sohn, Kim & Sung 1999, Moattar & Homayounpour 2009, Martin 2001, Ramírez et al. 2004, ITU-T P.56 / P.340 — see [`voice_activity_hook.md`](./voice_activity_hook.md).
13. I. Stylianou, A. K. Sarkar, N. Dawalatabad, J. Glass, Z.-H. Tan, *"LibriVAD: A scalable open dataset with deep learning benchmarks for Robust Voice Activity Detection,"* Computer Speech & Language, vol. 102 (as cited in the LibriVAD README) [S, DOI not yet fetched]. https://www.sciencedirect.com/science/article/pii/S0885230826001063

**2026-12-06 user decisions (Q1-Q5, D8-D11)**: see [`../reviews/m13_plan_validation_review.md`](../reviews/m13_plan_validation_review.md) §7. D11 (pull-model SSE) rejected: the hook is a push broadcast for virtual PTT mapping.
