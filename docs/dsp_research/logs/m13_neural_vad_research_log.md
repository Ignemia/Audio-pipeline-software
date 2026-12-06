# M13 Neural Speech Gate - Research Log (raw, chronological)

> Session date: 2026-12-05. Companion to the dossier [`../neural_vad_gate.md`](../neural_vad_gate.md).
> Purpose: record **every** query, source and verdict, including claims that could NOT be verified.
> Verification levels: **[P]** primary source fetched directly (repo file / HF API / arXiv API / OpenSLR page) -
> **[S]** web-search summary only (not independently confirmed; treat as a lead) - **[K]** prior knowledge, unverified.

## 0. Starting state of the repo

- `POC_DEVELOPMENT_PLAN.md` M13 / Task 13-001 existed as a **heuristic-DSP** VAD hook (SNR + SBR + SFM + ZCR + 4-state FSM, SSE broadcaster). Research dossier `voice_activity_hook.md` and deck chunk `phase3_plan.html#m13-vad-hook` exist; Plan review was still open.
- User request changes the scope: M13 becomes a **neural, convolutional speech/no-speech gate** that other nodes sit behind. The heuristic design is kept as the post-processing / fallback layer (FSM, hangover, onset debounce are reusable).
- Environment check: `pip list` shows **no torch / onnxruntime** installed. Both will need to be added as optional dependencies (training-only for torch, runtime for onnxruntime or a numpy forward pass).
- `NodeIds` has no VAD id yet (`INPUT, AEC, GATE, DENOISE, HPF, COMP, EQ, LIMITER, OUTPUT, ANC_*`).

## 1. Queries run

| # | Query (abridged) | Result |
| :-: | :--- | :--- |
| Q1 | Silero VAD architecture / license / chunk size | S + P (see 2.1) |
| Q2 | MarbleNet NeMo paper + license | S + P (see 2.2) |
| Q3 | TEN VAD / pyannote segmentation-3.0 / SpeechBrain CRDNN licenses | S + P (see 2.3-2.5) |
| Q4 | Open datasets for VAD (MUSAN, LibriSpeech, DNS, FSD50K, whisper/shout) | S + P (see 3) |
| Q5 | Personal VAD / Zazo CLDNN / Tong robustness papers | S + P (arXiv API for Personal VAD) |
| Q6 | Whispered-speech corpora with open license | S (negative result, see 3.6) |
| Q7 | Shouted-speech corpora with open license | S + partial P (see 3.7) |
| Q8 | DNS-Challenge / DEMAND / LibriVAD licenses | S + P for LibriVAD (HF API) |
| Q9 | Causal small-footprint conv VAD training recipe | S (generic recipe, code not copied; ideas only) |

Direct fetches: GitHub raw `LICENSE` (Silero, TEN VAD), Hugging Face model/dataset API (license tags, gating, file lists), HF raw model card (MarbleNet v2.0), OpenSLR pages 12 & 17, arXiv export API (titles for 1908.04284, 2406.06185, 2010.13886).

## 2. Existing open-source VAD solutions

### 2.1 Silero VAD (snakers4/silero-vad) - **best "weights available" candidate**
- [P] `LICENSE`: **MIT**, (c) 2020-present Silero Team. README: "no telemetry, no keys, no registration, no expiration".
- [P] README: trained on corpora covering "over 6000 languages"; one audio chunk (30+ ms) takes < 1 ms on a single CPU thread; PyTorch + ONNX; also a tinygrad model + `silero_vad_16k.safetensors` weights are shipped in-repo.
- [S] Architecture: STFT front-end -> small Conv1d encoder (ReLU) -> LSTM (128 hidden) -> Conv decoder -> sigmoid; ~260-310 K params; 16 kHz / 512-sample (32 ms) chunks, 8 kHz / 256 samples. **Not purely convolutional** (stateful LSTM). Exact layer sizes not verified from source.
- [P-gap] The training data and training code are **not published** (weights only), so it cannot be retrained for whisper/yell without re-implementation.

### 2.2 MarbleNet (NVIDIA NeMo) - **best architecture match for "convolutional only"**
- [P] arXiv **2010.13886** "MarbleNet: Deep 1D Time-Channel Separable Convolutional Neural Network for Voice Activity Detection" (Jia, Majumdar, Ginsburg), ICASSP 2021.
- [P] HF card `nvidia/Frame_VAD_Multilingual_MarbleNet_v2.0`: **91.5 K parameters**, one speech probability per **20 ms** frame, ONNX export documented, post-processing (smoothing + threshold, e.g. 0.5) recommended, code in NeMo (`EncDecFrameClassificationModel`). HF license tag `other`; card states "governed by the **NVIDIA Open Model License Agreement**" -> weights are NOT plain Apache/MIT; commercial redistribution terms must be read before bundling.
- [P] Training data listed on the card includes Mozilla Common Voice 7 (several languages) + other multilingual sets (full list not captured).
- [S] NeMo source code is Apache-2.0 (not re-verified this session).
- Takeaway: the **architecture** (separable 1-D conv residual stack, ~90 K params, 20 ms frames) is the template for our own PyTorch net; the **weights** are usable for benchmarking only unless the NVIDIA license is accepted.

### 2.3 TEN VAD (TEN-framework/ten-vad)
- [P] `LICENSE`: Apache-2.0 **plus extra conditions**: may not Deploy "in a way that competes with Agora's offerings". HF repo has no license tag. -> **Reject for bundling** (non-standard, restrictive).

### 2.4 pyannote/segmentation-3.0
- [P] HF license tag **MIT**, but repo is **gated=auto** (user must accept conditions to download). Weights `pytorch_model.bin`. 10 s chunks, powerset segmentation (speech / overlap / speaker), SincNet + LSTM per [K]. Heavy for a real-time gate; valuable later for speaker-change/overlap work (NN-2 phase). Gate flow unsuitable for a redistributable weight file.

### 2.5 SpeechBrain `vad-crdnn-libriparty`
- [P] HF has weights (`model.ckpt`, `hyperparams.yaml`, normalizer ckpts), ungated, **no license tag**. [S] toolkit Apache-2.0; CRDNN = CNN + RNN + DNN trained on LibriParty. Offline chunked double-windowing, not frame-causal. -> reference/benchmark only; license ambiguity on weights.

### 2.6 Others (not evaluated in depth)
- [K] WebRTC VAD (GMM, BSD-style, 10/20/30 ms frames) - classic baseline, no neural net; useful as a comparison row in benchmarks.
- [K] rVAD (unsupervised), Cobra (Picovoice, proprietary), Google Personal VAD (below). Not adopted.

## 3. Datasets

### 3.1 LibriSpeech - [P] OpenSLR 12: **CC BY 4.0**. ~1000 h read English @16 kHz. No frame labels (needs forced alignment or teacher labels).
### 3.2 MUSAN - [P] OpenSLR 17: **CC BY 4.0**. Speech + music + noise (~109 h per [K]; search said ~60 h - discrepancy, check on download). Best single source for non-speech negatives.
### 3.3 FSD50K - [P] HF `Fhrozen/FSD50k` tag **CC BY 4.0** (dataset-level; underlying clips carry per-clip CC0/CC-BY/CC-BY-NC, so filter by clip license). Environmental negatives (keyboard, mouse, fans, dishes, door, music instruments...).
### 3.4 DNS Challenge - [S] repo code MIT, content CC BY 4.0 with **mixed per-subset licences** (Freesound CC0 clips, AudioSet CC BY, DEMAND CC BY-SA). Audit per subset before use.
### 3.5 DEMAND - [S] CC BY-SA 3.0 (share-alike -> avoid redistributing derived datasets).
### 3.6 Whispered speech - [S, negative]
- wTIMIT, CHAINS: not under an open CC licence (LDC / institutional terms). No verified permissive large whisper corpus found. Mitigations in the dossier: (a) EARS whisper segments (NC), (b) synthetic whisper augmentation from LibriSpeech, (c) user enrollment recordings later.
### 3.7 Shouted / loud / high-pitch speech - [S + P]
- **BERSt** - [P] HF `Rosie-Lab/BERSt` tag **cc-by-4.0**, ungated. Smartphone recordings of phrases spoken and **shouted** at distances/rooms. Usable.
- **EARS** (arXiv 2406.06185 verified [P]) - [S] **CC BY-NC 4.0**, ~100 h anechoic, includes whispering to yelling, high/low pitch and 22 emotions. Perfect coverage of the user's 7-style matrix but **non-commercial**: allowed for research training/eval; decide before shipping weights. HF API returned 401, licence not independently confirmed.
### 3.8 LibriVAD - [P] HF `LibriVAD/LibriVAD` tag **cc-by-nc-sa-4.0** -> **research/benchmark only**; do not train shippable weights on it.
### 3.9 Common Voice - [K] CC0 text-and-audio; HF mirror reports no tag + gating by terms. Verify on download page before use.

## 4. Papers

| ID | Paper | Verified | Note |
| :-: | :--- | :-: | :--- |
| N1 | Jia, Majumdar, Ginsburg - MarbleNet (arXiv 2010.13886, ICASSP 2021) | P | 1-D time-channel separable conv, ~1/10 params of baselines |
| N2 | Ding et al. - Personal VAD (arXiv 1908.04284) | P (title) | speaker-conditioned 3-class VAD, ~130 K params [S]; template for **NN-2** stage |
| N3 | Zazo, Sainath, Simko, Parada - Raw-waveform CLDNN VAD, Interspeech 2016 | S | conv front-end learned from waveform; relative FA reduction claim (78 %) unverified |
| N4 | Tong et al. - robustness of deep VAD, ICASSP 2016 | S | **exact title/authors uncertain**; the search blended it with a "multi-resolution CNN" paper. Do NOT cite in dossier until located. |
| N5 | Hershey, Chaudhuri et al. - CNN architectures for large-scale audio classification (ICASSP 2017) | K | informs CNN-on-log-mel design |
| N6 | Warden - Speech Commands (arXiv 1804.03209) | K | CC BY 4.0 dataset for keyword/word clips; optional positives |
| N7 | Sohn, Kim, Sung 1999; Ramirez 2004; Martin 2001; ITU-T G.729B; P.56/P.340 | prior dossier | already in `voice_activity_hook.md`, reused for FSM/hangover/noise-floor |
| N8 | EARS (arXiv 2406.06185) | P (title) | dataset paper (Richter et al., 2024 per [K]) |

## 5. Decisions drawn from the evidence
1. No open-source solution is both (a) purely convolutional, (b) freely redistributable weights, (c) trainable on whisper/yell. => **Train our own causal separable-conv net in PyTorch (MarbleNet-style)**, and ship **Silero VAD (MIT) as the immediate pretrained baseline/teacher and benchmark**.
2. Negatives/noise: MUSAN + FSD50K (CC0/CC-BY-filtered) + DNS (CC0/CC-BY subsets). Positives: LibriSpeech + Common Voice. Style coverage: BERSt (shout), EARS (whisper-to-yell, research-only), synthetic whisper aug.
3. Frame labels: Silero-v5 teacher posteriors thresholded + LibriSpeech alignment cross-check (distillation is licence-clean because Silero is MIT).
4. Keep M13's existing FSM/hangover/onset logic as the post-processor of the CNN probability.

## 6. Open items / unverified (resolved 2026-12-06 audit below)
- ~~EARS licence text~~ → **RESOLVED [P]** via `github.com/facebookresearch/ears_dataset/LICENSE` = CC BY-NC 4.0; `README.md` = 100 h, 107 speakers, 48 kHz anechoic, whispering→yelling, 7 reading styles, 22 emotions (Interspeech 2024).
- ~~MUSAN size~~ → **RESOLVED**: ~109 h total (60 h speech, 42 h music, 7 h noise); OpenSLR 17 `musan.tar.gz` 11 GB, CC BY 4.0, arXiv:1510.08484v1 [P].
- ~~NeMo repo licence~~ → **RESOLVED [P]** via `github.com/NVIDIA/NeMo/LICENSE` = Apache 2.0.
- ~~Silero layer dims & ONNX I/O~~ → **RESOLVED [P]** via `tinygrad_model.py` (STFT Conv1d(1,258,k=256,s=128) + 4 Conv1d + LSTMCell(128,128) + Conv1d(128,1,1) = **309,633 params**) and direct protobuf parse of `silero_vad.onnx` (IR v8, opset 16, 2,204,103 B, SHA-256 `F6F4407B...`, inputs `input f32[?,?]`, `state f32[2,?,128]`, `sr i64[]`, outputs `output f32[?,1]`, `stateN f32[2,?,128]`).
- ~~Tong 2016 citation~~ → **RESOLVED [S]**: S. Tong, H. Gu, K. Yu, *"A comparative study of robustness of deep learning approaches for VAD"*, ICASSP 2016, DOI `10.1109/ICASSP.2016.7472768`.
- ~~DNS-Challenge licence~~ → **RESOLVED [P]** via GitHub `LICENSE` (CC BY 4.0) & `LICENSE-CODE` (MIT); upstream subsets still require per-subset audit (skip DEMAND CC BY-SA 3.0).
- ~~MarbleNet features~~ → **RESOLVED [S]**: `MarbleNet-3x2x64` evaluated 64 MFCCs vs log-mel (25 ms win, 10 ms stride, 512 FFT) and found 64 MFCCs superior in noise; Track B will ablate log-mel vs 64 MFCC.
- ~~LibriSpeech alignments~~ → **RESOLVED [P]**: `LibriVAD` ships precomputed `Forced_alignments` (under CC BY-NC-SA 4.0 — eval only); for shippable CC BY 4.0 training, run MFA / `torchaudio` forced aligner directly on CC BY 4.0 LibriSpeech alongside MIT Silero teacher labels.
- Remaining minor pre-download check (Task 13-002 only): verify Common Voice download terms on Mozilla Data Collective when downloading, and confirm whether NVIDIA Open Model License is acceptable for MarbleNet weights (default: not bundled).

## 7. Codebase & Plan Audit Log (2026-12-06)
- Found & fixed **5 broken HTML links** in `m13_neural_speech_gate_plan.html` (`voice_activity_hook.html` did not exist → updated to `voice_activity_hook.md`).
- Found & fixed **UML stereotype mismatch** (`"interface"` had no CSS class in `deck.css` → changed to `"abstract"` matching `.stereo-abstract`) and **1 card overlap** in UML #1 (`VoiceActivityState` vs `NodeIds`).
- **C6 (Real-time safety catch)**: `StreamingResampler.process()` allocates (`np.concatenate` + `np.empty`). Moved `StreamingResampler` + `MonoHopFramer` onto `VadInferenceWorker`; audio thread pushes raw host-rate mono samples into lock-free `SpscSampleRing` (0 allocations).
- **C7 (Determinism catch)**: `OfflineBlockRenderer` / `GoldenVectorStore` / unit tests run at 100% CPU speed and never stop background threads. Added `VadExecutionMode` (`SYNCHRONOUS` standalone default vs `ASYNC_WORKER` managed by `AudioEngineService` via new `IAsyncWorkerNode` capability in `src/dsp_core/`).
- **C8 (CI compatibility catch)**: `.venv` and `requirements-ci.txt` do NOT include `onnxruntime`, and CI runs `pyrefly check` against `requirements-ci.txt`. `OnnxSessionHost` must lazy-import `onnxruntime` via `importlib.import_module` and `SpeechGateNode` must fall back cleanly to `HeuristicVadRunner` so CI stays green.
- **C9 (Config/DOM consistency catch)**: `DefaultSettingsFactory.to_dom_node_id('speech_gate')` produces `'node-speech-gate'` (not `node-speech_gate`), and optional nodes require entries in `DefaultSettingsFactory.DEFAULT_NODE_PARAMS` / `DEFAULT_NODE_POSITIONS`.
- **Spec sync**: updated `DSP_SPECIFICATION.md` Section 13 from legacy heuristic `vad_hook` to M13 `SpeechGateNode` (`speech_gate`).
- **Baseline health**: 522 tests in repo (467 non-HTTP pass; HTTP API tests pass with `NO_PROXY=127.0.0.1,localhost` in proxied shells). `uvx pyrefly` reports 0 errors and 5 pre-existing warnings in `src/config/import_*.py` & `tests/test_config/test_import_loader.py` (untouched by M13).

