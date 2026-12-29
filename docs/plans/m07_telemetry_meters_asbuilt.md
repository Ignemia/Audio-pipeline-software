# M07 Plan v1.0: Telemetry Collector & Browser Meters (As-Built)

> **Status**: As-built (documentation of existing code; no approval gate). Generated from the code at commit 6f78316 (branch docs/phase1-3-gap-closure) on 2026-12-09 and cross-checked with the legacy deck [`docs/plans/_legacy/phase2_plan.html`](./_legacy/phase2_plan.html) (left unedited) and git history (5d2df7b). Deck data: `docs/deck_data/plans/m07.json` (Plan tab `#/milestone?m=m07&tab=plan`).

## 0. Recap
Per-node nanosecond timing and Peak/RMS dBFS metering collected off the audio thread into a lock-free telemetry queue, served as snapshots via GET /api/telemetry/snapshot (the SSE stream of M04 shipped on 2026-12-10) and rendered by the webapp meters.

Tasks covered: `7-001`.

## 1. File Inventory (one class per directory)
| Class | Layer | File |
|---|---|---|
| `TelemetryCollectorService` | visualizer | `src/visualizer/telemetry_collector_service/telemetry_collector_service.py` |
| `TelemetrySpscQueue` | visualizer | `src/visualizer/telemetry_spsc_queue/telemetry_spsc_queue.py` |
| `PipelineTelemetryPacket` | visualizer | `src/visualizer/pipeline_telemetry_packet/pipeline_telemetry_packet.py` |
| `TelemetryConstants` | visualizer | `src/visualizer/telemetry_constants/telemetry_constants.py` |
| `MeterBallisticsCalculator` | visualizer | `src/visualizer/meter_ballistics_calculator/meter_ballistics_calculator.py` |
| `LevelMeter` | dsp_math | `src/dsp_math/level_meter/level_meter.py` |
| `TelemetryController` | api | `src/api/telemetry_controller/telemetry_controller.py` |

## 2. Class Diagram
```mermaid
classDiagram
  class TelemetryCollectorService
  class TelemetrySpscQueue
  class PipelineTelemetryPacket
  class TelemetryConstants
  class MeterBallisticsCalculator
  class LevelMeter
  class AudioPipelineService
  class TelemetryController
  TelemetryCollectorService *-- TelemetrySpscQueue
  TelemetryCollectorService ..> PipelineTelemetryPacket
  TelemetryCollectorService ..> MeterBallisticsCalculator
  AudioPipelineService ..> LevelMeter
  MeterBallisticsCalculator ..> LevelMeter
  TelemetryController ..> TelemetryCollectorService
```

## 3. Public Surface (first methods per class)

### `TelemetryCollectorService` (visualizer)
Aggregates per-node timings, dBFS ballistics, and deadline headroom at ~60 FPS.

- `m_update_stream_timing(sample_rate: int, buffer_size: int) -> bool` — Update sample rate and buffer size used for dt_sec and deadline calculations.
- `m_get_queue() -> TelemetrySpscQueue` — Return underlying drop-oldest telemetry queue.
- `m_collect_cycle(input_buffer: np.ndarray, output_buffer: np.ndarray, total_dsp_ns: int, executed_nodes: tuple[AudioNode, ...] | list[AudioNode], ring_metrics: dict[str, RingBufferMetrics] | None=None, audition_label: str=TelemetryConstants.DEFAULT_AUDITION_LABEL, force_emit: bool=False, audition_nodes: tuple[AudioNode, ...] | list[AudioNode]=()) -> bool` — Update meter ballistics on every block and publish throttled packet at ~60 FPS.
- `m_pop_latest() -> ServiceResult[PipelineTelemetryPacket]` — Return newest available telemetry packet without blocking.
- `m_get_snapshot_dict() -> dict[str, Any]` — Return JSON-ready snapshot dictionary (returns silence defaults if idle).
- `m_reset() -> bool` — Reset meters, throttle timer, and telemetry queue.

### `TelemetrySpscQueue` (visualizer)
Bounded non-blocking drop-oldest queue isolating DSP worker from HTTP consumers.

- `m_push_drop_oldest(packet: PipelineTelemetryPacket) -> bool` — Enqueue packet without blocking; drops oldest entry when full.
- `m_pop_oldest() -> PipelineTelemetryPacket | None` — Pop and return oldest packet, or None when empty.
- `m_peek_latest() -> PipelineTelemetryPacket | None` — Return most recent packet without removing it, or None when empty.
- `m_get_dropped_count() -> int` — Return total packets overwritten due to consumer lag.
- `m_get_size() -> int` — Return current queued packet count.
- `m_clear() -> bool` — Empty queue and reset dropped counter.

### `PipelineTelemetryPacket` (visualizer)
Immutable snapshot of one pipeline telemetry frame for browser consumption.

- `m_get_timestamp_ns() -> int` — Return monotonic capture timestamp in nanoseconds.
- `m_get_total_dsp_us() -> float` — Return total DSP processing time in microseconds.
- `m_get_deadline_us() -> float` — Return audio buffer real-time deadline in microseconds.
- `m_get_headroom_pct() -> float` — Return remaining buffer headroom percentage in [0.0, 100.0].
- `m_get_input_peak_dbfs() -> float` — Return smoothed input peak level in dBFS.
- `m_get_input_rms_dbfs() -> float` — Return smoothed input RMS level in dBFS.
- `m_get_output_peak_dbfs() -> float` — Return smoothed output peak level in dBFS.
- `m_get_output_rms_dbfs() -> float` — Return smoothed output RMS level in dBFS.

### `TelemetryConstants` (visualizer)
Encapsulated ballistics, queue capacity, and timing conversion constants.

- (constants / data only)

### `MeterBallisticsCalculator` (visualizer)
Computes instantaneous Peak/RMS dBFS and applies instant-attack / decay smoothing.

- `s_ComputeInstantDbfs(samples: np.ndarray) -> tuple[float, float]` — Compute instantaneous (peak_dbfs, rms_dbfs) safely clamped above FLOOR_DBFS.
- `m_update(samples: np.ndarray, dt_sec: float) -> tuple[float, float]` — Update ballistic peak/RMS levels over dt_sec and return smoothed tuple.
- `m_get_smoothed_peak_dbfs() -> float` — Return current smoothed peak dBFS.
- `m_get_smoothed_rms_dbfs() -> float` — Return current smoothed RMS dBFS.
- `m_reset() -> bool` — Reset smoothed levels to digital silence floor.

### `LevelMeter` (dsp_math)
Block RMS, per-channel RMS, peak, and dBFS measurements.

- `s_Rms(samples: np.ndarray, dtype: type=np.float32) -> float` — Root-mean-square of a 1-D block, accumulated in dtype.
- `s_MeanSquare(samples: np.ndarray, n: int) -> float` — Mean square of samples[:n] via a dot product (no temporary array; RT-safe).
- `s_RmsPerChannel(samples: np.ndarray, dtype: type=np.float32) -> np.ndarray` — RMS of each column of an (N, C) block.
- `s_Peak(samples: np.ndarray) -> float` — Maximum absolute sample value.
- `s_PeakDbfs(samples: np.ndarray, floor_db: float=DspBaseConstants.SILENCE_DBFS) -> float` — Peak expressed in dBFS clamped above floor_db cleanly.
- `s_RmsDbfs(samples: np.ndarray, dtype: type=np.float32, floor_db: float=DspBaseConstants.SILENCE_DBFS) -> float` — RMS expressed in dBFS using the shared converter.

### `TelemetryController` (api)
Exposes GET /api/telemetry/snapshot for live browser meter and latency polling.

- `m_register_routes(router: ApiRouter) -> bool` — Register telemetry snapshot route.
- `m_get_snapshot(_params: dict[str, str], _payload: dict[str, object]) -> ServiceResult[dict[str, object]]` — Return latest pipeline Peak/RMS dBFS, per-node ns metrics, and headroom.

## 4. Sequence
```mermaid
sequenceDiagram
  participant AudioPipelineService
  participant LevelMeter
  participant TelemetryCollectorService
  participant TelemetrySpscQueue
  participant TelemetryController
  AudioPipelineService->>LevelMeter: peak/rms of each node output
  TelemetryCollectorService->>TelemetrySpscQueue: m_push_drop_oldest(packet)
  TelemetryController->>TelemetryCollectorService: m_get_snapshot_dict()
```

## 5. Implementation Steps (bottom-up, as built)
| Step | Title | Layer | Gate |
|---|---|---|---|
| S1 | LevelMeter and MeterBallisticsCalculator | dsp_math | `pytest tests/test_dsp_math/test_level_meter.py tests/test_visualizer -q` |
| S2 | Telemetry queue, packet and collector | visualizer | `pytest tests/test_visualizer/test_telemetry.py -q` |
| S3 | TelemetryController (/api/telemetry/snapshot) | api | `pytest tests/test_api -q` |

## 6. Tests (existing)
| Id | File | Verifies |
|---|---|---|
| T-M07-01 | `tests/test_dsp_math/test_level_meter.py` | LevelMeter peak/RMS |
| T-M07-02 | `tests/test_visualizer/test_meter_ballistics.py` | Meter ballistics |
| T-M07-03 | `tests/test_visualizer/test_telemetry.py` | Telemetry collector |

## 7. Decisions & Deviations from the Legacy Deck
- **D1**: Telemetry was snapshot-polled (160 ms) until M04. Its SSE stream shipped on 2026-12-10 (`GET /api/telemetry/stream`); the 160 ms poll is only the fallback.
- **D2**: Level definitions (sample-peak, RMS) are project definitions; standards (AES17/IEC) are paywalled.
- **D3**: Open: manual live-meter check ticked per MTP TC3/TC12 verified notes.

## 8. Research & References
- [TS-10] Microsoft, Acquiring high-resolution time stamps: <https://learn.microsoft.com/en-us/windows/win32/sysinfo/acquiring-high-resolution-time-stamps>
- [TS-7] EBU Tech 3341: <https://tech.ebu.ch/docs/tech/tech3341.pdf>
