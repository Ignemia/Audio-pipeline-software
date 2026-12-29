# M05 Plan v1.0: Hardware Audio Device Enumeration (As-Built)

> **Status**: As-built (documentation of existing code; no approval gate). Generated from the code at commit 6f78316 (branch docs/phase1-3-gap-closure) on 2026-12-09 and cross-checked with the legacy deck [`docs/plans/_legacy/phase2_plan.html`](./_legacy/phase2_plan.html) (left unedited) and git history (5d2df7b). Deck data: `docs/deck_data/plans/m05.json` (Plan tab `#/milestone?m=m05&tab=plan`).

## 0. Recap
DeviceDiscoveryService enumerates input/output devices through an IAudioBackendProvider (sounddevice/PortAudio), exposes them via GET /api/devices, and powers the browser device dropdowns; loopback and virtual-cable detection were added later (M09, M21).

Tasks covered: `5-001`.

## 1. File Inventory (one class per directory)
| Class | Layer | File |
|---|---|---|
| `DeviceDiscoveryService` | audio | `src/audio/device_discovery_service/device_discovery_service.py` |
| `AudioDeviceInfo` | audio | `src/audio/audio_device_info/audio_device_info.py` |
| `SoundDeviceBackendProvider` | audio | `src/audio/sound_device_backend_provider/sound_device_backend_provider.py` |
| `DeviceConstants` | audio | `src/audio/device_constants/device_constants.py` |
| `LoopbackDeviceInfo` | audio | `src/audio/loopback_device_info/loopback_device_info.py` |
| `DeviceController` | api | `src/api/device_controller/device_controller.py` |

## 2. Class Diagram
```mermaid
classDiagram
  class DeviceDiscoveryService
  class AudioDeviceInfo
  class SoundDeviceBackendProvider
  class DeviceConstants
  class LoopbackDeviceInfo
  class DeviceController
  class LoopbackReferenceService
  DeviceDiscoveryService ..> SoundDeviceBackendProvider
  DeviceDiscoveryService *-- AudioDeviceInfo
  DeviceController ..> DeviceDiscoveryService
  DeviceController ..> LoopbackReferenceService
  LoopbackReferenceService ..> LoopbackDeviceInfo
```

## 3. Public Surface (first methods per class)

### `DeviceDiscoveryService` (audio)
Microservice discovering, filtering, probing, and caching hardware audio endpoints.

- `m_scan_devices(force_refresh: bool=False) -> ServiceResult[list[AudioDeviceInfo]]` — Query backend, filter to preferred host API, probe sample rates, and cache.
- `m_get_cached_devices() -> list[AudioDeviceInfo]` — Return shallow copy of all cached hardware endpoints.
- `m_get_input_devices() -> list[AudioDeviceInfo]` — Return all input-capable endpoints.
- `m_get_output_devices() -> list[AudioDeviceInfo]` — Return all output-capable endpoints.
- `m_find_device_by_index(device_index: int) -> ServiceResult[AudioDeviceInfo]` — Look up a cached device by its backend index.
- `m_find_device_by_name(name: str, direction: AudioDeviceDirection=AudioDeviceDirection.INPUT) -> ServiceResult[AudioDeviceInfo]` — Find first matching device by exact or substring name for direction.
- `m_get_default_input() -> ServiceResult[AudioDeviceInfo]` — Return the default physical (non-virtual) input microphone if available, else the first physical one (a virtual one only when no physical input exists).
- `m_build_api_payload() -> dict[str, object]` — Serialize input/output hardware endpoints for GET /api/devices.

### `AudioDeviceInfo` (audio)
Immutable descriptor representing a single hardware audio endpoint.

- `m_get_index() -> int` — Return backend device index.
- `m_get_name() -> str` — Return human-readable endpoint name.
- `m_get_host_api() -> HostApiType` — Return normalized host API enum.
- `m_get_direction() -> AudioDeviceDirection` — Return INPUT, OUTPUT, or DUPLEX direction.
- `m_get_max_input_channels() -> int` — Return maximum supported input channel count.
- `m_get_max_output_channels() -> int` — Return maximum supported output channel count.
- `m_get_supported_rates() -> tuple[int, ...]` — Return probed supported sample rates in Hz.
- `m_is_default() -> bool` — Return True if this device is the OS default for its direction.

### `SoundDeviceBackendProvider` (audio)
Concrete PortAudio / WASAPI adapter backed by the sounddevice package.

- `m_query_host_apis() -> list[dict[str, object]]` — Return PortAudio host API records.
- `m_query_devices() -> list[dict[str, object]]` — Return PortAudio device records.
- `m_get_default_indices() -> tuple[int, int]` — Return PortAudio default (input, output) device indices.
- `m_check_settings(device_index: int, channels: int, sample_rate: int, is_input: bool) -> bool` — Probe whether PortAudio accepts specified device, channel count, and rate.
- `m_refresh_backend() -> bool` — Terminate and re-initialize PortAudio to pick up newly attached hardware.

### `DeviceConstants` (audio)
Encapsulated probing rates, channel limits, and host API priority constants.

- (constants / data only)

### `LoopbackDeviceInfo` (audio)
Descriptor of a Windows playback endpoint eligible for WASAPI loopback capture.

- `m_get_endpoint_id() -> str` — Return Windows MMDevice endpoint string ID.
- `m_get_name() -> str` — Return friendly endpoint name.
- `m_get_sample_rate() -> int` — Return native mix sample rate in Hz.
- `m_get_channels() -> int` — Return native mix channel count.
- `m_is_default() -> bool` — Return True if this is the OS default render endpoint.
- `m_to_dict() -> dict[str, object]` — Serialize descriptor for GET /api/devices playback_outputs array.

### `DeviceController` (api)
Exposes GET /api/devices and POST /api/devices/refresh for device discovery.

- `m_register_routes(router: ApiRouter) -> bool` — Register hardware device endpoints.
- `m_get_devices(_params: dict[str, str], _payload: dict[str, object]) -> ServiceResult[dict[str, object]]` — Scan devices if cache is empty and return API payload.
- `m_refresh_devices(_params: dict[str, str], _payload: dict[str, object]) -> ServiceResult[dict[str, object]]` — Force PortAudio refresh and return updated endpoint list.

## 4. Sequence
```mermaid
sequenceDiagram
  participant DeviceController
  participant DeviceDiscoveryService
  participant SoundDeviceBackendProvider
  DeviceController->>DeviceDiscoveryService: m_scan_devices() if the cache is empty
  DeviceDiscoveryService->>SoundDeviceBackendProvider: m_query_devices()
  DeviceDiscoveryService->>DeviceController: list[AudioDeviceInfo]
```

## 5. Implementation Steps (bottom-up, as built)
| Step | Title | Layer | Gate |
|---|---|---|---|
| S1 | AudioDeviceInfo / DeviceConstants models | audio | `pytest tests/test_audio/test_devices.py -q` |
| S2 | Backend provider and DeviceDiscoveryService | audio | `pytest tests/test_audio/test_devices.py -q` |
| S3 | DeviceController (/api/devices) | api | `pytest tests/test_api/test_phase2_api.py -q` |

## 6. Tests (existing)
| Id | File | Verifies |
|---|---|---|
| T-M05-01 | `tests/test_audio/test_devices.py` | Device discovery |
| T-M05-02 | `tests/test_api/test_phase2_api.py` | Devices endpoint (phase 2 API) |

## 7. Decisions & Deviations from the Legacy Deck
- **D1**: Backend access is behind IAudioBackendProvider so tests inject fake devices.
- **D2**: Done: manual real-device dropdown check is TC7 step 5; POC checkbox ticked per MTP TC7 verified note.

## 8. Research & References
- [SD-1] python-sounddevice documentation: <https://python-sounddevice.readthedocs.io/>
- [PA-1] PortAudio documentation: <https://www.portaudio.com/docs/v19-doxydocs/>
