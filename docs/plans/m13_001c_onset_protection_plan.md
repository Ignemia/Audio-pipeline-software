# Plan 13-001c: Onset Protection (Noise Gate lookahead + long speech gate lookahead)

> Status: **implemented** (commit 585e8b3); approved 2026-12-08 (O1 = 20 ms, O2 = yes). Follows 13-001b. Requirements: agent memory entries 20261208-013 / 014.

## 1. Problem (measured)

The user hears 5–20 ms of every utterance cut: the output jumps straight to full loudness and the syllable build-up is lost.
The raw take `rec_20261208_124244_222` was replayed offline through the live chain (`input → gate → aec → hpf → speech_gate → limiter → comp → output`). The table gives the ms of speech cut at each of the 5 onsets:

| Variant | Cut per onset (ms) |
|---|---|
| Live processed recording | 28, 16, 10, 18, 14 |
| Replay with the user's settings | 38, 22, 32, 24, 52 |
| Noise Gate fully open, speech gate L = 60 ms | 18, 4, 0, 0, 10 |
| Noise Gate fully open, L = 100 ms | 0, 4, 0, 0, 0 |
| Noise Gate fully open, L = 150 ms | 0, 0, 0, 0, 0 |

On its own the speech gate (Silero) decides 36–65 ms after the −36 dB crossing; the async worker adds only about 5 ms. There are two causes:

1. **The Noise Gate has no lookahead.**
   - It opens only after the sidechain crosses the threshold. The user's settings are −28.5 dBFS, Peak, and `autoFloorMargin` on.
   - Everything quieter before that point is muted at the −80 dB floor.
   - Because the gate sits upstream, the speech gate also hears the word late.
2. **The speech gate lookahead (60 ms) is shorter than the detector's decision time for soft starts.**

## 2. Changes

### 2.1 Noise Gate lookahead (new parameter, `NoiseGateNode`)

| Key | Type | Range | Node default | Basic / Advanced |
|---|---|---|---|---|
| `lookaheadMs` | float | `0–50 ms` | `0.0` (golden vectors stay byte-identical) | Basic segmented `Off / 5 / 10 / 20 / 40 ms`; Advanced slider `0–50 ms`, step `0.5` |

- **Algorithm**: a standard feed-forward lookahead gate [NG-1, NG-2, NG-3, NG-7].
  - The detector, sidechain filter, floor tracker and state machine keep running on the **undelayed** input.
  - The gain envelope multiplies the input **delayed by `D = round(lookaheadMs · fs / 1000)`** samples: `y[n] = x[n − D] · g[n]`.
  - So the gate is already open `D` samples before the first above-threshold sample reaches the output.
- **Tail protection**: with lookahead, the release would start `D` samples early relative to the delayed audio. The state machine therefore uses an effective hold of `hold + D` samples. This adds no audio delay.
- **Implementation**:
  - `CircularDelayLine` (existing `src/dsp_math`), pre-allocated in `__init__` at `MAX_LOOKAHEAD_MS`. No allocation in `m_process`.
  - `Gate_Run_Block` gets a `delayed_buf` scratch plus the delay line, and multiplies `delayed[:n] · gain[:n]`.
  - Changing `D` resets the delay line, as the compressor does.
- **Constants** (`GateConstants`):
  - `MIN_LOOKAHEAD_MS = 0.0`, `MAX_LOOKAHEAD_MS = 50.0`, `DEFAULT_LOOKAHEAD_MS = 0.0`;
  - the Basic choices (0, 5, 10, 20, 40) are `LOOKAHEAD_BASIC_MS` in `RaPanelGate.vue`;
  - `MSG_INVALID_LOOKAHEAD`.
- **Param key and telemetry**:
  - `GateParamKeys.LOOKAHEAD_MS = "lookaheadMs"`;
  - the `latency_samples` telemetry key, published like comp/limiter.
- **Config**:
  - `DefaultSettingsFactory` gate default **`20.0 ms`** (open question O1);
  - `SettingsValueDomainConstants` float range `0–50`.
- **Webapp**: `pipelineDefaults.ts`, `RaPanelGate` Basic/Advanced controls, a help entry `gate_lookahead`, and a node card row.
- **Correction to my earlier suggestion**: a Noise Gate lookahead **adds `D` ms** of delay. It cannot share the speech gate's delay without coupling the two nodes across the graph. That coupling would break node independence, so it is not proposed here.

### 2.2 Speech gate lookahead becomes a continuous range 20 ms – 4 s, default 120 ms

- **`SpeechGateConstants`**:
  - `MIN_LOOKAHEAD_MS = 20`, `MAX_LOOKAHEAD_MS = 250 → 4000`, `DEFAULT_LOOKAHEAD_MS = 60 → 120`;
  - `LOOKAHEAD_CHOICES_MS` removed;
  - `MSG_INVALID_LOOKAHEAD` reads "20–4000 ms".
- **Validation**: `SpeechGateParameterConfig.c_ParseLookahead` accepts any integer number of ms in `[20, 4000]` instead of the choice set.
  - The type stays `int`, so stored settings with 20/40/60/100/150/200/250 stay valid.
  - `SettingsValueDomainConstants` changes from enumerated to an integer range.
- **Memory**: the delay line is pre-allocated at 4 s (192 000 float32 samples, about 750 KB per node instance, including audition shadows). It is still allocated once at construction, never in the callback.
- **Presets**: conversation `120`, noisy_desk `120`, whisper_sensitive `200`, fast_ptt `60` ms.
  - Fastest-option rule: fast_ptt 60 + compressor 5 + limiter 5 = 70 ≤ 80 ms. The slider minimum is 20 ms.
  - With the Noise Gate the budget test also adds its lookahead: fast_ptt 60 + 5 + 5 + gate 0 (Off) = 70 ms.
- **Webapp (`RaPanelSpeechGate.vue`)**: Basic and Advanced both get a log-scaled slider from 20 ms to 4 s, reusing the onset-slider mapping, and the read-out switches to seconds above 1 s.
- **Other places**:
  - the node card fallback and `clarifications.ts` (`sgate_lookahead`: default 120 ms; longer means more delay; only clipped starts need more);
  - DSP spec, GUI §8.1, m13 plan table;
  - `test_fastest_lookaheads_sum_within_80ms` extended with the Noise Gate minimum.
- **PTT release alignment**: it already counts `L + releaseMs` down per block, so it works unchanged for long `L`.

## 3. Expected delay (default chain, wired headphones)

| Part | ms |
|---|---|
| Input | about 22 |
| Noise Gate | 20 |
| Speech gate | 120 |
| AEC dereverb | 11 |
| Limiter + compressor | 7 |
| Browser monitor | 16–32 |
| Output | about 10–40 |
| **Total** | **about 205–250** |

That exceeds the earlier 80–160 ms target. The user chose delay over clipped onsets (entry 013). The fastest settings still keep all lookaheads ≤ 80 ms.

## 4. Tests

- **New `tests/test_dsp/test_noise_gate_lookahead.py`**:
  - `D = 0` is byte-identical to the current output;
  - with `D = 20 ms` a ramped onset keeps ≥ 95 % of its first 10 ms of energy, whereas `D = 0` keeps < 50 %;
  - the tail is not cut with hold = 0 (effective hold `+D`);
  - out-of-range values are rejected;
  - `latency_samples` equals `D`.
- **Speech gate tests**:
  - default 120;
  - 75 and 300 now accepted, 10 and 5000 rejected;
  - presets 120/120/200/60;
  - a 4 s lookahead delays the output by exactly 192 000 samples;
  - budget test.
- **Other**: the config import domain test, the noise gate smoke test, and the golden vectors for the gate unchanged (`D = 0`). Then the full gate, docs sync and a server restart.

## 5. Research

All in `docs/dsp_research/noise_gate.md` (addendum 2026-12-08):

- [NG-1] Giannoulis, Massberg, Reiss, JAES 60(6) 2012, AES E-Library elib=16354. The previously cited DOI `10.17743/jaes.2012.0001` returns 404; it is also cited in `compressor_and_limiter.md` and `compressor_node_validation.md`.
- [NG-2] Zölzer, *DAFX* 2nd ed., [doi.org/10.1002/9781119991298](https://doi.org/10.1002/9781119991298) (verified).
- [NG-3] Reiss & McPherson, *Audio Effects*, [doi.org/10.1201/b17593](https://doi.org/10.1201/b17593) (verified).
- [NG-7] FabFilter Pro-G, [Time controls](https://www.fabfilter.com/help/pro-g/using/timecontrols): "Lookahead (often also called pre-open) … open up to 10 ms before the audio level actually exceeds the threshold" (verified).
- Evidence: offline replay of the user's take (§1).

## 6. Decisions (were open questions)

- **O1 → 20 ms**: Noise Gate lookahead default for the chain/webapp: **20 ms** (recommended; covers the 10–40 ms build-ups measured, except the slowest) or 10 ms (less delay). The node constant stays 0 for golden parity.
- **O2 → yes**: Apply to the user's saved settings now: gate `lookaheadMs = 20`, speech gate `lookaheadMs = 120`? (Recommended: yes.)
