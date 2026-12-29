# Task 10-002: Click-free bypass at the DSP library level (`KD-021`, `KD-020`)

> **Status**: implemented 2026-12-19 (as-built) · Milestone 10 · listening check open: [Test Case 18 step 9](../../MANUAL_TESTING_PLAN.md)
> Research: [`hpf_bypass_transients.md`](../dsp_research/hpf_bypass_transients.md), [`hpf_slope_latch_reset.md`](../dsp_research/hpf_slope_latch_reset.md) · Defects: [`KNOWN_DEFECTS.md`](../../KNOWN_DEFECTS.md) · Plan data: [`m10_t10002.json`](../deck_data/plans/m10_t10002.json)

## 1. Summary

**Before**: switching a node off or on made a click. Switching it back on could also replay a short piece of old sound, heard as a thump, even in silence.

**Now**: the high-pass filter, noise gate, compressor, limiter and echo canceller fade over 20 ms in both directions and never replay old sound. Since 2026-12-20 the speech gate, mic input and virtual output do too (`KD-023`, [defect sweep](./open_defects_sweep_2026-12-20_plan.md)), and the equalizer and AI Denoise were built that way. A bypassed node still costs almost nothing.

The fix sits in the DSP library, not in each node. A node installs it with one line and states two things: which memory to clear, and how long it needs to warm up.

## 2. What is addressed

| Defect | Scope here |
|---|---|
| `KD-021` click and thump on bypass | Fixed for `hpf`, `gate`, `comp`, `limiter`, `aec` |
| `KD-020` slope change lost on reset | Fixed. It had to come first: switching the filter back on resets it, which would have dropped a waiting slope change |

**Not addressed by this task** (the first two were resolved on 2026-12-20)

| Defect | Reason |
|---|---|
| `KD-022` high-pass presets keep the old Q | Unrelated cause, [fixed separately](./code_review_fixes_2026-12-19_plan.md) |
| `KD-023` `speech_gate`, `input`, `output` switched hard | Then: blending the speech gate pressed push-to-talk again after a bypass (prototype), and the mic input had to deliver the raw signal at once when bypassed (existing test). Resolved: all three use `BypassCrossfader` ([sweep](./open_defects_sweep_2026-12-20_plan.md) section 3) |
| `KD-024` rewiring or soloing a node replayed old sound | Same stale memory, with the trigger in `src/dsp_graph`. Resolved: a node that returns to the chain or to the solo selection resumes as after a bypass (`m_resume_after_gap`, `m_force_resume`; [sweep](./open_defects_sweep_2026-12-20_plan.md) section 2) |

## 3. Why it happened

`AudioNode.m_process` returned the input directly while a node was off:

```python
if not self.m_enabled:
    return audio_buffer            # the node's memory stays frozen
return self.m_process_core(audio_buffer)
```

1. **Thump**: filters and delay lines hold recent sound. During a bypass that memory froze, and the first block after it played the rest. Measured: a peak of up to 0.79 of full scale out of silence.
2. **Click**: the output jumped from processed to unprocessed sound within one sample, in both directions. Measured: up to 0.7 dBFS above 1 kHz from a signal that has nothing above 150 Hz.

Every processing node inherits this method, so every one clicked. The defect was first reported for the high-pass filter only.

## 4. Why this solution

**Options compared**

| Option | Verdict |
|---|---|
| Clear the memory on switch-on only (first proposal) | Removes the thump. The click stays: -33 dBFS on switch-on, -4.7 dBFS on switch-off (dossier, section 3) |
| Keep every node running while bypassed | Removes the thump but still needs a blend for the click. Costs full CPU for nodes that are off |
| Blend inside each node | Same logic five times, in five state machines |
| Blend in the pipeline | The pipeline does not know what a node must clear or how long it needs to warm up |
| **Blend in the library, details from the node (chosen)** | One implementation, one line per node, no cost while bypassed |

**Evidence** (details and reading depth in the [dossier](../dsp_research/hpf_bypass_transients.md)): the plug-in standards LV2 and VST 3 require click-free switching. Wishnick (DAFx-14) shows that an instant change is heard as a click even when the filter state is correct. `beamer-core` (Rust) uses the same four-state design.

**Design choices**

| Choice | Reason |
|---|---|
| 20 ms | 5 ms misses the -50 dBFS limit (-45.9), 10 ms passes by 2.8 dB, 20 ms by 8.9 dB. Same length as the slope change |
| Linear fade | The output never exceeds the louder of the two signals. An equal-power fade adds up to 3 dB when they are alike |
| No full `m_reset()` on switch-on | It would shut the gate in the middle of speech, forget the echo model (echo left after 0.1 to 0.5 s: -7.5 dB, against -34.0 dB now) and close the fault breaker |
| A switch during a fade waits | The fade in progress ends first, then reverses. No jump; same rule as `HighPassSlopeCrossfader` |
| Interface in `dsp_core`, blend in `dsp_math` | `AudioNode` drives it, and `dsp_core` may not import `dsp_math` |

## 5. How it works

### 5.1 Classes

```mermaid
classDiagram
    class AudioNode {
        +m_process(audio_buffer)
        +m_install_bypass_transition(transition) bool
        +m_prepare_resume() int
        +m_resume_after_gap() bool
    }
    class IBypassTransition {
        <<interface>>
        +m_begin_block(enabled) BypassAction
        +m_start_warmup(samples) bool
        +m_finish_block(dry, wet) ndarray
        +m_configure(sample_rate) bool
        +m_reset() bool
        +m_force_resume() bool
    }
    class BypassAction {
        <<enum>>
        PASSTHROUGH
        PROCESS
        RESUME
    }
    AudioNode *-- IBypassTransition
    IBypassTransition ..> BypassAction
    IBypassTransition <|.. HardBypassSwitch : default, dsp_core
    IBypassTransition <|.. BypassCrossfader : dsp_math
    BypassCrossfader *-- ParametricCrossfader
    AudioNode <|-- HighPassFilterNode
    AudioNode <|-- NoiseGateNode
    AudioNode <|-- CompressorNode
    AudioNode <|-- PeakLimiterNode
    AudioNode <|-- EchoCancellationNode
    AudioNode <|-- SpeechGateNode
    AudioNode <|-- MicInputNode
    AudioNode <|-- VirtualOutputNode
```

"Dry" is the node's input, "wet" its output.

### 5.2 States of `BypassCrossfader`

```mermaid
stateDiagram-v2
    [*] --> Active: first block, node on
    [*] --> Bypassed: first block, node off
    Active --> BlendingOut: switched off
    BlendingOut --> Bypassed: 20 ms over
    Bypassed --> WarmingUp: switched on, RESUME
    Bypassed --> BlendingIn: switched on, no warm-up needed
    WarmingUp --> BlendingIn: warm-up filled
    WarmingUp --> Bypassed: switched off
    BlendingIn --> Active: 20 ms over
    BlendingOut --> BlendingIn: switched on, after the fade ends
    BlendingIn --> BlendingOut: switched off, after the fade ends
```

| State | Node runs | Output |
|---|---|---|
| Active | yes | wet |
| BlendingOut / BlendingIn | yes | `out = old · (1 - w) + new · w`, `w` rising linearly to 1 |
| Bypassed | no | dry (the same array, no copy) |
| WarmingUp | yes | dry, while the node's delay lines fill |

### 5.3 Sequence

```mermaid
sequenceDiagram
    participant A as AudioNode.m_process
    participant T as BypassCrossfader
    participant N as Node
    Note over A,N: switched off
    A->>T: m_begin_block(False)
    T-->>A: PROCESS
    A->>N: m_process_core(input)
    A->>T: m_finish_block(dry, wet)
    T-->>A: blend towards dry
    A->>T: m_begin_block(False), fade over
    T-->>A: PASSTHROUGH
    Note over A,N: switched on
    A->>T: m_begin_block(True)
    T-->>A: RESUME
    A->>N: m_prepare_resume()
    N-->>A: warm-up in samples
    A->>T: m_start_warmup(samples)
    A->>N: m_process_core(input)
    A->>T: m_finish_block(dry, wet)
    T-->>A: dry, then blend towards wet
```

### 5.4 What each node clears and keeps

| Node | Clears | Keeps, and why | Warm-up at 48 kHz |
|---|---|---|---|
| `hpf` | Filter state, slope fade, smoothing | Parameters. The filter has no delay, and starts almost transparent | 0 |
| `gate` | Lookahead delay | Open / closed state, detector, noise floor, calibration. Clearing them would cut speech in progress | Lookahead (20 ms in the default chain, else 0) |
| `comp` | Sidechain filter, detector, gain smoothing, lookahead | Loudness meter and makeup gain: a jump in makeup would be audible | Lookahead (default 0) |
| `limiter` | All `SafetyLimiter` state, which describes old sound only | Parameters | Latency: 78 samples by default (1.6 ms) |
| `aec` | Hop queue, STFT overlap, echo estimate | Echo model and delay lock, which take seconds to learn | 640 samples (13.3 ms); 0 when both stages are off |

The warm-up runs in whole blocks, so it can last up to one block longer. The AEC value is its largest measured delay (512 samples) plus one hop of 128.

## 6. Special cases

| Case | Behaviour |
|---|---|
| Start-up, settings load, reset | The first block takes over the switch position without a fade. Offline runs and golden vectors are unchanged |
| Fast toggling | Each fade finishes first; the final position always wins |
| Switched off during warm-up | Stops at once, because the dry signal was playing anyway |
| Repeated "on" commands | Ignored. Solo copies receive one on every sync |
| Parameter changed while bypassed | Applied. A cleared node starts with the new value |
| Node fails during a fade | The fade is cancelled and the normal fault fallback is returned |
| Tripped fault breaker | Off and on still allows one trial block, as before |
| Sample-rate change | Cancels the fade; the length stays 20 ms at any rate |
| Telemetry and UI | Show "bypassed" at once, while the sound follows within 20 ms |
| Solo copies | Follow the same rules, because each copy builds its own `BypassCrossfader` |

## 7. Evidence

All figures were measured on the finished code. "Before" is the same node with `HardBypassSwitch` installed, which is the old behaviour. `T-BYP-22` keeps this comparison as a permanent check.

**Method**: 40 Hz (0.5) + 150 Hz (0.3) tone, 48 kHz; worst of 4 switching phases and blocks of 64, 512 and 2048 samples. Click = peak above 1 kHz; limit -50 dBFS (the project's M10 limit for slope changes).

| Node | Click off / on before | Click off / on now | Peak from silence before → now |
|---|---|---|---|
| `hpf` | -4.5 / -4.5 | -59.0 / -59.4 | 0.71 → 0 |
| `gate` | -5.0 / -7.2 | -59.4 / -60.8 | 0 → 0 |
| `gate`, 20 ms lookahead | -5.0 / -5.0 | -59.4 / -62.1 | 0.79 → 0 |
| `comp` | -17.7 / -17.9 | -72.1 / -69.0 | 0 → 0 |
| `comp`, 5 ms lookahead | -5.5 / -5.1 | -59.0 / -57.6 | 0.60 → 0 |
| `limiter` | -7.8 / -9.0 | -61.7 / -62.1 | 0.79 → 0 |
| `limiter`, 5 ms lookahead | -4.0 / -3.8 | -58.0 / -57.4 | 0.79 → 0 |
| `aec` | 0.7 / 0.7 | -53.7 / -55.4 | 0.79 → 0 |

- **In the real pipeline**: -56.3 dBFS or lower for every node (before: -2.4 to -25.7).
- **`hpf` stress** (6 settings, 44.1 / 48 / 96 kHz, blocks 64 to 8192, switching every 1 or 3 blocks): worst click -53.1 dBFS. At 20 to 300 Hz with Q up to 2, the output peak reached 1.21 x the input, which is the filter's own resonance.
- **Echo model**: echo left 0.1 to 0.5 s after a 2 s bypass is -34.0 dB (before: -32.6).
- **`KD-020`**: 0 of 256 slope sequences end wrong, for reset and for rate change (before: 180 of 256).
- **Fade length, `hpf`, click off / on**: 2 ms -39.6 / -38.6 · 5 ms -46.8 / -45.9 · 10 ms -52.8 / -53.4 · **20 ms -58.9 / -59.4** · 50 ms -66.9 / -66.5.

**Cost per 512-sample block** (median, µs; one block lasts 10,667 µs)

| Node | Active | Fading out | Bypassed |
|---|---|---|---|
| `hpf` | 26 | 37 | 0.3 |
| `gate` | 64 | 78 | 0.3 |
| `comp` | 269 | 268 | 0.3 |
| `limiter` | 295 | 313 | 0.3 |
| `aec` | 845 | 836 | 0.4 |

**Tests**

| File | IDs |
|---|---|
| [`test_bypass_crossfader.py`](../../tests/test_dsp_math/test_bypass_crossfader.py) | T-BYP-01 to 08: states, fade shape, warm-up, sample rates, allocation |
| [`test_bypass_transition_contract.py`](../../tests/test_dsp_core/test_bypass_transition_contract.py) | T-BYP-09 to 13: default switch, telemetry, faults, breaker, one resume per bypass |
| [`test_bypass_click_contract.py`](../../tests/test_dsp/test_bypass_click_contract.py) | T-BYP-14 to 19, 22: all five nodes, silence, open gate, echo model, slope, fast toggling, control |
| [`test_bypass_integration.py`](../../tests/integration/test_bypass_integration.py) | T-BYP-20, 21: toggling over HTTP under live audio, pipeline output |
| [`test_high_pass_slope_crossfader.py`](../../tests/test_dsp_math/test_high_pass_slope_crossfader.py) | T-HSX-06: `KD-020` |

The seven cases that were expected failures for `KD-020` and `KD-021` (T-REV-03, 04, 05, 09 and T-INT-02, 05) are now normal passing tests.

Full suite on 2026-12-19: 1126 passed, 4 skipped, 3 expected failures (`KD-022`). Ruff, Pyrefly, frontend and docs checks are clean.

**Accepted limits**

- **Short level dip with lookahead**: delayed and direct sound overlap for 20 ms. On a voice-like test tone the level dips by up to 9.6 dB for about 5 ms at 5 ms lookahead or more, and by 3.3 dB with the default limiter. Before, there was no dip on switch-off and up to 5.3 dB on switch-on.
- **The limiter protects fully only after its warm-up and fade** (about 30 ms at a 512 buffer). Until then peaks pass partly unlimited, as they did while it was bypassed.
- **A gate that was closed when bypassed** still needs a moment to open on speech: about 10 ms below half level in the test (before: 20 ms).
- **No published audibility limit fits this signal**, so the listening check in Test Case 18 stays necessary.

## 8. File-by-file changes

| File | Change |
|---|---|
| [`src/dsp_core/enums.py`](../../src/dsp_core/enums.py) | New enum `BypassAction` |
| [`src/dsp_core/i_bypass_transition/`](../../src/dsp_core/i_bypass_transition/i_bypass_transition.py) | New interface |
| [`src/dsp_core/hard_bypass_switch/`](../../src/dsp_core/hard_bypass_switch/hard_bypass_switch.py) | New default: old behaviour |
| [`src/dsp_core/audio_node/`](../../src/dsp_core/audio_node/audio_node.py) | `m_process` asks the transition; new `m_install_bypass_transition` and `m_prepare_resume`; reset, rate change and faults cancel a fade |
| [`src/dsp_math/bypass_crossfader/`](../../src/dsp_math/bypass_crossfader/bypass_crossfader.py) | New: fade and warm-up |
| [`src/dsp_math/high_pass_slope_crossfader/`](../../src/dsp_math/high_pass_slope_crossfader/high_pass_slope_crossfader.py) | `KD-020`: reset and rate change apply the waiting slope |
| [`high_pass_filter_node.py`](../../src/dsp_nodes/highpass/high_pass_filter_node/high_pass_filter_node.py), [`noise_gate_node.py`](../../src/dsp_nodes/gate/noise_gate_node/noise_gate_node.py), [`compressor_node.py`](../../src/dsp_nodes/compressor/compressor_node/compressor_node.py), [`peak_limiter_node.py`](../../src/dsp_nodes/limiter/peak_limiter_node/peak_limiter_node.py) | Install the crossfader, add `m_prepare_resume` |
| [`echo_cancellation_node.py`](../../src/dsp_nodes/aec/echo_cancellation_node/echo_cancellation_node.py), its `utils.py`, [`aec_constants.py`](../../src/dsp_nodes/aec/aec_constants/aec_constants.py) | Same, plus `RESUME_WARMUP_SAMPLES`. `Aec_Configure_Post_Filter` moved to `utils.py` to stay under 500 lines |

No parameter, API, settings or webapp change. Golden vectors were not re-recorded.

**Differences from the approved plan**

1. A fault cancels the fade in `m_contain_fault`, not only in the `except` branch. This also covers a node whose breaker has already tripped.
2. When both AEC stages are off, `m_prepare_resume` changes nothing. The node's existing full reset then still runs.
3. `KD-023` also covers `output` when its gain is not 0 dB, and `KD-024` also covers `limiter` and `aec`. Both were found while re-measuring.
4. Extra tests: the pipeline check (T-BYP-21), the hard-switch control (T-BYP-22) and T-HSX-06.

**Adding this to another node**: see [`CONTRIBUTING.md`](../../CONTRIBUTING.md), "Make a node's bypass click-free".
