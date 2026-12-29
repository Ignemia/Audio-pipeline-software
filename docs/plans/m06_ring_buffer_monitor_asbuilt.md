# M06 Plan v1.0: SPSC Ring Buffer, Resampler & In-Browser Monitor (As-Built, Tasks 6-001..6-003)

> **Status**: As-built (documentation of existing code; no approval gate). Generated from the code at commit 6f78316 (branch docs/phase1-3-gap-closure) on 2026-12-09 and cross-checked with the legacy deck [`docs/plans/_legacy/phase2_plan.html`](./_legacy/phase2_plan.html) (left unedited) and git history (5d2df7b). Deck data: `docs/deck_data/plans/m06_t6001.json` (Plan tab `#/milestone?m=m06&tab=plan`).

## 0. Recap
Lock-free single-producer/single-consumer ring buffer, streaming resampler with format adapter, and the audio engine + browser PCM monitor stream (AudioWorklet consumer). Research: docs/dsp_research/ring_buffer_and_resampling.md. Task 6-004 (monitor output device) has its own plan.

Tasks covered: `6-001..6-003`.

## 1. File Inventory (one class per directory)
| Class | Layer | File |
|---|---|---|
| `SpscRingBuffer` | dsp_math | `src/dsp_math/spsc_ring_buffer/spsc_ring_buffer.py` |
| `StreamingResampler` | dsp_math | `src/dsp_math/streaming_resampler/streaming_resampler.py` |
| `AudioFormatAdapter` | dsp_math | `src/dsp_math/audio_format_adapter/audio_format_adapter.py` |
| `AudioEngineService` | audio | `src/audio/audio_engine_service/audio_engine_service.py` |
| `SoundDeviceStreamFactory` | audio | `src/audio/sound_device_stream_factory/sound_device_stream_factory.py` |
| `BrowserAudioStreamService` | audio | `src/audio/browser_audio_stream_service/browser_audio_stream_service.py` |

## 2. Class Diagram
```mermaid
classDiagram
  class SpscRingBuffer
  class StreamingResampler
  class AudioFormatAdapter
  class AudioEngineService
  class SoundDeviceStreamFactory
  class BrowserAudioStreamService
  AudioEngineService *-- SpscRingBuffer
  AudioEngineService ..> StreamingResampler
  AudioEngineService ..> AudioFormatAdapter
  AudioEngineService ..> SoundDeviceStreamFactory
  BrowserAudioStreamService ..> SpscRingBuffer
  AudioEngineService ..> BrowserAudioStreamService
```

## 3. Public Surface (first methods per class)

### `SpscRingBuffer` (dsp_math)
Zero-allocation power-of-two float32 circular ring buffer (Rust rtrb parity).

- `m_get_capacity() -> int` — Return power-of-two buffer capacity in samples.
- `m_available_read() -> int` — Return number of unread samples currently available to consumer.
- `m_available_write() -> int` — Return number of free sample slots available to producer.
- `m_write(samples: np.ndarray) -> int` — Write contiguous float32 samples without blocking or allocating.
- `m_read_into(out_buffer: np.ndarray) -> int` — Copy available samples into pre-allocated out_buffer; zero-fills on underrun.
- `m_skip(count: int) -> int` — Advance read cursor by up to available unread samples without allocation.
- `m_get_overrun_count() -> int` — Return cumulative producer overrun count.
- `m_get_underrun_count() -> int` — Return cumulative consumer underrun count.

### `StreamingResampler` (dsp_math)
Stateful rational polyphase FIR resampler preserving phase continuity.

- `m_configure(src_rate: int, dst_rate: int) -> ServiceResult[bool]` — Build polyphase Kaiser-windowed FIR filter bank for src_rate -> dst_rate.
- `m_get_ratio() -> tuple[int, int]` — Return reduced rational (up_factor L, down_factor M) tuple.
- `m_is_identity() -> bool` — Return True when source and destination rates match (zero-copy bypass).
- `m_get_group_delay_samples() -> float` — Return filter group delay in input samples.
- `m_reset() -> bool` — Clear filter overlap history and polyphase phase accumulator.
- `m_process(chunk: np.ndarray) -> np.ndarray` — Resample incoming 1D float32 audio chunk with seamless boundary state.

### `AudioFormatAdapter` (dsp_math)
Converts hardware int16/int24/stereo audio into sanitized mono float32.

- `s_SanitizeNonFinite(samples: np.ndarray) -> np.ndarray` — Replace any NaN or +/-Inf values with 0.0 and clamp within [-1.0, +1.0].
- `s_DownmixToMono(samples: np.ndarray) -> np.ndarray` — Downmix multi-channel (N, C) audio to 1D mono float32 by channel averaging.
- `s_Int24BytesToFloat32(raw_bytes: bytes) -> np.ndarray` — Decode packed little-endian 24-bit signed PCM bytes into mono float32.
- `s_ToFloat32Mono(raw_samples: np.ndarray, sample_type: InputSampleType=InputSampleType.FLOAT32) -> np.ndarray` — Convert integer or float multi-channel buffer into sanitized mono float32.

### `AudioEngineService` (audio)
Real-time audio engine orchestrating capture, SPSC transport, DSP worker, and monitoring.

- `m_get_status() -> AudioEngineStatus` — Return current engine lifecycle status.
- `m_is_running() -> bool` — Return True when input stream and DSP worker are actively running.
- `m_get_config() -> AudioEngineConfig` — Return active immutable AudioEngineConfig.
- `m_get_blocks_processed() -> int` — Return cumulative number of audio blocks processed by the DSP worker.
- `m_get_negotiated_input_block_size() -> int` — Return frames per block actually delivered by hardware callback.
- `m_get_command_executor() -> INodeCommandExecutor` — Return executor applying node mutations on the DSP worker between blocks.
- `m_get_dsp_error_count() -> int` — Return contained node failures plus whole blocks dropped by escaped exceptions.
- `m_get_last_dsp_error() -> str` — Return most recent DSP error (node or worker) as one bounded line.

### `SoundDeviceStreamFactory` (audio)
Concrete sounddevice stream factory producing float32 PortAudio input streams.

- `m_open_input_stream(device_index: int | None, sample_rate: int, block_size: int, callback: Callable[[np.ndarray, int, object, object], bool]) -> ServiceResult[IManagedAudioStream]` — Instantiate sounddevice.InputStream with mono/stereo and host-blocksize fallbacks.
- `m_open_output_stream(device_index: int, sample_rate: int, block_size: int, channels: int, callback: Callable[[np.ndarray, int, object, object], bool]) -> ServiceResult[IManagedAudioStream]` — Open sounddevice.OutputStream, falling back from the requested channels to mono.

### `BrowserAudioStreamService` (audio)
Feeds monitor audio from the DSP worker to the browser page over chunked f32le HTTP.

- `m_get_sample_rate() -> int` — Return configured stream sample rate in Hz.
- `m_set_sample_rate(sample_rate: int) -> bool` — Update advertised sample rate and flush ring buffer.
- `m_get_chunk_frames() -> int` — Return default frame count per HTTP PCM chunk.
- `m_push_monitor_block(samples: np.ndarray) -> int` — Queue one monitor block without blocking the DSP worker.
- `m_begin_session() -> int` — Start a new single-consumer HTTP stream session, superseding any stale listener.
- `m_is_session_current(session_id: int) -> bool` — Return True if session_id is still the active monitor listener.
- `m_invalidate_sessions() -> int` — Invalidate any active HTTP stream listeners so idle threads terminate promptly.

## 4. Sequence
```mermaid
sequenceDiagram
  participant SoundDeviceStreamFactory
  participant AudioEngineService
  participant SpscRingBuffer
  participant StreamingResampler
  participant BrowserAudioStreamService
  SoundDeviceStreamFactory->>AudioEngineService: callback(block)
  AudioEngineService->>SpscRingBuffer: m_write(mono)
  AudioEngineService->>SpscRingBuffer: m_read_into(scratch)
  AudioEngineService->>StreamingResampler: m_process to the DSP rate
  AudioEngineService->>BrowserAudioStreamService: m_push_monitor_block
  BrowserAudioStreamService->>SpscRingBuffer: m_read_into(buf)
```

## 5. Implementation Steps (bottom-up, as built)
| Step | Title | Layer | Gate |
|---|---|---|---|
| S1 | SpscRingBuffer (pre-allocated, wait-free) | dsp_math | `pytest tests/test_dsp_math/test_spsc_ring_buffer.py -q` |
| S2 | StreamingResampler and AudioFormatAdapter | dsp_math | `pytest tests/test_dsp_math -q` |
| S3 | AudioEngineService, stream factory and browser monitor stream | audio | `pytest tests/test_audio/test_engine.py -q` |

## 6. Tests (existing)
| Id | File | Verifies |
|---|---|---|
| T-M06-01 | `tests/test_dsp_math/test_spsc_ring_buffer.py` | Ring buffer behaviour |
| T-M06-02 | `tests/test_dsp_math/test_spsc_ring_buffer.py` | Ring buffer relocation to dsp_math |
| T-M06-03 | `tests/test_audio/test_engine.py` | Audio engine |
| T-M06-04 | `tests/test_audio/test_engine_command_path.py` | Engine command path |

## 7. Decisions & Deviations from the Legacy Deck
- **D1**: SpscRingBuffer lives in dsp_math (relocated from audio, M13 entry 20261206-014) and is re-exported from src.audio.
- **D2**: Numeric resampler/DLL values are project choices, only the design families are literature-backed (see research doc).
- **D3**: Open: manual monitor check (POC Task 6-003) ticked per MTP TC7/TC8 verified notes.

## 8. Research & References
- [RB-1] Bencina, Real-time audio programming 101: <http://www.rossbencina.com/code/real-time-audio-programming-101-time-waits-for-nothing>
- [RB-2] J. O. Smith, Digital Audio Resampling: <https://ccrma.stanford.edu/~jos/resample/>
- [RB-5] W3C Web Audio API: <https://www.w3.org/TR/webaudio/>
