# PLAN: hardware tier, warnings and estimated node delay (Task 21-007)

> **Status: prototype built 2026-12-29. Sections 1 to 16 are the approved plan, not the code; section 17 lists what is built and what is not.** Approved 2026-12-29 with the maintainer's own tiers. Section 5.4 was rewritten; where another section differs from 5.4, 5.4 wins. Written 2026-12-29 against `fixes` at `5818613c7`; class and file names may have changed since.
> Closes `XCONTRACT-12` and `SIMPLE-SETTINGS-A-10`. Builds what `ARCHITECTURE.md` 4.2 calls planned.
> On approval the class list goes into `docs/deck_data/plans/m21_t21007.json` before any code (AGENTS.md, plan gate).

## 1. The idea in short

1. At start the backend reads processor, memory and graphics cards. No admin rights, no new package, a few milliseconds.
2. It rates the processor and the graphics card separately and gives the PC one of the three existing tiers.
3. A **measured** speed always wins over a guess. The app already times each denoise model when it loads; today it throws the number away. From now on it is kept.
4. **Warnings depend on the model and on the part it runs on, not on the tier name.** The tier only fills in where nothing was measured. A PC with a weak processor and a strong card gets no warning for a model on the card.
5. No warning blocks or changes a choice. The start check that already refuses a model over 10 ms stays as it is.
6. Every filter gets an **estimated node delay**. The sum of all of them is the "Total delay" in the status bar.

## 2. What exists, and the gaps

| Exists | State |
|---|---|
| `global.hardware_tier` (`budget`, `mid`, `high`) | saved, checked, imported; nothing reads it. The test bar sets it, and its tooltip promises "latency hints" that do not exist |
| `src/hardware` | only a package description |
| `InferenceDeviceCatalog`, `GpuAdapterProbe` | card name, vendor, memory of its own, card used by games. **Windows only**; on Linux the list is empty. Processor: only the word "Processor", no name, cores or RAM |
| `DenoiseSpeedCheck` | 1 s at real pace, 95 % of blocks (p95) within 10 ms; result used once, not kept or shown |
| `DenoiseEnginePlanner` | falls back by itself, from DPDFNet-8 to DPDFNet-2 and from a card to the processor |
| `ILatencyReportingNode` | delay per node in samples; a node without it counts as 0 |
| `NodeTelemetry.m_get_execution_time_ms` | time of the **last** block only, so it jumps |
| `ChainDelayReporter`, `VoiceDelayReporter` | only the sums; no value per node reaches the page, except "Added delay" of AI Denoise |
| Game warning | on game start, if a demanding model runs on the game's card. **Not changed by this plan** |

## 3. Measured costs

### 3.1 New, for this plan (2026-12-29)

Ryzen 9 9900X, 12 cores, 96 GB. Test runner at lowest priority with a processor cap, no audio, no graphics card. So these are on the slow side. One run each.

| Part | Median | p95 | Time there is |
|---|---:|---:|---:|
| DPDFNet-2, real pace (`DenoiseSpeedCheck`) | 1.7 ms | 2.1 ms | 10 ms |
| DPDFNet-8, same check | 4.4 ms | 5.4 ms | 10 ms |
| Silero, one step | 0.10 ms | 0.16 ms | 32 ms |
| Heuristic detector, one step | 0.03 ms | 0.03 ms | 20 ms |
| Listing all cards (DXGI) | 16 ms once | | |
| Processor name, cores, RAM | 0.1 ms once | | |

An own paced run of DPDFNet-8 beside it gave a p95 of 11.9 ms (one busy moment). One measurement can therefore mislead: section 5.3 uses the median of the last five.

Filters on the audio thread, default settings of the node classes, noise as input, median / p95 in ms:

| Filter | 256 samples | 512 | 1024 |
|---|---:|---:|---:|
| Echo cancelling | 0.39 / 0.62 | 0.84 / 1.33 | 1.73 / 2.79 |
| Limiter | 0.22 / 0.37 | 0.30 / 0.50 | 0.36 / 0.59 |
| Compressor | 0.19 / 0.32 | 0.25 / 0.42 | 0.40 / 0.66 |
| Speech gate (without the detector) | 0.10 / 0.23 | 0.21 / 0.40 | 0.38 / 0.56 |
| Noise gate | 0.06 / 0.10 | 0.07 / 0.12 | 0.09 / 0.12 |
| High pass, input, output, EQ (flat), each | up to 0.02 / 0.03 | up to 0.02 / 0.04 | up to 0.03 / 0.04 |
| **All together** | **1.0 / 1.7** | **1.7 / 2.9** | **3.0 / 4.8** |
| Share of the block time | 19 / 32 % | 16 / 27 % | 14 / 23 % |

Limits: echo cancelling had no speaker sound to cancel, and the EQ was flat. Both can cost more. Step 0 measures again with sound from `tests/samples`.

### 3.2 From the project's documents

| Model on device | Figure | Source |
|---|---|---|
| FastEnhancer-S / -M, RTX 4070 Ti | p95 1.1 / 2.1 ms | `m16_people_first_denoise_plan.md` section 10 |
| FastEnhancer-S / -M, built-in graphics of the 9900X | p95 3.1 / 6.4 ms | same |
| Inworld, RTX 4070 Ti, idle | median 3.6, p99 6.6 ms | `m16_ai_denoise_plan.md` |
| Inworld, same card with a game and another CUDA job | median 5.1, p99 9.9 ms | same |
| Inworld, card memory | about 1.3 GB | `docs/dsp_research/ai_denoise.md` |

**There is no figure from any other PC.** The limits below follow from the time available, not from many computers. The guess for a PC without a measurement is therefore always marked as a guess.

## 4. What is read, and how

Every value may be "unknown". Each one is read on its own, so one failure does not lose the others.

| Value | Windows | Linux | macOS |
|---|---|---|---|
| Processor name | registry `HKLM\HARDWARE\DESCRIPTION\System\CentralProcessor\0`, `ProcessorNameString` | `/proc/cpuinfo`, `model name` | `sysctlbyname("machdep.cpu.brand_string")` |
| Cores, fast cores | `GetLogicalProcessorInformationEx(RelationProcessorCore)`: one record per core; `EfficiencyClass`, higher is faster [W1] | `/sys/devices/system/cpu/cpu*/topology/` `physical_package_id` + `core_id` [L1]; fast cores unknown = all | `hw.physicalcpu`, `hw.perflevel0.physicalcpu` (missing on Intel Macs = all) [M1, M2] |
| Threads | `os.cpu_count()` | same | same |
| RAM | `GlobalMemoryStatusEx`, `ullTotalPhys` [W2] | `/proc/meminfo`, `MemTotal` | `hw.memsize` |
| Card name, vendor | `InferenceDeviceCatalog` (DXGI), as today | NVIDIA: `/proc/driver/nvidia/gpus/*/information`, `Model` [L3]; else vendor from `/sys/class/drm/card*/device/vendor`, name "AMD graphics" or "Intel graphics" | "Mac graphics" plus the chip name |
| Card memory | DXGI `DedicatedVideoMemory` [W3] | AMD: `mem_info_vram_total` [L2]; NVIDIA: `nvidia-smi --query-gpu=name,memory.total --format=csv,noheader,nounits`, if present, 2 s limit [L4]; else unknown | shared with RAM: not shown separately |

- All of it goes through `ctypes`, `winreg` and plain files from Python itself. No WMI, no PowerShell, no `psutil`.
- `nvidia-smi` is the only program that is started: once, off the audio thread, on Linux only.
- **`GpuAdapterProbe` is not extended to Linux.** Its list feeds the device choice of AI Denoise, and a card listed there would be offered for DirectML, which only Windows has. The Linux reader therefore has a list of its own, used only for rating.
- Built-in graphics report little memory of their own (2021 MB on the test PC). The existing limit `SEPARATE_CARD_MB = 3072` tells them from separate cards.
- In Docker or a virtual machine the values are those of the container's host or guest. If they are missing, the unknown rules below apply.
- **Unknown value:** shown as "Unknown". It never lowers a rating and never causes a warning on its own.
- Nothing leaves the PC, and no serial number is read.

**Sources** (accessed 2026-12-29). This is not a DSP stage, so the research gate does not apply; they are documentation of system calls.
[W1] <https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-processor_relationship>
[W2] <https://learn.microsoft.com/en-us/windows/win32/api/sysinfoapi/nf-sysinfoapi-globalmemorystatusex>
[W3] <https://learn.microsoft.com/en-us/windows/win32/api/dxgi/ns-dxgi-dxgi_adapter_desc1>
[L1] <https://docs.kernel.org/admin-guide/cputopology.html>
[L2] <https://docs.kernel.org/gpu/amdgpu/driver-misc.html>
[L3] <https://download.nvidia.com/XFree86/Linux-x86_64/595.84/README/procinterface.html>
[L4] <https://docs.nvidia.com/deploy/nvidia-smi/index.html>
[M1] Chromium's use of the same names: <https://chromium.googlesource.com/chromium/src.git/+/lkgr-android-internal/base/system/sys_info_mac.mm>
[M2] <https://eclecticlight.co/sysctl-information/> (Apple's own page could not be read; the names must be checked on a real Mac)

Tried on this PC: only the Windows column. Linux and macOS are written from the documents and tested with fake files until somebody runs them.

## 5. Tiers

### 5.1 Fit of one model on one device

| Fit | Rule (p95 per 10 ms hop) | Reason |
|---|---|---|
| `GOOD` | up to 7 ms | at buffer 1024 three hops can fall into one block of 21.3 ms, so each may take 7.1 ms (`KD-073`) |
| `TIGHT` | over 7 up to 10 ms | passes today's start check, but blocks can come late |
| `TOO_SLOW` | over 10 ms (`SPEED_LIMIT_P95_MS`) | the start check refuses it |
| `UNKNOWN` | no measurement, and no rule fits | no warning |

If the fix of `KD-073` ("judge the speed by the hops of one block") changes the start check, both limits move to that one place.

For the filters on the audio thread together: load = sum of p95 / block time. `GOOD` up to 50 %, `TIGHT` up to 90 %, above that `TOO_SLOW`. These two limits are a proposal without measurements behind them.

### 5.2 Where the number comes from, best first

1. **Measured on this PC**: the start check of that model on that device.
2. **Derived**: DPDFNet-8 is about 3 times DPDFNet-2 (measured ratios here and in earlier runs: 2.5 to 3.4). Filters: the table in 3.1 times `this PC's DPDFNet-2 p95 / 2.1 ms`.
3. **Guessed** from the parts, only if 1 and 2 are missing:

| Part | Guess |
|---|---|
| Processor, fewer than 4 fast cores | DPDFNet-2 `TIGHT`, DPDFNet-8 `TOO_SLOW` |
| Processor, 4 to 7 fast cores | DPDFNet-2 `GOOD`, DPDFNet-8 `TIGHT` |
| Processor, 8 or more fast cores | both `GOOD` |
| Built-in graphics | FastEnhancer-S `GOOD`, -M `TIGHT` |
| Separate card (3 GB or more) | FastEnhancer-S and -M `GOOD` |
| NVIDIA, under 6 GB, or the card games use | Inworld `TIGHT` |
| Other NVIDIA with 6 GB or more | Inworld `GOOD` |
| NPU, Mac graphics | `UNKNOWN` |

No list of chip names: it would be wrong with every new generation. Names are only shown. Core count says little about the speed of one core, and DPDFNet uses only one. That is why this guess should almost never be needed, see next section.

### 5.3 Short processor test

Setup installs DPDFNet-2, so it can serve as a yardstick for every PC.

- Runs **once per PC**, only if no DPDFNet measurement exists yet: `DenoiseSpeedCheck` with DPDFNet-2, 1 to 3 s, plus about 0.2 s to load.
- 10 s after the start, on a background thread, at the priority the real model gets. Not while a recording or a game runs; then it tries again a minute later.
- If AI Denoise is in the chain, its own start check delivers the number and the test does not run.
- Model missing or no ONNX Runtime: the guess stays.
- For each pair of model and device the **median of the last five** results counts, so the tier does not jump from start to start.

### 5.4 The tier of the PC (decided by the maintainer, 2026-12-29)

| Part | Low: this class and below | High: this class and above | Middle |
|---|---|---|---|
| Processor | Ryzen 5 2600 | Ryzen 7 7800X3D, Ryzen 9 7900X | between |
| Graphics | RTX 2060, or 4 GB of memory or less, built-in, none | RTX 4070 Ti, RTX 4080, RX 7900 XTX, each with 12 GB or more | between |
| RAM | 8 GB or less | 32 GB or more | between |

- **`BUDGET`**: all three low. **`HIGH`**: all three high. **`MID`**: everything else.
- Each class includes the competitors' parts of about the same speed. **Graphics cards are ranked by AI inference, not by speed in games**: an RTX 4070 Ti is high, an AMD card only from the RX 7900 XTX.
- The class of a part comes from its **name**: product line, generation and number are read from it and compared with a small table of limits in the constants (no list of every chip). Laptop parts count lower than desktop parts with the same number. A newer generation than the table knows is placed by the same number rules.
- A name that cannot be read: the processor is rated by its measured DPDFNet-2 and DPDFNet-8 speed (5.1), the card by its memory alone, but then never above middle.
- An unknown part is neither low nor high, so such a PC is `MID`.
- RAM limits allow for the memory the system keeps back: 90 % of the nominal size for "32 GB or more"; a PC sold with 8 GB is low.
- The tier is a label and the last fallback. Warnings still follow the measured speed of a model on its device (sections 5.1 to 5.3).
- The test PC (Ryzen 9 9900X, 96 GB, RTX 4070 Ti with 12 GB) is `HIGH`.

## 6. Warnings

The backend sends an id and the numbers; the page has the words (one file). "about" stands in front of every number that is not measured. In a guess the sentence starts with "Probably:".

| Id | When | Where | Words |
|---|---|---|---|
| `MODEL_TIGHT` | chosen model `TIGHT` on its processor or card | AI Denoise dialog, under the model list | "**{model}** is close to the limit of your {device}: it needs {ms} of 10 ms. Parts of your voice may come through unfiltered when the PC is busy. **{lighter}** is safer." |
| `MODEL_TOO_SLOW` | `TOO_SLOW` | same | "**{model}** is too slow for your {device}: it needs {ms} ms, and there are 10. The app will use a lighter model or turn noise removal off." |
| `MODEL_ON_GAME_CARD` | demanding model on the card games use | same | "Your games use this card too. In a demanding game your voice can break up, or the game can stutter." |
| `LOW_VRAM` | Inworld, card under 4 GB | same | "{model} needs about 1.3 GB of graphics memory. Your card has {gb} GB, which can be too little beside a game." |
| `DETECTOR_HEAVY` | detector p95 over 25 % of its step | Speech Gate dialog, under the detector | "{detector} is heavy for your processor. **Heuristic** needs less." |
| `CHAIN_TIGHT` | filters over 50 % of the block time | dialog of the most expensive filter, and "Your PC" | "Your filters need about {percent} % of the time your processor has. If you hear clicks, choose a larger buffer in the settings. **{filter}** needs the most." |
| `LOW_RAM` | under 8 GB | "Your PC" | "Your PC has {gb} GB of memory. Close programs you do not need while you talk." |

- The most severe one per dialog is shown, others behind "more". Yellow hint box as already used, no pop-up, no toast.
- In the model list the entries get " · may be too heavy" (`TIGHT`) or " · too slow for this PC" (`TOO_SLOW`). They stay selectable.
- `MODEL_TOO_SLOW` states what the existing start check does. It adds no new block.
- `MODEL_ON_GAME_CARD` is the quiet version of the game warning. The window at game start and its switch stay.
- **Voice detection will practically never warn.** Silero needs 0.16 ms of 32 ms; a processor would have to be 50 times slower than this one. The rule exists for later detectors and for `KD-067` step 2 (four times the work, still far below). What detection really costs is **delay** (its lookahead of 120 ms), and that is what the node delay shows.
- The one ordinary filter that can matter is Echo cancelling, about half of all filter time. On a processor four times slower the chain would need about 108 % of a 512 block.

Expected on a few PCs:

| PC | Tier | DPDFNet-2 / -8 | FastEnhancer-M | Inworld |
|---|---|---|---|---|
| Test PC | High | none / none (measured) | none | game-card hint |
| 6 cores, 16 GB, RTX 3060, no measurement | Mid | none / tight (guess) | none | tight, game-card hint |
| 2 fast cores, 8 GB, built-in graphics, no measurement | Budget | tight / too slow (guess) | tight | not offered |

## 7. Estimated node delay

### 7.1 Formula

$$E_n = \underbrace{\frac{A_n}{f_s}}_{\text{the filter's own delay}} + \underbrace{\frac{W_n}{f_s}}_{\text{waiting for the block}} + \underbrace{P_n}_{\text{computing}}$$

| Node | $A_n$ own delay | $W_n$ waiting | $P_n$ computing |
|---|---|---|---|
| Input | what the driver reports beyond one block | one block | small |
| Noise gate, Limiter, Compressor | lookahead | 0 | time on the audio thread |
| Echo cancelling | overlap, 384 samples | hop queue, 128 samples | same |
| Speech gate | lookahead; 0 in "observe" | 0 | same, **without** the detector |
| AI Denoise | model (2400 / 992 / 864 / 3424 samples) + stability buffer | 480 + max(block, 480) | same, **without** the model |
| High pass, EQ | 0 | 0 | same |
| Output | device buffer | waiting sound (target 20 ms or one block) | small |

- **The block is waited for once, at the microphone.** The next filters get it whole, so adding a block per node would be wrong. Only AI Denoise and Echo cancelling collect pieces of their own size again.
- **Model time is not added.** The model runs beside the audio thread, and its hop and block of waiting are there for it. Too slow a model does not give more delay but holes; that is the job of the warnings. The dialog shows the model's time separately.
- A switched-off filter counts 0 (tripped nodes as in `ChainDelayReporter` today).

### 7.2 Source of the numbers

| Situation | $A_n$, $W_n$ | $P_n$ |
|---|---|---|
| Sound runs | reported by the running node | measured, smoothed over about 20 blocks |
| Sound is off | reported by the node, or for AI Denoise without a loaded model from the planned model | table 3.1 × speed of this PC; marked "about" |
| No speed of this PC | same | table × 1, 2 or 4 for a high, middle or low processor; marked "about" |

Error of the last row: all filters together compute 1 to 3 ms on the test PC, so even a factor of two moves the total by a few ms out of more than 200.

### 7.3 Example: the chain of `KD-067` (48 kHz, 512 samples)

| Node | Own | Waiting | Computing | Estimated |
|---|---:|---:|---:|---:|
| Input | 0 | 10.7 | 0.0 | 10.7 |
| Noise gate | 20.0 | 0 | 0.1 | 20.1 |
| Echo cancelling | 8.0 | 2.7 | 0.8 | 11.5 |
| High pass | 0 | 0 | 0.0 | 0.0 |
| **Speech gate** | 120.0 | 0 | 0.2 | **120.2** |
| **AI Denoise, DPDFNet** | 50.0 | 20.7 | 0.0 | **70.7** |
| EQ | 0 | 0 | 0.0 | 0.0 |
| Limiter | 1.6 | 0 | 0.3 | 1.9 |
| Compressor | 0 | 0 | 0.3 | 0.3 |
| Output (silent stand-in) | 0 | 0 | 0.0 | 0.0 |
| **Total** | | | | **about 235** |

`KD-067` has 237 ms with 3 ms of computing measured in the running app; the table uses 1.7 ms from the offline run.

### 7.4 The approved +70 ms

| Change | Where it appears | Plus |
|---|---|---:|
| `KD-070` fuller output buffer | Output, waiting | 20 ms |
| `KD-071` larger Windows buffer | Output, own | about 30 ms |
| `KD-073` stability buffer 20 ms | AI Denoise, own (70.7 → 90.7) | 20 ms |

- Counted like `KD-067`: 237 → **about 307 ms**. That figure leaves out the real devices.
- With real devices today: about 11 ms more at the microphone (22 instead of 10.7), 20 ms waiting sound and about 20 ms device buffer, so roughly 290 ms, and **roughly 360 ms** after the three changes. This is added up, not measured.
- The estimate reads the live values and constants, so it follows these changes without being touched.
- The goal of 80 to 160 ms is missed either way. This plan makes visible where the time goes; it saves none. `KD-067` steps 1 to 3 do that.

### 7.5 Estimated against measured

- "Total delay" today is itself a sum of reported and measured parts, not a measurement with a microphone. **Both will come from the same rows**, so list and total always agree.
- Not in it: the microphone's and headphones' own electronics, the resampler (under 0.5 ms), and the receiving program (Discord, OBS).
- A true measurement needs a sound sent through the real devices. It is only possible by hand and is added to `MANUAL_TESTING_PLAN.md`.

## 8. What the page shows

1. **Settings, new section "Your PC"** (a tab in small windows, so nothing scrolls): processor, graphics, memory, tier, "measured" or "estimated from your parts", warnings that concern the whole PC, button **Check again**.
2. **AI Denoise and Speech Gate dialogs**: warnings of section 6.
3. **Every filter dialog, bottom left**: "Estimated node delay **71 ms**". Advanced mode adds "50 own · 21 waiting · 0 computing". It is the value of the saved settings; it changes after OK.
4. **Status bar**: a click on **Total delay** opens the list of all nodes with their estimated delay and the sum, longest first.
5. **Cards in the graph**: tooltip only. Three rows are full on AI Denoise (question 3).
6. **Test bar**: the three buttons stay, but only simulate (section 10).

## 9. When it runs, threads, KD-079

- **Detection**: once per start, on the worker thread of `HardwareProfileService`. Audio does not wait. Until it is done, the API answers `state: "checking"`.
- **Cached**: the finished profile is one object that is swapped in whole; readers take no lock.
- **Changed hardware**: a fingerprint (processor name, cores, RAM in GB, `m_key` of the cards, system) is compared at each start. If it differs, measurements of parts that are gone are dropped and the processor test runs again if the processor changed. An external card plugged in while the app runs is noticed at the next start or with **Check again**. Constant polling is not worth it, because it can wake a sleeping laptop card.
- **Audio thread**: one extra line in `NodeTelemetry.m_update_timing`, smoothing with two multiplications and no allocation. Everything else is outside.
- **KD-079**: detection, rating, warnings and estimates are backend. `src/hardware` imports neither `src/api` nor a node class. `HardwareController` sees only `IHardwareReportSource` and adds no import of `src/audio`, `src/dsp_graph` or `src/dsp_nodes`. "Check again" is a trigger that returns at once; the page reads the state again. With two processes later, the report is plain JSON and can cross the border unchanged.

## 10. What is saved, and the old setting

- **New file `hardware_profile.json`** in the settings folder, written with `AtomicFileWriter`: schema, fingerprint, facts, up to five results per model and device, date. Not part of settings export: it belongs to the PC, not to the user. Missing or damaged: detected again.
- **`global.hardware_tier` is removed** from model, patch, keys, page types and saving. It holds `high` for everybody who never touched the test bar, so it carries no information. An old file loads as before; the key is dropped by the upgrade step of the next schema version. If GD-01 adds a version in the same release, both share it. An import that contains the key gives no error and no "unknown" entry.
- `HardwareTier` moves from `src/config/enums.py` to `src/hardware/enums.py`.
- **Simulation**: `GET /api/hardware?tier=budget`, only in the test environment. The answer is what a PC of that tier without measurements would get. Nothing is saved, and the device choice of AI Denoise stays real, as today.

## 11. Classes

Each has its own directory and file, Hungarian names, `try / except / finally`. "Data" = read-only values with `m_to_dict()`.

### 11.1 Enums

| Enum | File | Values |
|---|---|---|
| `HardwareTier` (moved) | `src/hardware/enums.py` | `BUDGET`, `MID`, `HIGH` |
| `PartRating` | same | `UNKNOWN`, `LOW`, `MIDDLE`, `HIGH` |
| `ModelFit` | same | `UNKNOWN`, `GOOD`, `TIGHT`, `TOO_SLOW` |
| `FigureBasis` | same | `MEASURED`, `DERIVED`, `GUESSED`, `NONE` |
| `ProfileState` | same | `CHECKING`, `READY`, `FAILED` |
| `HardwareWarningId` | same | the seven ids of section 6 |

### 11.2 `src/win32` and `src/dsp_core`

| Class | Members |
|---|---|
| `MemoryStatusExStruct` (new) | ctypes fields of `MEMORYSTATUSEX` |
| `ComputerFacts` (new, `src/win32`) | `s_GetMemoryMb() -> int`; `s_GetCoreClasses() -> tuple[int, ...]` (efficiency class of each core); `s_GetProcessorName() -> str`; fail values `0`, `()`, `""` |
| `ModelSpeedResult` (new, `src/dsp_core`, data) | `m_model: str`, `m_device: str`, `m_p95_ms: float` (infinite = failed) |
| `ILatencyReportingNode` (changed) | new, not abstract: `m_get_waiting_samples() -> int`, default 0; the part of `m_get_latency_samples()` that waits for a block |
| `NodeTelemetry` (changed) | `m_get_smoothed_time_ms() -> float`; constant `TIME_SMOOTHING = 0.05` in `DspBaseConstants`; not in the packet |
| `DenoiseStatus`, `DenoiseStatusKeys` (changed) | `m_speed_results: tuple[ModelSpeedResult, ...]`, also of refused models |

### 11.3 `src/dsp_nodes`

| Class | Change |
|---|---|
| `DenoiseEngineQualifier` | keeps the measured p95: `m_get_last_speed() -> ModelSpeedResult \| None` |
| `DenoiseEngineLoader` | collects them: `m_get_speed_results() -> tuple[ModelSpeedResult, ...]` |
| `DenoiseStatusReporter` | puts them into the status |
| `DenoiseModelFacts` | new `m_core_latency_samples: int`; one home for 2400 / 992 / 864 / 3424, the engines read it too |
| `DenoiseYardstick` (new) | `__init__(factory: IDenoiseEngineFactory \| None, speed_check: DenoiseSpeedCheck \| None)`; `m_measure() -> ServiceResult[ModelSpeedResult]`: start DPDFNet-2 on the processor, time it, close it |
| `DenoiseNode`, `EchoCancellationNode` | implement `m_get_waiting_samples()` |

### 11.4 `src/hardware`

| Class | Members |
|---|---|
| `HardwareConstants` | `COMFORT_P95_MS = 7.0`; `CHAIN_TIGHT_SHARE = 0.5`; `CHAIN_LIMIT_SHARE = 0.9`; `DETECTOR_LIMIT_SHARE = 0.25`; `MIN_FAST_CORES = 4`; `MANY_FAST_CORES = 8`; `LARGE_CARD_MB = 6144`; `INWORLD_MIN_CARD_MB = 4096`; `LOW_RAM_GB = 8`; `HIGH_RAM_GB = 16`; `NOMINAL_SIZE_SHARE = 0.9`; `KEPT_RESULTS = 5`; `YARDSTICK_DELAY_S = 10.0`; `YARDSTICK_RETRY_S = 60.0`; `COMMAND_LIMIT_S = 2.0`; `REFERENCE_P95_MS = 2.1`; `LARGE_MODEL_RATIO = 3.0`; `GUESSED_SLOWNESS = {HIGH: 1.0, MIDDLE: 2.0, LOW: 4.0}`; `PROFILE_FILENAME`; `PROFILE_SCHEMA = 1` |
| `ProcessorFacts`, `GraphicsFacts`, `HardwareFacts` (data) | name, cores, fast cores, threads; name, vendor, memory, key, is separate, used by games; both plus RAM and system. `HardwareFacts.m_get_fingerprint() -> str` |
| `IHardwareFactReader` | `m_read() -> HardwareFacts` |
| `WindowsFactReader` | `ComputerFacts` + `InferenceDeviceCatalog` |
| `LinuxFactReader` | `__init__(root: Path, run_command)`, so tests pass a folder of fake files |
| `MacFactReader` | `__init__(read_value: Callable[[str], str])` |
| `HardwareFactReaderFactory` | `s_Create(system: str \| None = None) -> IHardwareFactReader`; unknown system: a reader that knows only the thread count |
| `ModelSpeedHistory` | `m_add(result) -> bool`; `m_get_p95_ms(model, device) -> float \| None` (median); `m_keep_devices(keys) -> bool`; `m_to_dict()`; `s_FromDict(raw)` |
| `ModelFitJudge` | `m_judge(model: str, device: GraphicsFacts \| None) -> ModelFitResult`, in the order of 5.2; `m_get_slowness() -> tuple[float, FigureBasis]` |
| `ModelFitResult` (data) | model, device, fit, p95, basis |
| `PcTierJudge` | `s_RateProcessor(...)`, `s_RateGraphics(...)`, `s_RateMemory(...) -> PartRating`; `s_Judge(processor, graphics, memory) -> HardwareTier` |
| `FilterCost` (data), `FilterCostTable` | per node id: fixed ms and ms per 1024 samples, median and p95 (from 3.1); `s_GetTypicalMs(node_id, block, slowness) -> float`; `s_GetSlowMs(...) -> float` |
| `HardwareWarning` (data) | id, node id or `""`, model, device, numbers, basis |
| `HardwareWarningAdvisor` | `m_list(profile: HardwareProfile, node_ids: tuple[str, ...], block_ms: float) -> tuple[HardwareWarning, ...]`, most severe first; for every model and device pair of the matrix, so the dialog can also label models that are not chosen |
| `HardwareProfile` (data) | state, facts, tier, three ratings, fits, basis, time |
| `HardwareProfileStore` | `m_load() -> HardwareProfileRecord \| None`; `m_save(record) -> ServiceResult[bool]` |
| `HardwareProfileRecord` (data) | what the file holds |
| `IHardwareReportSource` | `m_get_report(simulated: HardwareTier \| None) -> dict[str, object]`; `m_request_check() -> ServiceResult[bool]` |
| `HardwareProfileService` | implements it; `__init__(reader, store, measure: Callable[[], ServiceResult[ModelSpeedResult]], is_busy: Callable[[], bool], read_chain)`; `m_start()`, `m_stop()`, `m_note_speeds(results) -> bool`; owns one `WorkerThread` |

`GraphicsFacts` for the pair rules comes from the same `m_key` as in AI Denoise. Model names stay strings (`ModelAssetId`, plus `inworld`), so no node class is imported.

### 11.5 `src/app`, `src/api`, `src/config`

| Class | Change |
|---|---|
| `NodeDelayEstimate` (new, data) | node id, own, waiting, computing, total in ms, `is_measured` |
| `NodeDelayEstimator` (new) | `m_estimate() -> ServiceResult[tuple[NodeDelayEstimate, ...]]` from the running plan, telemetry, `FilterCostTable` and the profile |
| `ChainDelayReporter` | **removed**; its rules for disabled and tripped nodes move into the estimator |
| `VoiceDelayReporter` | adds input and output rows, `m_get_rows()`; `m_get_total_ms()` is the sum of the rows. While sound runs, the computing sum is scaled to the block time of the telemetry, so the total stays what it is today |
| `HardwareApiWiring` (new) | builds service and controller; `is_busy` = recording or game |
| `DenoiseSupervisor` | hands new speed results to `m_note_speeds` in its 2 s step |
| `HardwareController` (new) | `GET /api/hardware`, `POST /api/hardware/check` |
| `EngineControlController` | `GET /api/state` gets `node_delays` beside `voice_delay_ms`, from one reading |
| `GlobalSettingsModel`, `GlobalSettingsPatch`, `SettingsJsonKeys`, `SettingsSchemaConstants`, `SettingsValueDomainConstants`, `SettingsUpgradeV0` | `hardware_tier` removed; new upgrade step for the next schema version |

### 11.6 Page

| File | Content |
|---|---|
| `workstation/hardwareApi.ts`, `hardwareStore.ts` | read and check the answer, keep it, `requestHardwareCheck()` |
| `constants/hardwareTexts.ts` | all sentences of section 6, tier names |
| `components/SettingsComputer.vue` | "Your PC" |
| `components/panels/HardwareHint.vue` | one warning; used by AI Denoise, Speech Gate and the filter dialogs |
| `components/NodeDelayLine.vue`, `NodeDelayList.vue`, `workstation/nodeDelays.ts` | dialog line, list at Total delay |
| `DenoiseDeviceCard.vue`, `PanelSpeechGate.vue`, `NodeModal.vue`, `NodeCard.vue`, `AppStatusBar.vue`, `SettingsPage.vue`, `settingsLayout.ts` | places from section 8 |
| `hardwareTier.ts`, `TestEnvironmentBar.vue` | simulate instead of save; the tooltip becomes true |
| `settingsDocument.ts`, `settingsEdit.ts`, `settingsHydration.ts`, `settingsSave.ts`, `pipelineDefaults.ts`, `types/pipeline.ts` | `hardwareTier` leaves the settings |

New names follow the rule decided in item 27 at the time of building.

### 11.7 Answer of `GET /api/hardware` (shortened)

```json
{"state": "ready", "tier": "high", "basis": "measured", "simulated": false,
 "processor": {"name": "AMD Ryzen 9 9900X 12-Core Processor", "cores": 12, "fast_cores": 12, "threads": 24, "rating": "high"},
 "graphics": [{"key": "gpu-10de-2782-88e51043-0", "name": "NVIDIA GeForce RTX 4070 Ti", "memory_mb": 11994, "used_by_games": true}],
 "graphics_rating": "high", "memory_mb": 95924, "memory_rating": "high",
 "fits": [{"model": "dpdfnet8", "device": "cpu", "fit": "good", "p95_ms": 5.4, "basis": "measured"}],
 "warnings": [{"id": "model_on_game_card", "node_id": "denoise", "model": "inworld", "device": "gpu-10de-2782-88e51043-0"}]}
```

## 12. Steps

One commit each, each with its tests; all gates green before the next.

| Step | Content |
|---|---|
| 0 | Measure the filters again with real speech and speaker sound; put the numbers into `FilterCostTable` |
| 1 | Facts: `src/win32`, three readers, factory |
| 2 | Keep the speed results; `DenoiseYardstick`; model delays in one place |
| 3 | Judges, table, advisor, store, service |
| 4 | Estimated node delay in the backend; `ChainDelayReporter` goes |
| 5 | `/api/hardware`, `node_delays`, wiring |
| 6 | `hardware_tier` out of the settings, schema step |
| 7 | Page: "Your PC", warnings, delays, simulation; pictures before and after |
| 8 | Documents and deck |

**Order against other work:** after GD-01 (schema), GD-03 (removed fields) and GD-04 (detectors), because they touch the same files. The changes for `KD-070`, `-071` and `-073` can come before or after.

**Size:** about 30 new Python classes (half of them small data classes), about 20 changed ones, 8 new and about 15 changed files in the page, roughly 3,500 lines including tests. No golden vector changes, because no sound changes.

## 13. Tests (all with faked hardware)

| Test | Checks |
|---|---|
| Fact readers | Windows with scripted calls; Linux with fake `/proc` and `/sys` folders (NVIDIA, AMD, Intel, no card, container); Mac with a fake `sysctl`; each value missing, empty or nonsense gives "unknown" and nothing else is lost; `nvidia-smi` hangs, is missing, prints an error |
| Real PC, smoke | reads without an exception and in under 1 s; no value is asserted |
| `PcTierJudge` | every cell of 5.4 and each limit from both sides; unknown values |
| `ModelFitJudge` | measured beats derived beats guess; 7.0 and 10.0 ms exactly; infinite; the device key of a card that is gone |
| `ModelSpeedHistory` | median of five; one bad value changes nothing |
| `HardwareWarningAdvisor` | the table "Expected on a few PCs"; no warning for `UNKNOWN`; no result changes a parameter |
| `HardwareProfileStore` | round trip, damaged file, newer schema, no write rights |
| `HardwareProfileService` | changed fingerprint; test waits for game and recording; runs once; stops in time; `CHECKING` before the end; a failing reader gives `FAILED`, not a crash |
| `NodeDelayEstimator` | the table of 7.3 to 0.1 ms; +20, +30, +20 of 7.4 land in the right row; switched off, tripped, "observe"; own + waiting = `m_get_latency_samples` for **every** registered node; rows add up to `voice_delay_ms` |
| `NodeTelemetry` | smoothing without allocation (`allocation_meter`) |
| Settings | files of all old versions with `hardware_tier` load; import without an error |
| API | both routes, simulation refused outside the test environment, contract sample in `apiSamples.json` |
| Page | every warning id has words; models stay selectable; "about" only without a measurement; old server without the fields shows nothing; "Your PC" fits the smallest window |
| Architecture | `src/api/hardware_controller` imports no audio, graph or node code |

**By hand** (`BACKLOG.md` if skipped): a laptop with fast and slow cores, a Linux PC, a Mac, a PC without a separate card; delay through real devices against the estimate.

## 14. Documents

`ARCHITECTURE.md` 4.2 (from "planned" to as built) and section 10; `DSP_SPECIFICATION.md` 4 (fits, kept speed results) and 13 (delay formula); `GUI_SPECIFICATION.md` section 6 and the status bar; `KNOWN_DEFECTS.md` `KD-067` (points to the list); `MANUAL_TESTING_PLAN.md`; `docs/plans/m03_settings_store_asbuilt.md` (removed setting); `RUST_MIGRATION_GUIDE.md` (new classes; that file was removed since); `POC_DEVELOPMENT_PLAN.md`; `CHANGELOG.md`; deck data (`milestones.json`, `m21_t21007.json`) and regenerated bundles.

## 15. Not part of this

- Choosing a model, device or buffer automatically by tier. AI Denoise already chooses from what it measures.
- Less delay (`KD-067`). Watching load and temperature while running. A list of chip names. Sending data anywhere.

## 16. Answers of the maintainer (2026-12-29)

1. Tiers: as in section 5.4. 2. Short processor test: yes, once per PC, never during a game or a recording. 3. Node delay in each filter's dialog and in the list behind "Total delay", not on the cards. 4. The saved `hardware_tier` goes; the test bar only simulates. 5. "Close to the limit" from 7 of 10 ms.

## 17. Prototype of 2026-12-29 and what waits

The maintainer cut the work to a prototype; the review loop comes first. Later: processor test, saved profile, speed history, `FilterCostTable`, Linux and Mac readers, simulated tiers, the other warnings, a delay formula per node in `DSP_SPECIFICATION.md`.

**Built** (see [`ARCHITECTURE.md`](../../ARCHITECTURE.md) section 4.2):

- `HardwareFactReader` with `ComputerFacts` (Windows; other systems tell only the number of threads).
- `PcTierJudge` with `ChipLimit` and `ChipLimitConstants`; `ModelFitJudge` on the speeds AI Denoise measured.
- `HardwareReportBuilder` and `HardwareReportService` with the warnings `model_failed`, `model_too_slow`, `model_tight` and `low_ram`; `GET /api/hardware` (`HardwareController`, `HardwareApiWiring`).
- `NodeDelayEstimator` and `node_delays` in `GET /api/state`; `ChainDelayReporter` is gone. The setting `hardware_tier` is gone too.
- On the page: Your PC (`RaSettingsComputer.vue`), the warning line (`RaHardwareHint.vue`), `RaNodeDelayLine.vue` and `RaNodeDelayList.vue`.

**Not built**, so these names of the plan do not exist: `HardwareProfileService` and `IHardwareReportSource`, `HardwareWarningAdvisor` and the other warnings, `DenoiseYardstick` and the processor test, `ModelSpeedHistory`, `FilterCost` and `FilterCostTable`, `HardwareProfileStore` and `hardware_profile.json`, `IHardwareFactReader` with the Linux and Mac readers, `POST /api/hardware/check`, simulated tiers. The open work is in [`BACKLOG.md`](../../BACKLOG.md) ("Finish the hardware check and the node delays").

Step 0 was measured before the cut (whole chain at real pace with speech, speaker sound and an EQ curve; median / p95 in ms; one run at lowest priority with a processor cap on a PC about 25 % busy, so on the slow side):

| Filter | 256 samples | 512 | 1024 |
|---|---:|---:|---:|
| Echo cancelling | 0.77 / 1.16 | 1.45 / 1.95 | 3.28 / 4.22 |
| Limiter | 0.29 / 0.46 | 0.40 / 0.72 | 0.80 / 1.35 |
| Compressor | 0.23 / 0.36 | 0.34 / 0.64 | 0.78 / 1.19 |
| Noise gate | 0.15 / 0.25 | 0.20 / 0.36 | 0.33 / 0.55 |
| Every other node, at most | | | 0.10 / 0.26 |
| **All together** | **1.80 / 2.39** | **2.90 / 3.64** | **5.81 / 7.15** |

Echo cancelling needs nearly twice the time of table 3.1, the whole chain about 1.7 times.
