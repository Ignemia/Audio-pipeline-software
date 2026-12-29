# AI Noise Suppression (M16 `denoise`): model survey, benchmark and selection

Status: research behind the M16 plan, which is implemented (`docs/plans/m16_ai_denoise_plan.md`). Sources accessed 2026-12-21; measured 2026-12-21 and 2026-12-22.

## 0. Requirements (user, 2026-12-21)

| Requirement | Light tier (RTX 5060, RX 9060 and below, including no GPU) | Strong tier (RTX 5060 Ti, RX 9070 XT and above) |
|---|---|---|
| Output quality | best in tier | best in tier |
| Inference delay | lowest | lowest |
| Inference device | GPU, AMD and NVIDIA | GPU, AMD and NVIDIA |
| Overhead | minimum, least GPU memory | not a primary constraint |
| Licence | must be usable free in an open-source project. Non-commercial weights are allowed in the Python POC but must be flagged and must not go into the separate Rust version | same |

## 1. Selection (user decision, 2026-12-22)

**Decided by the user on 2026-12-22, replaces the table below:**

| Where | Models | Why |
|---|---|---|
| Processor | DPDFNet-8, DPDFNet-2 for weak PCs | best noise removal and whispers; too heavy for graphics cards (53% and 15% of an RTX 4070 Ti) |
| Graphics card | FastEnhancer-S (4%) and M (9%) on any brand; Inworld on NVIDIA and Mac | low load and 21 ms delay; Inworld for the best voice |
| NPU | FastEnhancer-S and M | fixed graph, already ported to an NPU by others (section 10) |

FastEnhancer-L (17% load for 0.6 dB more than M) and DeepFilterNet3 (loses 23% of whispers) were considered and dropped. Evidence in sections 2, 9 and 10, plan in [`../plans/m16_people_first_denoise_plan.md`](../plans/m16_people_first_denoise_plan.md).

First selection, as built in Task 16-003:

| Tier | Model | Quality (OVRL / SI-SDR) | Total delay | GPU time per 10 ms | VRAM | Licence |
|---|---|---|---|---|---|---|
| Medium | **DPDFNet-8 48 kHz HR** (ONNX, DirectML) | 2.95 / 19.5 dB (full set) | 60 ms | 6.1 ms | 109 MB | Apache-2.0 |
| High | **Inworld Voice Isolator realtime** (PyTorch, CUDA, fused kernels and CUDA graphs) | 2.83 / 20.7 dB (54-clip subset; DPDFNet-8 there: 2.98 / 19.9 dB) | 71 ms | 3.2 ms | 1.3 GB | Apache-2.0 |

### Inworld usability check (RTX 4070 Ti, Windows, live-speed feed)

| Setup | Median / worst 1% ms | Budget ms | Late % | Delay ms |
|---|---|---|---|---|
| PyPI package 1.0.0, 10 ms pieces | 13.7 / 17.8 | 10 | 100 (falls behind) | 71 |
| PyPI package 1.0.0, 20 ms pieces | 14.4 / 18.5 | 20 | 0.6 | 81 |
| GitHub `2c7fa05`, fused kernels | 6.5 / 9.4 | 10 | 0.4 | 71 |
| **GitHub `2c7fa05`, fused kernels + CUDA graphs** (`window_frames=400`) | **3.2 / 4.4** | 10 | 0.2 | 71 |
| Fused kernels + graphs, a game and another CUDA job running | 5.1 / 9.9 | 10 | about 10 (refused by the start check) | 71 |
| Same, another CUDA job saturating the GPU (98%) | 19.0 / 28.6 | 10 | 62 (falls behind) | 71 |

The fast setup keeps the quality: on 19 noisy clips it scores 18.7 dB / 2.86 / 0.91 (SI-SDR / OVRL / ESTOI), against 18.8 / 2.87 / 0.91 before.

Conditions on the high tier:

- **NVIDIA only for now.** The fused kernels switch themselves off on AMD's PyTorch. RX 9070 XT users get DPDFNet-8 until an AMD path is proven.
- Needs the GitHub version, PyTorch with CUDA, and Triton. On Windows, Triton came from the community package `triton-windows` 3.9.0.post30.
- A buffer catches late blocks first; what still comes too late is replaced by the dry signal or silence (section 6, "Late blocks"). The model never switches by itself (user decision, 2026-12-22). A real game has not been tested.
- No official ONNX export, so another runtime needs a port or a conversion.

### Runtimes and code added by the optional installers

The installers download these onto the user's computer; the project redistributes none of them. Licences marked "installed metadata" were read from the package metadata of an Inworld environment built by `run.ps1 install-inworld` (2026-12-23).

| Component | Pinned version or revision | Licence | Source of the licence |
|---|---|---|---|
| PyTorch (`torch`, `torchaudio`) | 2.11.0+cu128 | BSD-3-Clause (`torchaudio`: "BSD License") | installed metadata |
| `triton-windows` | 3.9.0.post30 | MIT | installed metadata |
| Inworld voice isolation package | commit `2c7fa05` (version 1.0.0) | Apache-2.0 | installed metadata |
| `numpy`, `safetensors`, `huggingface_hub`, `soundfile`, `setuptools` | 2.5.5, 0.8.0, 2.8.0, 0.14.0, 78.1.0 (`requirements-inworld.txt` and its `.lock`, as for PyTorch and `triton-windows`) | BSD-3-Clause and others, Apache-2.0, Apache-2.0, BSD-3-Clause, MIT | installed metadata |
| `hatchling`, `hatch-fancy-pypi-readme` (build Inworld's package) | 1.33.0, 25.1.0 (same files) | not verified | - |
| MLX (`mlx`, Mac) | 0.33.0 | not verified | - |
| Moonbox MLX port of Inworld (downloaded and run) | revision `ff92fd1` | Apache-2.0 | comment in `InferenceConstants`; its LICENSE and NOTICE are saved beside the files |
| `onnxruntime-windowsml` (NPU) | 1.25.2.202605110140 | not verified | - |
| Windows ML packages (`wasdk-*`, NPU) | 2.3.0 | not verified | - |
| Windows App Runtime (NPU, through `winget`) | 2.3.1 | not verified | - |
| Intel OpenVINO execution provider (NPU, downloaded by Windows) | not pinned | not verified | terms: [list](https://learn.microsoft.com/windows/ai/new-windows-ml/supported-execution-providers) |

### Other options considered

| Option | Choose it when |
|---|---|
| FastEnhancer-M | delay first (21 ms), or a smaller footprint (86 MB) |
| DPDFNet-2 | nearly DPDFNet-8 quality at a third of the GPU time |
| HarmoChrono `se_pro` / `se_base` | voice preservation. **Non-commercial: not for the separate Rust version** |

## 2. Measured results

**Method.** 166 clips at 48 kHz: EARS speech (normal, high, low and whispered) mixed with keyboard, appliance, sudden-event, music and ambient noise at -5, 5 and 15 dB; a competing talker; clean speech; noise alone; and the three `tests/samples` pairs. Frame-by-frame streaming, except where noted. SI-SDR, ESTOI and spectral distance are computed after a 100 Hz high-pass, because the EARS references contain strong rumble below 40 Hz that denoisers rightly remove. Higher is better except HF distance and whisper loss.

### Quality (full set; first six columns are the 120 noisy mixes)

| Model | DNSMOS OVRL | SIG | BAK | SI-SDR dB | ESTOI | HF distance dB | Clean-speech SI-SDR dB | Whisper frames lost % | Noise-only reduction dB |
|---|---|---|---|---|---|---|---|---|---|
| Unprocessed input | 2.03 | 2.62 | 2.23 | 6.0 | 0.76 | 2.9 | - | 0 | 0 |
| RNNoise 0.2 | 2.86 | 3.14 | 3.96 | 10.2 | 0.76 | 1.9 | 15 | 25.3 | 27 |
| GTCRN (16 kHz) | 2.65 | 2.99 | 3.62 | 11.9 | 0.81 | 5.1 | 18 | 8.5 | 22 |
| UL-UNAS (16 kHz) | 2.70 | 3.03 | 3.67 | 12.2 | 0.82 | 5.1 | 17 | 26.1 | 19 |
| Hush (16 kHz) | 2.69 | 3.04 | 3.62 | 8.8 | 0.80 | 5.2 | 12 | 27.1 | 27 |
| FastEnhancer-T | 2.60 | 2.89 | 3.70 | 12.7 | 0.80 | 1.5 | 48 | 10.3 | 18 |
| FastEnhancer-B | 2.70 | 2.96 | 3.78 | 15.0 | 0.82 | 1.4 | 49 | 9.2 | 22 |
| FastEnhancer-S | 2.73 | 2.98 | 3.77 | 16.0 | 0.84 | 1.2 | 49 | 6.3 | 19 |
| **FastEnhancer-M** | 2.80 | 3.07 | 3.82 | 17.8 | 0.87 | 1.1 | 56 | 5.2 | 23 |
| FastEnhancer-L | 2.78 | 3.06 | 3.76 | 18.4 | 0.88 | 1.0 | 58 | 5.6 | 25 |
| DeepFilterNet3 | 2.84 | 3.12 | 3.80 | 14.4 | 0.83 | 1.4 | 28 | 22.6 | 31 |
| DeepFilterNet3-LL | 2.86 | 3.12 | 3.81 | 15.5 | 0.87 | 1.3 | 30 | 7.9 | 27 |
| DPDFNet-2 | 2.93 | 3.18 | 3.98 | 18.9 | 0.90 | 1.0 | 36 | 1.7 | 52 |
| **DPDFNet-8** | 2.95 | 3.20 | 3.99 | 19.5 | 0.91 | 1.0 | 36 | 1.4 | 59 |
| HarmoChrono `se_base` | 2.75 | 3.09 | 3.53 | 18.4 | 0.90 | 1.0 | 59 | 0.8 | 27 |

Whisper loss is the share of active frames in whispered clips (clean and noisy) turned down by more than 15 dB.

Two models were scored only on a 54-clip subset. Compare them with these subset scores, not with the table above:

| Subset (54 clips) | OVRL | SI-SDR dB | ESTOI | Whisper frames lost % |
|---|---|---|---|---|
| Inworld realtime | 2.83 | 20.7 | 0.93 | 0.6 |
| HarmoChrono `se_pro` | 2.84 | 18.9 | 0.91 | 0.9 |
| DPDFNet-8 | 2.98 | 19.9 | 0.92 | 1.0 |
| FastEnhancer-M | 2.85 | 18.0 | 0.88 | 6.8 |

### Delay, GPU time and memory (RTX 4070 Ti, idle)

Total delay is measured, worst case within a frame: window, look-ahead and frame buffering, without compute time or audio-device buffers.

| Model | Total delay ms | Frame ms | DirectML median / worst 1% ms | Late frames % | VRAM MB | AMD integrated GPU median / worst 1% ms |
|---|---|---|---|---|---|---|
| FastEnhancer-T | 21 | 10.7 | 0.7 / 1.4 | 0 | 18 | 2.2 / 2.7 |
| FastEnhancer-B | 21 | 10.7 | 0.9 / 1.7 | 0 | 19 | 2.5 / 3.0 |
| FastEnhancer-S | 21 | 10.7 | 0.9 / 1.7 | 0 | 20 | 2.9 / 3.3 |
| **FastEnhancer-M** | 21 | 6.7 | 1.0 / 1.9 | 0.1 | 86 | 3.6 / 4.2 |
| FastEnhancer-L | 21 | 4.2 | 1.2 / 2.2 | 0 | 90 | 3.4 / 4.2 (2.6% late) |
| GTCRN | 32 | 16 | 2.5 / 4.0 | 0 | 85 | 3.7 / 4.3 |
| DPDFNet-2 | 60 | 10 | 2.2 / 3.3 | 0 | 95 | 4.2 / 4.7 |
| **DPDFNet-8** | 60 | 10 | 6.1 / 7.6 | 0 | 109 | 8.1 / 9.3 (0.9% late) |
| HarmoChrono `se_base` | 63 | 10 | 4.4 / 5.1 | 0 | 134 | 18.1 / 20.4 (always late) |
| HarmoChrono `se_pro` | 63 (from its published delay) | 10 | 7.7 / 8.8 | 0.1 | 197 | not run |
| Inworld realtime (PyPI package; see section 1 for the fast setup) | 71 | 10 | 13.1 / 17.5 | not real time | 966 | not run |
| DeepFilterNet3 / LL | 40 / 20 | 10 | about 17 / 20 (estimate) | - | not comparable | about 16 / 18 (estimate) |
| RNNoise | 30 | 10 | no GPU version | - | 0 | - |

**Busy GPU.** With another job holding the card at about 94%, DirectML stayed usable (DPDFNet-2: 3.5 / 4.4 ms, 0% late; DPDFNet-8: 9.1 / 10.4 ms, 4% late). CUDA did not (DPDFNet-2: 65% late, FastEnhancer-M: 62% late). Prefer DirectML on NVIDIA cards too. FastEnhancer on DirectML was not tested under load, nor was any model under a game.

**CPU for comparison.** One Ryzen 9 9900X core takes 0.9 ms for FastEnhancer-M, 0.9 ms for DPDFNet-2 and 2.7 ms for DPDFNet-8, so a CPU fallback is realistic.

### Limits of this evidence

- No RTX 5060, RTX 5060 Ti, RX 9060 or RX 9070 XT was tested. AMD support was shown on a Ryzen integrated GPU only.
- Scores are predictions and signal measures. Nobody has listened to the results yet; do that before sign-off.
- DeepFilterNet3 and Hush quality comes from the official weights with our own port of the feature code. Their timing is an estimate, because the released graphs do not expose streaming state.
- FastEnhancer quality was scored on the CPU export. The DirectML version's output matches it to 90 dB or better.

## 3. Strengths and drawbacks of every alternative

| Model | Licence | Strengths | Drawbacks |
|---|---|---|---|
| **FastEnhancer** (T to L) | MIT | lowest delay of the 48 kHz GPU options; tiny; leaves clean speech untouched; peer reviewed | leaves more noise than DPDFNet; loses 5 to 10% of whisper frames; only the `_spec` export runs on DirectML, so the node does the transform |
| **DPDFNet-2 / -8** | Apache-2.0 | best noise removal and DNSMOS; keeps whispers; one simple state tensor; ONNX | 60 ms delay; paper is a preprint; -8 costs three times -2 for a small gain |
| DeepFilterNet3 / LL | MIT or Apache-2.0 | mature; native Rust library; LL has 20 ms delay | no streaming ONNX; some operations fall back to the CPU; standard version loses 23% of whisper frames; Python package was dropped here for Python 3.12 |
| RNNoise 0.2 | BSD-3-Clause | extremely light and proven; Rust port exists | no GPU version; no intelligibility gain (ESTOI unchanged); loses 25% of whisper frames |
| GTCRN | MIT | tiny; runs on DirectML | 16 kHz: everything above 8 kHz is lost |
| UL-UNAS | MIT | small; better than GTCRN | 16 kHz; **hung the DirectML device on the RTX: do not run it there** |
| Hush | Apache-2.0 | trained to suppress background talkers; 20 ms delay | 16 kHz; weakest SI-SDR; loses 27% of whisper frames |
| HarmoChrono `se_base` / `se_pro` | weights CC BY-NC-SA 4.0 | best whisper retention among the real-time models; very faithful voice | **non-commercial: not for the separate Rust version**; 63 ms delay; leaves more noise; released December 2026 |
| Inworld Voice Isolator realtime | Apache-2.0 | highest SI-SDR and ESTOI measured; removes quieter talkers | real time on Windows only with the fused kernels (section 1); NVIDIA only so far; about 1.3 GB VRAM; PyTorch only; 71 ms delay; reported fp16 NaN bug |
| GigaEdge Enhance 48 kHz | MIT | low published delay; ONNX | not run here; its own paper places it below DPDFNet-2 on nearly every metric |
| NVIDIA Real-time RE-USE | NVIDIA non-commercial | also repairs bandwidth and codec damage | non-commercial; needs Mamba on Linux and NVIDIA; full depth takes 25 ms per 20 ms frame on an A100 |
| Stream.FM | AGPL-3.0 code | generative repair in 48 ms | 16 kHz; copyleft code; about 0.87 of real time on an RTX 4080 Laptop at five steps |
| MossFormer2 SE 48K | Apache-2.0 | strong offline 48 kHz model | not built for live use |
| Facebook Denoiser | CC BY-NC 4.0 | early causal waveform model | 16 kHz; archived; non-commercial |

## 4. Verified bibliography

DOIs were checked against Crossref and arXiv titles against arxiv.org.

**Algorithms**

1. J.-M. Valin, "A Hybrid DSP/Deep Learning Approach to Real-Time Full-Band Speech Enhancement", MMSP 2018. [doi:10.1109/MMSP.2018.8547084](https://doi.org/10.1109/MMSP.2018.8547084), [arXiv:1709.08243](https://arxiv.org/abs/1709.08243). RNNoise.
2. H. Schröter et al., "DeepFilterNet: A Low Complexity Speech Enhancement Framework for Full-Band Audio Based on Deep Filtering", ICASSP 2022. [doi:10.1109/ICASSP43922.2022.9747055](https://doi.org/10.1109/ICASSP43922.2022.9747055).
3. H. Schröter et al., "DeepFilterNet2", IWAENC 2022. [doi:10.1109/IWAENC53105.2022.9914782](https://doi.org/10.1109/IWAENC53105.2022.9914782).
4. H. Schröter et al., "DeepFilterNet: Perceptually Motivated Real-Time Speech Enhancement", Interspeech 2023 show and tell. [arXiv:2305.08227](https://arxiv.org/abs/2305.08227). DeepFilterNet3.
5. D. Rika, N. Sapir, I. Gus, "DPDFNet: Boosting DeepFilterNet2 via Dual-Path RNN", 2025. [arXiv:2512.16420](https://arxiv.org/abs/2512.16420) (preprint).
6. S. H. Ahn et al., "FastEnhancer: Speed-Optimized Streaming Neural Speech Enhancement", ICASSP 2026. [arXiv:2509.21867](https://arxiv.org/abs/2509.21867).
7. X. Rong et al., "GTCRN: A Speech Enhancement Model Requiring Ultralow Computational Resources", ICASSP 2024. [doi:10.1109/ICASSP48485.2024.10448310](https://doi.org/10.1109/ICASSP48485.2024.10448310).
8. X. Rong et al., "UL-UNAS", IEEE TASLPRO 2026. [doi:10.1109/TASLPRO.2026.3661271](https://doi.org/10.1109/TASLPRO.2026.3661271).
9. S. Welker et al., "Real-Time Streamable Generative Speech Restoration with Flow Matching", IEEE TASLPRO 2026. [doi:10.1109/TASLPRO.2026.3696215](https://doi.org/10.1109/TASLPRO.2026.3696215).
10. S.-W. Fu et al., "One Model, Many Latencies", IEEE SLT 2026. [arXiv:2606.25621](https://arxiv.org/abs/2606.25621). Real-time RE-USE.
11. A. Sokolov et al., "GigaEdge Enhance", 2026. [arXiv:2611.13243](https://arxiv.org/abs/2611.13243) (preprint).

**Specialist documentation**: [RNNoise](https://github.com/xiph/rnnoise), [DeepFilterNet](https://github.com/Rikorose/DeepFilterNet), [DPDFNet](https://github.com/ceva-ip/DPDFNet), [FastEnhancer](https://github.com/aask1357/fastenhancer), [GTCRN](https://github.com/Xiaobin-Rong/gtcrn), [UL-UNAS](https://github.com/Xiaobin-Rong/ul-unas), [Hush](https://huggingface.co/weya-ai/hush), [Inworld Voice Isolator](https://huggingface.co/inworld/voice-isolator), [HarmoChrono](https://huggingface.co/VoVanPhuc/HarmoChrono), [GigaEdge Enhance](https://github.com/salute-developers/giga-edge-enhance).

**Metrics**: DNSMOS P.835 (Reddy et al., ICASSP 2022, [doi:10.1109/ICASSP43922.2022.9746108](https://doi.org/10.1109/ICASSP43922.2022.9746108)), ESTOI (Jensen and Taal, 2016, [doi:10.1109/TASLP.2016.2585878](https://doi.org/10.1109/TASLP.2016.2585878)), SI-SDR (Le Roux et al., ICASSP 2019, [doi:10.1109/ICASSP.2019.8683855](https://doi.org/10.1109/ICASSP.2019.8683855)).

## 5. Algorithmic foundations

All live candidates work on a short-time Fourier transform (or a learned equivalent) frame by frame and carry recurrent state between frames.

| Family | What the network predicts | Frame / hop at 48 kHz | Models |
|---|---|---|---|
| Hybrid DSP + small GRU | gains for 32 perceptual bands, plus a pitch filter | 20 ms / 10 ms | RNNoise |
| Two-stage deep filtering | ERB-band gains for the envelope, then a 5-tap complex FIR across frames for the low 4.8 kHz | 20 ms / 10 ms | DeepFilterNet3, Hush (16 kHz) |
| Deep filtering + dual-path RNN | as above with recurrence across frequency in the encoder | 20 ms / 10 ms | DPDFNet |
| Efficient U-Net + RNN former | complex spectrum | 21.3 ms / 10.7 ms (T, B, S), 6.7 ms (M), 4.2 ms (L) | FastEnhancer |
| Band-split dual-path, attention + Mamba | bounded complex mask plus residual over 46 bands | 42.7 ms window / 10 ms, 0 to 40 ms look-ahead | Inworld Voice Isolator |

Two quantities are kept apart here:

- **Latency**: how late the output is. It comes from the window, look-ahead and hop buffering, and is fixed by the model.
- **Compute time per hop**: must stay below the hop, including the slowest frames, or the audio drops out.

## 6. Failure modes and guards

| Failure | Guard in the node |
|---|---|
| Quiet or whispered speech removed | attenuation limit (mix a fraction of the input back); test with whisper clips |
| Inference slower than the hop (CPU load from a game) | run inference off the audio thread (`IAsyncWorkerNode`), keep a buffer for late blocks, count late hops, play the dry signal or mute (`DenoiseFailPolicy`, "Late blocks" below); the model never switches while audio runs. A model too slow at start-up is replaced there, before audio runs |
| Model missing or `onnxruntime` unavailable (Python 3.15, KD-012) | passthrough with a health status, as `speech_gate` does |
| NaN or Inf in output or recurrent state | check each frame, reset state, output dry signal. Inworld reports NaN with fp16 ([issue 11](https://github.com/inworld-ai/voice-isolator/issues/11)) |
| Stale state after bypass, device change or sample-rate change | reset state; fade with `BypassCrossfader` |
| Engine rate other than the model rate | resample at the node boundary; 16 kHz models lose everything above 8 kHz |
| A second talker stays in the output | expected: these are denoisers, not speaker separators |
| GPU model competing with a game | keep GPU inference opt-in; while audio runs, a late block is caught by the buffer or replaced by the dry signal or silence. A device that is missing or too slow at start-up is replaced by the processor for that session |

### Late blocks (as built, `KD-073`)

All values are **project choices**; no source gives them. Without them each late block let the untouched microphone through for about 19 ms, more than 15 dB louder than the clean output.

- **"Extra stability buffer" (`stabilityMs`)**: 20 ms by default, 0 to 40 ms. A block may be late by this much; it costs the same amount of delay (approved by the maintainer, 2026-12-29).
- **The dry policy (`GapLevelHolder`)**: a block that is still missing plays the microphone at the level that the output had last (measured over about 10 ms), holds it for 100 ms, so that a short gap between words lets no room noise through, and then rises to the full input within 100 ms, so that a voice is heard.
- **The mute policy** plays silence. Both are joined and left without a click (10 ms fades).

## 7. Default settings (research proposal; the shipped values are below)

The sources define an attenuation limit (DeepFilterNet `--atten-lim-db`, DPDFNet `attn_limit_db`) but give no per-room values. These are starting points, not measured results.

| Environment | Attenuation limit |
|---|---|
| Quiet studio | 12 dB |
| Desk with PC fans | 24 dB |
| Far-field microphone | 18 dB |
| Keyboard, construction, street | unlimited |
| Open speakers | unlimited, with `aec` upstream |

**As built (`DenoiseConstants.PRESET_LIMITS_DB`, M16 plan):** the presets are four strengths, not rooms: `natural` 12 dB, `balanced` 28 dB (default), `strong` 42 dB, `maximum` 60 dB. The range is 6 to 60 dB, and at 60 dB none of the input is mixed back (the "unlimited" above). The per-environment table was not built; the plan records the shipped numbers but no measurement or source that explains why they differ from it.

## 8. Mapping to Simply Voice

- Node `denoise` (a passthrough stub when this research was made, built since) under `src/dsp_nodes/`, registered through `NodeRegistry`; the research position is after `aec`. **As built:** the maintainer's default chain places it directly after `speech_gate` (`... aec -> hpf -> speech_gate -> denoise -> eq -> limiter -> comp ...`, 2026-12-22).
- Fixed hop framing: `MonoHopFramer`. STFT: `StftFrameProcessor` and `WindowFactory` in `src/dsp_math` (DPDFNet needs the Vorbis window; FastEnhancer a Hann window with overlap normalisation at a 320-sample hop).
- Threading: `IAsyncWorkerNode` and a hop queue, as used by `speech_gate`.
- Runtime: `onnxruntime` is already a dependency, but GPU use needs the `onnxruntime-directml` build instead (both install the same module, so Silero must be retested on it). DirectML is in maintenance mode; Windows ML is Microsoft's successor. Pick the adapter explicitly: device 0 is not always the strong GPU.
- `POC_DEVELOPMENT_PLAN.md` M16 follows this selection (no RNNoise, DeepFilterNet or `denoise_fifo`); the denoise worker and the FastEnhancer engine reuse `MonoHopFramer`.

## 9. Published evidence for the revised selection (2026-12-22)

Collected without new measurements, for six kinds of users ([`../USER_STORIES.md`](../USER_STORIES.md)). Figures from different sources use different clips and cannot be compared across rows.

### Quality

| Source | Test | Result |
|---|---|---|
| [DPDFNet paper](https://arxiv.org/abs/2512.16420), table I (by its authors) | multilingual speech in strong noise, 16 kHz, combined score PRISM | DPDFNet-8 1.00, DPDFNet-4 0.98, DPDFNet-2 0.95, FastEnhancer-L 0.87, DeepFilterNet3 0.82, FastEnhancer-S 0.81, RNNoise 0.52, GTCRN 0.49 |
| [GigaEdge paper](https://arxiv.org/abs/2611.13243) (by a competitor) | EARS and WHAM, 48 kHz | DPDFNet-2: NISQA 3.81, SI-SDR 14.69 dB. RNNoise: 2.17, 9.21 dB. Best GigaEdge model: NISQA 3.17 |
| [WorkAdventure](https://github.com/workadventure/noise-suppression/pull/15) (independent) | 50 VoiceBank+DEMAND pairs, 48 kHz | PESQ: DeepFilterNet3 3.22, DPDFNet-2 3.13, DPDFNet-8 3.02. SI-SDR: 19.2, 18.8, 18.8 dB |
| [Inworld](https://inworld.ai/blog/introducing-voice-isolator) (by its authors, private test set) | own benchmark VIBE | realtime model 0.718, FastEnhancer-L 0.589, DeepFilterNet3 0.510 |

The last two rows show that DPDFNet-8 is not better everywhere and that DeepFilterNet3 is strong on easier noise.

### Load

| Model | Published figure |
|---|---|
| DPDFNet-2, 48 kHz | 2.58 M parameters, 2.42 G operations per second; 17.3 streams at once on a Core Ultra 5 125H (GigaEdge); the [model card](https://huggingface.co/Ceva-IP/DPDFNet) recommends the processor through ONNX |
| DPDFNet-8, 48 kHz | 3.63 M parameters, 7.17 G operations per second |
| DPDFNet, 48 kHz (size not stated) | 0.20 of one Apple M4 core with TFLite (WorkAdventure) |
| DeepFilterNet2 | 0.04 of one i5-8250U core ([paper](https://arxiv.org/abs/2205.05474), table 1); RNNoise 0.03 |
| DeepFilterNet3 | 0.19 of one i5-8250U core ([paper](https://arxiv.org/abs/2305.08227)) |
| Inworld realtime | about 12 ms per 20 ms of sound on an A100; "Smaller GPUs are not tested yet" ([repository](https://github.com/inworld-ai/voice-isolator)) |
| NVIDIA Broadcast | 5 to 10% performance impact on an RTX 5090 ([FAQ](https://www.nvidia.com/en-us/geforce/broadcasting/broadcast-app/faq/)) |

For comparison, Riot recommends an i5-8250 for League of Legends ([requirements](https://support.riotgames.com/en-us/league-of-legends/performance/minimum-and-recommended-system-requirements-league-of-legends)).

### Built into the system or for later

| Option | What is known |
|---|---|
| Apple Sound Isolation | part of macOS 13 and later, high-quality voice model from macOS 15. Delay 92.5 ms high, 56.4 ms standard ([AnySoundIsolator](https://github.com/mattt/AnySoundIsolator)) |
| [VoxLock](https://huggingface.co/arbazsiddiqui/voxlock) | removes other voices too; Apache-2.0, 27 M parameters, 16 kHz only |
| [Scicom voice isolator](https://huggingface.co/Scicom-intl/voice-isolator-cpu) | the same goal with less load; Apache-2.0, 16 kHz only |
| [NVIDIA Audio Effects SDK](https://docs.nvidia.com/maxine/afx/latest/) | fast on RTX cards; separate files per card generation |
| Bluetooth headsets | sound quality drops while their microphone is in use ([Apple](https://support.apple.com/102217)) |

### Saving work during silence

- In conversation one person talks 38.53% of the time ([ITU-T P.59](https://www.itu.int/rec/T-REC-P.59)).
- Le et al. (2022, `doi:10.1109/TASLP.2022.3190738`, [arXiv:2207.11108](https://arxiv.org/abs/2207.11108)) update the recurrent state only now and then, guided by voice detection, and report a large saving without evident artifacts. They do not erase the state.
- No publication was found on how erasing the state affects the next first syllable. This is the open risk of Task 16-005.
- One-way delay in a call should stay below 150 ms ([ITU-T G.114](https://www.itu.int/rec/T-REC-G.114)).

## 10. Published evidence for graphics cards, NPUs and Macs (2026-12-22)

| Device | Model | What is published |
|---|---|---|
| Apple M4 graphics (10 cores) | Inworld realtime, MLX Swift, 16 bit | live 20 ms piece: 7.7 ms median, 8.7 ms p95; 32-bit 9.9 / 11.8 ms ([starkdmi/VoiceIsolatorMLX](https://github.com/starkdmi/VoiceIsolatorMLX)) |
| Apple M5 MacBook Air under other heavy load | Inworld realtime, MLX Python (`mlx` and `numpy` only) | 20 ms piece: 19.0 ms mean, 41.9 ms p95, so 40 ms pieces are advised under load; PESQ 2.93, SI-SDR 19.89 dB ([Moonbox](https://huggingface.co/moonbox-dev/voice-isolator-realtime-MLX)) |
| Apple M5 | Inworld realtime | 9.02 s clip in 0.897 s, against 5.456 s with PyTorch; 62 ms delay for noise removal only ([ClearMic Studio](https://github.com/okanerturan/clearmic-studio)) |
| Apple M5 Pro | Inworld realtime, Core ML | pieces of 3,840 samples; many late pieces on a busy Mac ([model card](https://huggingface.co/aufklarer/Inworld-Voice-Isolator-v1-Realtime-CoreML)). Weaker than the MLX versions |
| Apple silicon | DPDFNet-8 48 kHz, Core ML | 6.33 ms median, 7.07 ms p95 per 10 ms piece ([model card](https://huggingface.co/iky1e/DPDFNet8-48kHz-HR-CoreML)); on Metal many pieces are late, because small steps suit graphics chips badly ([notes](https://github.com/kylehowells/DeepFilterNet-mlx/blob/HEAD/docs/dpdfnet.md)) |
| Axera AX650N NPU | FastEnhancer Students, 48 kHz | size M: about 0.70 ms per 6.7 ms piece (0.104 of real time), size S: 0.58 ms per 10.7 ms piece, C++ on three NPU cores; similarity to 32-bit 0.9983 or better ([port](https://huggingface.co/HY-2012/fastenhancer-students.AXERA)) |
| Processor, Xeon 8259CL, one thread | FastEnhancer Students (network taught by Inworld, MIT) | size M: 18.3 dB SI-SDR on 431 VoiceBank clips, Inworld realtime 18.1 dB; speech quality in rooms (DNSMOS) 2.60 against 2.99; 2.5 to 3.2 times real time ([models](https://huggingface.co/melser/fastenhancer-students-onnx), [figures](https://github.com/nglmercer/nnnoiseless/issues/14)) |
| Intel NPU, OpenVINO | DeepFilterNet3 | runs in [mic-denoise](https://github.com/ahambidg/mic-denoise) (MIT) with a fixed graph and spectrum values scaled by 256; without the scaling the 16-bit result was silence. No timings published |
| Intel processor, graphics, NPU | DeepFilterNet2 and 3 | ready OpenVINO files from [Intel](https://huggingface.co/Intel/deepfilternet-openvino), used on whole files in [Audacity](https://github.com/intel/openvino-plugins-ai-audacity), not live |
| NVIDIA RTX 3080 Laptop | Inworld realtime, ONNX | 0.76 of real time in blocks of 16 frames; plain PyTorch 1.40, too slow ([Moonbox](https://huggingface.co/moonbox-dev/voice-isolator-realtime-ONNX)) |
| Intel Arc B580, Vulkan | Inworld realtime, Rust with Burn | a user reports it works; 0.26 s delay, about 1.4 GB, 99 MB larger program ([sdroxide](https://github.com/dividebysandwich/sdroxide/pull/981)). Shows a way to AMD and Intel cards for the Rust version |
| AMD NPU | RE-USE | whole files only ([model card](https://huggingface.co/brishen/iron-reuse-npu2)) |

**Windows ML.** Contains processor and DirectML support on every supported Windows. On Windows 11 24H2 and later, Windows downloads the OpenVINO (Intel), NvTensorRtRtx (NVIDIA), MIGraphX and VitisAI (AMD) and QNN (Qualcomm) parts. Intel's NPU part asks for Arrow Lake or newer ([list](https://learn.microsoft.com/windows/ai/new-windows-ml/supported-execution-providers)). Python 3.10 to 3.13 ([setup](https://learn.microsoft.com/windows/ai/new-windows-ml/get-started)).

**Windows Voice Focus** runs on the NPU, but Microsoft lists it for the built-in microphone only ([Studio Effects](https://learn.microsoft.com/windows/ai/studio-effects/)).

**Recurrent layers on NPUs** are a known obstacle: Redesigning LiSenNet ([arXiv:2609.29866](https://arxiv.org/abs/2609.29866)) had to replace them. DPDFNet uses more of them than DeepFilterNet3, and no public example runs it on a PC's NPU. FastEnhancer has three (S) or four (M) of them, fixed input sizes and no branches; the Axera port shows that an NPU can run it. No run on an Intel, AMD or Qualcomm NPU was found.
