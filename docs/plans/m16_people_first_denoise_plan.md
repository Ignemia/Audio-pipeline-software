# M16 Plan v2.0: noise removal for six real people

> **Status: awaiting approval.** No code has been written. Nothing was measured for this plan, as the user asked: the choices rest on published figures, and predictions are marked as such.
> **Tasks:** 16-004 (models), 16-005 (sleep while the speech gate is closed), 16-006 (people, profiles, scenarios).
> **People:** [`../USER_STORIES.md`](../USER_STORIES.md). **Evidence:** [`../dsp_research/ai_denoise.md`](../dsp_research/ai_denoise.md) section 9.
> Where this differs from [`m16_ai_denoise_plan.md`](./m16_ai_denoise_plan.md), this plan applies once approved.

## 1. Decision in short

1. **Ship two small model files, both on the processor:** DPDFNet-8 (15 MB) and DPDFNet-2 (10 MB). Same maker, same code, Apache-2.0.
2. **Inworld stays, as an optional extra** the user selects by hand. "Automatic" never picks it.
3. **Noise removal sleeps while the speech gate is closed.**
4. **One question at first start** sets up the whole chain.
5. **DirectML goes.** No person in our list needs it, and Windows then uses the standard `onnxruntime` package.

This meets "one processor model for weak computers, one medium model with at most 5% graphics card load": the medium model uses 0%.

## 2. Models per person

| Person | Model | Strength | Why |
|---|---|---|---|
| 1 League player | DPDFNet-2 | Balanced (28 dB) | the lightest model that keeps whispers |
| 2 Cinematic streamer | DPDFNet-8 | Natural (12 dB) | the graphics card is full; a light touch keeps the voice untouched |
| 3 Discord streamer | DPDFNet-8 | Balanced (28 dB) | no frames lost |
| 4 Headset gamer | DPDFNet-8 | Balanced (28 dB) | best at keeping whispers; shouting is handled by compressor and limiter |
| 5 Meeting engineer | DPDFNet-8 | Strong (42 dB) | far microphone, much noise; the CAD program keeps the graphics card |
| 6 Therapist | DPDFNet-8 | Balanced (28 dB) | best voice quality that also runs on a Mac without extra parts |

### Why DPDFNet

| Published evidence | DPDFNet-2 | DPDFNet-8 | Others |
|---|---|---|---|
| Combined quality score PRISM, noisy multilingual set, 16 kHz (DPDFNet paper, table I) | 0.95 | **1.00** | FastEnhancer-L 0.87, DeepFilterNet3 0.82, RNNoise 0.52 |
| Overall quality NISQA, 48 kHz (GigaEdge paper, table 3, by a competitor) | **3.81** | not tested | their own model 3.17, RNNoise 2.17 |
| PESQ / SI-SDR, 50 VoiceBank clips, 48 kHz (WorkAdventure) | 3.13 / 18.8 dB | 3.02 / 18.8 dB | **DeepFilterNet3 3.22 / 19.2 dB** |
| Work per second of audio, 48 kHz | 2.42 G | 7.17 G | DeepFilterNet3 about 0.35 G |

DPDFNet wins in hard noise and in the independent comparison. In the easier VoiceBank test DeepFilterNet3 is slightly ahead and much cheaper. We still prefer DPDFNet, because losing whispers is exactly what person 4 complains about: in our earlier benchmark DeepFilterNet3 lost 23% of whispered frames and DPDFNet-2 lost 1.7%. DPDFNet-8 is not better in every test, so the difference between the two is mainly insurance for hard noise.

### Why not the graphics card

- NVIDIA names 5 to 10% performance impact for its own Broadcast effects on an RTX 5090.
- In a simulated full-load game, measured before testing stopped, Inworld failed on nearly every block, DPDFNet through DirectML fell behind as well, and Windows' GPU priority did not help. The same models on the processor cost no frames, on a 12-core Ryzen 9 9900X; smaller processors were not measured.
- Persons 2 and 3 are exactly this case. Persons 1 and 5 have small cards. Person 6 has no DirectML or CUDA.

### Predicted processor load (estimates, not measurements)

| Computer | Basis | DPDFNet-2 | DPDFNet-8 |
|---|---|---|---|
| Laptop i5-8250U; Riot recommends an i5-8250 for League | low end: DeepFilterNet2 takes 0.04 of a core there, scaled by the amount of work. High end: our Ryzen 9 9900X figures times three for the slower core | 0.3 to 0.5 of a core | 0.8 to 1.1, too much |
| Core Ultra 5 125H | GigaEdge ran 17 DPDFNet-2 streams at once | about 1/17 of the chip | about 1/6 |
| Ryzen 5 7600X | our earlier figures on a Ryzen 9 9900X (0.16 and 0.37) | about 0.2 | about 0.45 |

### Looked at and not used

| Option | Reason |
|---|---|
| Inworld as ONNX (community version) | needs 80 ms pieces and about 210 ms of delay on an RTX 3080 laptop; far too slow on a processor |
| NVIDIA Audio Effects SDK | NVIDIA only; separate downloads per card generation; terms for open source not confirmed |
| AMD Noise Suppression, Windows Voice Focus | part of the driver or of Windows, and we found no way to use them from our app. Voice Focus needs an NPU |
| Apple Sound Isolation | built into macOS, nothing to ship, 92.5 ms delay in high quality (56.4 ms standard). **Candidate for the Mac version**; no published comparison with DPDFNet found |
| Intel NPU through OpenVINO | large extra runtime; no published figures for these models |
| VoxLock, Scicom voice isolator | remove *other people's* voices, Apache-2.0, run on a processor, but only up to 8 kHz of sound. Candidate for a later "only my voice" option |
| RNNoise | tiny, but loses whispers |
| DeepFilterNet3 | first replacement if DPDFNet-2 proves too heavy for person 1; has a native Rust library |

## 3. Task 16-004: models on the processor

- **Automatic** loads DPDFNet-8 and times it for one second at startup, before audio runs through it. If the slowest 5% of blocks take more than 5 ms (half the time available), it loads DPDFNet-2 instead. That one may take up to 8 ms, because a weak PC with some load is better served than one with no noise removal. Above 8 ms, noise removal stays off, the rest of the chain works, and the panel says why. One model per session, as decided before.
- A model picked by hand is not replaced; the panel only warns.
- The worker asks Windows for the "Pro Audio" thread class (MMCSS), so a game that fills the processor cannot starve it.
- DPDFNet-8 no longer needs its extra 10 ms. Both models: 71 ms at a 512-sample buffer.
- GPU priority and the game warning apply only while Inworld runs. "Switch to a smaller model" then means DPDFNet-8.

| Class | Change |
|---|---|
| `DenoiseSpeedCheck` (`dsp_nodes/denoise`) | new: `m_measure(engine: DenoiseEngine) -> float`, `s_IsFastEnough(p95_ms: float, is_last: bool) -> bool` |
| `AudioThreadPriority` (`dsp_inference`) | new: `m_raise() -> ServiceResult[bool]`, `m_restore() -> bool` |
| `DenoiseHardwareAdvisor` | `s_Candidates()` returns DPDFNet-8, DPDFNet-2; Inworld only on request |
| `DenoiseEngineLoader` | tries the candidates in order, using the speed check |
| `DenoiseEngineFactory`, `OnnxSessionHost`, `DpdfNetEngine` | processor only; DirectML and headroom removed |
| `DenoiseEngineId` | `DPDFNET_2_CPU` removed |
| `requirements*.txt`, `pyproject.toml`, `setup.ps1` | `onnxruntime` instead of `onnxruntime-directml` |

Constants: `SPEED_CHECK_HOPS = 100`, `SPEED_LIMIT_P95_MS = 5.0` (DPDFNet-8), `SPEED_LIMIT_LAST_P95_MS = 8.0` (DPDFNet-2).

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
- **Asleep:** output is exact silence, no block reaches the model, the processor or graphics load is zero.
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
| `PanelDenoise` | shows "Resting while you are silent"; hints when no speech gate comes first |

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
- **Classes:** `UsageProfile` (enum), `UsageProfileCatalog` (`s_Get(profile) -> dict`), `UsageProfileService` (`m_apply(profile) -> ServiceResult[bool]`), `GET /api/profiles`, `POST /api/profiles/apply`, `ProfilePicker.vue`.

## 6. Steps

| Step | Content | Task |
|---|---|---|
| S13 | Gate state interfaces, pipeline function, sleep controller | 16-005 |
| S14 | Speech gate and denoise node use them; panel line | 16-005 |
| S15 | Processor-only DPDFNet, speed check, thread class, package change | 16-004 |
| S16 | GPU priority and game warning only for Inworld; panel texts | 16-004 |
| S17 | Profiles, API, first-start question, Bluetooth hint | 16-006 |
| S18 | Specifications, docs deck, scenarios | 16-006 |

Tests are written with the code but run only when the user allows testing again.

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
| T-16004-02 | a model picked by hand is never replaced for speed; Automatic never picks Inworld |
| T-16006-01 | every profile is valid and applies as one change |
| TC28 | six scenarios with real people and hardware |

## 8. Questions (defaults apply if you just approve)

| # | Question | Default |
|---|---|---|
| Q1 | Person 4: does "not clearing out yells" mean their own shouting or someone else's? | their own; compressor and limiter handle it |
| Q2 | Remove DirectML completely? | yes |
| Q3 | Should Automatic never choose Inworld, even on an RTX 4090? | yes; it stays selectable |
| Q4 | Build the first-start question now or with the preset milestone (M21)? | now, with the six profiles only |

## 9. Risks

| Risk | Answer |
|---|---|
| The load on person 1's PC is an estimate, and up to half a core on a four-core laptop is not nothing | sleep removes it while they are silent; the speed check decides on the real machine; DeepFilterNet3 is the next candidate |
| The speech gate misses a whisper, so nothing reaches noise removal | whisper preset in profile 4; 60 ms or more lookahead |
| Loud keyboard noise opens the gate | noise removal is awake then and removes it |
| Person 6 has to wait for the Rust version for full Mac support | stated openly in the user stories |
