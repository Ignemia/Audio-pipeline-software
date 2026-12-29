# Third-party notices

The AGPL licence of Simply Voice does not replace the licences below. Each part keeps its own.

## Bundled fonts (`frontend/webapp/public/RobotoMono-OFL.txt`, shipped to `frontend/webapp/dist/RobotoMono-OFL.txt`)

| Font | Licence | Text | Source |
|---|---|---|---|
| Roboto Mono | SIL Open Font License 1.1, Copyright 2015 The Roboto Mono Project Authors | `RobotoMono-OFL.txt` | https://github.com/googlefonts/robotomono |

The bundled files are version 3.001, the Google Fonts subsets `latin` and `latin-ext`, in `frontend/webapp/src/assets/fonts/`:

| File | SHA-256 |
|---|---|
| `roboto-mono-latin.woff2` | `b81cd55177300649be8f95b3b747d721ce607e8ed2856e25bd0c630cfd631faf` |
| `roboto-mono-latin-ext.woff2` | `4cc0d52e0fa37c28084e0cbce3589a8ab32dd21e6ea619489c5f7c6e8c43b922` |

## Test audio (`tests/samples/`)

The six voice clips come from the Kaggle dataset
[Speech Noise Dataset](https://www.kaggle.com/datasets/abdullahhaydarkadolu/speech-noise-dataset). They are test inputs
only and are **not** covered by the AGPL licence of this project. Their own terms have not been confirmed, so check the
dataset page before you redistribute them. They will be replaced.

## Libraries installed with the app

Their licence files are part of each installed package.

| Library | Licence |
|---|---|
| NumPy, SciPy | BSD-3-Clause |
| psutil | BSD-3-Clause |
| sounddevice (and the PortAudio library it loads) | MIT |
| ONNX Runtime | MIT |
| DirectML, shipped inside `onnxruntime-directml` | Microsoft software licence terms (not open source) |
| Vue (built into the web app and the documentation pages) | MIT |
| axios, lodash-es (built into the documentation pages only) | MIT |

## Training tools (only from `requirements-training.txt`)

The app does not install or load them; they train the project's own speech detector.

| Package | Licence |
|---|---|
| PyTorch, torchaudio | BSD-style |
| ONNX | Apache-2.0 |
| ONNX Script | MIT |
| silero-vad | MIT |
| webrtcvad-wheels (and the WebRTC code inside it) | MIT, BSD-3-Clause |
| soundfile | BSD-3-Clause |

## Downloaded models (`assets/models/`)

Setup or the app downloads them, with their licence texts. None of them is part of this repository.

| Model | Licence | Text | Source |
|---|---|---|---|
| DPDFNet-2, DPDFNet-8 (48 kHz HR) | Apache-2.0 | `LICENSE-dpdfnet2`, `LICENSE-dpdfnet8` | https://github.com/ceva-ip/DPDFNet |
| FastEnhancer-S, FastEnhancer-M | MIT, Copyright (c) 2025 AHN Sung Hwan | `LICENSE-fastenhancer_s`, `LICENSE-fastenhancer_m` | https://github.com/aask1357/fastenhancer |
| Silero VAD | MIT, Copyright (c) 2020-present Silero Team | `LICENSE-silero-vad` | https://github.com/snakers4/silero-vad |

## Optional downloads (only when you run the install command)

| Part | Command | Licence |
|---|---|---|
| Inworld Voice Isolator, code and weights, Copyright 2026 Inworld AI | `run.ps1 install-inworld` | Apache-2.0; `LICENSE` and `NOTICE` are saved beside the download |
| Inworld MLX port by Moonbox (Apple chips) | `python tools/inworld_runtime/__init__.py install` | Apache-2.0; `LICENSE` and `NOTICE` are saved beside the download |
| PyTorch, torchaudio | part of the Inworld install | BSD-style |
| NVIDIA CUDA and cuDNN libraries, shipped inside the CUDA build of PyTorch | part of the Inworld install | NVIDIA's licence terms (not open source) |
| triton-windows, safetensors, huggingface_hub, setuptools, soundfile | part of the Inworld install | MIT, Apache-2.0 or BSD |
| MLX (Apple chips) | `python tools/inworld_runtime/__init__.py install` | MIT |
| Windows ML packages and Intel's NPU provider | `run.ps1 install-npu` | Microsoft and Intel licence terms (not open source) |
