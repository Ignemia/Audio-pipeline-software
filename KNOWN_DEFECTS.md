# ResonantAudio — Known Defects & Deferred Improvements

This document tracks verified real-world defects, acoustic corner cases, and deferred quality-of-life improvements discovered during live hardware and integration testing. Each entry records reproduction conditions, engineering root-cause hypotheses, workarounds, and planned resolution milestones.

---

## Active Defects

### `KD-001` — Ambient Room Noise Acoustic Feedback Loop Above `-8 dB` Input Gain (`input -> aec`)

- **Status**: `Open` (Deferred post-M09; approved for review as room for future improvement)
- **Severity**: `Medium` (Feature works well up to `-8 dB` input trim; usable with Gain Gate / headphone discipline)
- **Component**: `EchoCancellationNode` (`src/dsp/aec.py`) + `MicInputNode` (`src/dsp/io_nodes.py`) + Live Browser/Speaker Monitor (`Mic Input -> Echo Cancellation -> Monitor`)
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
   While `PbfdafEchoCanceller`'s per-frame orthogonal projection guard strictly guarantees $E_{\text{out}} \le E_{\text{mic}}$ inside the linear echo canceller (`src/dsp/aec.py`), pushing `MicInputNode` trim above `-8 dB` adds net pre-AEC acoustic gain between the speakers and microphone across every round-trip of the live monitor stream.

#### Workaround
- Keep `Mic Input` gain (`trim`) at or below **`-8.0 dB`** when auditioning `input -> aec` over open speakers.
- Use headphones for continuous live monitoring (as noted in the amber `.aec-loop-warning` banner inside `#node-modal`), or keep live browser monitor **OFF** when testing high microphone trim while recording Dual-Track A/B via `⏺ Rec Solo A/B`.

#### Planned Resolution Path
1. **Milestone 11 (`5-State Noise Gate` — Implemented; Pending Live Hardware Verification)**: `src/dsp/gate.py` (`NoiseGateNode`) is now implemented and placed upstream of `aec` by default (`input -> gate -> aec -> ... -> output`), clamping idle ambient room noise by `-80 dB` before it reaches AEC or live monitoring while `PbfdafEchoCanceller` freezes adaptive weights across gated silence (`e_mic <= ENERGY_ACTIVE_FLOOR`). Keep `KD-001` **Open** pending live hardware verification in **Manual Test Case 14** ([`MANUAL_TESTING_PLAN.md`](./MANUAL_TESTING_PLAN.md)).
2. **Post-M11 AEC Feedback Hardening Pass**: If any residual self-howling remains when the gate is open or bypassed at high trim, evaluate closed-loop self-howling / ambient howl suppression inside `EchoCancellationNode` (e.g., adaptive open-loop energy floor tracking, comfort-noise / sub-threshold attenuation, or low-level residual gain shaping when microphone trim is elevated).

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
