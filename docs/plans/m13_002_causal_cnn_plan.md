# M13 Plan v1.0: ResonantVAD-CNN: Own Causal Speech/Singing Model (Training Pipeline + Runner)

> **Status: Plan review (not approved for implementation).** Refines plan v2.1 section 2.2 ([`m13_neural_speech_gate_plan.md`](./m13_neural_speech_gate_plan.md)); Q3 (type-checked training code) and Q5 (singing) are already decided.
> **Interactive view**: docs deck `docs/plans/index.html#/milestone?m=m13&tab=plan` (data: `docs/deck_data/plans/m13_t13002.json`).
> **Research**: [`../dsp_research/neural_vad_gate.md`](../dsp_research/neural_vad_gate.md) (sections 3, 5, 6) and the local M13 dossier (sources.md).

## 0. Requirement Recap
Silero v5 is excellent but external (fetched, not bundled) and has no singing output. Goal: an in-house causal CNN that matches Silero within 2 F1 points on LibriSpeech+MUSAN, beats it on whisper/yell, exposes P(singing) for the toggle, and ships as `assets/models/resonant_vad_cnn.onnx` (project licence).

## 1. Execution & Threading Model
- Runtime: worker thread resamples to 16 kHz (`StreamingResampler`), frames 32 ms window / 20 ms hop, `MelFilterbank` -> `StreamingCmvn` -> `ResonantCnnRunner`; the audio thread is untouched.
- Training: offline in a separate venv (`requirements-training.txt`), never imported by `src/`; sample data excluded from linters and destined for Git LFS.

## 2. File Inventory (one class per directory)
| Class | Kind | Change | Layer | File |
|---|---|---|---|---|
| `VadModelRunner` | interface | **existing** | dsp_nodes | `src/dsp_nodes/speech_gate/vad_model_runner/vad_model_runner.py` |
| `MelFilterbank` | class | **new** | dsp_math | `src/dsp_math/mel_filterbank/mel_filterbank.py` |
| `StreamingCmvn` | class | **new** | dsp_nodes | `src/dsp_nodes/speech_gate/streaming_cmvn/streaming_cmvn.py` |
| `ResonantCnnRunner` | class | **new** | dsp_nodes | `src/dsp_nodes/speech_gate/resonant_cnn_runner/resonant_cnn_runner.py` |
| `VadRunnerFactory` | class | **edit** | dsp_nodes | `src/dsp_nodes/speech_gate/vad_runner_factory/vad_runner_factory.py` |
| `VadBackendId` | enum | **edit** | dsp_nodes | `src/dsp_nodes/speech_gate/enums.py` |
| `TorchModuleHost` | class | **new** | vad_training | `tools/vad_training/torch_module_host/torch_module_host.py` |
| `DatasetManifest` | class | **new** | vad_training | `tools/vad_training/dataset_manifest/dataset_manifest.py` |
| `VadDataset` | class | **new** | vad_training | `tools/vad_training/vad_dataset/vad_dataset.py` |
| `VadAugmenter` | class | **new** | vad_training | `tools/vad_training/vad_augmenter/vad_augmenter.py` |
| `TeacherLabeler` | class | **new** | vad_training | `tools/vad_training/teacher_labeler/teacher_labeler.py` |
| `SeparableConvBlock` | class | **new** | vad_training | `tools/vad_training/separable_conv_block/separable_conv_block.py` |
| `ResonantVadCnn` | class | **new** | vad_training | `tools/vad_training/resonant_vad_cnn/resonant_vad_cnn.py` |
| `VadTrainer` | class | **new** | vad_training | `tools/vad_training/vad_trainer/vad_trainer.py` |
| `OnnxExporter` | class | **new** | vad_training | `tools/vad_training/onnx_exporter/onnx_exporter.py` |
| `VadBenchmark` | class | **new** | vad_training | `tools/vad_training/vad_benchmark/vad_benchmark.py` |

## 3. Class Diagram
```mermaid
classDiagram
  class VadModelRunner
  class MelFilterbank
  class StreamingCmvn
  class ResonantCnnRunner
  class VadRunnerFactory
  class VadBackendId
  class TorchModuleHost
  class DatasetManifest
  class VadDataset
  class VadAugmenter
  class TeacherLabeler
  class SeparableConvBlock
  class ResonantVadCnn
  class VadTrainer
  class OnnxExporter
  class VadBenchmark
  VadModelRunner <|.. ResonantCnnRunner
  ResonantCnnRunner ..> MelFilterbank
  ResonantCnnRunner ..> StreamingCmvn
  VadRunnerFactory ..> ResonantCnnRunner
  VadRunnerFactory ..> VadBackendId
  ResonantVadCnn *-- SeparableConvBlock
  VadTrainer ..> ResonantVadCnn
  VadTrainer ..> VadDataset
  VadTrainer ..> TorchModuleHost
  VadDataset ..> DatasetManifest
  VadDataset ..> VadAugmenter
  VadDataset ..> TeacherLabeler
  OnnxExporter ..> ResonantVadCnn
  VadBenchmark ..> OnnxExporter
```

## 4. Signatures

### `MelFilterbank` (new, dsp_math)
64-band log-mel (50 Hz-8 kHz) from a 512-pt Hann FFT at 16 kHz; pre-allocated, one home for mel math (uses FftEngine and WindowFactory).

- n_mels = 64
- f_min = 50.0
- f_max = 8000.0
- `m_process_into(frame: np.ndarray, out: np.ndarray) -> bool`: Log-mel of one 512-sample frame into a pre-allocated vector.
- `m_get_band_count() -> int`: 64.

### `StreamingCmvn` (new, dsp_nodes)
Running mean/variance normalisation (no peak normalisation, so whisper vs yell loudness stays informative).

- decay: float
- `m_normalize_into(features: np.ndarray, out: np.ndarray) -> bool`: Update running stats and write the normalised vector.
- `m_reset() -> bool`: Clear statistics.

### `ResonantCnnRunner` (new, dsp_nodes)
Stateful ONNX causal CNN runner producing P(speech) and P(singing) per 20 ms frame; supports the singing toggle (m_supports_singing() is True).

- `m_infer(hop: np.ndarray) -> ServiceResult[tuple[float, float]]`: (p_speech, p_singing) for one hop.
- `m_supports_singing() -> bool`: True.
- `m_reset() -> bool`: Zero the recurrent state.

### `VadRunnerFactory` (edit, dsp_nodes)
Registers backend `resonant_cnn` (VadBackendId.RESONANT_CNN) with fallback to Silero then heuristic when the model is missing.

- `s_Create(backend: VadBackendId, cfg: SpeechGateParameterConfig) -> ServiceResult[VadModelRunner]`: Adds the new backend.

### `VadBackendId` (edit, dsp_nodes)
Adds RESONANT_CNN.

- HEURISTIC
- SILERO
- RESONANT_CNN

### `TorchModuleHost` (new, vad_training)
Single lazy-import facade (importlib.import_module) for torch/torchaudio so CI type-checks without torch (decision Q3).

- `m_get_module(name: str) -> ServiceResult[object]`: Import on first use; ERROR result if unavailable.

### `DatasetManifest` (new, vad_training)
Licence-aware manifest: shippable flag per source (CC0/CC-BY only), attribution, per-clip filters (FSD50K CC0+CC-BY; drop human-voice classes as negatives).

- `m_load(path: Path) -> ServiceResult[bool]`: Read manifest.
- `m_iter_shippable() -> list[ManifestEntry]`: Entries allowed in release weights.
- `m_write_attribution(path: Path) -> bool`: Generate ATTRIBUTION.md.

### `VadDataset` (new, vad_training)
Speaker-disjoint train/val/test frames with speech/singing/non-speech labels.

- `m_get_item(index: int) -> ServiceResult[tuple[object, object]]`: Features + labels.
- `m_size() -> int`: Number of items.

### `VadAugmenter` (new, vad_training)
SNR -5..+30 dB, RIR, gain +-30 dB, clipping to 12 dB, band-limit 3.4-8 kHz, pitch +-4 st, 5-18 ms clicks, synthetic whisper.

- `m_augment(clean: np.ndarray, rng: np.random.Generator) -> np.ndarray`: One augmented sample (labels from the clean signal).

### `TeacherLabeler` (new, vad_training)
Frame labels from Silero posteriors on CLEAN speech (on 0.5, off 0.35) before mixing noise.

- `m_label(clean: np.ndarray) -> ServiceResult[np.ndarray]`: Frame-level speech labels.

### `SeparableConvBlock` (new, vad_training)
Causal depthwise-1D + pointwise block with BN, ReLU, dropout (left padded).

- `m_forward(x: object) -> object`: Torch forward.

### `ResonantVadCnn` (new, vad_training)
Input conv + 4-5 causal residual blocks (k=5, dilations 1,2,4,8), two sigmoid heads (speech, singing); target <= 100 K params.

- `m_forward(x: object) -> object`: Torch forward.
- `m_count_parameters() -> int`: Parameter count.

### `VadTrainer` (new, vad_training)
BCE (+ optional focal) training loop, speaker-disjoint validation, checkpoints.

- `m_train(epochs: int) -> ServiceResult[str]`: Returns checkpoint path.

### `OnnxExporter` (new, vad_training)
Stateful ONNX export with parity check <= 1e-4 against the torch model.

- `m_export(ckpt: Path, out: Path) -> ServiceResult[float]`: Returns max abs parity error.

### `VadBenchmark` (new, vad_training)
Frame F1, false-alarm rate at 2 % false-rejection, onset latency, clipped-onset rate, per SNR and vocal style; baselines Silero, WebRTC VAD, heuristic.

- `m_run(model: Path, test_set: Path) -> ServiceResult[dict[str, float]]`: Metrics report.

## 5. Constants & Parameters
| Item | Value | Basis |
|---|---|---|
| Sample rate | 16 kHz | Silero, MarbleNet |
| Hop / window | 20 ms / 32 ms (512-pt Hann) | MarbleNet v2 frame rate |
| Features | 64 log-mel 50 Hz-8 kHz (ablate vs 64 MFCC) | whisper energy 1-8 kHz |
| Backbone | input conv + 4-5 causal residual blocks, k=5, dilations 1,2,4,8 (61 frames = 1.22 s) | MarbleNet |
| Size | <= 100 K params | MarbleNet v2.0 = 91.5 K |
| Teacher thresholds | on 0.5 / off 0.35 | Silero defaults |
| ONNX parity | <= 1e-4 | exporter gate |

## 6. Sequence: Offline training pipeline
```mermaid
sequenceDiagram
  participant DatasetManifest
  participant VadDataset
  participant VadTrainer
  participant OnnxExporter
  participant VadBenchmark
  VadDataset->>DatasetManifest: m_iter_shippable()
  VadTrainer->>VadDataset: m_get_item(i)
  VadTrainer->>OnnxExporter: m_export(ckpt, onnx)
  VadBenchmark->>OnnxExporter: run onnx on test set
```

## 7. Implementation Steps (bottom-up; gate after every step)
| Step | Title | Layer | Files | Gate |
|---|---|---|---|---|
| S1 | Pre-download gates: Common Voice terms (open), dataset licence audit, ATTRIBUTION.md | tools | `tools/vad_training/dataset_manifest/dataset_manifest.py` | `pytest tests/test_tools/test_dataset_manifest.py -q` |
| S2 | MelFilterbank and StreamingCmvn (real-time side, no torch) | dsp_math/dsp_nodes | `src/dsp_math/mel_filterbank/mel_filterbank.py`, `src/dsp_nodes/speech_gate/streaming_cmvn/streaming_cmvn.py` | `pytest tests/test_dsp_math/test_mel_filterbank.py tests/test_dsp/test_streaming_cmvn.py -q` |
| S3 | Training tooling behind TorchModuleHost (type-checked, torch lazy) | tools | `tools/vad_training/torch_module_host/torch_module_host.py`, `tools/vad_training/vad_augmenter/vad_augmenter.py`, `tools/vad_training/teacher_labeler/teacher_labeler.py`, `tools/vad_training/vad_dataset/vad_dataset.py` | `pytest tests/test_tools -q` |
| S4 | Model, trainer, exporter, benchmark; log-mel vs MFCC ablation; train in the separate venv | tools | `tools/vad_training/resonant_vad_cnn/resonant_vad_cnn.py`, `tools/vad_training/vad_trainer/vad_trainer.py`, `tools/vad_training/onnx_exporter/onnx_exporter.py`, `tools/vad_training/vad_benchmark/vad_benchmark.py` | `python -m tools.vad_training (training venv)` |
| S5 | ResonantCnnRunner + factory backend + singing support | dsp_nodes | `src/dsp_nodes/speech_gate/resonant_cnn_runner/resonant_cnn_runner.py`, `src/dsp_nodes/speech_gate/vad_runner_factory/vad_runner_factory.py` | `pytest tests/test_dsp/test_resonant_cnn_runner.py -q` |
| S6 | Acceptance benchmark and docs sync | docs | `docs/dsp_research/neural_vad_gate.md`, `DSP_SPECIFICATION.md` | `py tools/docs_extractor/__init__.py --verify` |

## 8. TDD Test Contract (all pending; tests are written before implementation)
| Id | File | Test | Verifies | Threshold |
|---|---|---|---|---|
| T-13002-01 | `tests/test_tools/test_dataset_manifest.py` | `test_only_cc0_cc_by_entries_are_shippable` | NC / NC-SA sources (EARS, LibriVAD) are never shippable; FSD50K keeps CC0+CC-BY clips; human-voice classes are not negatives. |  |
| T-13002-02 | `tests/test_dsp_math/test_mel_filterbank.py` | `test_matches_reference_librosa_values` | 64-band log-mel equals a reference computation on a fixed frame. | abs err <= 1e-4 |
| T-13002-03 | `tests/test_dsp/test_streaming_cmvn.py` | `test_running_stats_converge_and_reset` | Statistics converge on stationary input; reset clears them; no peak normalisation. |  |
| T-13002-04 | `tests/test_tools/test_torch_module_host.py` | `test_missing_torch_returns_error_result` | Without torch installed the facade returns an ERROR result (CI has no torch). |  |
| T-13002-05 | `tests/test_tools/test_resonant_vad_cnn_size.py` | `test_parameter_budget` | Parameter count <= 100 K (skipped when torch is absent). | <= 100 K |
| T-13002-06 | `tests/test_tools/test_onnx_exporter_parity.py` | `test_onnx_matches_torch` | Stateful ONNX equals the torch model (skipped without torch). | <= 1e-4 |
| T-13002-07 | `tests/test_dsp/test_resonant_cnn_runner.py` | `test_runner_contract` | Satisfies the VadModelRunner contract (LSP) with a stub ONNX session. |  |
| T-13002-08 | `tests/test_dsp/test_speech_gate_singing.py` | `test_singing_toggle_with_cnn_backend` | p_eff = max(p_speech, p_singing) only when singingOpensGate; heuristic/Silero keep the documented limitation. |  |
| T-13002-09 | `tests/validation/test_gate_labeled_corpus.py` | `test_acceptance_vs_silero` | Within 2 F1 points of Silero on LibriSpeech+MUSAN test and better on whisper/yell subsets (needs tests/samples/vad, currently skipped). | F1 delta <= 2 pts |

## 9. Decisions & Open Questions
- **D1**: The real-time side (mel, CMVN, runner) lives in src/ and never imports torch; training lives in tools/vad_training behind one lazy facade (D7, Q3).
- **D2**: Two-head output P(speech), P(singing) honours the 'singing is not speaking by default' toggle (Q5).
- **D3**: All architecture numbers (64 log-mel, k=5, dilations 1,2,4,8, <= 100 K params) are hypotheses fixed by the log-mel vs MFCC ablation in S4; they move to SpeechGateConstants afterwards.
- **D4**: Shippable weights use only CC0/CC-BY data; EARS (CC BY-NC) and LibriVAD (CC BY-NC-SA) are evaluation-only.
- **O1**: OPEN (pre-download check): Mozilla Common Voice terms/licence could not be machine-verified (the pages are JavaScript apps); confirm at download time. Fallback: exclude Common Voice.
- **O2**: OPEN: where training runs (local GPU vs cloud) and how much compute budget you accept; not decided.
- **O3**: OPEN: Git LFS for sample data (tests/samples/vad) - add `.gitattributes` with this task?

## 10. Risks
- Compute/time cost of training (O2); label noise from teacher distillation.
- Licence mistakes in datasets (mitigated by DatasetManifest tests and ATTRIBUTION.md).
- Accuracy on whisper/yell may not beat Silero; acceptance gate T-13002-09 decides whether the model ships.
- torch/torchaudio dependency drift is isolated to the training venv.

## 11. Sync After Implementation
Regenerate deck bundles (`py tools/docs_extractor/__init__.py`), set this plan's status to `done`, flip the tests to `written`, update `DSP_SPECIFICATION.md`, `ARCHITECTURE.md`, `GUI_SPECIFICATION.md`, `POC_DEVELOPMENT_PLAN.md`, `MANUAL_TESTING_PLAN.md` and `CHANGELOG.md`.
