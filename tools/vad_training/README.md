# tools/vad_training - ResonantVAD-CNN training toolchain (Task 13-002)

Status: **toolchain implemented** (2026-12-17, plan [`m13_002_causal_cnn_plan.md`](../../docs/plans/m13_002_causal_cnn_plan.md) v2.0 as-built). The pipeline is verified end to end on a synthetic corpus (`smoke`); the real training run waits for the compute and data decision (plan O2).
Research: [`docs/dsp_research/neural_vad_gate.md`](../../docs/dsp_research/neural_vad_gate.md).
Environment: separate venv from `requirements-training.txt` (D7). Runtime never imports `torch`.

## Dataset register (licence-aware; `shippable=False` entries are excluded from release builds, D4)

| Dataset | Role | Licence | Shippable | Source | Verified |
| :--- | :--- | :--- | :-: | :--- | :-: |
| LibriSpeech | speech | CC BY 4.0 | yes | https://www.openslr.org/12 | OpenSLR 12 fetched |
| MUSAN | noise/music/speech (~109 h: 60 s / 42.5 m / ~6 n) | CC BY 4.0 | yes | https://www.openslr.org/17 | OpenSLR 17 & arXiv:1510.08484 |
| FSD50K | hard negatives (51,197 clips / 108.3 h) | CC BY 4.0 dataset; per clip CC0/CC-BY/CC-BY-NC/Sampling+ (keep CC0 + CC-BY) | per clip | https://huggingface.co/datasets/Fhrozen/FSD50k | arXiv:2010.00475 & HF tag |
| BERSt | shouted speech (48 kHz) | CC BY 4.0 | yes | https://huggingface.co/datasets/Rosie-Lab/BERSt | HF README fetched |
| Common Voice | multilingual speech | CC0 1.0 (confirm terms on download) | yes | https://commonvoice.mozilla.org/datasets | search verified |
| EARS | whisper..yell, 7 styles (100 h / 107 spk) | CC BY-NC 4.0 | **no** (D4) | https://github.com/facebookresearch/ears_dataset | GitHub LICENSE & README fetched |
| LibriVAD | benchmark (has Forced_alignments) | CC BY-NC-SA 4.0 | **no** | https://huggingface.co/datasets/LibriVAD/LibriVAD | GitHub README & HF tag |
| DNS Challenge subsets | noise/RIR | MIT code / CC BY 4.0 repo; mixed subsets (skip DEMAND CC BY-SA 3.0) | per subset | https://github.com/microsoft/DNS-Challenge | GitHub LICENSE fetched |

Datasets are downloaded to `data/vad/` (git-ignored; never committed).

## Usage (training venv only; the app never imports torch)

```powershell
py -m venv .venv-train
# Only for --device cuda, before the requirements: the CUDA build of PyTorch comes from its own index
.\.venv-train\Scripts\pip install torch --index-url https://download.pytorch.org/whl/cu128
.\.venv-train\Scripts\pip install -r requirements-training.txt
.\.venv-train\Scripts\python tools\vad_training\__init__.py smoke                         # synthetic end-to-end check (CPU, ~10 s)
.\.venv-train\Scripts\python tools\vad_training\__init__.py attribution --manifest data\vad\manifest.json
.\.venv-train\Scripts\python tools\vad_training\__init__.py train --manifest data\vad\manifest.json --epochs 30 --device cuda
.\.venv-train\Scripts\python tools\vad_training\__init__.py export --ckpt data\vad\checkpoints\ckpt_best.pt
.\.venv-train\Scripts\python tools\vad_training\__init__.py benchmark --model assets\models\resonant_vad_cnn.onnx --manifest data\vad\manifest.json
```

`train` and `benchmark` use Silero as the teacher (needs `onnxruntime` and the downloaded model). The manifest JSON lists clips with `path, source, licence, role, speaker_id, attribution`; only CC0 / CC-BY clips are used for release weights (`DatasetManifest`). `attribution` is the author credit of a CC-BY clip: the `attribution` command writes every one of them into the credits. `train` writes the best epoch to `ckpt_best.pt`; the file of an earlier run in the same folder is kept as `ckpt_best_1.pt`, `ckpt_best_2.pt` and so on. The exported ONNX is picked up by backend `resonant_cnn` (Advanced mode of the speech gate) and cannot be selected while the file is missing. `benchmark` exits 0 when the acceptance gate is met, 3 when it is not, 1 on errors. Optional manifest field `style` (`normal`, `whisper`, `yell`) groups the scores; the gate needs whisper and yell clips.

## Layout (as built)
One directory per class (`tools/` is a STRICT root): `optional_module_host/`, `manifest_entry/`, `dataset_manifest/`, `speaker_splitter/`, `singing_labeler/`, `checkpoint_score/`, `labelled_clip/`, `labelled_features/`, `epoch_result/`, `clip_scorer/`, `vad_metrics/`, `vad_acceptance_gate/`, `benchmark_runner_loader/`, `vad_dataset/`, `vad_augmenter/`, `teacher_labeler/`,
`separable_conv_block/`, `resonant_vad_cnn/`, `vad_trainer/`, `onnx_exporter/`, `vad_benchmark/`, `synthetic_vad_corpus/`, `synthetic_energy_runner/`, `webrtc_vad_runner/`, `vad_training_cli/`, `vad_training_constants/`; enums in `enums.py`.
Explicit return types, Hungarian notation, try/except/finally - same rules as `src/`. The code stays type-checked in CI;
`torch` is reached only through a lazy-import `optional_module_host/` facade (Q3). Sample data (`data/vad/`) is excluded from scans
and will move to Git LFS (CC0/CC-BY clips with attribution only; never NC/NC-SA sources).

Licence/label rules (plan v2.0): FSD50K clips CC0 + CC-BY only; voice classes never used as negatives; MUSAN vocal music and FSD50K Singing
are kept and labelled **singing** (two-head net, UI toggle `singingOpensGate`).
