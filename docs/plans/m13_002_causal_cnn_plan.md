# M13 Plan v2.0 (as-built): ResonantVAD-CNN: Own Causal Speech/Singing Model (Training Pipeline + Runner)

> **Status: done (as-built v2.0, infrastructure).** Runtime side and training toolchain are implemented and tested (smoke run OK); the real training run and acceptance benchmark T-13002-09 were skipped by the user on 2026-12-17 and are tracked in `BACKLOG.md`.
> **Interactive view**: docs deck `docs/plans/index.html#/milestone?m=m13&tab=plan` (data: `docs/deck_data/plans/m13_t13002.json`).
> **Research**: [`../dsp_research/neural_vad_gate.md`](../dsp_research/neural_vad_gate.md) (sections 3, 5, 6) and the local M13 dossier (sources.md).

## 0. Requirement Recap
Silero v5 is excellent but external (fetched, not bundled) and has no singing output. Goal: an in-house causal CNN that matches Silero within 2 F1 points on LibriSpeech+MUSAN, beats it on whisper/yell, exposes P(singing) for the toggle, and ships as `assets/models/resonant_vad_cnn.onnx` (project licence).

## 1. Execution & Threading Model
- Runtime: worker thread resamples to 16 kHz (`StreamingResampler`), frames 32 ms window / 20 ms hop, `MelFilterbank` -> `StreamingCmvn` -> `ResonantCnnRunner`; the audio thread is untouched.
- Training: offline in a separate venv (`requirements-training.txt`), never imported by `src/`; sample data (none committed yet) stays outside the repo until Git LFS is added with the first corpus (O3).

## 2. File Inventory (one class per directory)
| Class | Kind | Change | Layer | File |
|---|---|---|---|---|
| `VadModelRunner` | interface | **existing** | dsp_nodes | `src/dsp_nodes/speech_gate/vad_model_runner/vad_model_runner.py` |
| `MelFilterbank` | class | **new** | dsp_math | `src/dsp_math/mel_filterbank/mel_filterbank.py` |
| `StreamingCmvn` | class | **new** | dsp_nodes | `src/dsp_nodes/speech_gate/streaming_cmvn/streaming_cmvn.py` |
| `ResonantCnnRunner` | class | **new** | dsp_nodes | `src/dsp_nodes/speech_gate/resonant_cnn_runner/resonant_cnn_runner.py` |
| `ResonantCnnConstants` | class | **new** | dsp_nodes | `src/dsp_nodes/speech_gate/resonant_cnn_constants/resonant_cnn_constants.py` |
| `OnnxSessionHost` | class | **edit** | dsp_nodes | `src/dsp_nodes/speech_gate/onnx_session_host/onnx_session_host.py` |
| `VadRunnerFactory` | class | **edit** | dsp_nodes | `src/dsp_nodes/speech_gate/vad_runner_factory/vad_runner_factory.py` |
| `VadBackendId` | enum | **edit** | dsp_nodes | `src/dsp_nodes/speech_gate/enums.py` |
| `TorchModuleHost` | class | **new** | vad_training | `tools/vad_training/torch_module_host/torch_module_host.py` |
| `ManifestEntry` | class | **new** | vad_training | `tools/vad_training/manifest_entry/manifest_entry.py` |
| `DatasetManifest` | class | **new** | vad_training | `tools/vad_training/dataset_manifest/dataset_manifest.py` |
| `VadDataset` | class | **new** | vad_training | `tools/vad_training/vad_dataset/vad_dataset.py` |
| `VadAugmenter` | class | **new** | vad_training | `tools/vad_training/vad_augmenter/vad_augmenter.py` |
| `TeacherLabeler` | class | **new** | vad_training | `tools/vad_training/teacher_labeler/teacher_labeler.py` |
| `SeparableConvBlock` | class | **new** | vad_training | `tools/vad_training/separable_conv_block/separable_conv_block.py` |
| `ResonantVadCnn` | class | **new** | vad_training | `tools/vad_training/resonant_vad_cnn/resonant_vad_cnn.py` |
| `VadTrainer` | class | **new** | vad_training | `tools/vad_training/vad_trainer/vad_trainer.py` |
| `OnnxExporter` | class | **new** | vad_training | `tools/vad_training/onnx_exporter/onnx_exporter.py` |
| `VadBenchmark` | class | **new** | vad_training | `tools/vad_training/vad_benchmark/vad_benchmark.py` |
| `SyntheticVadCorpus` | class | **new** | vad_training | `tools/vad_training/synthetic_vad_corpus/synthetic_vad_corpus.py` |
| `VadTrainingCli` | class | **new** | vad_training | `tools/vad_training/vad_training_cli/vad_training_cli.py` |
| `WebrtcVadRunner` | class | **new** | vad_training | `tools/vad_training/webrtc_vad_runner/webrtc_vad_runner.py` |
| `SyntheticEnergyRunner` | class | **new** | vad_training | `tools/vad_training/synthetic_energy_runner/synthetic_energy_runner.py` |
| `VocalStyle` | enum | **new** | vad_training | `tools/vad_training/enums.py` |

## 3. Class Diagram
```mermaid
classDiagram
  class VadModelRunner
  class MelFilterbank
  class StreamingCmvn
  class ResonantCnnRunner
  class ResonantCnnConstants
  class OnnxSessionHost
  class VadRunnerFactory
  class VadBackendId
  class TorchModuleHost
  class ManifestEntry
  class DatasetManifest
  class VadDataset
  class VadAugmenter
  class TeacherLabeler
  class SeparableConvBlock
  class ResonantVadCnn
  class VadTrainer
  class OnnxExporter
  class VadBenchmark
  class SyntheticVadCorpus
  class VadTrainingCli
  class WebrtcVadRunner
  class SyntheticEnergyRunner
  class VocalStyle
  ResonantCnnRunner <|.. VadModelRunner
  ResonantCnnRunner ..> MelFilterbank
  ResonantCnnRunner ..> StreamingCmvn
  ResonantCnnRunner ..> OnnxSessionHost
  ResonantCnnRunner ..> ResonantCnnConstants
  VadRunnerFactory ..> ResonantCnnRunner
  VadRunnerFactory ..> VadBackendId
  ResonantVadCnn *-- SeparableConvBlock
  ResonantVadCnn ..> TorchModuleHost
  VadTrainer ..> ResonantVadCnn
  VadTrainer ..> VadDataset
  VadDataset ..> DatasetManifest
  DatasetManifest *-- ManifestEntry
  VadDataset ..> VadAugmenter
  VadDataset ..> TeacherLabeler
  VadDataset ..> MelFilterbank
  VadDataset ..> StreamingCmvn
  OnnxExporter ..> ResonantVadCnn
  OnnxExporter ..> OnnxSessionHost
  VadBenchmark ..> ResonantCnnRunner
  VadBenchmark ..> VadDataset
  VadTrainingCli ..> VadTrainer
  VadTrainingCli ..> OnnxExporter
  VadTrainingCli ..> VadBenchmark
  VadTrainingCli ..> SyntheticVadCorpus
  VadBenchmark ..> WebrtcVadRunner
  ManifestEntry ..> VocalStyle
  VadTrainingCli ..> SyntheticEnergyRunner
  TeacherLabeler ..> SyntheticEnergyRunner
```

## 4. Signatures

### `VadModelRunner` (existing, dsp_nodes)
Stateful detector consuming fixed 16 kHz hops; never raises from m_infer_into.


### `MelFilterbank` (new, dsp_math)
64-band log-mel (50 Hz - 8 kHz, HTK scale) of one Hann-windowed 512-sample frame at 16 kHz.

- `s_HzToMel(hz: float) -> float`: HTK mel value of a frequency in Hz.
- `s_MelToHz(mel: np.ndarray) -> np.ndarray`: Inverse HTK mapping for an array of mel values.
- `m_get_band_count() -> int`: Return the number of mel bands (64).
- `m_get_frame_length() -> int`: Return the analysis frame length in samples (512).
- `m_process_into(frame: np.ndarray, out: np.ndarray) -> bool`: Write the log-mel vector of one frame into out (len >= n_mels); False on bad input.

### `StreamingCmvn` (new, dsp_nodes)
Per-band exponential running mean and variance, bias-corrected during the first frames.

- `m_normalize_into(features: np.ndarray, out: np.ndarray) -> bool`: Update the running statistics with one frame and write the normalised vector.
- `m_get_frame_count() -> int`: Return how many frames updated the statistics since the last reset.
- `m_reset() -> bool`: Clear the statistics.

### `ResonantCnnRunner` (new, dsp_nodes)
One 20 ms hop in (window 32 ms = 192 overlap + 320 new samples), P(speech), P(singing) out.

- `s_DefaultModelPath() -> str`: Return <repo>/assets/models/resonant_vad_cnn.onnx next to the Silero default.
- `m_load(model_path: str) -> ServiceResult[bool]`: Open the model ('' = default path), validate the streaming contract, size the state.
- `m_get_backend_id() -> VadBackendId`: Return RESONANT_CNN.
- `m_get_model_sample_rate() -> int`: Return 16000.
- `m_get_hop_samples() -> int`: Return 320 (20 ms).
- `m_get_hop_ms() -> float`: Return 20 ms.
- `m_is_ready() -> bool`: Return True once a session satisfying the streaming contract is loaded.
- `m_supports_singing() -> bool`: Both heads are real: out[1] is P(singing).
- `m_infer_into(hop: np.ndarray, out: np.ndarray) -> bool`: Advance the 512-sample window by one hop and run the causal CNN once.
- `m_reset() -> bool`: Clear the window, the CMVN statistics and the recurrent state.

### `ResonantCnnConstants` (new, dsp_nodes)
The streaming ONNX contract shared by the runtime runner and tools/vad_training.


### `OnnxSessionHost` (edit, dsp_nodes)
Single-threaded CPU inference session loaded on demand via importlib.

- `m_get_input_shape(name: str) -> tuple[int, ...]`: Return the static input shape (symbolic dims become 1); empty when unknown.
- `m_get_output_names() -> tuple[str, ...]`: Return the model output names (empty when not loaded).

### `VadRunnerFactory` (edit, dsp_nodes)
Backend id + model path -> ready runner.

- `s_Create(backend: VadBackendId | None, model_path: str) -> ServiceResult[VadModelRunner]`: Return a ready runner, or an error (unknown backend, missing model, no ORT).
- `s_CreateWithFallback(backend: VadBackendId | None, model_path: str) -> VadModelRunner`: Return the requested runner; ResonantCNN falls back to Silero, then the heuristic one.

### `VadBackendId` (edit, dsp_nodes)
SILERO_ONNX, RESONANT_CNN (new), HEURISTIC.


### `TorchModuleHost` (new, vad_training)
Imports a module by name on first use and caches it; missing modules are ERROR results.

- `m_is_available(name: str) -> bool`: Return True when the module can be found without importing it.
- `m_get_module(name: str) -> ServiceResult[Any]`: Import (once) and return the module, or an ERROR result when it is unavailable.
- `m_require(name: str) -> Any`: Return the imported module or raise RuntimeError (code paths past the build check).

### `ManifestEntry` (new, vad_training)
Path, provenance and label role of a clip; shippable only for CC0 / CC-BY licences.

- `m_is_shippable() -> bool`: Return True when weights trained on this clip may be released (D4).
- `m_to_dict() -> dict[str, str]`: Serialize for the manifest JSON.
- `s_FromDict(raw: dict[str, object]) -> 'ManifestEntry'`: Parse one manifest record; raises ValueError on a missing or unknown field.

### `DatasetManifest` (new, vad_training)
Collects ManifestEntry rows; release builds only ever see the shippable subset.

- `s_RoleForFsd50kLabels(labels: list[str]) -> ManifestRole | None`: SINGING for singing classes, None (drop) for any other human voice, else NOISE.
- `m_add(entry: ManifestEntry) -> bool`: Append one entry.
- `m_add_fsd50k_clip(path: str, licence: str, labels: list[str], attribution: str = '') -> bool`: Add an FSD50K clip when its licence allows release and it is not a speech negative.
- `m_load(path: Path) -> ServiceResult[bool]`: Read a manifest JSON file; an error leaves the current entries untouched.
- `m_save(path: Path) -> bool`: Write the manifest JSON file.
- `m_iter_shippable() -> list[ManifestEntry]`: Entries allowed in release weights (CC0 / CC-BY only).
- `m_iter_all() -> list[ManifestEntry]`: Every entry including evaluation-only (NC / NC-SA) sources.
- `m_write_attribution(path: Path) -> bool`: Write ATTRIBUTION.md: each shippable source, licence, clip count and every distinct credit (`KD-041`).

### `VadDataset` (new, vad_training)
Item i is a pure function of (entries, seed, epoch, i): features [T, 64], labels [T, 2].

- `m_size() -> int`: Return the number of items of this split.
- `m_set_epoch(epoch: int) -> bool`: Draw new excerpts, noise and augmentation for the next pass over the data.
- `m_set_snr(snr_db: float | None) -> bool`: Mix noise at one fixed SNR (benchmark passes); None restores the random SNR.
- `m_get_entry(index: int) -> ManifestEntry`: Return the manifest entry behind item index.
- `m_get_audio_item(index: int) -> ServiceResult[tuple[np.ndarray, np.ndarray]]`: Return (augmented 16 kHz audio, labels [T, 2]); any runner can be scored on it.
- `m_get_item(index: int) -> ServiceResult[tuple[np.ndarray, np.ndarray]]`: Return (features [T, 64] float32, labels [T, 2] float32) for item index.
- `m_compute_features(audio: np.ndarray) -> np.ndarray`: Causal log-mel + streaming CMVN exactly as ResonantCnnRunner computes them.

### `VadAugmenter` (new, vad_training)
Every transform draws only from the supplied Generator, so items are reproducible.

- `m_augment(clean: np.ndarray, rng: np.random.Generator, noise: np.ndarray | None = None, snr_db: float | None = None) -> np.ndarray`: Return one augmented copy of clean (same length); snr_db None draws a random SNR.
- `m_mix_noise(x: np.ndarray, noise: np.ndarray, snr_db: float, rng: np.random.Generator) -> np.ndarray`: Add a looped noise excerpt scaled to the requested SNR against x.
- `m_apply_rir(x: np.ndarray, rng: np.random.Generator) -> np.ndarray`: Convolve with a direct path at t = 0 plus a decaying noise tail at a random DRR (0 to 15 dB, `KD-029`).
- `m_band_limit(x: np.ndarray, cutoff_hz: float) -> np.ndarray`: Brick-wall low-pass (telephone-like bandwidth) in the FFT domain.
- `m_add_clicks(x: np.ndarray, rng: np.random.Generator) -> np.ndarray`: Add 1-4 short decaying clicks (5-18 ms) such as keyboard or mouse noise.
- `m_pitch_shift(clean: np.ndarray, semitones: float) -> np.ndarray`: Resample-based pitch (and tempo) shift; apply to clean audio BEFORE labelling.
- `m_make_whisper(clean: np.ndarray, rng: np.random.Generator) -> np.ndarray`: Synthetic whisper: random-phase spectrum of the clip shaped by its own envelope.

### `TeacherLabeler` (new, vad_training)
Runs the teacher at its own hop and maps decisions onto the 20 ms training grid.

- `m_label(clean: np.ndarray) -> ServiceResult[np.ndarray]`: Return float32 labels (0/1) per 20 ms frame, or an ERROR when no teacher is available.

### `SeparableConvBlock` (new, vad_training)
One block; the same weights run on whole sequences (training) and frame by frame (stream).

- `m_cache_length() -> int`: Number of past input frames the block needs: (k - 1) * dilation.
- `m_build(dropout: float) -> ServiceResult[Any]`: Create the layer container (a torch ModuleDict) and return it for registration.
- `m_forward(x: Any, training: bool = False) -> Any`: Whole-sequence pass [B, C, T] -> [B, C, T] with causal zero left padding.
- `m_forward_step(x: Any, cache: Any) -> tuple[Any, Any]`: One frame [B, C, 1] with its cache [B, C, (k-1)*d]; returns (y, new_cache).

### `ResonantVadCnn` (new, vad_training)
Streaming-capable detector (plan 13-002): P(speech) and P(singing) per 20 ms frame.

- `m_build() -> ServiceResult[bool]`: Create every layer; an ERROR result when torch is not installed.
- `m_get_config() -> dict[str, object]`: Return the architecture so a checkpoint can rebuild the identical model.
- `m_get_container() -> Any`: Return the torch ModuleDict (parameters, train/eval, state_dict).
- `m_count_parameters() -> int`: Return the number of trainable parameters.
- `m_get_state_size() -> int`: Return the flattened streaming-state width S.
- `m_get_receptive_field() -> int`: Return the receptive field in frames.
- `m_forward(x: Any, training: bool = False) -> Any`: Sequence pass: features [B, 64, T] -> logits [B, 2, T] (speech, singing).
- `m_forward_step(features: Any, state: Any) -> tuple[Any, Any]`: One frame: features [B, 64], state [B, S] -> (probs [B, 2], state_out [B, S]).

### `VadTrainer` (new, vad_training)
Speaker-disjoint train/val loop; unusable items are counted, too many are an error.

- `m_train(epochs: int) -> ServiceResult[str]`: Train, validate each epoch and return the path of the best checkpoint.
- `m_validate() -> float`: Mean loss over the validation split (NaN when it is empty).

### `OnnxExporter` (new, vad_training)
features[1,64] + state_in[1,S] -> probs[1,2] + state_out[1,S] (the runtime contract).

- `m_load_model(ckpt: Path) -> ServiceResult[ResonantVadCnn]`: Rebuild the architecture stored in the checkpoint and load its weights (eval mode).
- `m_export(ckpt: Path, out: Path) -> ServiceResult[float]`: Export, check parity (<= 1e-4) and only then replace the output file atomically.
- `m_check_parity(model: ResonantVadCnn, onnx_path: Path) -> float`: Stream random frames through torch and onnxruntime; return the max abs difference.

### `VadBenchmark` (new, vad_training)
Scores the CNN against Silero, WebRTC VAD and the heuristic on the dataset labels.

- `m_run(model: Path, test_set: VadDataset) -> ServiceResult[dict[str, float]]`: Score every available runner; ERROR when the requested model cannot be loaded.
- `m_collect_items(test_set: VadDataset, snr_db: float | None) -> list[tuple[np.ndarray, np.ndarray, VocalStyle]]`: Render (audio, speech labels, style) once per pass so every runner hears the same.
- `m_score(runner: Any, items: list[tuple[np.ndarray, np.ndarray, VocalStyle]]) -> np.ndarray`: Speech scores [N, T]; frame t uses the last hop finished by its end (causal).
- `m_check_acceptance(report: dict[str, float]) -> ServiceResult[bool]`: Gate T-13002-09: F1 within 2 points of Silero, better on whisper and yell.
- `m_compute_metrics(scores: np.ndarray, labels: np.ndarray) -> dict[str, float]`: F1, false-alarm rate at 2 % false rejection, onset latency and clipped-onset rate.

### `SyntheticVadCorpus` (new, vad_training)
Harmonic bursts (speech-like), vibrato tones (singing-like) and coloured noise (negatives).

- `m_write(out_dir: Path, per_split: int = 2, seed: int = 3) -> tuple[DatasetManifest, Path]`: Write voice and noise clips for all three splits; return the manifest and its path.

### `VadTrainingCli` (new, vad_training)
Thin orchestration only; every step is a unit-tested class.

- `s_Main(argv: list[str] | None = None) -> int`: Run the selected command; returns a process exit code.

### `WebrtcVadRunner` (new, vad_training)
Duck-typed VadModelRunner: a hard 0/1 decision per 20 ms hop, no singing head.

- `m_load() -> ServiceResult[bool]`: Create the detector, or an ERROR result when webrtcvad is not installed.
- `m_get_hop_samples() -> int`: Return 320 (20 ms at 16 kHz).
- `m_infer_into(hop: np.ndarray, out: np.ndarray) -> bool`: Write 1.0 or 0.0 into out[0] and NaN into out[1].
- `m_reset() -> bool`: Drop the adaptive noise model by creating a fresh detector.

### `SyntheticEnergyRunner` (new, vad_training)
Duck-typed VadModelRunner: p = 1 when a 20 ms hop of the clean clip is loud.

- `m_get_hop_samples() -> int`: Return 320 (20 ms at 16 kHz).
- `m_infer_into(hop: np.ndarray, out: np.ndarray) -> bool`: Write 1.0 for a loud hop, else 0.0; no singing head.
- `m_reset() -> bool`: Stateless.

### `VocalStyle` (new, vad_training)
UNSPECIFIED, NORMAL, WHISPER, YELL: optional manifest field that groups benchmark scores.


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
| S1 | Licence-aware DatasetManifest + ManifestEntry + attribution (Common Voice excluded, O1) | tools | `tools/vad_training/dataset_manifest/dataset_manifest.py`, `tools/vad_training/manifest_entry/manifest_entry.py` | `pytest tests/test_tools/test_dataset_manifest.py -q` |
| S2 | MelFilterbank and StreamingCmvn (real-time side, no torch) | dsp_math/dsp_nodes | `src/dsp_math/mel_filterbank/mel_filterbank.py`, `src/dsp_nodes/speech_gate/streaming_cmvn/streaming_cmvn.py` | `pytest tests/test_dsp_math/test_mel_filterbank.py tests/test_dsp/test_streaming_cmvn.py -q` |
| S3 | Training tooling behind TorchModuleHost (type-checked, torch lazy) | tools | `tools/vad_training/torch_module_host/torch_module_host.py`, `tools/vad_training/vad_augmenter/vad_augmenter.py`, `tools/vad_training/teacher_labeler/teacher_labeler.py`, `tools/vad_training/vad_dataset/vad_dataset.py` | `pytest tests/test_tools -q` |
| S4 | Model, trainer, exporter, benchmark, CLI and the synthetic smoke run (training venv) | tools | `tools/vad_training/resonant_vad_cnn/resonant_vad_cnn.py`, `tools/vad_training/vad_trainer/vad_trainer.py`, `tools/vad_training/onnx_exporter/onnx_exporter.py`, `tools/vad_training/vad_benchmark/vad_benchmark.py`, `tools/vad_training/vad_training_cli/vad_training_cli.py` | `py tools/vad_training/__init__.py smoke (training venv)` |
| S5 | ResonantCnnRunner + factory backend + singing support + UI backend button | dsp_nodes | `src/dsp_nodes/speech_gate/resonant_cnn_runner/resonant_cnn_runner.py`, `src/dsp_nodes/speech_gate/vad_runner_factory/vad_runner_factory.py`, `src/dsp_nodes/speech_gate/onnx_session_host/onnx_session_host.py` | `pytest tests/test_dsp/test_resonant_cnn_runner.py -q` |
| S6 | Real training run and acceptance benchmark (skipped by the user, in BACKLOG.md) and docs sync | docs | `docs/dsp_research/neural_vad_gate.md`, `DSP_SPECIFICATION.md` | `py tools/docs_extractor/__init__.py --verify` |

## 8. TDD Test Contract (automated tests written and passing; not done: T-13002-09)
| Id | File | Test | Verifies | Threshold | Status |
|---|---|---|---|---|---|
| T-13002-01 | `tests/test_tools/test_dataset_manifest.py` | `test_only_cc0_cc_by_entries_are_shippable` | NC / NC-SA sources (EARS, LibriVAD) are never shippable; FSD50K keeps CC0+CC-BY clips; human-voice classes are not negatives. |  | written |
| T-13002-02 | `tests/test_dsp_math/test_mel_filterbank.py` | `test_matches_reference_on_fixed_frame` | 64-band log-mel equals an independent loop reference (librosa is not a dependency). | abs err <= 1e-4 | written |
| T-13002-03 | `tests/test_dsp/test_streaming_cmvn.py` | `test_running_stats_converge_and_reset` | Statistics converge on stationary input; reset clears them; a level step stays visible (no peak normalisation). |  | written |
| T-13002-04 | `tests/test_tools/test_torch_module_host.py` | `test_missing_torch_returns_error_result` | Without the module the facade returns an ERROR result (CI has no torch). |  | written |
| T-13002-05 | `tests/test_tools/test_resonant_vad_cnn_size.py` | `test_parameter_budget` | Default model is 22,978 parameters (<= 100 K), receptive field 61 frames; streaming step equals the sequence forward (skipped without torch). | <= 100 K | written |
| T-13002-06 | `tests/test_tools/test_onnx_exporter_parity.py` | `test_onnx_matches_torch_and_loads_in_the_runtime_runner` | Stateful ONNX equals torch (1.2e-7 measured) and the production ResonantCnnRunner streams the file (skipped without torch/onnxscript). | <= 1e-4 | written |
| T-13002-07 | `tests/test_dsp/test_resonant_cnn_runner.py` | `test_runner_contract` | Satisfies the VadModelRunner contract (LSP) with a stub ONNX host; state carry-over, window overlap, wrong I/O rejection and factory fallback. |  | written |
| T-13002-08 | `tests/test_dsp/test_resonant_cnn_runner.py` | `test_singing_toggle_with_cnn_backend` | p_eff = max(p_speech, p_singing) only when singingOpensGate is on (runner injected into the node). |  | written |
| T-13002-09 | `BACKLOG.md` | `real training run + `benchmark` acceptance gate` | Within 2 F1 points of Silero on LibriSpeech+MUSAN test and better on whisper/yell. The gate itself is tested (T-13002-18); the run was skipped by the user. | F1 delta <= 2 pts | pending |
| T-13002-10 | `tests/test_tools/test_vad_dataset.py` | `test_training_features_equal_runtime_features` | Dataset (training) features equal the per-hop features the runtime runner feeds the model for the same audio. | abs err <= 1e-4 | written |
| T-13002-11 | `tests/test_tools/test_vad_dataset.py` | `test_no_clip_is_shared_between_splits` | Voices, noise and music are split by a stable hash; no clip is shared between train, val and test. |  | written |
| T-13002-12 | `tests/test_tools/test_vad_augmenter.py` | `test_noise_mix_hits_requested_snr` | Noise mixing hits the requested SNR; seeded output is reproducible; band limit, whisper and pitch shift behave. |  | written |
| T-13002-13 | `tests/test_tools/test_teacher_labeler.py` | `test_hysteresis_and_grid_mapping` | Teacher on/off hysteresis maps to 20 ms frames; a missing teacher is an ERROR result. |  | written |
| T-13002-14 | `tests/test_tools/test_vad_benchmark.py` | `test_late_detector_reports_latency_and_clipping` | F1, FAR at 2 % FRR, onset latency and clipped-onset rate on synthetic scores. |  | written |
| T-13002-15 | `tests/test_tools/test_vad_training_cli.py` | `test_attribution_command_writes_only_shippable_sources` | CLI exit codes and ATTRIBUTION.md contain only shippable sources. |  | written |
| T-13002-16 | `tests/test_tools/test_vad_trainer.py` | `test_unreadable_clips_fail_without_a_checkpoint` | Unusable data is an ERROR without a checkpoint; an empty validation split keeps the best epoch by training loss (skipped without torch). |  | written |
| T-13002-17 | `tests/test_tools/test_onnx_exporter_parity.py` | `test_failed_parity_keeps_the_installed_model` | A failed export neither replaces the installed model nor leaves a temporary file (skipped without torch). |  | written |
| T-13002-18 | `tests/test_tools/test_vad_benchmark.py` | `test_acceptance_gate` | F1 within 2 points of Silero and better on whisper and yell; an unloadable model is an ERROR; scores only use finished hops. |  | written |
| T-13002-19 | `tests/test_tools/test_vad_dataset.py` | `test_every_epoch_draws_new_audio_reproducibly` | New excerpts and augmentation per epoch, reproducible; noise clips are all-negative items. |  | written |

## 9. Decisions & Open Questions
- **D1**: The real-time side (mel, CMVN, runner) lives in src/ and never imports torch; training lives in tools/vad_training behind one lazy facade (D7, Q3).
- **D2**: Two-head output P(speech), P(singing) honours the 'singing is not speaking by default' toggle (Q5); the existing worker already applies p_eff = max(speech, singing) only for runners with a singing head.
- **D3**: Architecture numbers are hypotheses: 64 log-mel (50 Hz-8 kHz, HTK, 512-pt Hann), input conv 64->64, 4 causal separable residual blocks k=5 dilations 1,2,4,8 (61-frame field), two sigmoid heads: 22,978 parameters. The log-mel vs MFCC ablation needs real data and stays open with the training run.
- **D4**: Shippable weights use only CC0/CC-BY data (DatasetManifest enforces it); EARS (CC BY-NC) and LibriVAD (CC BY-NC-SA) are evaluation-only.
- **D5**: AS-BUILT ONNX contract (ResonantCnnConstants): inputs features[1,64] + state_in[1,S], outputs probs[1,2] + state_out[1,S]; S = 3840 for the default model (flattened per-block conv caches). One 20 ms hop in = one frame (window 512 = 192 old + 320 new samples).
- **D6**: AS-BUILT: training and runtime share MelFilterbank and StreamingCmvn from src, so features are identical by construction (test T-13002-10).
- **D7**: AS-BUILT: the torch build available here has no TorchScript tracing, so OnnxExporter exports through the dynamo exporter (needs onnxscript, added to requirements-training.txt) with a dynamically created Module wrapper; parity 1.2e-7.
- **D8**: AS-BUILT: the CLI is py tools/vad_training/__init__.py <attribution|train|export|benchmark|smoke>. `smoke` runs the chain on a synthetic corpus with an energy teacher; held-out F1 rises from 0.27 (2 epochs) to 0.70 (40 epochs), which shows that the chain learns. It says nothing about real speech.
- **D9**: AS-BUILT: selecting backend 'resonant_cnn' without the model file is rejected and the running detector stays. Only a runner rebuilt with this backend already configured falls back to Silero, then the heuristic. modelPath '' means assets/models/resonant_vad_cnn.onnx (no pinned hash: the file is project-trained).
- **O1**: DECIDED (plan fallback, agent): Mozilla Common Voice is excluded because its terms could not be machine-verified; add it later only after the licence is confirmed at download time.
- **O2**: DECIDED 2026-12-17 / 2026-12-19 (user): the real training run is deferred to the late prototype stage together with 13-004 and 13-005; the infrastructure is ready. Tracked in `BACKLOG.md`.
- **O3**: DEFERRED (agent): Git LFS for tests/samples/vad is added together with the first sample corpus; no sample data is committed yet.
- **D10**: AS-BUILT: the benchmark reports overall, per SNR (-5, 0, 5, 10, 20 dB) and per vocal style against Silero, WebRTC VAD and the heuristic. Labels come from Silero on the clean clip, so Silero's own score is optimistic; a final claim needs human labels.
- **O4**: OPEN (user, UX): what the 'ResonantVAD (Own CNN)' button does until weights exist. Today the choice is rejected with a toast and reverted. Proposed: disable it with a 'not trained yet' note.

## 10. Risks
- Compute/time cost of training (O2); label noise from teacher distillation.
- Licence mistakes in datasets (mitigated by DatasetManifest tests and ATTRIBUTION.md).
- Accuracy on whisper/yell may not beat Silero; acceptance gate T-13002-09 decides whether the model ships.
- torch/torchaudio dependency drift is isolated to the training venv.

## 11. Sync After Implementation
Done: deck bundles regenerated (`py tools/docs_extractor/__init__.py`), tests `written`, `DSP_SPECIFICATION.md`, `ARCHITECTURE.md`, `GUI_SPECIFICATION.md`, `POC_DEVELOPMENT_PLAN.md`, `MANUAL_TESTING_PLAN.md` and `CHANGELOG.md` updated.
