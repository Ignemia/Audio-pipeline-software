# M21 Plan v1.3: Stream the Main Output Into an Existing Virtual Input (Task 21-002A)

> **Status: implemented 2026-12-08; verified and corrected 2026-12-09 (v1.3, §12: seven defects fixed, automated gates green, live loopback clean; manual Test Case 20 pending). As-built notes and deviations: §11 and §12.** Plan v1.2, approved 2026-12-08 ("everything else seems fine") with the monitor-to-device addition (§10). v1.1 applies the answers: D1 confirm-on-click for recording devices, D4 stereo/directional moved to Task 21-005, D6 monitor + cable + recording run together. Splits Task 21-002: **21-002A** (this plan) uses a virtual cable the user already has; **21-002B** (bundled VB-Cable silent installer) is deferred.
> **Interactive view**: docs deck `docs/plans/index.html#/milestone?m=m21&tab=plan` (data: `docs/deck_data/plans/m21.json`).
> **User decisions already taken (2026-12-08)**: no installer; auto-detect VB-Audio cables; **＋ Add a new virtual input…** lets the user flag any other device; the list shows everything with a large notice that a "virtual input" is really a playback device that forwards our stream; virtual inputs are excluded from the AEC loopback reference list (Q1); the default destination is **None** (Q2).
> **References** (audio I/O, not a new DSP stage; drift correction reuses the researched loopback ASRC):
> - `docs/dsp_research/loopback_clock_sync.md` (clock drift / ASRC already used by `LoopbackReferenceService`)
> - python-sounddevice `OutputStream`: https://python-sounddevice.readthedocs.io/en/latest/api/streams.html#sounddevice.OutputStream
> - PortAudio callback rules (no blocking, no allocation): https://www.portaudio.com/docs/v19-doxydocs/writing_a_callback.html
> - VB-Audio Virtual Cable (endpoint names `CABLE Input` / `CABLE Output`): https://vb-audio.com/Cable/
> - VB-Audio Voicemeeter (endpoint names `VoiceMeeter Input`, `VoiceMeeter Aux Input`, `VoiceMeeter VAIO3 Input`): https://vb-audio.com/Voicemeeter/

---

## 0. Problem

The server never sends the processed audio to a device. `VirtualOutputNode`'s `dest` parameter (`'VB-Cable In'`) is only a label, so apps such as Discord or OBS cannot receive the cleaned voice. The browser monitor (Task 6-004) can be pointed at `CABLE Input`, but it is mono through the browser, stops when the tab closes, mutes during Rec A/B and adds about 60–110 ms.

**Terminology used in the UI.** A *virtual input* is the input side of a virtual cable. Windows lists it as a **playback** device (`CABLE Input`). Simply Voice plays into it; the driver forwards the audio to the matching **recording** device (`CABLE Output`), which the other app selects as its microphone.

## 1. Behaviour After the Fix

> Sections 1 to 10 are the plan before the build: names such as `wsVirtualOutputs.ts`, `m_push_master_block` and `m_get_monitor_output` were not built. §11 and §12 give the built ones.

1. The **Virtual Cable** node popup (`output`) gets a **Destination** dropdown:
   ```
   None (no hardware output)                   ← default
   ── Virtual inputs ──
   CABLE Input (VB-Audio Virtual Cable)        [auto-detected]
   VoiceMeeter Input (VB-Audio VoiceMeeter)    [auto-detected]
   My Loopback Device                          [added by you]  ✕
   ＋ Add a new virtual input…
   ```
2. **＋ Add a new virtual input…** opens a dialog with a large yellow notice (text in §6) and lists **every** WASAPI device not already recognised: playback devices and recording devices. Clicking a **recording** device opens a confirmation explaining why it will not work ("This is a recording device. Windows does not let applications play audio into it, so nothing will be sent and the destination will show an error.") with **Cancel** / **I know what I'm doing**; confirming flags it like any other device and the stream reports `error` with that reason. Picking a playback device flags it as a user virtual input, saves it and selects it. ✕ removes the flag (and resets Destination to None if it was selected).
3. Choosing a destination opens a server-side output stream into that device. The **master** output (post-`output` node, not the solo audition) plays continuously, including during Rec A/B and with the browser closed, until Destination is set back to None or the engine stops.
3a. **Browser monitor, cable output and Rec A/B run at the same time (D6).** Today starting Rec A/B mutes the browser monitor (server branch `if recorder … elif monitor` in `Audio_Process_Engine_Block`, and `toggleRecord()` stops the player). Both mutes are removed: the recorder, the browser monitor and the cable sink each receive every block. With open speakers this can put monitor audio into the recording (`KD-002`); the Rec button tooltip and `KD-002` workaround text say to use headphones while recording.
4. Missing device (unplugged, renamed): no output, a warning on the node popup and card, and the stream re-opens automatically when `POST /api/devices/refresh` finds it again.
5. Virtual inputs (auto and user) never appear in the AEC **Speaker Loopback Reference** list.

## 2. Classes, Modules & Signatures

| Item | Kind | Change | File |
|---|---|---|---|
| `VirtualCableConstants` | constants | new | `src/audio/virtual_cable_constants/virtual_cable_constants.py` |
| `VirtualOutputSource` | enum | new | `src/audio/enums.py` (`AUTO`, `USER`) |
| `VirtualCableDetector` | class | new | `src/audio/virtual_cable_detector/virtual_cable_detector.py` |
| `MasterOutputConstants` | constants | new | `src/audio/master_output_constants/master_output_constants.py` |
| `HardwareOutputStreamService` | class | new | `src/audio/hardware_output_stream_service/hardware_output_stream_service.py` |
| `IAudioStreamFactory` | interface | edit | `+ m_open_output_stream(...)` |
| `SoundDeviceStreamFactory` | class | edit | implements `m_open_output_stream` (`sounddevice.OutputStream`, float32) |
| `MockAudioBackendProvider` / mock factory | test support | edit | `tests/support/...` output stream double |
| `Audio_Process_Engine_Block` | function | edit | `src/audio/audio_engine_service/utils.py`: `+ master_sink` push |
| `AudioEngineService` | class | edit | owns/injects the sink, stop/reconfigure lifecycle (file is 495/500 lines: the sink wiring moves `Audio_Reset_Engine_Buffers`-style helpers into `utils.py` to stay under the limit) |
| `DeviceController` | class | edit | `is_virtual` / `virtual_source` on outputs, `virtual_outputs` list, AEC list filter |
| `GlobalSettingsModel` | class | edit | `+ user_virtual_outputs: tuple[str, ...]` (additive, default `()`, no schema bump) |
| `SettingsJsonKeys` / `SettingsValueDomainConstants` | constants | edit | `user_virtual_outputs` key + import domain (list of text) |
| `IoNodeConstants.DEFAULT_OUTPUT_DEST` | constant | edit | `'VB-Cable In'` → `''` (None); legacy `'VB-Cable In'` read as `''` |
| `GraphController` / `SettingsRuntimeHydrator` | class | edit | apply `output.dest` to the sink after a successful node update / hydrate |
| `RaOutputDestinationPicker.vue` | SFC | new | `frontend/webapp/src/components/panels/RaOutputDestinationPicker.vue` |
| `RaAddVirtualInputDialog.vue` | SFC | new | `frontend/webapp/src/components/panels/RaAddVirtualInputDialog.vue` |
| `wsVirtualOutputs.ts` | module | new | `frontend/webapp/src/workstation/wsVirtualOutputs.ts` |
| `PanelIo.vue`, `wsBridge.ts`, `types/pipeline.ts`, `pipelineDefaults.ts` | edit | webapp wiring, `dest: ''` default |
| `wsTransport.ts` (`toggleRecord`, `monitorButton`), `WorkstationHeader.vue` | edit | D6: no monitor pause during recording, `MUTED (REC)` state removed, headphones hint |

```python
# src/audio/virtual_cable_constants/virtual_cable_constants.py
class VirtualCableConstants:
    NAME_PATTERN: str = r"^(CABLE(-[A-D])?|VoiceMeeter( Aux| VAIO3)?) Input\b"   # re.IGNORECASE
    VENDOR_HINT: str = "VB-Audio"
    LEGACY_DEFAULT_DEST: str = "VB-Cable In"                                    # pre-21-002A label, read as None

# src/audio/virtual_cable_detector/virtual_cable_detector.py
class VirtualCableDetector:
    def m_is_auto_virtual(self, device_name: str) -> bool: ...                  # NAME_PATTERN or VENDOR_HINT in name
    def m_classify(self, outputs: list[AudioDeviceInfo],
                   user_flagged: tuple[str, ...]) -> dict[str, VirtualOutputSource]: ...  # name -> AUTO | USER
    def m_is_virtual(self, device_name: str, user_flagged: tuple[str, ...]) -> bool: ...

# src/audio/master_output_constants/master_output_constants.py
class MasterOutputConstants:
    OUTPUT_CHANNELS: int = 2               # mono master duplicated to L/R
    RING_CAPACITY_MS: float = 200.0
    TARGET_FILL_MS: float = 15.0           # added latency budget (see §5)
    DEVICE_BLOCK_FRAMES: int = 0           # 0 = PortAudio/WASAPI default period

# src/audio/hardware_output_stream_service/hardware_output_stream_service.py
class HardwareOutputStreamService:
    def __init__(self, factory: IAudioStreamFactory, discovery: DeviceDiscoveryService) -> None: ...
    def m_set_target(self, device_name: str, engine_rate: int) -> ServiceResult[bool]: ...  # '' closes; resolve name -> index; open + start
    def m_push_master_block(self, block: np.ndarray) -> bool: ...   # DSP worker: non-blocking ring write, drop-oldest on overflow
    def m_update_sample_rate(self, engine_rate: int) -> bool: ...
    def m_stop(self) -> bool: ...
    def m_get_status_dict(self) -> dict[str, object]: ...           # device, state(none|streaming|missing|error), drift_ppm, fill_ms, underruns, overruns
    def __m_on_output_callback(self, outdata: np.ndarray, frames: int, time_info: object, status: object) -> None: ...
        # pre-allocated only: ClockDriftController.m_update -> VariableRateResampler.m_synthesize_into(scratch)
        # -> outdata[:, ch] = scratch for each channel; underrun -> zero-fill + counter; never blocks
```

```ts
// webapp
interface VirtualOutputEntry { name: string; source: 'auto' | 'user'; present: boolean; }
// wsVirtualOutputs.ts
export const virtualOutputs = reactive({ entries: [] as VirtualOutputEntry[], playback: [] as AudioDeviceItem[],
                                         recording: [] as AudioDeviceItem[], status: {} as Record<string, unknown> });
export async function refreshVirtualOutputs(): Promise<boolean>;            // GET /api/devices
export async function flagVirtualOutput(name: string): Promise<boolean>;    // PUT /api/global { user_virtual_outputs: [...] }
export async function unflagVirtualOutput(name: string): Promise<boolean>;
export function addableDevices(): { playback: AudioDeviceItem[]; recording: AudioDeviceItem[] };  // minus recognised
```

## 3. Sequences

**Pick destination**: `RaOutputDestinationPicker` → `PUT /api/nodes/output { dest }` (existing node update) → `GraphController.update_node` applies on the DSP worker → on success `HardwareOutputStreamService.m_set_target(dest, rate)` (HTTP thread; opening a device must not run on the DSP worker) → status in `GET /api/state` (`master_output`).

**Per block (DSP worker)**: `Audio_Process_Engine_Block` → `pipeline.m_process_block()` → recorder push (if recording) **and** browser monitor push (if enabled) **and** `master_sink.m_push_master_block(block_out.m_get_master_buffer())` — three independent consumers (D6).

**Device callback (PortAudio thread)**: ring fill → `ClockDriftController.m_update()` → ratio → `VariableRateResampler.m_synthesize_into()` → duplicate to channels.

**Add a virtual input**: dialog → `flagVirtualOutput(name)` → `PUT /api/global { user_virtual_outputs }` → `GlobalSettingsModel` patch + persist → `GET /api/devices` now marks it `virtual_source: 'user'` → picker selects it (same path as above).

**Startup / hydrate**: `SettingsRuntimeHydrator` applies `output.dest` → `m_set_target`; `'VB-Cable In'` (legacy) → `''`.

## 4. API & Persistence

- `GET /api/devices`: each `outputs[]` item gains `is_virtual: bool` and `virtual_source: 'auto' | 'user' | null`; new top-level `virtual_outputs: [{ name, source, present }]` (includes flagged devices that are currently absent); `playback_outputs` (AEC reference list) excludes every virtual input (Q1).
- `PUT /api/global`: accepts `user_virtual_outputs: string[]` (trimmed, de-duplicated, max 16 entries); stored in `settings.json` `global.user_virtual_outputs`.
- `GET /api/state`: adds `master_output` = `HardwareOutputStreamService.m_get_status_dict()`.
- `output.dest` stays a text node parameter holding the device **name** (same persistence as today). Default `''` = None.

## 5. Real-Time & Latency

- No allocation or locking in the DSP push or the device callback: ring, scratch and resampler state are allocated in `m_set_target` / `m_update_sample_rate`.
- The device runs on its own clock; the existing loopback ASRC pair (`ClockDriftController` + `VariableRateResampler`) keeps the ring near `TARGET_FILL_MS`.
- Added latency ≈ ring target 15 ms + WASAPI shared period (~10 ms) ≈ 25 ms, inside the 80–160 ms end-to-end target (memory entries 20261208-011/012).
- Opening/closing a device happens on the HTTP thread with the engine running; the DSP worker only sees an atomic swap of the active sink.

## 6. UI Text

**Notice in the Add dialog (large, yellow, `ra-callout-warning`)**:
> ⚠ **Virtual inputs are really playback (output) devices.** Simply Voice plays its processed voice into the device you pick here. A virtual cable then forwards that audio to its own recording side (for example `CABLE Input` → `CABLE Output`), and that recording side is what you select as the microphone in Discord, OBS or your game. Picking real speakers or headphones here will simply play your voice through them.

**Missing device line (node popup)**: `⚠ "<name>" is not connected. No audio is being sent. It reconnects automatically when the device returns.`

## 7. Steps

| Step | Work | Gate |
|---|---|---|
| S1 | `VirtualCableConstants`, `VirtualOutputSource`, `VirtualCableDetector` + unit tests | `pytest tests/test_audio -q` |
| S2 | `IAudioStreamFactory.m_open_output_stream`, `SoundDeviceStreamFactory`, mock output stream | `pytest tests/test_audio -q` |
| S3 | `MasterOutputConstants`, `HardwareOutputStreamService` + unit tests (lifecycle, drift, underrun, no-alloc) | `pytest tests/test_audio -q` |
| S4 | Engine wiring (`utils.py` push, `AudioEngineService` lifecycle, ≤ 500 lines) | `pytest tests/test_audio tests/architecture -q` |
| S5 | `GlobalSettingsModel` + keys/domains; `IoNodeConstants` default + legacy read; `GraphController` / hydrator apply; `DeviceController` payload + AEC filter + API tests | `pytest tests/test_api tests/test_config -q` |
| S6 | Webapp: `wsVirtualOutputs.ts`, `RaOutputDestinationPicker.vue`, `RaAddVirtualInputDialog.vue`, `PanelIo.vue`, defaults, styles | `check:standards`, `typecheck`, `build` |
| S7 | Docs: POC Task 21-002 split, ARCHITECTURE, GUI spec, MANUAL_TESTING_PLAN Test Case 20, deck data; restart `main.py` | full gate |

## 8. Tests

| ID | File | Verifies |
|---|---|---|
| T-VCD-01 | `tests/test_audio/test_virtual_cable_detector.py` | `CABLE Input (VB-Audio Virtual Cable)`, `CABLE-A Input`, `VoiceMeeter Input`, `VoiceMeeter Aux Input`, `VoiceMeeter VAIO3 Input` → AUTO; `Speakers (Realtek)`, `CABLE Output` (recording side) → not virtual |
| T-VCD-02 | same | user-flagged names → USER; auto wins over user for the same name |
| T-HOS-01 | `tests/test_audio/test_hardware_output_stream_service.py` | `m_set_target('')` = no stream; valid name opens + starts stereo stream at engine rate; unknown name → `missing` |
| T-HOS-02 | same | mono block arrives identical on both channels (after resampler warm-up) |
| T-HOS-03 | same | consumer faster/slower by ±200 ppm keeps fill within ±5 ms of target over 60 s simulated |
| T-HOS-04 | same | underrun zero-fills and counts; overflow drops oldest and counts; callback never raises |
| T-HOS-05 | same | `tracemalloc` shows no allocation in push + callback after warm-up |
| T-ENG-01 | `tests/test_audio/test_engine_master_output.py` | master buffer (not audition) is pushed every block, including while recording |
| T-ENG-02 | same | while recording with Monitor on, the browser stream and the recorder both receive every block (D6) |
| T-API-01 | `tests/test_api/test_output_routing_api.py` | `/api/devices` flags; `virtual_outputs` lists absent user entries; `playback_outputs` excludes virtual |
| T-API-02 | same | `PUT /api/global user_virtual_outputs` persists, de-dupes, caps at 16; `PUT output.dest` opens the sink; `''` closes it |
| T-API-03 | same | legacy `dest = 'VB-Cable In'` hydrates as None |
| T-SMK-01 | `tests/smoke/test_smoke_master_output.py` | engine start → set dest → 1 s of blocks → stop with the mock backend |
| MT-21002A | `MANUAL_TESTING_PLAN.md` Test Case 20 | Discord/OBS hear the cleaned voice from `CABLE Output` / Voicemeeter; Add dialog notice; unplug/replug; AEC list excludes cables |

Golden vectors are unaffected (no DSP change).

## 9. Decisions (answered 2026-12-08)

- **D1** Recording devices are shown in the Add dialog. Clicking one explains why it cannot work and asks the user to confirm they know what they are doing; if confirmed it is flagged and the stream reports `error`.
- **D2** The POC lists WASAPI devices only (de-duplicated by name).
- **D3** Approved: the destination plays the **master** output, never the solo audition, and keeps playing during Rec A/B.
- **D4** POC: mono master duplicated to stereo, engine rate when supported, else device default through the resampler. True stereo output and directional (spatial) input/output are **Task 21-005** in Phase 5.
- **D5** Agreed: `user_virtual_outputs` is additive (no schema bump); legacy `dest = 'VB-Cable In'` reads as None.
- **D6** Browser monitor, cable output and Rec A/B run **at the same time**; the record-time monitor mute is removed (§1.3a). One cable destination at a time.
- **D7** Agreed: Task 21-002 split into 21-002A (this) and 21-002B (installer, deferred) in `POC_DEVELOPMENT_PLAN.md` (done).

---

## 10. Monitor Directly to a Hardware Device (v1.2, user note 2026-12-08)

> "Also make sure that the monitor can be also directed into a different device than just browser."

Task 6-004 lets the **browser** monitor pick its output device. v1.2 adds a second monitor path that does not go through the browser at all: the **server** plays the monitor mix (the solo-audition / monitor buffer, unlike the cable which always gets the master) straight into a hardware device. `MonitorOutputTarget.HARDWARE_DEVICE` already exists in `src/audio/enums.py` but nothing implements it.

**Settings → Monitor Output Target** becomes two groups:

```
── Through this browser page ──                (Task 6-004, browser setSinkId)
Browser Page Output (Active OS Output Device)
Headphones (Sony INZONE H9)
…
── Directly from the server (lower latency, works with the tab closed) ──
Headphones (Sony INZONE H9)  [server]
Focusrite Scarlett 2i2       [server]
…
```

- Persistence: new additive global `monitor_target` (`'browser'` default | `'hardware'`) next to the existing `monitor_device_name`. No schema bump.
- Server path: a **second** `HardwareOutputStreamService` instance (`AudioEngineService.m_get_monitor_output()`), fed with `block_out.m_get_monitor_buffer()` when monitoring is enabled and `monitor_target == HARDWARE_DEVICE`. Same allocation-free callback and drift correction as the cable sink.
- **🎧 Monitor** button: with a server target it calls `POST /api/monitor` as today; the server opens/closes the device sink and the browser player is not started. The start toast names the server device.
- The browser monitor and the server monitor are exclusive (one monitor target at a time); the cable sink and Rec A/B run alongside either (D6).
- Devices listed in the server group are the WASAPI playback devices from `GET /api/devices` (`outputs`), virtual inputs included (they are playback devices).
- Added tests: T-HOS-06 (monitor sink receives the monitor/audition buffer, cable sink the master, in the same block), T-API-04 (`PUT /api/global { monitor_target: 'hardware', monitor_device_name }` + `POST /api/monitor` opens the server sink; `'browser'` closes it), MT-21002A step for server monitoring with the browser tab closed.
- Files added to the plan: `src/audio/audio_engine_config/audio_engine_config.py` (target already modelled), `src/api/engine_control_controller/engine_control_controller.py` (honour the target instead of hard-coding `BROWSER_PAGE`), `GlobalSettingsModel` (`monitor_target`), `GlobalSettingsModal.vue` (two groups), `wsMonitorOutput.ts` / `wsTransport.ts` (skip the browser player for a server target).

## 11. As Built (2026-12-08) & Deviations

The plan was built as approved, with these adjustments. They change no decision above.

| # | Plan said | As built | Why |
| :--- | :--- | :--- | :--- |
| A1 | Auto-detect VB-Audio cables and Voicemeeter inputs | Patterns also match `Virtual Cable`, `Virtual Audio Cable`, `Virtual Mic(rophone)`, `Sonar - Microphone` and `Steam Streaming Microphone` (`VirtualCableConstants.NAME_PATTERNS`) | These endpoints feed a virtual microphone. A broader first draft (`Virtual Audio Device`, `Steam Streaming`) also caught SteelSeries Sonar Chat/Gaming/Media and Steam Streaming Speakers. Those are listening sinks, and hiding them from the AEC reference list would break AEC for Sonar users. |
| A2 | Drift correction reuses the loopback ASRC (`ClockDriftController` + DLL) | New `FillLevelDriftController` (`src/dsp_math/`) uses the same PI law (`kp = √2·ωn/fs`, `ki = ωn²/fs`, 0.25 → 0.05 Hz bandwidth, ±0.5 % clamp) on the smoothed ring fill. `VariableRateResampler` renders on the DSP worker. | The output side has no packet timestamps for a DLL. The ring fill is the error signal, so the producer resamples and the device callback only copies. |
| A3 | `AudioEngineService.m_get_monitor_output()` and a cable sink on the engine | `HardwareOutputBus` (`m_output_bus`) owns the master and monitor sinks. `Audio_Process_Engine_Block` pushes the master every block, and the monitor only when the target is `HARDWARE_DEVICE`. | Keeps `audio_engine_service.py` under the 500-line limit (+3 lines) |
| A4 | Destination stored in the Output node `dest`; `monitor_target` global | Routing lives in global settings: `master_output_device` (`''` = None; legacy `VB-Cable In` reads as None), `monitor_output_target` (`browser` / `hardware`) and `user_virtual_outputs` (≤ 16), all modelled by `OutputRoutingSettings` (`src/config/`). It is served by `GET/PUT /api/output-routing` (`OutputRoutingController`) and applied at startup after hydration. | One store for the stream state, independent of graph hydration. No schema bump (additive keys, `TEXT_LIST` import domain). |
| A5 | Target fill | 20 ms (`MasterOutputConstants.TARGET_FILL_MS`, at least one block; 40 ms since `KD-070`); the callback stays silent until primed and re-primes after an underrun | Measured on WASAPI shared mode: fill held at 19.2 ms with 0 under- or overruns, streaming into `Speakers (Steam Streaming Microphone)` |
| A6 | `IAudioStreamFactory.m_open_output_stream` | Non-abstract default returning Err (existing mocks unchanged). The `SoundDeviceStreamFactory` stream is float32 with `latency='low'` (since `KD-071` a 50 ms device buffer on Windows, `MasterOutputConstants.WASAPI_LATENCY_S`), uses `WasapiSettings(auto_convert=True)` on WASAPI and falls back from stereo to mono. | |
| A7 | D6: monitor, cable and recording together | `RecordingController` no longer mutes the browser monitor (`monitor_muted_for_recording` was then always `false` and has since been removed), the engine's recorder/monitor `elif` became two `if`s, and `wsTransport` no longer pauses the player or shows `MUTED (REC)` | |

**Files**:
- `src/audio/{virtual_cable_constants, virtual_cable_detector, master_output_constants, hardware_output_stream_service, hardware_output_bus}/`
- `src/dsp_math/fill_level_drift_controller/`
- `src/config/output_routing_settings/`
- `src/api/{output_routing_constants, output_routing_controller}/`
- Webapp: `wsOutputRouting.ts`, `RaOutputDestinationPicker.vue`, `RaAddVirtualInputDialog.vue`, `virtual-input.styl` (built as `ws-7-output-routing.styl`), plus the Settings monitor groups

**Tests**: `test_virtual_cable_detector.py`, `test_fill_level_drift_controller.py`, `test_hardware_output_stream_service.py` (including T-HOS-05, no allocation in the callback), `test_hardware_output_bus.py`, `test_engine_master_output.py`, `test_output_routing_api.py`, `tests/smoke/test_smoke_master_output.py`.

## 12. Verification & Fixes (2026-12-09, v1.3)

> User request: "Verify that the output to virtual device pipeline has been implemented properly and will work when used. Verify the plan and the implementation update as needed."

The whole path was reviewed: picker → `PUT /api/output-routing` → `OutputRoutingController` → `HardwareOutputBus` → engine push → `HardwareOutputStreamService` → PortAudio/WASAPI. It was then simulated and run live into `Speakers (Steam Streaming Microphone)` while its capture side was recorded. Seven defects were found and fixed:

| # | Defect | Fix | Tests |
| :--- | :--- | :--- | :--- |
| V1 | A 16 kHz or 8 kHz mic is upsampled to the engine rate, so 384–1536 samples arrive per block. The push rendered into a scratch sized for the open block, so longer blocks were cut and the sink kept underrunning. | `m_push_block` picks the PI ratio once per block and renders in chunks of at most `PUSH_CHUNK_FRAMES` (256) into a fixed scratch | T-HOS-07 |
| V2 | Every webapp settings save (`PUT /api/settings` without routing keys) erased the stored routing. Reset and import changed the stored routing but left the open sinks as they were, and the hydrator took the monitor target from the engine instead of the document. | `Api_Keep_Omitted_Global` (then named `Api_Keep_Omitted_Routing`; removed since, `SettingsApplyService.c_FillOmitted` does it now) keeps omitted routing keys. `SettingsController(on_hydrated=OutputRoutingController.m_apply_saved)` re-applies routing after replace, reset and import. Applying is idempotent: `m_is_open_on` keeps a stream already open on the same device and rate. The webapp re-reads routing after reset and import. | T-API-07 |
| V3 | `POST /api/devices/refresh` re-initializes PortAudio, which frees every open stream while the sinks still use them | `DeviceController(refresh_guard=OutputRoutingController.m_run_refresh)` closes the sinks before the re-scan and re-applies the saved routing after it | T-API-06 |
| V4 | A flagged recording device (D1) showed `missing` instead of `error` with the reason | `m_set_error(name, MSG_RECORDING_DEVICE)` | T-API-05 |
| V5 | A stream the device stopped (unplugged, disabled, taken in exclusive mode) still showed `streaming` | The status reports `error` with `MSG_STREAM_STOPPED` once the stream is no longer active | T-HOS-08 |
| V6 | §1.4 and §6 promise an automatic reconnect, but nothing re-opens a sink: PortAudio lists devices once per process and the webapp never calls refresh | The picker shows **↻ Reconnect** for `missing` / `error` and explains that a device absent at startup appears after a server restart (since 2026-12-20 also with **↻ Refresh devices**, `KD-011`) | webapp gate |
| V7 | Start-up and stall transients. The callback primed as soon as the fill reached the target, so the loop started up to one device period off target, and the integrator also ran while unprimed and after a stall burst. Drift then sat at ±5000 ppm for 7–20 s; live, a 41 ms producer stall held +5000 ppm for about 9 s and settled after about 24 s. The guards of `loopback_clock_sync.md` §4 were missing. Also, the stream asked PortAudio for 128-frame callbacks, which WASAPI serves as bursts of about four callbacks per 10 ms period, so `frames` did not show the real period. | Research §4 guards: prime at `target + (device period + push) / 2` and trim any excess to exactly that level; hold the integrator while unprimed (`m_get_hold_ratio`); re-seed the smoothed fill after every underrun or hard skip (`m_reseed_fill`); trim back to the priming level when the ring exceeds `device period + max(4096, 8 × push)`, counted in `hard_skips` (the picker counts these as dropouts). The device stream asks for `HOST_PERIOD_FRAMES = 0`, so each callback is one WASAPI period. | T-HOS-09 – T-HOS-12, T-FLD-01 |

**Measured after the fixes**
- Simulation (48 kHz, 480-frame device period): a 45 ms or 200 ms DSP stall causes one underrun, and the fill is back at the 20 ms target within 1 s with no drift excursion (before: +5000 ppm for about 7 s). A 150 ms device stall causes one hard skip, after which latency is back at target. Bursty input (10–32 ms mic periods, 128–1536-sample pushes, ±200 ppm) runs with 0 underruns and 0 hard skips.
- Live (WASAPI shared, `Speakers (Steam Streaming Microphone)` → its capture side, four runs, 100 s in total): the start-up drift excursion is −850 ppm with 128-sample pushes and −3000 ppm with 384-sample pushes, and settles within 10 s at a 20 ± 1 ms fill (before: −5000 ppm, 16–26 ms fill). There were no hard skips, and the median SNR over 50 ms windows was 50–51 dB. Two underruns (gaps of 10 and 19 ms), consistent with stalls of the test's own Python producer thread, each recovered with one re-prime.

**Open items**
- Manual Test Case 20 (Discord / OBS) is still pending.
- ~~Fill-measurement aliasing~~ — resolved 2026-12-09 by `m21_output_fill_estimator_plan.md` (KD-010). Original note: the loop samples the fill at push time. When the mic and device periods are commensurate (both 10 ms on WASAPI), the device's read sawtooth aliases into the error signal. In simulation the fill then swings by up to half a device period and the drift estimate is off by up to the true skew, leaving a minimum post-read margin of 5–16 ms with no xruns. The research's timestamped sawtooth-free estimator (`loopback_clock_sync.md` §3.4) would remove this, but it changes the error signal, so it needs its own plan.
- ~~Stall tolerance~~: closed by `KD-070` and `KD-071`: the target fill is 40 ms (`MasterOutputConstants.TARGET_FILL_MS`) and Windows gets a 50 ms device buffer (`WASAPI_LATENCY_S`). Original note: with the 20 ms target, a DSP-worker stall longer than about 15 ms (GIL, scheduling) causes a 10–20 ms dropout, which recovers within one period. A larger target trades latency for tolerance (decision A5).
- `KD-007` (`POST /api/devices/refresh` also freed the engine's microphone stream) was resolved on 2026-12-20 together with `KD-011`: the picker has **↻ Refresh devices**.

**Follow-up (2026-12-09)**: items V2, V3, V5 and V6 were hardened further (write gate, atomic refresh, sticky stop, automatic reconnect) in `m21_output_routing_robustness_plan.md`; the start-up line in §6 is now true for devices that stay in PortAudio's list.

**Tests added**: `tests/test_audio/test_hardware_output_stream_guards.py` (T-HOS-09 – T-HOS-12), `tests/test_api/test_output_routing_sync.py` (T-API-05 – T-API-07), plus new cases in `test_hardware_output_stream_service.py` (T-HOS-07, T-HOS-08) and `test_fill_level_drift_controller.py` (T-FLD-01).
