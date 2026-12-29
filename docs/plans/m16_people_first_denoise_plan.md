# M16 Plan v2.3: noise removal for six real people

> **Status: approved, implemented and automatically tested (2026-12-22);** the listening and game tests are open. See section 10 for what differs from the plan. Nothing was measured for this plan, as the user asked: the choices rest on published figures, and predictions are marked as such.
> **v2.1 (2026-12-22):** the user rejected "processor only". Everyone now chooses where noise removal runs: processor, any graphics card (also a second one), or NPU. New Task 16-007.
> **v2.2 (2026-12-22):** DPDFNet no longer runs on graphics cards, because it loads them too much (user). FastEnhancer takes its place there.
> **v2.3 (2026-12-22):** the user decided the models: DPDFNet on the processor, FastEnhancer S and M and Inworld on graphics cards and NPUs. FastEnhancer-L and DeepFilterNet3 are out.
> **Tasks:** 16-004 (choosing the device, processor models), 16-005 (sleep while the speech gate is closed), 16-006 (people, profiles, scenarios), 16-007 (graphics cards and NPUs).
> **People:** [`../USER_STORIES.md`](../USER_STORIES.md). **Evidence:** [`../dsp_research/ai_denoise.md`](../dsp_research/ai_denoise.md) sections 9 and 10.
> Where this differs from [`m16_ai_denoise_plan.md`](./m16_ai_denoise_plan.md), this plan applies.

## 1. Decision in short

**Decided by the user:**

| Where | Models |
|---|---|
| Processor | DPDFNet-8, DPDFNet-2 for weak PCs |
| Graphics card | FastEnhancer-S or M on any brand; Inworld on NVIDIA and Mac |
| NPU | FastEnhancer-S or M |

**Proposed with it:**

1. **One setting, "Run noise removal on",** lists what the computer really has: processor, each graphics card by name, NPU. Below it, only the models that work there.
2. **Automatic uses the processor** on Windows, because it is the only choice that never competes with a game. When a free second card or an NPU is found, the panel recommends it. On a Mac, Automatic uses the graphics part.
3. **Windows ML replaces the DirectML package.** It contains processor and DirectML support and lets Windows download the Intel, AMD and NVIDIA parts, so we do not ship them.
4. **Noise removal sleeps while the speech gate is closed,** on every device.
5. **One question at first start** sets up the whole chain.

## 2. What runs where

### Per person

| Person | Automatic | Graphics card option | NPU option |
|---|---|---|---|
| 1 League player | processor, DPDFNet-2 | FastEnhancer-S, if the card has room | none expected in an old PC |
| 2 Cinematic streamer | processor, DPDFNet-8 | **second NVIDIA card: Inworld. Any other second card: FastEnhancer-M** | **FastEnhancer-M** on an Intel Core Ultra 200 or newer |
| 3 Discord streamer | processor, DPDFNet-8 | FastEnhancer-M on the processor's built-in graphics, or FastEnhancer-S on the gaming card | same as 2 |
| 4 Headset gamer | processor, DPDFNet-8 | **FastEnhancer-M on the built-in graphics of the Ryzen 5 7600X**, so the RX 7600 stays free; or FastEnhancer-S on the RX 7600 | none in this processor |
| 5 Meeting engineer | processor, DPDFNet-8 | **FastEnhancer-M on Intel's built-in graphics or the professional card** | **FastEnhancer-M on the Intel NPU** |
| 6 Therapist | **Mac graphics, Inworld** | the same | none; the processor with DPDFNet-8 is the second choice |

Strength per person: Natural (12 dB) for 2, Strong (42 dB) for 5, Balanced (28 dB) for the others.

### Per model

| Model | Processor | Graphics card, Windows | Intel NPU | Mac | Download |
|---|---|---|---|---|---|
| DPDFNet-2 | **yes** | no, too heavy | no | processor | 10 MB |
| DPDFNet-8 | **yes** | no, far too heavy | no | processor | 15 MB |
| FastEnhancer S, M | not offered, DPDFNet is better there | **yes, any brand** | **yes, first one we build for it** | not planned | 1 MB (S), 2 MB (M) |
| Inworld | no, far too slow | NVIDIA only | no | **yes, without PyTorch** | 233 MB plus runtime on Windows; 117 MB on a Mac |

A model is only downloaded when someone chooses it. Nobody downloads more than one or two.

### Why these

- **Second graphics card:** a card that draws nothing has all its time free, so the failures we saw under full load do not apply. Inworld lost the fewest whispers in our earlier benchmark (0.6%) and had the best SI-SDR.
- **Mac graphics:** on a basic M4, a 20 ms piece takes 7.7 ms (8.7 ms at the 95th percentile) in the MLX port by starkdmi. A Mac Studio has a much larger graphics part. The Moonbox version needs only `mlx` and `numpy` from Python.
- **NPU:** a public port runs FastEnhancer models of size M on an Axera AX650N NPU in about 0.7 ms per 6.7 ms piece, and size S in 0.58 ms per 10.7 ms. Our S and M files already have fixed shapes and no branches, which NPUs require. Nobody has published a run on an Intel NPU, so this is likely but unproven. The project mic-denoise found that Intel's NPU calculates in 16 bits and can turn very quiet sound into silence; therefore every NPU start is compared with the processor's result (`DenoiseOutputCheck`).
- **FastEnhancer on graphics cards:** designed for streaming with little work per piece. S and M share the same code, and the device decides which one is preselected (table below).
- **Built-in graphics:** in our earlier measurement FastEnhancer-M needed 3.6 ms (4.2 ms for the slowest 1%) of its 6.7 ms on the small built-in graphics of a Ryzen 9 9900X. The Ryzen 5 7600X has the same kind. That is about half of what this small part can do, and it leaves the gaming card alone. It was not measured with a game running, and built-in graphics can be switched off in the BIOS.
- **Processor:** DPDFNet scores best in hard noise and keeps whispers.

**Graphics card models compared** (our earlier measurements on an RTX 4070 Ti and 166 clips, not new ones)

| Model | Graphics load | Delay of the model | SI-SDR | Whispers lost | Noise lowered by | Preselected for |
|---|---|---|---|---|---|---|
| FastEnhancer-S | **4%** | **21 ms** | 16.0 dB | 6.3% | 19 dB | a card that also runs a game |
| FastEnhancer-M | 9% | **21 ms** | 17.8 dB | 5.2% | 23 dB | built-in graphics, professional card, second card, NPU |
| FastEnhancer-L, dropped | 17% | **21 ms** | 18.4 dB | 5.6% | 25 dB | – |
| Inworld | 15% | 71 ms | 20.7 dB (54 clips) | 0.6% (54 clips) | not measured | second NVIDIA card |
| DPDFNet-2, dropped here | 15% | 60 ms | 18.9 dB | 1.7% | 52 dB | processor only |
| DPDFNet-8, dropped here | 53% | 60 ms | 19.5 dB | 1.4% | 59 dB | processor only |

- **What FastEnhancer costs:** it leaves more noise than DPDFNet and loses more whispers. The Strong setting (42 dB) cannot be reached with it. That is why Automatic stays on the processor.
- **What it gains:** about 40 ms less delay and almost no load.
- **Why L is out:** it needs nearly twice the load of M for 0.6 dB, and 2.6% of its pieces were late on built-in graphics.
- **In a fully loaded game** FastEnhancer-S still cost about 7% of the frame rate. Built-in graphics or the processor avoid that.

| Published evidence | DPDFNet-2 | DPDFNet-8 | Others |
|---|---|---|---|
| Combined quality score PRISM, noisy multilingual set, 16 kHz (DPDFNet paper, table I) | 0.95 | **1.00** | FastEnhancer-L 0.87, DeepFilterNet3 0.82, FastEnhancer-S 0.81, FastEnhancer-M 0.80, RNNoise 0.52 |
| Overall quality NISQA, 48 kHz (GigaEdge paper, table 3, by a competitor) | **3.81** | not tested | their own model 3.17, RNNoise 2.17 |
| PESQ / SI-SDR, 50 VoiceBank clips, 48 kHz (WorkAdventure) | 3.13 / 18.8 dB | 3.02 / 18.8 dB | **DeepFilterNet3 3.22 / 19.2 dB** |

### Not promised

| Device | Reason |
|---|---|
| AMD NPU (Ryzen AI) | Windows ML offers AMD's part. FastEnhancer may run there, but nobody has published it; added only after someone has tried it |
| Plug-in NPU cards | the M5Stack LLM-8850 card has an AX8850 NPU, a platform the FastEnhancer port names as supported. It needs its own runtime, and we have not found Windows support. Candidate for the streamer later |
| Intel NPU before Core Ultra 200 | Windows ML asks for Arrow Lake or newer |
| Inworld on AMD or Intel cards under Windows | the fast version needs NVIDIA; the ONNX version needs 80 ms pieces and about 210 ms of delay |
| Inworld on a small professional card | an ordinary RTX 3080 laptop card needs 0.76 s per second of sound with the ONNX version. The start check refuses cards that are too slow |
| Windows Voice Focus (NPU) | only for built-in microphones |
| Apple Sound Isolation | built into macOS, 92.5 ms delay. Kept as a candidate for the Mac version |
| FastEnhancer Students | the same small network taught by Inworld, MIT, also removes room sound, which would help person 5. SI-SDR 18.3 dB against 18.1 dB for Inworld in the makers' own test on 431 clips, but weaker on naturalness in rooms, and no whisper figures. **Candidate to replace the files later without new code paths** |
| VoxLock, Scicom voice isolator | remove other people's voices, but only up to 8 kHz of sound. Candidate for a later "only my voice" option |

### Predicted processor load (estimates, not measurements)

| Computer | Basis | DPDFNet-2 | DPDFNet-8 |
|---|---|---|---|
| Laptop i5-8250U; Riot recommends an i5-8250 for League | low end: DeepFilterNet2 takes 0.04 of a core there, scaled by the amount of work. High end: our Ryzen 9 9900X figures times three for the slower core | 0.3 to 0.5 of a core | 0.8 to 1.1, too much |
| Core Ultra 5 125H | GigaEdge ran 17 DPDFNet-2 streams at once | about 1/17 of the chip | about 1/6 |
| Ryzen 5 7600X | our earlier figures on a Ryzen 9 9900X (0.16 and 0.37) | about 0.2 | about 0.45 |

## 3. Task 16-004: choosing the device, and models on the processor

- **"Run noise removal on":** Automatic, Processor, one entry per graphics card, NPU. A card is remembered by its identity, not its number, so adding a card does not change the choice. The card that drives the main screen is marked "used by your games".
- **Automatic** loads DPDFNet-8 on the processor and times it for one second at startup, before audio runs through it. If the slowest 5% of blocks take more than 5 ms (half the time available), it loads DPDFNet-2 instead. That one may take up to 8 ms, because a weak PC with some load is better served than one with no noise removal. Above 8 ms, noise removal stays off, the rest of the chain works, and the panel says why.
- **A device picked by hand** is timed the same way. If it is missing or too slow at startup, the processor takes over for that session and the panel says so. The device and the model never change while audio runs.
- The worker asks Windows for the "Pro Audio" thread class (MMCSS), so a game that fills the processor cannot starve it.
- GPU priority and the game warning apply only when noise removal runs on the card the game uses. A second card, an NPU and the processor never cause a warning.

| Class | Change |
|---|---|
| `InferenceDeviceInfo` (`dsp_inference`) | new: kind, name, stable key, memory, `is_main_display` |
| `InferenceDeviceCatalog` (`dsp_inference`) | new: `m_list() -> tuple[InferenceDeviceInfo, ...]`, `m_find(key: str) -> InferenceDeviceInfo \| None` |
| `InferenceDevice` | gains `NPU`, `OPENVINO_GPU`, `APPLE_GPU` |
| `DenoiseModelMatrix` (`dsp_nodes/denoise`) | new: the table "Per model" above; `s_ModelsFor(device) -> tuple[DenoiseEngineId, ...]` |
| `DenoiseSpeedCheck` (`dsp_nodes/denoise`) | new: `m_measure(engine: DenoiseEngine) -> float`, `s_IsFastEnough(p95_ms: float, is_last: bool) -> bool` |
| `AudioThreadPriority` (`dsp_inference`) | new: `m_raise() -> ServiceResult[bool]`, `m_restore() -> bool` |
| `DenoiseHardwareAdvisor` | Automatic as described; `s_Recommend()` names a free second card or NPU |
| `DenoiseEngineLoader`, `DenoiseEngineFactory` | device and model as separate choices, speed check |
| Setting `adapter` | becomes `device`; old values are carried over |

Constants: `SPEED_CHECK_HOPS = 100`, `SPEED_LIMIT_P95_MS = 5.0` (DPDFNet-8), `SPEED_LIMIT_LAST_P95_MS = 8.0` (DPDFNet-2 and any device picked by hand).

## 3b. Task 16-007: graphics cards and NPUs

| Part | What is built | Proof available |
|---|---|---|
| Any Windows graphics, built-in, first or second card | FastEnhancer S and M through DirectML | our earlier measurements |
| Second NVIDIA card | the existing Inworld process, bound to the chosen card | runs on our RTX 4070 Ti; no published figures for smaller cards |
| Intel NPU | FastEnhancer S and M through OpenVINO from Windows ML | the same models on an Axera NPU; not yet on Intel |
| Mac graphics | the Inworld process with the MLX version instead of PyTorch | published M4 and M5 timings |

- **Windows ML** (`onnxruntime-windowsml`, 26 MB) replaces `onnxruntime-directml`. Intel's part comes through Windows and needs Windows 11 24H2; its licence terms are shown before the first download. Older Windows keeps processor and DirectML. Microsoft lists Python 3.10 to 3.13, so on 3.14 we keep the current package.
- **The first NPU start** can take 10 to 60 seconds, because the model is compiled once. The processor runs until the restart that follows.
- **The Mac part** can only be finished on a Mac. It is built last and marked "not tried" until someone runs it.

| Class | Change |
|---|---|
| `WindowsMlCatalog` (`dsp_inference`) | new: `m_find(name: str) -> ServiceResult[str]`, `m_install(name: str) -> ServiceResult[bool]` |
| `OnnxSessionHost` | accepts an `InferenceDeviceInfo` |
| `FastEnhancerEngine` (`dsp_nodes/denoise`) | new `DenoiseEngine` for S and M; transform in `StftFrameProcessor` |
| `DenoiseOutputCheck` (`dsp_nodes/denoise`) | new: `m_matches(engine: DenoiseEngine, reference: DenoiseEngine) -> ServiceResult[bool]`; normal and very quiet speech, at startup on an NPU |
| `InworldRuntimeLocator`, `InworldEngine` | chosen NVIDIA card; MLX variant on a Mac |
| `MlxHopHandler` (`dsp_inference`) | new `IHopHandler` next to `InworldHopHandler` |

## 4. Task 16-005: sleep while the speech gate is closed

**Rule:** only when a speech gate sits *before* AI Denoise in the running chain, is switched on, works as a gate (not "observe") and closes to silence (-80 dB or lower). Otherwise AI Denoise runs all the time, as today.

```mermaid
stateDiagram-v2
    [*] --> Active
    Active --> Draining: gate closed
    Draining --> Active: gate opens (nothing was cleared)
    Draining --> Asleep: the last words are out, clear everything
    Asleep --> Active: gate opens
```

- **Why not clear at once:** the last 70 ms of speech are still inside when the gate closes. Clearing immediately would cut off the end of every sentence.
- **Draining** lasts the noise removal delay, plus the delay of nodes in between, plus 20 ms.
- **Clearing** empties the input and output rings, the delay line, the frame and resampler state and the model's memory.
- **Asleep:** output is exact silence, no block reaches the model, the processor, graphics card or NPU has nothing to do.
- **Waking up:** the stream was already cleared when falling asleep, so the first word is not lost. The delay stays the same, so the voice never jumps in time.
- **Preview copies** follow the gate of their own chain. A solo preview has no gate and runs normally.

**Expected gain (estimate).** In conversation people are silent about 61% of the time, with pauses of 1.6 s on average (ITU-T P.59). The gate needs about 0.5 s to close and drain. That leaves roughly **40% less work in a conversation**, and far more when someone mostly listens or plays.

**Known risk.** After clearing, the model has to get used to the room noise again, so the first moment of a sentence may be less clean. Published work on saving power slows the model's memory down instead of erasing it (Le et al. 2022). If the listening test shows a problem, the fallback is to keep the model's memory and clear only the audio. That is one constant: `CLEAR_MODEL_MEMORY = True`.

| Class | Change |
|---|---|
| `IGateStateSource` (`dsp_core`) | new: `m_is_output_silent() -> bool`, true when the whole last block was at the closed level |
| `IUpstreamGateAware` (`dsp_core`) | new: `m_set_upstream_gate(is_present: bool, is_silent: bool, delay_samples: int) -> bool` |
| `Pipeline_Inject_Gate_State` (`dsp_graph`) | new function next to `Pipeline_Inject_Reference`: finds the nearest gate before each such node and adds up the delay in between, every block, without allocating |
| `DenoiseSleepController` (`dsp_nodes/denoise`) | new: `m_update(is_present, is_silent, n, delay_samples) -> DenoiseSleepState` |
| `DenoiseSleepState` | new enum: `ACTIVE`, `DRAINING`, `ASLEEP` |
| `SpeechGateNode` | implements `IGateStateSource` |
| `DenoiseNode` | implements `IUpstreamGateAware`; status gets `asleep` |
| `RaPanelDenoise` | shows "Resting while you are silent"; hints when no speech gate comes first |

The gate state must be read after the gate and before AI Denoise has processed the same block, so `Pipeline_Evaluate_Chain` passes it on while it walks the chain. `SpeechGateNode` and `DenoiseNode` are at 499 of 500 lines, so one helper moves out of each first.

## 5. Task 16-006: people, profiles and scenarios

First start asks **"What do you mostly do?"**. The answer fills in existing settings and can be changed at any time. No new sound processing, no downloads apart from the chosen model.

| Profile | Person | Chain |
|---|---|---|
| Light gaming | 1 | high-pass, speech gate, denoise, leveler |
| Studio streaming | 2 | high-pass, speech gate, denoise (Natural), limiter |
| Game streaming | 3 | high-pass, speech gate, denoise, compressor, limiter |
| Noisy headset | 4 | high-pass, speech gate (whisper preset), denoise, compressor (lift whispers, hold back shouting), limiter |
| Meetings | 5 | echo cancellation and dereverb, high-pass, speech gate, denoise (Strong), compressor, limiter |
| Calls and care | 6 | echo cancellation (off with earbuds), high-pass, speech gate, denoise, light compressor, limiter |

- **Delay:** the speech gate looks 120 ms ahead by default. With 71 ms for noise removal that is about 190 ms before the call even starts; ITU-T G.114 recommends staying below 150 ms one way in total. Profiles for conversation therefore use 60 ms (about 130 ms together). Studio streaming keeps 120 ms and shows the number to enter in OBS.
- **Bluetooth hint:** when the chosen microphone runs at 24 kHz or less, the app suggests another one. Bluetooth call mode lowers the quality before we ever get the sound.
- **Classes:** `UsageProfile` (enum), `UsageProfileCatalog` (`s_Get(profile) -> dict`), `UsageProfileService` (`m_apply(profile) -> ServiceResult[bool]`), `GET /api/profiles`, `POST /api/profiles/apply`, `RaProfilePicker.vue`.

## 6. Steps

| Step | Content | Task |
|---|---|---|
| S13 | Gate state interfaces, pipeline function, sleep controller | 16-005 |
| S14 | Speech gate and denoise node use them; panel line | 16-005 |
| S15 | Device list, model table, speed check, thread class, setting `device` | 16-004 |
| S16 | GPU priority and game warning only on the card the game uses; panel | 16-004 |
| S17 | Windows ML package; FastEnhancer S and M; DPDFNet's graphics card path removed; Inworld on a chosen NVIDIA card | 16-007 |
| S18 | FastEnhancer on the Intel NPU, with the output check | 16-007 |
| S19 | Profiles, API, first-start question, Bluetooth hint | 16-006 |
| S20 | Mac: Inworld through MLX | 16-007 |
| S21 | Specifications, docs deck, scenarios | all |

All steps are implemented and the tests pass.

## 7. Tests to write

| ID | Checks |
|---|---|
| T-16005-01 | the last word is complete: output with sleep equals output without it until the drain ends |
| T-16005-02 | asleep: exact silence and no model call |
| T-16005-03 | waking up: the first sample arrives after exactly the normal delay |
| T-16005-04 | gate opens while draining: output identical to never having closed |
| T-16005-05 | no gate, gate after denoise, gate off, "observe" or a raised floor: never sleeps |
| T-16005-06 | nodes with delay between gate and denoise lengthen the drain |
| T-16004-01 | speed check: fast PC gets DPDFNet-8, slower one DPDFNet-2, too slow gets a clear message |
| T-16004-02 | a device that is missing or too slow leads to the processor at startup, never later; Automatic uses the processor on Windows |
| T-16004-03 | device list: two cards of the same name stay apart; a new card does not change the choice |
| T-16004-04 | the game warning appears only when noise removal runs on the game's card |
| T-16007-01 | every model in the table matches its processor output on each device it is listed for |
| T-16007-02 | the output check refuses an engine that returns silence, NaN or a different sound, also for very quiet speech |
| T-16007-03 | without Windows ML's Intel part or on older Windows, the NPU is not offered and nothing breaks |
| T-16007-05 | DPDFNet is never offered on a graphics card; a saved choice of it moves to the processor |
| T-16007-04 | Inworld opens on the chosen card, not the first |
| T-16006-01 | every profile is valid and applies as one change |
| TC28 | six scenarios with real people and hardware |

## 8. Questions (defaults apply if you just approve)

| # | Question | Default |
|---|---|---|
| Q1 | Person 4: does "not clearing out yells" mean their own shouting or someone else's? | their own; compressor and limiter handle it |
| Q2 | Should Automatic move to a free second card or NPU by itself? | no; it recommends, the user clicks |
| Q3 | Can you or someone you know try a Mac or a PC with an Intel Core Ultra 200? | if not, both are marked "not tried" in the app |
| Q4 | Build the first-start question now or with the preset milestone (M21)? | now, with the six profiles only |

## 9. Risks

| Risk | Answer |
|---|---|
| The load on person 1's PC is an estimate, and up to half a core on a four-core laptop is not nothing | sleep removes it while they are silent; the speed check decides on the real machine |
| The speech gate misses a whisper, so nothing reaches noise removal | whisper preset in profile 4; 60 ms or more lookahead |
| Loud keyboard noise opens the gate | noise removal is awake then and removes it |
| No published run of FastEnhancer on an Intel NPU | output check and speed check at startup; the processor takes over; marked "not tried" until someone runs it. If it fails for good, DeepFilterNet3 is the only model with a public example there |
| More devices mean more combinations to support | the model table allows only the pairs listed; everything else is hidden |
| Person 6 has to wait for the separate Rust version for full Mac support | stated openly in the user stories |

## 10. As built

| Plan | What was built | Why |
|---|---|---|
| Windows ML replaces the DirectML package | `onnxruntime-directml` stays; `run.ps1 install-npu` switches to Windows ML | nobody without an NPU gains from the change, and it could not be tested |
| The processor runs until the restart after the first NPU start | the microphone passes through unchanged while the model is compiled once | one model per session stays true |
| Mac: child process with MLX | MLX on one thread of the app (`MlxInworldEngine`, `MlxHopHandler`) | the channel to the child process needs Windows |
| Device kind `OPENVINO_GPU` | left out | Intel graphics run through DirectML |
| `UsageProfile` in its own folder | in `src/config/enums.py` | same place as the other settings enums |
| Speed limits 5 ms (DPDFNet-8) and 8 ms (last or hand-picked model) | one limit, 10 ms | decided by the user after DPDFNet-8 took 5.8 ms during startup on a Ryzen 9 9900X and was replaced. On a weak PC, DPDFNet-8 may now be chosen and use a whole core; DPDFNet-2 can be picked by hand |
| T-16007-01, every model against its processor output on each device | checked once by hand: FastEnhancer S and M sound the same on the RTX 4070 Ti, the AMD built-in graphics and the processor | needs the real devices, so it is not in the test suite |
| Game warning and GPU priority for DPDFNet-8 | now for FastEnhancer-M and Inworld | DPDFNet no longer uses a graphics card |
| `InferenceDeviceInfo.is_main_display` | `is_game_card` | it marks the card that games use |
| `DenoiseSpeedCheck.s_IsFastEnough(p95_ms, is_last)` | `s_IsFastEnough(p95_ms)` | one limit for every model (above), so no `is_last` |
| `AudioThreadPriority` in `dsp_inference` | in `src/win32` | it is a Windows call, not inference |
| `DenoiseSleepController`, `DenoiseSleepState` in `dsp_nodes/denoise` | `SilenceSleepController`, `SleepState` in `src/dsp_math` | general; nothing in them is about noise removal |
| `UsageProfileService.m_apply(profile) -> ServiceResult[bool]` | `m_apply(profile, has_earbuds=False) -> ServiceResult[dict[str, object]]` | earbuds change the calls-and-care chain, and the page gets the result |

**Found by running it (2026-12-22):**

- A virtual display (SuperDisplay) made the one NVIDIA card appear twice. Entries without a slot are dropped now.
- Inworld's third block after every clear took 16 to 23 ms and was late. With sleeping, that would have cut a hole into every sentence. It now prepares the new stream during the silence.

| Slowest 5% per block, limit 10 ms | FastEnhancer-S | FastEnhancer-M |
|---|---|---|
| RTX 4070 Ti | 1.1 ms | 2.1 ms |
| AMD built-in graphics (Ryzen 9 9900X) | 3.1 ms | 6.4 ms |

Untried: Intel NPU, Windows ML, Mac.
