# M16 Plan v1.3: AI Denoise (DPDFNet and Inworld)

> **Status: approved; 16-001 and 16-002 implemented (section 13), 16-003 implemented to revision 1.3 (sections 14 and 15). All automated tests pass; the listening test and a real game are open.** v1.1 swaps Tasks 16-001 and 16-003 as the user asked: 16-001 (settings, GUI, API), 16-002 (Inworld), 16-003 (node, DSP, final docs).
> **Interactive view**: docs deck `docs/plans/index.html#/milestone?m=m16&tab=plan` (data: `docs/deck_data/plans/m16.json`, `m16_t16002.json`, `m16_t16003.json`).
> **Models changed (user, 2026-12-22):** DPDFNet on the processor only; FastEnhancer S and M and Inworld on graphics cards and NPUs. See [`m16_people_first_denoise_plan.md`](./m16_people_first_denoise_plan.md); This file is the history of 2026-12-22 (sections 1, 2 and 4 to 9 still describe DPDFNet on DirectML and the ladder); it is replaced by sections 1 and 10 of that plan and `DSP_SPECIFICATION.md` section 4.
> **Research**: [`../dsp_research/ai_denoise.md`](../dsp_research/ai_denoise.md).

## 0. Requirement recap

- Models chosen by the user on 2026-12-22: Inworld for high-end NVIDIA cards, DPDFNet-8 for high-end AMD and medium PCs, DPDFNet-2 as the smaller model.
- Inference on the GPU; best quality first, then lowest delay.
- Non-commercial weights must be removable for the separate Rust version. Both chosen models are Apache-2.0, so nothing has to be removed.
- Replaces the M16 text that named RNNoise and DeepFilterNet.

### Answered questions (accepted as recommended, 2026-12-22)

| # | Question | Accepted answer |
|---|---|---|
| Q1 | If the GPU cannot keep up even with DPDFNet-2, run it on the CPU before giving up? It needs about 0.9 ms of one core per 10 ms (Ryzen 9900X). | Yes, with a switch to turn it off. The alternative is unfiltered sound while the GPU is saturated. |
| Q2 | Run Inworld in a separate process with its own Python environment? | Yes. PyTorch (several GB) stays out of the app, and a crash falls back instead of stopping the audio. |
| Q3 | Install Inworld by command (`run.ps1 install-inworld`) for now? DPDFNet still gets a Download button. | Yes. A button that installs third-party packages needs its own safety review. |
| Q4 | Drop the planned room-noise recording wizard? | Yes. Neither model uses a noise sample. |

## 1. Design

### 1.1 Threads and processes

- **Audio thread** (`m_process_core`): writes the block to a ring, takes whatever clean audio is ready, mixes. It never waits and never allocates.
- **Worker thread**: resamples to 48 kHz if needed, forms 480-sample hops, runs the engine, writes the output ring. All loading and switching happens here.
- **Inworld child process**: shared memory, one hop per exchange, 9 ms deadline.
- Preview (solo) copies of the node share loaded ONNX sessions but keep their own state. They do add GPU work; the ladder covers the overload case.

### 1.2 Which engine runs ("Automatic")

> **Replaced by section 14 (2026-12-22):** no automatic switching or CPU last resort.

| Detected GPU | Order of engines |
|---|---|
| High-end NVIDIA (RTX 5060 Ti class and above, Inworld installed and its start-up check passed) | Inworld, DPDFNet-8, DPDFNet-2, then CPU (Q1), then fail policy |
| High-end AMD, any medium card | DPDFNet-8, DPDFNet-2, CPU, fail policy |
| Integrated or entry-level GPU | DPDFNet-2, CPU, fail policy |
| No GPU, or not Windows | DPDFNet-2 on the CPU, fail policy |

- Detection: DXGI adapter list. NVIDIA and AMD tiers come from a name table in `DenoiseConstants`; unknown discrete cards count as medium. The start-up check has the last word: an engine whose slowest 1% of frames exceeds 80% of the hop is skipped.
- Step down: more than 5% late hops in 2 s, or a fault. Step up: retry after 30 s, doubling to at most 10 minutes, so it does not flap.
- A manual choice starts at that engine and still falls down the same list.
- During a switch the fail policy plays. The new engine first hears the last 0.5 s, then fades in over 10 ms.

### 1.3 Delay

`node delay = model delay + max(engine block, 480 samples) + stability buffer`

The extra block is the price of not blocking the audio thread: a block's result is collected on the next call.

| Engine block | DPDFNet-8 / -2 | With Inworld in the list |
|---|---|---|
| 256 or 480 samples | 70 ms | 81 ms |
| 512 samples | 71 ms | 82 ms |
| 1024 samples | 81 ms | 93 ms |
| 2048 samples | 103 ms | 114 ms |

Model delays are the measured 60 ms and 71.3 ms. The value uses the slowest engine in the list and stays fixed while the ladder steps, so a switch never shifts the voice in time. Installing or choosing Inworld changes it once, behind a fade. Audio devices and other nodes add their own delay.

### 1.4 Signal path

1. DPDFNet: 960-sample Vorbis window, 480 hop, real FFT; the ONNX model takes one spectrum and one state tensor. The initial state comes from the model's metadata, not zeros.
2. Mix: `out = g * dry_delayed + (1 - g) * wet`, `g = 10^(-limit/20)`, and `g = 0` at 60 dB. The dry path must match the wet delay to the sample, or the voice sounds hollow (T-16003-04).
3. Guards: every hop is checked for NaN and infinity; a bad hop resets the state and counts as a fault. Bypass uses the existing 20 ms `BypassCrossfader`.
4. Position: planned after `aec`, before `hpf`. In the default chain today `denoise` runs after `speech_gate` and before `eq` (`DefaultSettingsFactory.DEFAULT_EDGE_CHAIN`).

## 2. File inventory (one class per directory)

### Task 16-001: Denoise settings, GUI, API and shared model library

The shared model library and GPU detection, schema V5 settings, the model and status API, and the rebuilt AI Denoise panel. The node stays a passthrough until Task 16-003, and the panel says so.

| Class | Kind | Change | Layer | File | Purpose |
|---|---|---|---|---|---|
| `OnnxSessionHost` | class | **edit** | dsp_inference | `src/dsp_inference/onnx_session_host/onnx_session_host.py` | Moved from speech_gate (nodes may not import each other). Gains a device choice; the CPU default keeps Silero unchanged. |
| `InferenceDevice` | enum | **new** | dsp_inference | `src/dsp_inference/enums.py` | CPU, DIRECTML. |
| `GpuVendor` | enum | **new** | dsp_inference | `src/dsp_inference/enums.py` | NVIDIA, AMD, INTEL, OTHER (from the PCI vendor id). |
| `ModelAssetLocator` | class | **edit** | dsp_inference | `src/dsp_inference/model_asset_locator/model_asset_locator.py` | Moved from speech_gate; takes a ModelAssetSpec instead of Silero constants. |
| `ModelAssetSpec` | class | **new** | dsp_inference | `src/dsp_inference/model_asset_spec/model_asset_spec.py` | Immutable description of one downloadable model. |
| `ModelAssetCatalog` | class | **new** | dsp_inference | `src/dsp_inference/model_asset_catalog/model_asset_catalog.py` | The pinned list of known models. |
| `GpuAdapterInfo` | class | **new** | dsp_inference | `src/dsp_inference/gpu_adapter_info/gpu_adapter_info.py` | One graphics adapter as DirectML numbers it. |
| `GpuAdapterProbe` | class | **new** | dsp_inference | `src/dsp_inference/gpu_adapter_probe/gpu_adapter_probe.py` | Lists adapters through DXGI (ctypes, no new dependency). Same order as DirectML device ids; empty off Windows. |
| `DenoiseEngineId` | enum | **new** | dsp_nodes | `src/dsp_nodes/denoise/enums.py` | AUTO, INWORLD, DPDFNET_8, DPDFNET_2. |
| `DenoiseFailPolicy` | enum | **new** | dsp_nodes | `src/dsp_nodes/denoise/enums.py` | DRY (pass the delayed microphone) or MUTE. |
| `DenoiseHealth` | enum | **new** | dsp_nodes | `src/dsp_nodes/denoise/enums.py` | OFF, WARMING_UP, RUNNING, FALLBACK, DRY, MISSING_MODEL, FAULT. |
| `DenoiseConstants` | constants | **new** | dsp_nodes | `src/dsp_nodes/denoise/denoise_constants/denoise_constants.py` | Ranges, delays, ladder thresholds and messages (section 5). |
| `DenoiseParamKeys` | constants | **new** | dsp_nodes | `src/dsp_nodes/denoise/denoise_param_keys/denoise_param_keys.py` | model, limit, failPolicy, stabilityMs, adapter, cpuLastResort, preset. |
| `DenoiseTelemetryKeys` | constants | **new** | dsp_nodes | `src/dsp_nodes/denoise/denoise_telemetry_keys/denoise_telemetry_keys.py` | denoise_engine, denoise_device, denoise_health, denoise_infer_ms, denoise_infer_p99_ms, denoise_late_percent, denoise_latency_ms, denoise_reduction_db. |
| `DenoisePresetCatalog` | class | **new** | dsp_nodes | `src/dsp_nodes/denoise/denoise_preset_catalog/denoise_preset_catalog.py` | natural 12 dB, balanced 28 dB, strong 42 dB, maximum 60 dB. |
| `DenoiseParameterConfig` | class | **new** | dsp_nodes | `src/dsp_nodes/denoise/denoise_parameter_config/denoise_parameter_config.py` | Validate then commit, like SpeechGateParameterConfig. |
| `DependencyRules` | class | **edit** | tests | `tests/architecture/dependency_rules/dependency_rules.py` | Adds src.dsp_inference (may import dsp_core, dsp_math); dsp_nodes may import it. |
| `ModelDownloadService` | class | **edit** | api | `src/api/model_download_service/model_download_service.py` | One download at a time, any catalog model. |
| `ModelController` | class | **edit** | api | `src/api/model_controller/model_controller.py` | GET /api/models, GET /api/models/<id>, POST /api/models/<id>/download. The silero routes keep working. |
| `PinnedModelFetcher` | class | **new** | dsp_inference | `src/dsp_inference/pinned_model_fetcher/pinned_model_fetcher.py` | SileroModelFetcher generalised to any ModelAssetSpec; atomic write, hash check, licence file. |
| `DenoiseController` | class | **new** | api | `src/api/denoise_controller/denoise_controller/denoise_controller.py` | GET /api/denoise/status: adapters, detected tier, ladder, Inworld runtime state, live node status. |
| `DefaultSettingsFactory` | class | **edit** | config | `src/config/default_settings_factory/default_settings_factory.py` | New denoise defaults (section 5). |
| `SettingsSchemaMigrator` | class | **edit** | config | `src/config/settings_schema_migrator/settings_schema_migrator.py` | V4 to V5. |
| `SettingsValueDomainConstants` | constants | **edit** | config | `src/config/settings_value_domain_constants/settings_value_domain_constants.py` | DENOISE_FIELDS: exact ranges for import checks. |
| `RaPanelDenoise` | class | **edit** | webapp | `frontend/webapp/src/components/panels/RaPanelDenoise.vue` | Rebuilt Basic and Advanced panel. |
| `RaDenoiseLiveCard` | class | **new** | webapp | `frontend/webapp/src/components/panels/RaDenoiseLiveCard.vue` | What runs now, on which GPU, frame time, late frames, added delay, noise removed. |
| `RaDenoiseModelCard` | class | **new** | webapp | `frontend/webapp/src/components/panels/RaDenoiseModelCard.vue` | Install state, size, licence and Download button per model; Inworld runtime state and command. |
| `DenoiseApi` | class | **new** | webapp | `frontend/webapp/src/workstation/denoiseApi.ts` | Typed status and download calls; polls only while the panel is open. |
| `DenoiseCopy` | class | **edit** | webapp | `frontend/webapp/src/components/panels/denoiseCopy.ts` | All texts rewritten; precision, hop and sample-length options removed. |
| `NodeCardStats` | class | **edit** | webapp | `frontend/webapp/src/workstation/nodeCardStats.ts` | Card shows the running engine and device; amber on fallback. |

### Task 16-002: Inworld engine in its own process (high-tier NVIDIA)

Runs Inworld Voice Isolator with fused kernels and CUDA graphs in a separate Python environment and process, connected by shared memory, so PyTorch never enters the main app and a GPU crash only costs a ladder step.

| Class | Kind | Change | Layer | File | Purpose |
|---|---|---|---|---|---|
| `DenoiseEngine` | interface | **new** | dsp_nodes | `src/dsp_nodes/denoise/denoise_engine/denoise_engine.py` | One model on one device. Called only from the worker thread. 48 kHz mono. |
| `InworldEngine` | class | **new** | dsp_nodes | `src/dsp_nodes/denoise/inworld_engine/inworld_engine.py` | Parent side: exchanges 480-sample hops with the child; a missed reply or dead child is a fault. |
| `SharedHopChannel` | class | **new** | dsp_inference | `src/dsp_inference/shared_hop_channel/shared_hop_channel.py` | Shared-memory hop slots, sequence numbers, status word and two named events. |
| `IHopHandler` | interface | **new** | dsp_inference | `src/dsp_inference/ihop_handler/ihop_handler.py` | Child-side callback. |
| `InworldHopHandler` | class | **new** | dsp_inference | `src/dsp_inference/inworld_hop_handler/inworld_hop_handler.py` | Imports torch and inworld lazily; stream(block_frames=1, cuda_graphs=True, window_frames=400), 20 ms look-ahead, bf16. |
| `InworldChildMain` | class | **new** | dsp_inference | `src/dsp_inference/inworld_child_main/inworld_child_main.py` | Entry point run by the separate environment's Python. |
| `InworldRuntimeLocator` | class | **new** | dsp_inference | `src/dsp_inference/inworld_runtime_locator/inworld_runtime_locator.py` | Finds .venv-inworld and reads its version stamp. |
| `InworldRuntimeInstaller` | class | **new** | tools | `tools/inworld_runtime/inworld_runtime_installer/inworld_runtime_installer.py` | Creates .venv-inworld with pinned torch (CUDA), triton-windows and Inworld at commit 2c7fa05; checks free disk space first. |

### Task 16-003: AI Denoise node, DSP and DPDFNet on the GPU

DPDFNet-8/-2 through ONNX Runtime DirectML on a worker thread, delay-aligned mixing, the late-frame ladder with Inworld on top and a CPU last resort, the DenoiseNode that replaces the stub, and the final documentation.

| Class | Kind | Change | Layer | File | Purpose |
|---|---|---|---|---|---|
| `StftFrameProcessor` | class | **edit** | dsp_math | `src/dsp_math/stft_frame_processor/stft_frame_processor.py` | Optional window argument; the default stays bit-identical (golden vectors). |
| `WindowFactory` | class | **edit** | dsp_math | `src/dsp_math/window_factory/window_factory.py` | Adds the Vorbis power-complementary window. |
| `DpdfNetEngine` | class | **new** | dsp_nodes | `src/dsp_nodes/denoise/dpdf_net_engine/dpdf_net_engine.py` | DPDFNet-8 or -2: Vorbis STFT 960/480, one ONNX call, one state tensor seeded from model metadata. |
| `DenoiseEngineFactory` | class | **new** | dsp_nodes | `src/dsp_nodes/denoise/denoise_engine_factory/denoise_engine_factory.py` | Builds an engine for a ladder rung; tests inject fakes here. |
| `DenoiseRung` | class | **new** | dsp_nodes | `src/dsp_nodes/denoise/denoise_rung/denoise_rung.py` | Engine id plus device plus adapter index. |
| `DenoiseLadderPolicy` | class | **new** | dsp_nodes | `src/dsp_nodes/denoise/denoise_ladder_policy/denoise_ladder_policy.py` | Chooses the ordered rungs for this PC and decides when to step. |
| `LadderAction` | enum | **new** | dsp_nodes | `src/dsp_nodes/denoise/enums.py` | STAY, STEP_DOWN, TRY_UP. |
| `LateHopMonitor` | class | **new** | dsp_nodes | `src/dsp_nodes/denoise/late_hop_monitor/late_hop_monitor.py` | Rolling 2 s window of deadline misses and compute times. |
| `DenoiseInferenceWorker` | class | **new** | dsp_nodes | `src/dsp_nodes/denoise/denoise_inference_worker/denoise_inference_worker.py` | Input ring, resampler, framer, engine, output ring; owns ladder steps so nothing slow runs on the audio thread. |
| `DryWetMixer` | class | **new** | dsp_nodes | `src/dsp_nodes/denoise/dry_wet_mixer/dry_wet_mixer.py` | Mixes the delay-matched microphone with the clean voice; 10 ms fades whenever the wet signal appears or disappears. |
| `DenoiseNode` | class | **new** | dsp_nodes | `src/dsp_nodes/denoise/denoise_node/denoise_node.py` | AudioNode + IAsyncWorkerNode. Replaces the passthrough stub. |
| `DefaultNodeCatalog` | class | **edit** | dsp_nodes | `src/dsp_nodes/default_node_catalog/default_node_catalog.py` | denoise entry: stub becomes IMPLEMENTED DenoiseNode. |
| `DenoiseEngine` | interface | **existing** | dsp_nodes | `src/dsp_nodes/denoise/denoise_engine/denoise_engine.py` | From Task 16-002. |
| `InworldEngine` | class | **existing** | dsp_nodes | `src/dsp_nodes/denoise/inworld_engine/inworld_engine.py` | From Task 16-002; joins the ladder here. |
| `DenoiseParameterConfig` | class | **existing** | dsp_nodes | `src/dsp_nodes/denoise/denoise_parameter_config/denoise_parameter_config.py` | From Task 16-001. |
| `OnnxSessionHost` | class | **existing** | dsp_inference | `src/dsp_inference/onnx_session_host/onnx_session_host.py` | From Task 16-001. |
| `ModelAssetLocator` | class | **existing** | dsp_inference | `src/dsp_inference/model_asset_locator/model_asset_locator.py` | From Task 16-001. |
| `GpuAdapterInfo` | class | **existing** | dsp_inference | `src/dsp_inference/gpu_adapter_info/gpu_adapter_info.py` | From Task 16-001. |

## 3. Class diagrams

### Task 16-001
```mermaid
classDiagram
  class OnnxSessionHost
  class InferenceDevice
  class GpuVendor
  class ModelAssetLocator
  class ModelAssetSpec
  class ModelAssetCatalog
  class GpuAdapterInfo
  class GpuAdapterProbe
  class DenoiseEngineId
  class DenoiseFailPolicy
  class DenoiseHealth
  class DenoiseConstants
  class DenoiseParamKeys
  class DenoiseTelemetryKeys
  class DenoisePresetCatalog
  class DenoiseParameterConfig
  class DependencyRules
  class ModelDownloadService
  class ModelController
  class PinnedModelFetcher
  class DenoiseController
  class DefaultSettingsFactory
  class SettingsSchemaMigrator
  class SettingsValueDomainConstants
  class RaPanelDenoise
  class RaDenoiseLiveCard
  class RaDenoiseModelCard
  class DenoiseApi
  class DenoiseCopy
  class NodeCardStats
  GpuAdapterProbe ..> GpuAdapterInfo
  ModelAssetLocator ..> ModelAssetSpec
  ModelAssetCatalog *-- ModelAssetSpec
  ModelController ..> ModelDownloadService
  ModelDownloadService ..> PinnedModelFetcher
  RaPanelDenoise *-- RaDenoiseLiveCard
  RaPanelDenoise *-- RaDenoiseModelCard
  RaPanelDenoise ..> DenoiseCopy
  RaDenoiseModelCard ..> DenoiseApi
  RaDenoiseLiveCard ..> DenoiseApi
  DenoiseApi ..> DenoiseController
  DenoiseApi ..> ModelController
  SettingsSchemaMigrator ..> DefaultSettingsFactory
  DenoiseController ..> GpuAdapterProbe
  ModelDownloadService ..> ModelAssetCatalog
  DenoiseParameterConfig ..> DenoisePresetCatalog
  DenoiseParameterConfig ..> DenoiseParamKeys
```

### Task 16-002
```mermaid
classDiagram
  class DenoiseEngine
  class InworldEngine
  class SharedHopChannel
  class IHopHandler
  class InworldHopHandler
  class InworldChildMain
  class InworldRuntimeLocator
  class InworldRuntimeInstaller
  InworldEngine ..|> DenoiseEngine
  InworldEngine *-- SharedHopChannel
  InworldEngine ..> InworldRuntimeLocator
  InworldChildMain ..> SharedHopChannel
  InworldChildMain *-- InworldHopHandler
  InworldHopHandler ..|> IHopHandler
```

### Task 16-003
```mermaid
classDiagram
  class StftFrameProcessor
  class WindowFactory
  class DpdfNetEngine
  class DenoiseEngineFactory
  class DenoiseRung
  class DenoiseLadderPolicy
  class LadderAction
  class LateHopMonitor
  class DenoiseInferenceWorker
  class DryWetMixer
  class DenoiseNode
  class DefaultNodeCatalog
  class DenoiseEngine
  class InworldEngine
  class DenoiseParameterConfig
  class OnnxSessionHost
  class ModelAssetLocator
  class GpuAdapterInfo
  DenoiseNode *-- DenoiseInferenceWorker
  DenoiseNode *-- DryWetMixer
  DenoiseNode *-- DenoiseParameterConfig
  DenoiseInferenceWorker ..> DenoiseEngineFactory
  DenoiseInferenceWorker *-- DenoiseLadderPolicy
  DenoiseInferenceWorker *-- LateHopMonitor
  DenoiseInferenceWorker ..> DenoiseEngine
  DpdfNetEngine ..|> DenoiseEngine
  DpdfNetEngine *-- OnnxSessionHost
  DpdfNetEngine *-- StftFrameProcessor
  StftFrameProcessor ..> WindowFactory
  DenoiseEngineFactory ..> DpdfNetEngine
  DenoiseEngineFactory ..> ModelAssetLocator
  DenoiseLadderPolicy ..> DenoiseRung
  DenoiseLadderPolicy ..> GpuAdapterInfo
  DefaultNodeCatalog ..> DenoiseNode
  DenoiseEngineFactory ..> InworldEngine
```

## 4. Signatures

> Plan before the build: names, paths, methods and test names here differ from the code. The tests as built are in `tests/test_dsp/test_m16_*.py`, `tests/test_dsp_inference/`, `tests/test_api/test_m16_*.py`, `tests/test_app/test_denoise_supervisor.py` and `test_game_warning*.py`, `tests/smoke/test_denoise_smoke.py` and `tests/validation/`.

Every method also gets a docstring and the try/except/finally pattern.

**`OnnxSessionHost`**

- `m_load(model_path: str, device: InferenceDevice = CPU, adapter_index: int = 0) -> ServiceResult[bool]`: Create a sequential session; DirectML disables memory patterns.
- `m_get_metadata() -> dict[str, str]`: Model metadata (DPDFNet stores its initial state there).
- `m_run(feeds: dict[str, Any]) -> list[Any]`: Run once; raises when not loaded.

**`ModelAssetLocator`**

- `m_resolve(spec: ModelAssetSpec, override: str = '') -> ServiceResult[str]`: Verified absolute path, or missing / hash mismatch.

**`ModelAssetSpec`**

- `m_model_id: str`: silero, dpdfnet8, dpdfnet2, inworld
- `m_url: str`: pinned revision URL
- `m_sha256: str`: pinned hash
- `m_to_dict() -> dict[str, object]`: API form.

**`ModelAssetCatalog`**

- `s_Get(model_id: str) -> ServiceResult[ModelAssetSpec]`: Lookup; unknown id is an error.
- `s_All() -> tuple[ModelAssetSpec, ...]`: All specs in display order.

**`GpuAdapterInfo`**

- `m_index: int`: DirectML device id
- `m_name: str`: adapter name
- `m_vendor: GpuVendor`
- `m_vram_mb: int`: dedicated memory

**`GpuAdapterProbe`**

- `m_list_adapters() -> tuple[GpuAdapterInfo, ...]`: Hardware adapters only.
- `m_pick_best() -> GpuAdapterInfo | None`: Most dedicated memory, so an integrated GPU is never picked over a card.

**`DenoisePresetCatalog`**

- `s_Get(preset_id: str) -> ServiceResult[dict[str, object]]`: Preset values.

**`DenoiseParameterConfig`**

- `m_validate(name: str, value: object) -> ServiceResult[object]`: No side effects.
- `m_commit(name: str, value: object, parameters: dict[str, object]) -> bool`: Store the normalized value.

**`ModelDownloadService`**

- `m_start(model_id: str) -> ServiceResult[bool]`: 409 while one runs.
- `m_get_status_dict(model_id: str) -> dict[str, object]`

**`ModelController`**

- `m_get_all(params: dict[str, str], payload: dict[str, object]) -> ServiceResult[dict[str, object]]`

**`PinnedModelFetcher`**

- `m_fetch(spec: ModelAssetSpec, target: Path) -> ServiceResult[str]`

**`DenoiseController`**

- `m_get_status(params: dict[str, str], payload: dict[str, object]) -> ServiceResult[dict[str, object]]`

**`SettingsSchemaMigrator`**

- `c_UpgradeV4ToV5(upgraded: dict[str, object]) -> bool`: RNNoise, DeepFilterNet -> auto; Off -> bypassed; limit kept and clamped; four dead keys removed.

**`DenoiseEngine`**

- `m_start() -> ServiceResult[bool]`: Load, then warm up.
- `m_process_hop(hop_in: np.ndarray, hop_out: np.ndarray) -> bool`: 480 samples in, 480 out; False means fault.
- `m_get_core_latency_samples() -> int`: Fixed model delay including window, look-ahead and hop.
- `m_reset() -> bool`: Fresh recurrent state.
- `m_close() -> bool`: Release the session or process.

**`InworldEngine`**

- `m_start() -> ServiceResult[bool]`: Spawn the child and wait for READY (first start compiles kernels).
- `m_process_hop(hop_in: np.ndarray, hop_out: np.ndarray) -> bool`: Write, signal, wait with a deadline.
- `m_close() -> bool`: Ask to stop, then terminate after 2 s.

**`SharedHopChannel`**

- `m_exchange(hop_in: np.ndarray, hop_out: np.ndarray, timeout_ms: float) -> bool`: Parent call.
- `m_serve(handler: IHopHandler) -> int`: Child loop; exits when the parent dies.

**`IHopHandler`**

- `m_handle(hop_in: np.ndarray, hop_out: np.ndarray) -> bool`

**`InworldHopHandler`**

- `m_warm_up() -> ServiceResult[bool]`: 1 s of silence; checks for NaN and p99 below 6 ms.
- `m_handle(hop_in: np.ndarray, hop_out: np.ndarray) -> bool`

**`InworldChildMain`**

- `s_Main(argv: list[str]) -> int`: Exit code tells the parent why it stopped.

**`InworldRuntimeLocator`**

- `m_probe() -> ServiceResult[dict[str, object]]`: installed, versions, reason when unusable

**`InworldRuntimeInstaller`**

- `s_Main(argv: list[str]) -> int`: install, verify, remove

**`StftFrameProcessor`**

- `m_configure(fft_size: int, hop_size: int, window: np.ndarray | None = None) -> bool`: None keeps today's square-root Hann window.

**`WindowFactory`**

- `s_VorbisPower(length: int) -> np.ndarray`: sin(pi/2 * sin^2(pi*(n+0.5)/N)).

**`DpdfNetEngine`**

- `m_process_hop(hop_in: np.ndarray, hop_out: np.ndarray) -> bool`: Analyze, infer, check finite, synthesize.

**`DenoiseEngineFactory`**

- `m_create(rung: DenoiseRung) -> ServiceResult[DenoiseEngine]`: Missing model is an error, never a download.

**`DenoiseLadderPolicy`**

- `m_build(requested: DenoiseEngineId, adapter: GpuAdapterInfo | None, installed: frozenset[str]) -> tuple[DenoiseRung, ...]`: Table in section 1.2.
- `m_next_action(late_ratio: float, faulted: bool, now_s: float) -> LadderAction`: STAY, STEP_DOWN or TRY_UP, with back-off.

**`LateHopMonitor`**

- `m_record(compute_ms: float, late: bool) -> bool`: Worker thread only.
- `m_get_late_ratio() -> float`
- `m_get_p99_ms() -> float`

**`DenoiseInferenceWorker`**

- `m_configure(host_rate: int, ladder: tuple[DenoiseRung, ...]) -> ServiceResult[bool]`: Only while stopped.
- `m_push(buf: np.ndarray, n: int) -> int`: Audio thread: ring write.
- `m_pull(out: np.ndarray, n: int) -> int`: Audio thread: wet samples ready now; a short read means late.
- `m_step_sync(buf: np.ndarray, n: int) -> int`: Offline and tests: run inline.
- `m_start() -> ServiceResult[bool]`
- `m_stop() -> ServiceResult[bool]`: Joins within 2 s.

**`DryWetMixer`**

- `m_mix_into(dry_delayed: np.ndarray, wet: np.ndarray, wet_valid: int, out: np.ndarray, n: int) -> bool`: g_dry = 10^(-limit/20), exactly 0 at 60 dB.
- `m_set_limit_db(limit_db: float) -> bool`: Smoothed over 20 ms.

**`DenoiseNode`**

- `m_process_core(audio_buffer: np.ndarray) -> np.ndarray`: Push, pull, align, mix. No allocation, no waiting.
- `m_get_latency_samples() -> int`: Section 1.3; 0 when no model is installed.
- `m_start_async_worker() -> ServiceResult[bool]`
- `m_stop_async_worker() -> ServiceResult[bool]`
- `m_retry_load_after_download() -> bool`, `m_publish_denoise_status() -> dict[str, object]`: Engine, device, health, timing, reason.

## 5. Settings and constants

| Key | Type / range | Default | Basic | Advanced |
|---|---|---|---|---|
| `model` | `auto`, `inworld`, `dpdfnet8`, `dpdfnet2` | `auto` | yes | yes |
| `limit` | 6 to 60 dB (60 = no limit) | 28 dB | yes | yes |
| `preset` | `natural` 12, `balanced` 28, `strong` 42, `maximum` 60 dB, `custom` | `balanced` | yes | yes |
| `failPolicy` | `dry`, `mute` | `dry` | no | yes |
| `stabilityMs` | 0 to 40 ms | 0 | no | yes |
| `adapter` | `auto` or an adapter index | `auto` | no | yes |
| `cpuLastResort` | on / off (Q1) | on | no | yes |

Removed: `quality`, `hopSize`, `sampleLength`, `vadThresh` (no effect on these models).

**Schema V4 to V5**: `RNNoise` and `DeepFilterNet` become `auto`; `Off` becomes `auto` with the node bypassed; `limit` is kept and clamped, with the matching preset or `custom`; removed keys are deleted. Saved graphs stay as they are.

| Constant | Value |
|---|---|
| Hop / window | 480 / 960 samples at 48 kHz |
| Model delay | DPDFNet 2,880 samples; Inworld 3,424 samples (71.3 ms). Both are measured again in S7 and S8 |
| Late window, step-down, retry | 2 s, 5%, 30 s doubling to 600 s |
| Fades | 10 ms wet in/out, 20 ms limit smoothing |
| Child deadline, start timeout | 9 ms, 120 s (the first start compiles kernels) |

## 6. Sequences

### First use from the panel
```mermaid
sequenceDiagram
  participant RaDenoiseModelCard
  participant DenoiseApi
  participant DenoiseController
  participant ModelController
  participant ModelDownloadService
  RaDenoiseModelCard->>DenoiseApi: load status (panel opened)
  DenoiseApi->>DenoiseController: GET /api/denoise/status (recommended model for this GPU)
  RaDenoiseModelCard->>DenoiseApi: Download clicked (size and licence shown first)
  DenoiseApi->>ModelController: POST /api/models/dpdfnet8/download
  ModelController->>ModelDownloadService: m_start(id) (hash check, then the node reloads its ladder without a restart)
```

### One hop through the child process
```mermaid
sequenceDiagram
  participant InworldEngine
  participant SharedHopChannel
  participant InworldHopHandler
  InworldEngine->>SharedHopChannel: m_exchange(hop) (worker thread, deadline 9 ms)
  SharedHopChannel->>InworldHopHandler: m_handle(in, out) (child process, about 3.2 ms on the RTX 4070 Ti)
  SharedHopChannel->>InworldEngine: sequence number + samples (no reply = late or fault, then the ladder steps)
```

### One audio block
```mermaid
sequenceDiagram
  participant DenoiseNode
  participant DenoiseInferenceWorker
  participant DpdfNetEngine
  participant DryWetMixer
  DenoiseNode->>DenoiseInferenceWorker: m_push(block) (audio thread, lock-free)
  DenoiseNode->>DenoiseInferenceWorker: m_pull(wet) (whatever is ready, never waits)
  DenoiseNode->>DryWetMixer: m_mix_into(dry delayed, wet) (fades to fail policy when wet is short)
  DenoiseInferenceWorker->>DpdfNetEngine: m_process_hop(480) (worker thread)
```

### GPU too busy: step down
```mermaid
sequenceDiagram
  participant DenoiseInferenceWorker
  participant LateHopMonitor
  participant DenoiseLadderPolicy
  participant DenoiseEngineFactory
  participant DenoiseEngine
  DenoiseInferenceWorker->>LateHopMonitor: m_record(ms, late) (every hop)
  DenoiseInferenceWorker->>DenoiseLadderPolicy: m_next_action(...) (STEP_DOWN above 5% late in 2 s, or on a fault)
  DenoiseInferenceWorker->>DenoiseEngineFactory: m_create(next rung) (dry signal plays meanwhile)
  DenoiseInferenceWorker->>DenoiseEngine: m_start() + feed last 0.5 s (state warm before the 10 ms fade-in)
```

## 7. GUI

**Basic**
```
[ AI Denoise ]                                   [Bypass]
 Running: DPDFNet-8 on Radeon RX 9070 XT        delay 71 ms
 Frame time [####------] 6.1 of 10 ms   Late 0.0%   Noise -31 dB
 Engine      ( Automatic (recommended) v )
 Strength    Natural | Balanced | Strong | Maximum   [---o---] 28 dB
 Models      DPDFNet-8  14.9 MB  Apache-2.0        [Download]
             DPDFNet-2  10.5 MB  Apache-2.0        Installed
```
**Advanced** adds: exact limit, fail policy ("When the GPU can't keep up": let the microphone through / mute), stability buffer, graphics adapter, CPU last resort, and the Inworld row (installed or not, version, the install command, and why it is unavailable on AMD).

Messages, in plain words:

| Situation | Text |
|---|---|
| No model installed | "Noise removal is not active yet. Download a model to start." |
| Fallback | "Using DPDFNet-2: your graphics card was too busy for DPDFNet-8. Trying again in 30 s." |
| Fail policy active | "Noise removal paused: the PC can't keep up. Your microphone is passing through unfiltered." |
| Inworld on AMD | "Inworld needs an NVIDIA card. DPDFNet-8 is used instead." |

- The node card shows the engine really running, amber on fallback (same rule as the speech gate).
- Node presets and overarching presets keep their strength values but use `auto` instead of RNNoise or DeepFilterNet, and their summaries are rewritten. The +Add Filter text, help popovers and hardware ribbon texts lose the old model names and the invented CPU percentages.
- Sliders send live previews; engine changes apply on release.

## 8. Implementation steps (bottom-up; gate after every step)

| Step | Work | Layer | Tests | Gate |
|---|---|---|---|---|
| S0 | Prove the packages early: Silero on the DirectML build, Python 3.12 to 3.14 wheels, adapter order | build | - | pytest -q with onnxruntime-directml installed; stop and report if Silero differs |
| S1 | Create src/dsp_inference: move the session host and locator, add the adapter probe and model catalog | dsp_inference | T-16001-01, T-16001-02 | golden vectors byte-identical |
| S2 | Denoise parameters and presets, settings V5, import ranges, defaults | config | T-16001-03, T-16001-04 | pytest tests/test_config -q |
| S3 | Model and denoise API | api | T-16001-05, T-16001-06, T-16001-09 | pytest tests/test_api -q |
| S4 | Panel, cards, presets, help texts | webapp | T-16001-07, T-16001-08 | check:standards, typecheck, build; restart the server; user looks at the panel |
| S5 | Engine interface and shared-memory channel with a fake child | dsp_inference | T-16002-01, T-16002-02 | pytest tests/test_dsp_inference -q |
| S6 | Installer and runtime locator | tools | T-16002-03 | clean install and removal on this PC |
| S7 | Handler, child entry point, Inworld engine | dsp_nodes | T-16002-04 | 60 s live-speed run outside the pipeline |
| S8 | Vorbis window and DPDFNet engine | dsp_nodes | T-16003-01, T-16003-02, T-16003-03 | p99 per frame below 8 ms on the RTX 4070 Ti |
| S9 | Worker, late monitor, ladder, mixer; Inworld and DPDFNet on the ladder | dsp_nodes | T-16003-04, T-16003-05, T-16003-06, T-16003-07, T-16003-08, T-16003-09, T-16003-10 | pytest tests/test_dsp -q |
| S10 | DenoiseNode replaces the stub; live values reach the panel; golden and smoke tests | dsp_nodes | T-16003-11, T-16003-12, T-16003-13, T-16003-14, T-16003-15 | full gate; ruff, pyrefly, architecture at 0 |
| S11 | Listening test, a real game running, final documentation and docs-deck sync | docs | T-16003-16 | docs_extractor --verify; code, docs and deck in separate commits |

The full gate also runs after every step: ruff, pyrefly, architecture tests, pytest, docs drift, frontend checks. After Task 16-001 the panel, settings and downloads work, but no noise is removed yet: the panel shows "Noise removal is not built yet" and the node stays a passthrough. Sound is cleaned from S10 on. Tasks 16-001 to 16-003 are merged together, so users never get a panel without an engine. If Inworld runs late in S11 with a real game, it stays an opt-in choice and Automatic starts at DPDFNet-8.

## 9. Test contract

> Plan before the build: names, paths, methods and test names here differ from the code. The tests as built are in `tests/test_dsp/test_m16_*.py`, `tests/test_dsp_inference/`, `tests/test_api/test_m16_*.py`, `tests/test_app/test_denoise_supervisor.py` and `test_game_warning*.py`, `tests/smoke/test_denoise_smoke.py` and `tests/validation/`.

| Id | File | Test | Verifies | Limit |
|---|---|---|---|---|
| T-16001-01 | `tests/architecture/test_dependencies.py` | test_dsp_inference_layer | The new library imports only dsp_core and dsp_math; speech_gate and denoise do not import each other. | - |
| T-16001-02 | `tests/test_dsp_inference/test_gpu_adapter_probe.py` | test_adapters_and_best_pick | A discrete card beats an integrated GPU; no adapter gives None. | - |
| T-16001-03 | `tests/test_config/test_schema_v5_migration.py` | test_v4_denoise_values | Old model names, Off, limits and dead keys migrate; other nodes are untouched. | - |
| T-16001-04 | `tests/test_config/test_settings_value_domain_resolver.py` | test_denoise_domains | Import rejects values outside the ranges with a report. | - |
| T-16001-05 | `tests/test_api/test_m16_model_api.py` | test_any_model_download | Status, single flight, bad id, hash mismatch; silero routes unchanged. | - |
| T-16001-06 | `tests/test_api/test_m16_denoise_status_api.py` | test_status_reports_reason | Status names the running engine and why a better one is not used. | - |
| T-16001-07 | `tests/test_api/test_gui_contract.py` | test_gui_routes_exist | Every new URL in the webapp is served. | - |
| T-16001-08 | `tests/test_config/test_denoise_gui_defaults.py` | test_gui_and_backend_defaults_match | Webapp defaults, ranges and presets equal the backend's; no RNNoise or DeepFilterNet choice is left. | - |
| T-16001-09 | `tests/test_api/test_m16_denoise_status_api.py` | test_stub_is_reported_honestly | Until Task 16-003 the status says the engine is not built yet; nothing claims noise is being removed. | - |
| T-16002-01 | `tests/test_dsp_inference/test_shared_hop_channel.py` | test_round_trip_and_timeout | Hops arrive in order; a slow child times out; no shared memory is left behind. | overhead p99 < 1 ms |
| T-16002-02 | `tests/test_dsp_inference/test_shared_hop_channel.py` | test_child_exits_with_parent | No orphan process after the parent is killed. | - |
| T-16002-03 | `tests/test_dsp_inference/test_inworld_runtime_locator.py` | test_runtime_states | Missing, broken, wrong version and AMD each give a clear reason. | - |
| T-16002-04 | `tests/validation/test_m16_inworld_live.py` | test_real_time_on_this_gpu | 60 s live feed (skipped without the runtime). | p99 < 8 ms, late < 1% |
| T-16003-01 | `tests/test_dsp_math/test_stft_window_option.py` | test_default_window_bit_identical | Default STFT output is unchanged; the Vorbis window reconstructs the input. | 0 difference; error < -120 dB |
| T-16003-02 | `tests/test_dsp/test_m16_dpdfnet_engine.py` | test_matches_reference_output | DPDFNet output equals the reference package (skipped without the model file). | >= 60 dB match |
| T-16003-03 | `tests/test_dsp/test_m16_dpdfnet_engine.py` | test_nan_resets_and_faults | A NaN frame never reaches the output. | - |
| T-16003-04 | `tests/test_dsp/test_m16_dry_alignment.py` | test_dry_and_wet_are_sample_aligned | With an identity engine, output equals the delayed input at every limit, block size (64 to 8192) and rate. | error < -80 dB at 48 kHz |
| T-16003-05 | `tests/test_dsp/test_m16_node.py` | test_late_engine_fades_to_policy | A stalled engine fades to dry or mute without a click and recovers. | step < 0.05 of full scale |
| T-16003-06 | `tests/test_dsp/test_m16_ladder.py` | test_ladder_tables | Every tier, vendor and installed-model combination gives the table in section 1.2. | - |
| T-16003-07 | `tests/test_dsp/test_m16_ladder.py` | test_step_down_up_with_backoff | Steps down above 5% late, retries after 30 s, doubles the wait to at most 10 min. | - |
| T-16003-08 | `tests/test_dsp/test_m16_ladder.py` | test_latency_constant_across_steps | The reported and real delay do not change when the ladder steps. | - |
| T-16003-09 | `tests/test_dsp/test_m16_inworld_engine.py` | test_child_crash_steps_down | Killing the child moves the node to DPDFNet-8 with a fade. | - |
| T-16003-10 | `tests/test_dsp/test_m16_inworld_engine.py` | test_not_offered_on_amd_or_without_runtime | The rung is absent and the reason is reported. | - |
| T-16003-11 | `tests/test_dsp/test_m16_node.py` | test_no_allocation_no_wait | m_process allocates nothing and returns while the engine is blocked. | - |
| T-16003-12 | `tests/validation/test_m16_quality.py` | test_improves_project_samples | DPDFNet-8 improves all three tests/samples pairs after a 100 Hz high-pass (skipped without the model). | SI-SDR gain >= 4 dB on average |
| T-16003-13 | `tests/smoke/test_denoise_smoke.py` | test_node_in_chain | The full chain runs with and without models. | - |
| T-16003-14 | `tests/golden/golden_vector_suite/golden_vector_suite.py` | denoise_identity vectors | Golden vectors for the node with the synthetic engine (append only). | - |
| T-16003-15 | `tests/test_api/test_m16_denoise_status_api.py` | test_live_status_from_running_node | The panel's engine, timing, late and delay values come from the running node. | - |
| T-16003-16 | `MANUAL_TESTING_PLAN.md` | TC27 AI Denoise | Listening test on the three pairs and a live microphone; engine switching; a game running; delay on headphones. | - |

CI has no GPU and no weights: it uses a synthetic engine. Tests that need weights or a GPU skip with a reason and are run on the maintainer's PC.

## 10. Decisions

- **D10** Automatic uses the detected GPU. The Simulated PC ribbon only changes the preview texts, because every existing settings file says 'high' by default and that is not a user choice.
- **D11** A fresh setup without models passes audio through with no added delay and says so.
- **D12** In --test-env the node is unlocked and offered under + Add Filter, not added to the default chain.
- **D13** GUI first, node last (user, 2026-12-22). Shared pieces moved to the task that first needs them.
- **D6** Q2, accepted: separate process and environment. Costs about 1 ms and some code; keeps several GB of PyTorch, its package conflicts and its crashes out of the app.
- **D7** NVIDIA only: the fused kernels turn themselves off on AMD's PyTorch build.
- **D8** Q3, accepted: installed by a command (run.ps1 install-inworld), not by a web button, because it downloads and runs several GB of third-party packages.
- **D9** triton-windows is a community package; version and hash are pinned.
- **D1** Models (user, 2026-12-22): high NVIDIA = Inworld, high AMD and medium = DPDFNet-8, fallback DPDFNet-2.
- **D2** DirectML for DPDFNet on AMD and NVIDIA: CUDA missed 65% of deadlines on a busy card where DirectML missed none with DPDFNet-2.
- **D3** The room-noise profiler of the old Task 16-001 is dropped: neither model takes a noise sample.
- **D4** Q1, accepted: DPDFNet-2 on the CPU as the last rung before the dry signal.
- **D5** Models are downloaded only on an explicit click and hash-checked, never bundled (same rule as Silero).

## 11. Risks

| Risk | Answer |
|---|---|
| Not measured on an RTX 5060, 5060 Ti, RX 9060 or 9070 XT, nor with a game running | Start-up check, ladder, and TC27. The tier table is an assumption until tested. |
| `onnxruntime-directml` replaces `onnxruntime` (same module name) and may lag behind on Python versions | S0 proves it first. Setup must uninstall the old package, or both break. Non-Windows keeps `onnxruntime`. |
| A GPU driver hang, as seen with UL-UNAS on DirectML | Only the chosen models are offered. The DirectML engine runs inside the app, so a hang there is a fault and a step down to the CPU, but it is not isolated like Inworld. |
| Python's global lock delays the audio thread while the worker runs | Measured in S10 (longest `m_process` time under load). If it fails, DPDFNet moves into the same child-process design. |
| The dry and clean voice misalign by a few samples | T-16003-04 fails the build. |
| DirectML is in maintenance mode | Works today; Windows ML is the successor. Only `OnnxSessionHost` would change. |
| Inworld has no ONNX version | Another runtime needs a port or a conversion. |

## 12. Documentation and docs deck

| File | Change |
|---|---|
| `DSP_SPECIFICATION.md` section 4 | Rewritten: engines, ladder, delay formula, mixing, parameters |
| `GUI_SPECIFICATION.md` sections 6 and 8 | New panel, messages, hardware ribbon meaning |
| `ARCHITECTURE.md` | `dsp_inference` library, child process, V5 schema, default chain unchanged (as planned then; today `denoise` is in the default chain) |
| `CONTRIBUTING.md`, `README.md` | Model download, `install-inworld`, running the GPU tests |
| `MANUAL_TESTING_PLAN.md`, `CHANGELOG.md`, `KNOWN_DEFECTS.md` (KD-012, KD-016) | TC27, release note, package notes |
| `AGENTS.md` | Library list gains `dsp_inference` (needs the user's approval, included in this plan) |
| `docs/dsp_research/ai_denoise.md` | Final measured delays and the game test |
| Docs deck | Plan tab: done with this plan. After implementation: status `done`, tests `written`, UML, module and flowchart bundles regenerated, M16 progress in `milestones.json` and `phases.json` |

Commits stay separate: code, Markdown docs, generated deck. Branch `feature/M-16-AI_Denoise_filter`, pull request to `dev`.

## 13. As built: 16-001 and 16-002 (2026-12-22)

**Differences from the plan**
- Added classes: `InferenceConstants`, `DenoiseHardwareAdvisor` (the adapter-to-engines table; 16-003's ladder uses it), `DenoiseApiWiring`, and the enums `DenoiseGpuTier` (since removed), `DenoisePresetId`.
- The model catalog has no `inworld` entry: Inworld is installed by command, not downloaded as a file.
- `ModelAssetSpec` also carries the title, file name and licence URL. `PinnedModelFetcher` reused `SileroModelFetcher` when built; that class was removed later, and `PinnedModelFetcher` (in `src/dsp_inference`) fetches every model.
- The installer takes the Inworld package as a zip of the pinned commit, so it does not need git.
- Inworld's delay inside its process measures 2,944 samples; with hop framing that is the planned 3,424.
- T-16001-07 is the existing GUI contract test. The live Inworld test (T-16002-04) runs only with `RA_LIVE_GPU=1`.

**Findings to carry into 16-003**
- With a game and another CUDA job on the RTX 4070 Ti, Inworld measured 5.1 ms median and 9.9 ms worst 1% per hop (3.2 / 4.4 ms idle). The start check refused it, as designed.
- Inworld spikes every 200 hops, when it starts its second window lane (crossfade). Try a shorter crossfade before the ladder is tuned.

**Not yet verified**
- The full test suite has not been run since the last lint, type and documentation changes (testing paused while the GPU is training).
- The real Inworld model has not been run through the parent and child processes together (the channel and engine are tested with a stand-in child; the model was tested in the runtime on its own).
- T-16002-04 has not passed on an idle card.

## 14. Revision 1.3: one fixed model, GPU priority, game warning (approved 2026-12-22)

Changes Task 16-003. Where this differs from sections 1, 5, 7, 8 and 9, this section applies.

### 14.1 One model, kept loaded
- `Automatic` resolves to one engine at startup: the first of the tier's list in 1.2 that is installed. A PC without a graphics card runs DPDFNet-2 on the processor as its fixed model.
- No switching at runtime and no processor fallback. `DenoiseLadderPolicy`, `LadderAction`, `DenoiseRung` and the `cpuLastResort` setting are removed.
- Changing the model saves the settings and restarts the app; the model loads before audio starts.
- A late frame plays the fail policy (raw mic or mute) for that moment. A crashed engine restarts with the same model, at most 3 times a minute.
- Inworld processes 20 ms blocks from the start (10 ms more delay: about 92 ms at a 512-sample buffer). Its start check reports a slow card and no longer refuses.

### 14.2 Prioritize denoise on GPU scheduler
- Setting `gpuPriority`: `auto` (default), `on`, `off`. `auto` = on for Inworld and FastEnhancer-M, off for the other models. The tick box shows the effective value; touching it stores `on` or `off`.
- Applies at once, without a restart: `D3DKMTSetProcessSchedulingPriorityClass`, High when on, Normal when off, on the process that runs the model (the app or the Inworld child), and only when the model runs on the card of the game; DPDFNet runs on the processor and needs none. Never Realtime, which could freeze the desktop.
- Measured 2026-12-22: a normal (non-administrator) process may set High. Its effect against a running game is **not measured**; if S12 shows none, the option is removed.

Panel texts:

| Where | Text |
|---|---|
| Tick box | Prioritize denoise on GPU scheduler |
| Why, ticked by default | On by default because this model needs the graphics card many times a second. If it has to wait behind your game, your voice arrives late. |
| Why, unticked by default | Off by default because this model is light enough to rarely need it. |
| Ticked | Noise removal goes first. Your voice has the best chance of staying clean while you play, but your game and other programs using the graphics card may lose some frame rate or stutter. |
| Unticked | Your game goes first. When it keeps the card fully busy, parts of your voice may come through unfiltered, or be muted (see "When the PC can't keep up"). |
| Refused by Windows | Windows did not allow this, so your game goes first. |

### 14.3 Game warning
- Detected every 2 s: a full-screen program, a window covering its monitor, or a running Steam game. One warning per game session, only for Inworld and FastEnhancer-M.
- Text: "You are running a GPU demanding AI denoise model, your game performance might take a hit."
- Actions: **Dismiss** (Ctrl+Shift+F9), **Switch to a smaller model** (Ctrl+Shift+F10), **Don't show me this warning again** (Ctrl+Shift+F11). Switching saves FastEnhancer-S, or the processor without that model, and restarts the app, so the mic pauses for a few seconds.
- A separate always-on-top window (as built: section 15). Nothing is injected into games (anti-cheat risk). It may not appear over exclusive full screen.
- New setting `gameWarning` (global, on by default), so "don't warn me again" can be undone in Application Settings.

### 14.4 Settings and steps
- Schema V5 is not released yet, so it is changed in place: `cpuLastResort` out, `gpuPriority` and `gameWarning` in.
- Steps S8 to S12 and tests T-16003-06 to -10 and -17 to -19 are in the deck's Plan tab.

### 14.5 Behaviour the tests rely on
- **Delay**: engine delay + 480 (hop framing) + max(block, 480) + stability, in samples at 48 kHz. 0 when no model is loaded.
- **Mix**: `out = g * delayed microphone + (1 - g) * clean voice`, `g = 10^(-limit/20)`, and exactly 0 at 60 dB.
- `DenoiseNode.m_load_engine()` chooses and loads the engine. Before it, or without a model, audio passes through unchanged. `m_start_async_worker()` calls it.
- Health is `dry` while the last hop failed, `running` otherwise, and `fault` once three restarts within a minute are used up. It tries again when the oldest restart is a minute old.
- A restart is needed when the saved model or card resolves to something other than what runs, not when the text of the setting changes.
- Added class `GameWarningService`: connects detector, policy, window and actions, and closes the warning when the game ends.

### 14.6 State on 2026-12-22
- Tasks 16-001 and 16-002 are updated to this revision: `gpuPriority` and `game_warning` settings, one engine per session, 20 ms Inworld blocks, slow start only reported.
- The tests of 16-003 are written before the code. Those for missing classes skip until the class exists. T-16003-14 (golden vectors) and T-16003-16 (listening) come with S10 and S12.
- **No test has been run since these changes** (paused by the user).

## 15. As built: 16-003 (2026-12-22)

**Differences from section 14**
- **Loading:** the model loads in the background when the first audio block reaches the node, not inside `m_start_async_worker()`. A node that is not in the chain, or is switched off, therefore costs no graphics memory. Until the model is ready the microphone passes through (or is silent with "Mute"). A model downloaded while the app runs is loaded without a restart.
- **Hotkeys:** Ctrl+Shift+F9/F10/F11. Ctrl+Alt is AltGr on many keyboards and types letters there.
- **Restart:** only a *saved* choice restarts the app, not one previewed in the open popup, and not with `--no-persist`. The new process gets the same command line and the same log files. If it cannot be started after three attempts, the old one has already stopped its audio and ends with an error in the log.
- **Web page:** `GET /api/state` names the running process; a page that sees another one reloads its settings, so it cannot save the old model back.
- **Preview (audition):** opening the AI Denoise popup solos the node on a preview copy with its own model. The copy runs on the **processor**, so the graphics card stays free for the live voice. A preview of Inworld uses DPDFNet-8, or passes the microphone when no DPDFNet model is downloaded. It never starts a second Inworld process.
- **DPDFNet-8 headroom** (gone since DPDFNet moved to the processor on 2026-12-22, together with the method below): 10 ms more delay by default (`DenoiseEngine.m_get_headroom_samples`). DirectML needs about 6.5 ms per hop for this model, and about 10% of hops were late without it.
- **GPU priority of Inworld:** the child publishes its own process id, because `python.exe` in a virtual environment only starts the real process.
- **Warning window:** a native Windows window in the app's colours: Dismiss with a 30 s countdown next to a purple switch button, and a long red "Don't show me this warning again" below. It dismisses itself when the countdown ends. It never takes the keyboard focus, so a full-screen game is not minimized. Tk was dropped: it takes the focus when its first window opens, and it ended the whole app when another thread freed its objects.
- **`--test-env`:** AI Denoise is unlocked but stays out of the default chain (D12), through `EnvironmentConstants.OPT_IN_NODES`.

**Added classes:** `DenoiseEngineLoader` (loading, failure, GPU priority), `IFixedModelNode` (what the app may ask the node), `DenoiseSupervisor` (one look every 2 s: warning and restart), `GameActivityProbe` (the Windows checks), `GlobalHotkeyListener`, `IGameWarningWindow`, `GameWarningPainter`, `GameWarningConstants`.

**Added test:** T-16003-22 (`tests/test_app/test_denoise_supervisor.py`): only a saved model change restarts the app, once per choice.

**What counts as a game:** a Direct3D full-screen program, a borderless window as large as its screen, or a game Steam reports. Browsers, video players, PowerPoint, Remote Desktop and Wallpaper Engine are left out. A found game is followed by its process, so Alt+Tab does not end the session.

**Measured (processor, one 3 s clip, during development):** DPDFNet delays the voice by 2,400 samples (50 ms). DPDFNet-2 took 1.3 ms and DPDFNet-8 4.2 ms per 10 ms hop.

**Test results (RTX 4070 Ti, 2026-12-22)**

| Check | Result |
|---|---|
| Full automated suite | passes |
| Noise removal on the three clean/noisy pairs (T-16003-13) | +8.4, +8.8 and +2.8 dB |
| Inworld through both processes, 30 s (T-16002-04) | p50 3.6 ms, p99 6.6 ms, 0.17% late, 0 failed |
| Live app, late hops | DPDFNet-8 about 0.1%; Inworld 1% or less, 0 to 3% with the popup open |
| Added delay at a 512-sample buffer | DPDFNet-2 71 ms, DPDFNet-8 81 ms, Inworld 92 ms |
| Graphics card load | **DPDFNet-8 53%**, DPDFNet-2 16%, Inworld 17% (and about 1.2 GB of memory) |
| DPDFNet on the processor, per 10 ms hop | DPDFNet-8 3.5 ms (0.33 of a core), DPDFNet-2 1.3 ms (0.14 of a core) |
| Saved model change | new process after 2.4 to 4.8 s, model ready 0.4 to 3 s later |
| Killed Inworld process | microphone passes meanwhile, back after 3.1 s |
| Warning window | all three hotkeys work, focus stays where it was, closes when the game ends |

**Decided (2026-12-22):** DPDFNet runs on the processor only. DPDFNet-8 was faster there than on the graphics card, and there it costs a game no frames.

**Not yet verified**
- The listening test (Test Case 27, part B).
- A real game: the warning over it, and whether the GPU priority helps (part C, S12).
- An AMD or a mid-range NVIDIA card.

## 16. Moved after the review (2026-12-22)

These classes are general and moved out of `src/dsp_nodes/denoise`; older sections keep the original places.

| Class | Now in |
|---|---|
| `LateHopMonitor`, `DryWetMixer` | `src/dsp_math` |
| `DenoiseSleepController` (now `SilenceSleepController`), `DenoiseSleepState` (now `SleepState`) | `src/dsp_math` |
| `AudioThreadPriority` | `src/win32` |
| Thread start and stop of `DenoiseInferenceWorker` | `WorkerThread` in `src/common` |
