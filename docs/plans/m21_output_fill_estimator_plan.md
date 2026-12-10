# M21 Plan: Sawtooth-Free Output Fill Estimate (KD-010)

> **Status: implemented 2026-12-09 (T-CPF-01 – 03, T-HOS-13 green; live confirmation in manual TC20 pending).** Implementation authorised by the user on 2026-12-09 ("spawn an agent that will research it, write a dossier, prepare a plan and implement the plan", then "run it as a /goal" without agents).
> **Research**: [`docs/dsp_research/output_fill_estimator.md`](../dsp_research/output_fill_estimator.md) (Adriaensen 2012 [LB-5]; extends `loopback_clock_sync.md` §3.4); dossier `agent_memory/artifacts/dossiers/kd010_output_fill_estimator/`.

## 0. Problem
`FillLevelDriftController` smooths the ring fill sampled at push time. With 10 ms mic periods and 10 ms device periods the device's read sawtooth aliases into the loop (beat N/(skew·fs)). In simulation the drift estimate was off by up to ~1450 ppm and the post-read margin fell to ~5 ms (KD-010).

## 1. Design
1. **`ConsumerPhaseFillEstimator`** (`src/dsp_math/consumer_phase_fill_estimator/`):
   ```
   MAX_PHASE: float = 1.5;  MID_PHASE: float = 0.5
   __init__(sample_rate: int = 0) -> None
   m_configure(sample_rate: int) -> bool
   m_get_phase(now_s: float, last_read_s: float, last_read_frames: int) -> float
   m_estimate(fill: int, now_s: float, last_read_s: float, last_read_frames: int) -> float
   ```
   est = fill + (0.5 − φ)·N, φ = clamp((now − t_read)/(N/fs), 0, 1.5); raw fill before the first read.
2. **`HardwareOutputStreamService(stream_factory, clock: Callable[[], float] | None = None)`**: default `time.perf_counter`.
   - Callback: after the not-primed early return, `read_seq += 1` (odd), trims/reads, stores `read_time = clock()` and `read_frames = n`, then `read_seq += 1` (even). The except path makes an odd counter even again. Scalar stores only; no arrays, no locks.
   - Push: `__m_estimate_fill()` takes a seqlock snapshot (up to `READ_SEQ_ATTEMPTS` = 3, else raw fill) and passes the estimate to `FillLevelDriftController.m_update(fill_samples: float, block_frames)`.
3. Priming level, emergency trim, EMA, PI gains and target are unchanged (the ½ centring keeps the mean).

## 2. Tests
| ID | Test | Pass |
| --- | --- | --- |
| T-CPF-01 | Producer filling at fs between reads sees a constant estimate | spread ≤ 1 sample; value = fill at read + N/2 |
| T-CPF-02 | Mid-period estimate equals the raw fill | |est − raw| < 1e-6 |
| T-CPF-03 | Late reads clamp at 1.5; no read / rate 0 → raw | values as listed |
| T-HOS-13 | 10 ms mic bursts vs 10 ms reads, +200 ppm, 40 s, virtual clock | 0 xruns; |drift error| < 50 ppm after 15 s (raw: ~1300 ppm) |

Existing simulations in `test_hardware_output_stream_service.py` and `test_hardware_output_stream_guards.py` run on `tests/support/virtual_clock` (`VirtualClock`), because they run faster than real time.

## 3. Verification (simulation)
See the research note §4: worst drift error 4–7 ppm (raw 1–1453), minimum post-read margin ≥ 10.3 ms (raw 5.2), 0 xruns across 0/±50/±200/±500 ppm; with 2 ms jitter 21–26 ppm / 8.8 ms (raw 628–820 ppm / 5.4 ms).

## 4. Docs
`KNOWN_DEFECTS.md` KD-010 → resolved (live confirmation pending), `ARCHITECTURE.md`, `CHANGELOG.md`, `m21_virtual_input_output_plan.md` §12 open items, `docs/deck_data/plans/m21.json`, `docs/dsp_research/README.md`.
