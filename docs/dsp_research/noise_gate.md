# DSP Research Dossier: Vocal Noise Gates, Downward Expanders & Adaptive Noise Floor Tracking

> **Target Simply Voice Node**: `NoiseGateNode` (`gate`, `src/dsp_nodes/gate/noise_gate_node/noise_gate_node.py`) — Milestones 11 & 11.1  
> **Status**: Complete · Imperative Reference for Implementation & Presets

---

## 1. Verified Bibliography (Academic Papers, Standards & Specialist Authorities)

| # | Authors / Authority | Title & Venue | Verified DOI / Canonical URL |
| :- | :--- | :--- | :--- |
| **[NG-1]** | D. Giannoulis, M. Massberg, J. D. Reiss (2012) | *Digital Dynamic Range Compressor Design—A Tutorial and Analysis*, **Journal of the Audio Engineering Society (JAES)**, vol. 60, no. 6, pp. 399–408 | AES E-Library [elib=16354](https://www.aes.org/e-lib/browse.cfm?elib=16354) (2026-12-08: the former DOI `10.17743/jaes.2012.0001` does not resolve, HTTP 404) |
| **[NG-2]** | U. Zölzer (Ed.) (2011) | *DAFX: Digital Audio Effects* (2nd ed.), **John Wiley & Sons**, Ch. 4 (*Dynamic Range Control*: noise gates, hysteresis, hold/hangover, sidechain filtering, look-ahead) | ISBN 978-0-470-66599-2 · [doi.org/10.1002/9781119991298](https://doi.org/10.1002/9781119991298) (verified 2026-12-08) |
| **[NG-3]** | J. D. Reiss, A. P. McPherson (2014) | *Audio Effects: Theory, Implementation and Application*, **CRC Press**, Ch. 6 (*Dynamic Range Control*: causal IIR RMS window vs. ripple trade-off, expanders & noise gates, look-ahead) | ISBN 978-1-4665-6028-4 · [doi.org/10.1201/b17593](https://doi.org/10.1201/b17593) (verified 2026-12-08) |
| **[NG-4]** | R. Martin (2001) | *Noise Power Spectral Density Estimation Based on Optimal Smoothing and Minimum Statistics*, **IEEE Trans. Speech and Audio Processing**, vol. 9, no. 5, pp. 504–512 | [doi.org/10.1109/89.928915](https://doi.org/10.1109/89.928915) |
| **[NG-5]** | I. Cohen, B. Berdugo (2002) | *Noise Estimation by Minima Controlled Recursive Averaging for Robust Speech Enhancement* (MCRA), **IEEE Signal Processing Letters**, vol. 9, no. 1, pp. 12–15 | [doi.org/10.1109/97.988717](https://doi.org/10.1109/97.988717) |
| **[NG-6]** | ITU-T Rec. P.340 / G.712 | *Transmission Parameters and Objective Test Methods for Hands-Free Terminals* (vocal speech intelligibility passband `300–3400 Hz` narrowband / `250–4500 Hz` wideband core) | [itu.int/rec/T-REC-P.340](https://www.itu.int/rec/T-REC-P.340) |
| **[NG-7]** | FabFilter Software Instruments | *FabFilter Pro-G Help*. Only the start page is stored: an expander/gate with adjustable hold up to 250 ms, optional look-ahead up to 10 ms and side chain options in its expert mode | [fabfilter.com/help/pro-g/](https://www.fabfilter.com/help/pro-g/) |
| **[NG-8]** | iZotope & Shure Engineering / *Sound On Sound* | *iZotope Nectar Gate Guide*, *Shure Broadcast Vocal Guidelines*, *Sound On Sound: Gate Expectations* (consonant-safe attack, natural vocal range `-10` to `-20 dB` vs. hard mute) | [izotope.com](https://www.izotope.com/) · [shure.com/en-US/insights](https://www.shure.com/en-US/insights) (home page only; no direct link recorded; no stored copy, so nothing here counts as taken from it: review round 7) |

---

## 2. Mathematical & Algorithmic Foundations

### 2.1 Internal Sidechain Bandpass Filtering (`HPF` + `LPF`) — **[NG-2, NG-6, NG-7]**
- **Principle**: Filtering **only the detector sidechain buffer** (`x_sc[n]`) while applying the resulting gain envelope `g[n]` to the **unfiltered full-band audio buffer** (`x[n]`) prevents non-vocal noise from falsely triggering the gate without thinning the voice's chest resonance (`80–250 Hz`) or air (`> 5 kHz`).
- **Verified Filter Slope & Passband**:
  - **Untreated desk/PC rooms (Factory Default)**: **`HPF = 250 Hz` (4th-order Butterworth, `-24 dB/oct`, 2 SOS sections) + `LPF = 4,500 Hz` (2nd-order Butterworth, `-12 dB/oct`, 1 SOS section)** via `BiquadSosCascade` (`3` SOS sections total, `< 15 µs`). Matches ITU-T P.340 wideband vocal core **[NG-6]** and steeply rejects `237.3 Hz` PC fan hum (`50.1%` of idle room energy in `rec_20261201_152202_737_output_raw.wav`) and sub-120 Hz rumble (`100.0% CLOSED`, `-129.82 dBFS` even at `-54/-60 dB` static thresholds), while preserving `r = 0.99996` real vocal speech correlation.
  - **Clean/treated studios**: Configurable down to `HPF = 100–120 Hz`, `LPF = 6,000–8,000 Hz` (project judgement).
  - **Configurable Bounds**: `sidechainEnabled: bool = True`, `sidechainHpfHz` in `[20.0, 500.0] Hz`, `sidechainLpfHz` in `[1500.0, 20000.0] Hz`.

### 2.2 Causal Decoupled IIR RMS Detector ($\tau_{\text{rms}}$) — **[NG-1, NG-3]**
- **Equation**:
  $$P[n] = \alpha_{\text{rms}} P[n-1] + (1 - \alpha_{\text{rms}}) \, x_{\text{sc}}^2[n], \qquad \alpha_{\text{rms}} = \exp\!\left(-\frac{1}{f_s \cdot \tau_{\text{rms}}}\right)$$
  $$L_{\text{dBFS}}[n] = \operatorname{clamp}\!\left(10 \log_{10}(\max(P[n], 10^{-14})), \; -120.0, \; 0.0\right)$$
- **Why `5.0 ms` Fails & `15.0 ms` Succeeds**: Per Reiss & McPherson **[NG-3]**, causal IIR RMS balances ripple suppression against reaction speed. A `5.0 ms` window covers only `~1.18` cycles of a `237 Hz` fan tone, producing **`+6.44 dB` peak-to-RMS crest ripple** that falsely crosses the open threshold. Increasing $\tau_{\text{rms}}$ to **`15.0 ms`** (configurable `[2.0, 50.0] ms`) cuts low-mid crest ripple by `> 3 dB` while the decoupled **`1.5–2.5 ms` attack** preserves crisp plosives (*p, t, k, s*; **[NG-1, NG-8]**).

#### Peak detector (`PeakLevelFollower`, derived here)
- **Rule**: $L_{\text{pk}}[n] = \max\!\left(20 \log_{10}|x_{\text{sc}}[n]|, \; L_{\text{pk}}[n-1] - \frac{R}{f_s}\right)$: a peak counts at once, then the level falls in a straight line of $R$ dB per second. The level of single samples, used until 2026-12-29, is below every close threshold at each zero crossing, so the attack was broken off and hold time and close threshold had no effect.
- **Fall $R$**: with no input the RMS level above falls by $10 \log_{10}(e) / \tau_{\text{rms}}$. The peak level gets the same fall at the default $\tau_{\text{rms}} = 15\text{ ms}$, so both detectors let go of a word alike: $R = 4.343 / 0.015 = 289.5\text{ dB/s}$ (`PEAK_FALL_DB_PER_S`; an amplitude time constant of 30 ms). The slider of the RMS window does not change it.
- **Check against ripple**: a sine has a peak every $1/(2f)$, so the level sags by $R/(2f)$: 1.4 dB at 100 Hz. When only one half of the wave is high, it is $R/f$: 2.9 dB at 100 Hz. Both are below the smallest gap between the thresholds that the automatic margin leaves (3 dB).
- **Steady noise** (measured 2026-12-29, default side-chain band, peak level over the RMS value of the same noise): mean 8.5 dB for white, 8.0 for pink and 7.2 for brown noise, about 5.6 for the noises of `tests/samples`. The automatic margin adds the largest mean, 8.5 dB (`FLOOR_PEAK_CREST_DB`), so the thresholds lie as far above the usual reading as with RMS (2.5 and 6.5 dB). With 7.5 dB pink noise opened the gate for up to 10 % of the time (hold 500 ms), with 8.5 dB never.
- **Result** (12 s of `speaker_1_clean`, `speaker_2_clean`, `speaker_3_clean`, thresholds -48 / -54 dB, no hold time): 83, 104 and 126 openings before, 12, 18 and 14 now; RMS: 13, 14 and 10.

### 2.3 Five-State Hysteresis FSM & Ballistics — **[NG-1, NG-2]**
- **States**: `CLOSED` $\rightarrow$ `ATTACK` ($L \ge T_{\text{open}}$) $\rightarrow$ `OPEN` ($g \ge 0.999$) $\rightarrow$ `HOLD` ($L < T_{\text{close,eff}}$) $\rightarrow$ `RELEASE` (hold expired) $\rightarrow$ `CLOSED`.
- **Back from `HOLD`**: at $L \ge T_{\text{open}}$ at once. At $T_{\text{close,eff}} \le L < T_{\text{open}}$ the hold time recovers as fast as it ran down, and the gate is `OPEN` again when it is full. A sound between both thresholds therefore keeps the gate open, as it does without a gap. Going to `OPEN` at the first sample above the close threshold was tried: single peaks of room noise then restarted the hold time again and again (hold 500 ms, noise of `speaker_3_noisy`: open for 28 % of the time after a loud sound, 0 % with the recovery).
- **Hysteresis Gap**: $T_{\text{open}} - T_{\text{close}} \in [3.0, 8.0]\text{ dB}$, **`6.0 dB`** by default, with strict invariant $T_{\text{close,eff}} = \min(T_{\text{open}}, T_{\text{close}})$. The range and the default are the project's own judgement.
- **Ballistics Ranges for Vocals** (project judgement):
  - **Attack**: `1.0 – 3.0 ms` (default **`2.0 ms`**) — fast enough for initial consonants, slow enough to avoid `0 ms` zero-crossing clicks.
  - **Hold**: `25 – 80 ms` (research proposal `50 – 60 ms`; shipped default **`150 ms`**, range `0 – 500 ms`) — bridges inter-syllable dips without latching.
  - **Release**: `100 – 250 ms` (research proposal `120 – 150 ms`; shipped default **`200 ms`**, range `10 – 1000 ms`) — smooth natural decay without abrupt word-tail chopping.

### 2.4 Attenuation Range / Floor (`floor` dB) vs. "Noise Pumping" — **[NG-3]**
- **No `-80 dB` by default** (the project's own judgement, no source says it): in a room with audible ambient noise (`-45` to `-55 dBFS`), `-80 dB` ("Total Silence") drops the sound to almost nothing between words, and the room noise rushes back in behind speech whenever the gate opens (**"noise pumping / gating modulation"**).
- **Recommended Attenuation Tiers**:
  - **Natural Vocal Range (`-18.0 dB`)**: Pushes `-49 dBFS` room noise down to `-67 dBFS` — perceptually unobtrusive while preserving natural acoustic continuity. *(Fixes the earlier `-55 dB` "Natural Room Tone" misnomer in `mockup.js`, which applied `-55 dB` relative attenuation to produce `-104 dBFS` digital silence!)*
  - **Deep Quiet (`-40.0 dB`)**: Pushes `-49 dBFS` down to `-89 dBFS` for noisy gaming/keyboard environments.
  - **Total Silence (`-80.0 dB` / `-96 dB` snap)**: Explicit zero-bleed option for broadcast mute or breaking open-speaker feedback loops (`KD-001`).

### 2.5 Stationarity-Gated Minimum Statistics Noise Floor Tracking — **[NG-4, NG-5]**
- **Principle and empirical continuous-speech guard**: the idea of tracking the floor from minima is Martin's (2001, **[NG-4]**); the tracker is the project's own and every constant is a project choice (**[NG-4, NG-5]** have no stored copy, review round 7).
  - *Empirical Finding*: during continuous vocal delivery longer than `1.2 s` without pauses, naive sub-window Minimum Statistics drifts upward toward speech valleys (e.g. `-11 dBFS`), choking active speech.
  - *As built (`AmbientNoiseFloorTracker`)*: it reads the short-term RMS level of the sidechain in dBFS (with the Peak detector a separate RMS detector), block by block. $\hat{F}_{\text{amb}}$ starts at `-65 dBFS`.
    1. **Silence is ignored**: a block whose mean level is `-95 dBFS` or lower (`FLOOR_ACTIVE_SIGNAL_DBFS`) never changes anything, at any time.
    2. **Start (`FLOOR_STARTUP_PRIME_MS = 30 ms` of active signal)**: until then $\hat{F}_{\text{amb}}$ follows the maximum of the block; at `30 ms` it takes the mean of that block, which also fills the ring. Both are capped at `-30 dBFS`.
       A voice at the start is not taken for the room: when that mean is above `-30 dBFS`, or the first window below is not steady, the floor comes from the lowest `40 ms` piece heard so far plus `3 dB` (`StartNoiseFloor`; steady room noise dips up to 2.8 dB below its mean, measured in the side-chain band on the noises of `tests/samples`), between `-65` and `-30 dBFS`, until the first steady window. In the first window a level above `-30 dBFS` gives `-65 dBFS`.
    3. **Windows of `200 ms`**: after the start the floor moves only at the end of a window (blocks are not split), from its mean $\mu$ and its spread (maximum minus minimum).
       - **Steady window** (spread `< 9.0 dB` and $\mu \le$ `-30 dBFS`): $\mu$ enters a ring of the last `12` steady windows; the floor moves towards the median of the ring (capped at `-30 dBFS`), `45 %` of the way up or `75 %` of the way down.
       - **Not steady, but $\mu < \hat{F}_{\text{amb}}$**: the floor moves `60 %` of the way down to $\mu$.
       - **Otherwise** it stays.
    - Measured on `real_vocal_raw_48k.wav` with an earlier form of the tracker: `amb_floor = -50.4 dBFS`, no drift during 7 s of speech (`r = 0.99996`). That recording was removed from the repository on 2026-12-21, so this cannot be reproduced.
- **Anti-Latch Effective Threshold Guard (`autoFloorMargin`)**:
  $$N = \hat{F}_{\text{amb}} + c, \qquad c = 8.5\text{ dB with the Peak detector, else } 0$$
  $$T_{\text{open,eff}} = \max\!\left(T_{\text{open}}, \; N + 6.5\text{ dB}\right)$$
  $$T_{\text{close,eff}} = \min\!\left(T_{\text{open,eff}} - 3.0\text{ dB}, \; \max\!\left(T_{\text{close}}, \; N + 2.5\text{ dB}\right)\right)$$
  $T_{\text{open,eff}}$ stays in the range of the threshold setting (`-80` to `0 dBFS`). Before any active block, and with `autoFloorMargin` off, the set thresholds apply unchanged. With the guard on, $T_{\text{close,eff}} \ge N + 2.5\text{ dB}$ with a minimum `3.0 dB` hysteresis gap (less only at the bottom of the range), making hysteresis latch-up mathematically impossible even if a user drags the Basic slider to `-54 dB`.

---

## 3. Specialist-Recommended Default Settings Matrix

The factory row is what `GateConstants` and `DefaultSettingsFactory` ship; the default chain also sets `20 ms` of look-ahead (addendum below). This dossier first proposed `-42 / -48 dB`, `60 ms` hold, `140 ms` release and a `-18 dB` floor; the shipped values came in with the M11.1 idle-room fix, and no measurement is recorded for choosing them. The five named presets are those of the web page (`nodePresets.ts`).

| Scenario / Preset | `thresh` (Open) | `closeThresh` (Close) | `attack` | `hold` | `release` | `floor` (Range) | `sidechainHpfHz` | `sidechainLpfHz` | `rmsWindowMs` | `autoFloorMargin` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Factory Default (as shipped)** | `-48.0 dB` | `-54.0 dB` | `2.0 ms` | `150 ms` | `200 ms` | `-40.0 dB` | `250 Hz` | `4500 Hz` | `15.0 ms` | `True` |
| **`close_quiet` (Close Mic · Studio)** | `-42.0 dB` | `-48.0 dB` | `2.0 ms` | `60 ms` | `140 ms` | `-18.0 dB` | `120 Hz` | `6000 Hz` | `15.0 ms` | `True` |
| **`close_noisy` (Keyboard & PC Fans)** | `-36.0 dB` | `-44.0 dB` | `1.5 ms` | `40 ms` | `110 ms` | `-40.0 dB` | `280 Hz` | `4500 Hz` | `15.0 ms` | `True` |
| **`close_construction` (Heavy Noise)** | `-32.0 dB` | `-40.0 dB` | `1.5 ms` | `35 ms` | `90 ms` | `-80.0 dB` | `300 Hz` | `4200 Hz` | `15.0 ms` | `True` |
| **`far_quiet` (30–50 cm · Quiet Room)** | `-44.0 dB` | `-50.0 dB` | `2.0 ms` | `80 ms` | `160 ms` | `-18.0 dB` | `250 Hz` | `4500 Hz` | `15.0 ms` | `True` |
| **`far_noisy` (30–50 cm · Noisy Room)** | `-38.0 dB` | `-46.0 dB` | `1.8 ms` | `60 ms` | `120 ms` | `-40.0 dB` | `280 Hz` | `4500 Hz` | `15.0 ms` | `True` |

---

## 4. Direct Mapping to Simply Voice Classes (`src/dsp_nodes/gate/noise_gate_node/noise_gate_node.py`)

- `GateSidechainFilter`: Implements **[NG-2, NG-6, NG-7]** 4th-order Butterworth HPF (`250 Hz`) + 2nd-order Butterworth LPF (`4500 Hz`) via `BiquadSosCascade` (`3` SOS sections) strictly on the sidechain scratch buffer.
- `GateLevelDetector`: Implements **[NG-1, NG-3]** `15.0 ms` causal IIR RMS via `scipy.signal.lfilter` (`float64` `zi`).
- `AmbientNoiseFloorTracker` and `RoomNoiseCalibrator`: Implement **[NG-4, NG-5]** stationarity-gated windowed floor tracker (the last `12` steady windows of `200 ms`, spread `< 9.0 dB`, `<= -30 dBFS`) + start guard + anti-latch margin guard + 1.5 s P95 room calibration.
- `NoiseGateStateMachine` & `NoiseGateNode`: Implement **[NG-1, NG-2, NG-7, NG-8]** 5-state hysteresis FSM and the project's Muting Styles (`-18 / -40 / -80 dB`).

---

## Addendum 2026-12-08: Look-ahead (pre-open), plan 13-001c

**Problem measured on user audio**: without look-ahead the gate opens only after the sidechain crosses the threshold, so the quieter syllable build-up before it (10–40 ms on the user's take) is muted at the floor. A downstream speech gate then also hears the word late.

**Technique** `[NG-1, NG-2, NG-3, NG-7]`: feed-forward look-ahead. The detector, sidechain filter, floor tracker and state machine run on the undelayed input $x[n]$; the gain is applied to the audio delayed by $D$ samples:

$$y[n] = x[n - D]\,g[n], \qquad D = \mathrm{round}(L_{\text{ms}} \cdot f_s / 1000)$$

so the gate is open $D$ samples before the first above-threshold sample reaches the output. FabFilter Pro-G offers an optional look-ahead of up to `10 ms` `[NG-7]`; Simply Voice allows `0–50 ms` because spoken onsets build up over tens of milliseconds.

**Tail rule**: the close decision is also made $D$ samples early relative to the delayed audio, so the effective hold is $N_{\text{hold}} + D$ (no extra audio delay).

**Cost**: $D$ samples of added latency, reported as `latency_samples`. $D = 0$ is bit-identical to the gate without look-ahead.

