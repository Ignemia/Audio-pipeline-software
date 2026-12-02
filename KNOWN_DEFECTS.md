# ResonantAudio — Known Defects & Deferred Improvements

This document tracks verified real-world defects, acoustic corner cases, and deferred quality-of-life improvements discovered during live hardware and integration testing. Each entry records reproduction conditions, engineering root-cause hypotheses, workarounds, and planned resolution milestones.

---

## Active Defects

### `KD-001` — Ambient Room Noise Acoustic Feedback Loop Above `-8 dB` Input Gain (`input -> aec`)

- **Status**: `In Progress (M11.1 Automated Fixes Implemented; Pending Live Hardware Verification)`
- **Severity**: `Medium` (Feature works well up to `-8 dB` input trim; M11.1 automated fixes verified; full suite now `280` tests, awaiting user live speaker check)
- **Component**: `EchoCancellationNode` (`src/dsp_nodes/aec/node.py`) + `MicInputNode` (`src/dsp_nodes/{mic_input,virtual_output}/node.py`) + Live Browser/Speaker Monitor (`Mic Input -> Echo Cancellation -> Monitor`)
- **Reported During**: Milestone 09 Manual Live Hardware Verification (2026-11-29)

#### Observed Behavior
- Live `Mic Input -> Echo Cancellation` cancels speaker playback echo cleanly and sounds stable across speech and test bursts when `Mic Input` trim is at or below `-8.0 dB`.
- However, when **`Mic Input` gain (`trim`) is raised above `-8.0 dB`** while actively monitoring `input -> aec` over open desktop speakers (with no external music playing), ambient room noise recirculates through the open acoustic speaker-to-mic loop and becomes **audibly self-oscillating / buzzing** as a feedback tail.

#### Technical Root-Cause Hypotheses
1. **No Noise Gate Yet (`M11` Prioritized Next)**:
   Idle room noise enters the mic unattenuated. Until **Milestone 11 (`5-State Noise Gate`)** is implemented, steady low-level microphone hiss and room ambience flow continuously out to the monitor/speakers and back into the microphone.
2. **Low-Level Energy Gating Floor in AEC (`DTD_MIN_REF_ENERGY` / `POST_RES_MIN_ECHO_ENERGY`)**:
   Near silence, recirculating ambient noise can hover near or below `DTD_MIN_REF_ENERGY` (`1e-7`) / `POST_RES_MIN_ECHO_ENERGY` (`1e-8`) or exhibit weak temporal autocorrelation compared to broadband room hiss, allowing low-level residual self-loopback energy to rebuild cleanly when open-loop mic gain pushes loop amplification above `1.0`.
3. **Closed Positive-Feedback Physics on Live Self-Monitoring**:
   While `PbfdafEchoCanceller`'s per-frame orthogonal projection guard strictly guarantees $E_{\text{out}} \le E_{\text{mic}}$ inside the linear echo canceller (`src/dsp_nodes/aec/node.py`), pushing `MicInputNode` trim above `-8 dB` adds net pre-AEC acoustic gain between the speakers and microphone across every round-trip of the live monitor stream.

#### Workaround
- Keep `Mic Input` gain (`trim`) at or below **`-8.0 dB`** when auditioning `input -> aec` over open speakers.
- Use headphones for continuous live monitoring (as noted in the amber `.aec-loop-warning` banner inside `#node-modal`), or keep live browser monitor **OFF** when testing high microphone trim while recording Dual-Track A/B via `⏺ Rec Solo A/B`.

#### Planned Resolution Path
1. **Milestone 11.1 (`Tasks 11-002A..D` — Automated Fixes Implemented; Pending Live Hardware Verification)**:
   - Reordered canonical default pipeline to `input -> aec -> gate -> ... -> output` (Schema V3 migration) so `EchoCancellationNode` models a strictly linear echo path and `NoiseGateNode` cleanly closes on residual echo tails without gate-modulated nonlinearity.
   - Added 4th-order `250 Hz` HPF + 2nd-order `4,500 Hz` LPF voice-band sidechain, `15.0 ms` RMS smoothing, `12 × 200 ms` stationarity-gated Min-Stats anti-latch margin guard, and non-blocking `POST /api/nodes/gate/calibrate` P95 room-floor calibration in `src/dsp_nodes/gate/node.py`.
   - Added Cohen & Berdugo (2002) MCRA stationary-noise-transparent dereverb and DTD-gated narrowband howl suppressor in `src/dsp_nodes/aec/node.py`.
   - Remains `In Progress` until verified by user on live hardware (`Shure MV7` + open speakers).

---

### `KD-002` — Live Monitor Into Audible Speakers Causes Cleaned Vocals to Feedback-Loop Onto Themselves

- **Status**: `In Progress (M11.1 Automated Fixes Implemented; Pending Live Hardware Verification)`
- **Severity**: `Medium` (Automated 85 ms continuous-speech closed-loop tests pass at `0 dB` and `+5 dB` trim with `0` divergence resets; awaiting user live speaker check)
- **Component**: `EchoCancellationNode` (`src/dsp_nodes/aec/node.py`) + `NoiseGateNode` (`src/dsp_nodes/gate/node.py`) + `LoopbackReferenceService` (`src/audio/loopback.py`) + `BrowserAudioMonitorPlayer` (`design/mockup/mockup.js`)
- **Reported During**: Post-Milestone 11 Live Monitor & Speaker Feedback Hardware Testing (2026-12-01)

#### Observed Behavior
- When **live Monitor** is enabled and routed to desktop speakers that are audible to the microphone (`Mic Input -> Noise Gate -> Echo Cancellation -> Output -> Browser Monitor -> Speakers -> Mic`), speaking into the microphone causes the **cleaned vocal output** playing from the speakers to be picked back up by the microphone and **feedback-loop onto itself** (audible echo/re-circulation on top of live speech).
- During **Dual-Track A/B Recording** (`⏺ Rec Solo A/B`), live browser monitoring is automatically muted so no feedback loop occurs, causing live monitor output and recorded output to sound noticeably different when using open speakers.
- Commit `2aa4654` fixed the 100% false-DTD freeze under positive mic trim (`+5 dB`) and the 128-sample DTD coherence lag, significantly improving stability and preventing runaway full-scale howling, but live vocal self-monitoring over audible speakers still exhibits residual vocal feedback-looping.

#### Technical Root-Cause Hypotheses
1. **Self-Monitoring Round-Trip Latency & Closed-Loop Vocal Recirculation**:
   Browser Web Audio monitoring (`BrowserAudioStreamService` + `MonitorRingProcessor` buffering + OS/WASAPI output) introduces ~60–110 ms of round-trip latency. While speaking continuously, the delayed cleaned voice from the speakers overlaps with ongoing near-end speech (continuous double-talk), limiting PBFDAF convergence rate and allowing residual vocal energy to re-enter the mic.
2. **Non-Linear Noise Gate Upstream of AEC (`input -> gate -> aec -> output`)**:
   Because `NoiseGateNode` currently sits upstream of `EchoCancellationNode`, gate `ATTACK`/`RELEASE` gain envelopes non-linearly modulate speaker echo before AEC sees it, and speaker echo above threshold can hold or re-trigger the gate open.
3. **Click-to-Audition Solo Bypass**:
   Opening a node settings popup (`Mic Input` or `Noise Gate`) while Monitor is ON switches live monitoring to Solo Audition (`input` or `input -> gate`), bypassing `EchoCancellationNode` until the popup is closed.

#### Workaround
- Use **headphones** whenever live browser monitoring is enabled.
- When using open desktop speakers, keep live **Monitor OFF** and rely on **Dual-Track A/B Recording** (`⏺ Rec Solo A/B`) + A/B Review (`review.html`) to audition the true processed signal without acoustic feedback.
- Keep node popups closed during live speaker monitoring so audition stays on `Master Output`.

#### Planned Resolution Path
1. **Milestone 11.1 (`Tasks 11-002B..C` — Automated Fixes Implemented; Pending Live Hardware Verification)**:
   - Replaced binary shadow freeze with **Valin (2007)** continuous per-bin error-normalized NLMS step, upgraded RES to **WebRTC AEC3** subtractive Wiener filtering, added active-tail non-destructive `BulkDelayEstimator` lock hysteresis + DTD re-lock freeze, and added DTD-gated `ClosedLoopHowlSuppressor` (`src/dsp_nodes/aec/node.py`).
   - Promoted canonical `input -> aec -> gate -> ... -> output` default topology (`Schema V3`), tightened HTTP monitor streaming (`512 -> 256` frames, `2 ms` poll) and `MonitorRingProcessor` (`1536/6144/2048 -> 768/3072/1024`), and added `keepAecOnMonitor` Solo-Audition AEC Guard in `design/mockup/mockup.js`.
   - Verified in automated continuous-speech 85 ms closed-loop test (`test_kd002_continuous_speech_closed_loop_high_snr_and_zero_divergence`) with `0` divergence resets across both `0 dB` and `+5 dB` mic trim. Remains `In Progress` pending live user open-speaker confirmation.

---

### `KD-003` — `AudioPipelineService.reset_all_nodes()` Does Not Reset Audition Shadow Clones

- **Status**: `Open`
- **Severity**: `Low`
- **Component**: `AudioPipelineService` (`src/dsp_graph/audio_pipeline_service.py`)
- **Reported During**: S4.2 refactor audit (2026-12-02)

#### Observed Behavior
- The class defined `reset_all_nodes()` twice; Python kept the second definition, which resets the crossfader and every graph node but not the `AuditionShadowPool` clones. The first definition (dead code, removed in S4.2) also reset shadow clones but called a non-existent `graph.list_nodes()`.
- Pinned by `tests/test_dsp_graph/test_public_api.py::TestResetAllNodes`.

#### Technical Root-Cause Hypotheses
- Leftover from an earlier refactor; the shadow-pool reset was never wired into the surviving method.

#### Planned Resolution Path
- Decide whether shadow clones should be reset on `reset_all_nodes()` (likely yes: call `self._shadow_pool.reset_all()`), then update the pinning test.

---

## Defect Log Template

```markdown
### `KD-XXX` — Short Descriptive Title

- **Status**: `Open | In Progress | Resolved`
- **Severity**: `Low | Medium | High | Critical`
- **Component**: `module/path.py`
- **Reported During**: `Milestone / Test Case / Date`

#### Observed Behavior
...

#### Technical Root-Cause Hypotheses
...

#### Workaround
...

#### Planned Resolution Path
...
```

---

## Cross-References

- [`POC_DEVELOPMENT_PLAN.md`](./POC_DEVELOPMENT_PLAN.md)
- [`MANUAL_TESTING_PLAN.md`](./MANUAL_TESTING_PLAN.md)
- [`docs/reviews/m09_io_and_aec_review_notes.md`](./docs/reviews/m09_io_and_aec_review_notes.md)
- [`docs/plans/m09_io_and_aec_plan.html`](./docs/plans/m09_io_and_aec_plan.html)
- [`docs/plans/m11_1_idle_room_fix_plan.html`](./docs/plans/m11_1_idle_room_fix_plan.html)
- [`docs/dsp_research/acoustic_echo_cancellation.md`](./docs/dsp_research/acoustic_echo_cancellation.md)
