# tools/vad_training - ResonantVAD-CNN training toolchain (Task 13-002)

Status: **scaffold only** - no code until the M13 plan deck is approved
([`docs/plans/m13_neural_speech_gate_plan.md`](../../docs/plans/m13_neural_speech_gate_plan.md)).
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

## Planned layout (plan v2 §2.2)
One directory per class (`tools/` is a STRICT root): `dataset_manifest/`, `vad_dataset/`, `vad_augmenter/`, `teacher_labeler/`,
`separable_conv_block/`, `resonant_vad_cnn/`, `vad_trainer/`, `onnx_exporter/`, `vad_benchmark/`; Enums in `enums.py`.
Explicit return types, Hungarian notation, try/except/finally - same rules as `src/`. The code stays type-checked in CI;
`torch` is reached only through a lazy-import `torch_module_host/` facade (Q3). Sample data (`data/vad/`) is excluded from scans
and will move to Git LFS (CC0/CC-BY clips with attribution only; never NC/NC-SA sources).

Licence/label rules (plan v2.1): FSD50K clips CC0 + CC-BY only; voice classes never used as negatives; MUSAN vocal music and FSD50K Singing
are kept and labelled **singing** (two-head net, UI toggle `singingOpensGate`).
