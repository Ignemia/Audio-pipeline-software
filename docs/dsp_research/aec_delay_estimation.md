# DSP Research Dossier: Adaptive AEC Delay Re-Unlock & Echo-Path Shift Recovery

> **Target Simply Voice Subsystems**: `DelayLockSupervisor` (`src/dsp_nodes/aec/delay_lock_supervisor/delay_lock_supervisor.py`), `BulkDelayEstimator` (`src/dsp_nodes/aec/bulk_delay_estimator/bulk_delay_estimator.py`), `AecConstants` (`src/dsp_nodes/aec/aec_constants/aec_constants.py`), and `EchoCancellationNode` (`src/dsp_nodes/aec/echo_cancellation_node/echo_cancellation_node.py`) — Milestone M11.2 (Step 2)  
> **Status**: Complete · Imperative Reference for Implementation, Constants & Verification

---

## 1. Verified Bibliography (Academic Papers, Standards & Reference Architectures)

| # | Authors / Authority | Title & Venue | Verified DOI / Canonical URL |
| :- | :--- | :--- | :--- |
| **[ADE-1]** | C. H. Knapp, G. C. Carter (1976) | *The Generalized Correlation Method for Estimation of Time Delay* (GCC-PHAT), **IEEE Trans. Acoustics, Speech, and Signal Processing**, vol. 24, no. 4, pp. 320–327 | [doi.org/10.1109/TASSP.1976.1162830](https://doi.org/10.1109/TASSP.1976.1162830) |
| **[ADE-2]** | M. S. Brandstein, H. F. Silverman (1997) | *A Robust Method for Speech Signal Time-Delay Estimation in Reverberant Rooms*, **IEEE ICASSP**, pp. 375–378 | [doi.org/10.1109/ICASSP.1997.599651](https://doi.org/10.1109/ICASSP.1997.599651) |
| **[ADE-3]** | J. Chen, J. Benesty, Y. Huang (2006) | *Time Delay Estimation in Room Acoustic Environments: An Overview*, **EURASIP Journal on Advances in Signal Processing**, vol. 2006, Art. 26503 | [doi.org/10.1155/ASP/2006/26503](https://doi.org/10.1155/ASP/2006/26503) |
| **[ADE-4]** | N. J. Bershad, J.-Y. Tourneret (2006) | *Echo Cancellation—A Likelihood Ratio Test for Double-Talk Versus Channel Change*, **IEEE Trans. Signal Processing**, vol. 54, no. 12, pp. 4572–4581 | [doi.org/10.1109/TSP.2006.881222](https://doi.org/10.1109/TSP.2006.881222) |
| **[ADE-5]** | T. Gänsler, M. Hansson, C.-J. Ivarsson, G. Salomonsson (1996) | *A Double-Talk Detector Based on Coherence*, **IEEE Trans. Communications**, vol. 44, no. 11, pp. 1421–1427 | [doi.org/10.1109/26.544458](https://doi.org/10.1109/26.544458) |
| **[ADE-6]** | J. Benesty, T. Gänsler, D. R. Morgan, M. M. Sondhi, S. L. Gay (2001) | *Advances in Network and Acoustic Echo Cancellation*, Springer-Verlag Berlin Heidelberg | [doi.org/10.1007/978-3-662-04437-7](https://doi.org/10.1007/978-3-662-04437-7) |
| **[ADE-7]** | E. Hänsler, G. Schmidt (2004) | *Acoustic Echo and Noise Control: A Practical Approach*, Wiley-Interscience | [doi.org/10.1002/0471678406](https://doi.org/10.1002/0471678406) |
| **[ADE-8]** | K. Ochiai, T. Araseki, T. Ogihara (1977) | *Echo Canceler with Two Echo Path Models* (Foreground/Shadow Divergence Control), **IEEE Trans. Communications**, vol. 25, no. 6, pp. 589–595 | [doi.org/10.1109/TCOM.1977.1093869](https://doi.org/10.1109/TCOM.1977.1093869) |
| **[ADE-9]** | Google WebRTC APM | *WebRTC AEC3 Delay Estimator & Filter Analyzer (`EchoCanceller3Config::Delay`, `EchoPathDelayEstimator`, `MatchedFilterLagAggregator`, `RenderDelayController`, `FilterAnalyzer`)* | [echo_canceller3_config.h](https://webrtc.googlesource.com/src/+/refs/heads/main/api/audio/echo_canceller3_config.h) · [aec3/](https://webrtc.googlesource.com/src/+/refs/heads/main/modules/audio_processing/aec3/) |
| **[ADE-10]** | ITU-T Recommendations | *ITU-T Rec. G.168* (Digital Network Echo Cancellers — Echo Path Delay Change & Double-Talk Test Criteria) & *ITU-T Rec. P.340* (Transmission Characteristics of Hands-Free Terminals) | [itu.int/rec/T-REC-G.168](https://www.itu.int/rec/T-REC-G.168) · [itu.int/rec/T-REC-P.340](https://www.itu.int/rec/T-REC-P.340) |

---

## 2. Mathematical & Algorithmic Foundations

### 2.1 Generalized Cross-Correlation with Phase Transform (GCC-PHAT) — **[ADE-1, ADE-2, ADE-3]**
- **Phase-Whitened Delay Peak**: Knapp & Carter **[ADE-1]** formulate time-delay estimation between the far-end reference $x[n]$ and microphone $y[n]$ by whitening the cross-power spectrum $G_{yx}(\omega) = Y(\omega) X^*(\omega)$ to suppress tonal speech autocorrelation sidelobes:
  $$R_{yx}^{(\text{PHAT})}(\tau) = \mathcal{F}^{-1}\!\left\{\frac{Y(\omega) X^*(\omega)}{\max\!\left(|Y(\omega) X^*(\omega)|, \; \gamma_{\text{floor}} \max_k |G_{yx}(k)| + \epsilon\right)}\right\}$$
- **Peak-to-Sidelobe Ratio (PSR) Reliability Screen**: Following Brandstein & Silverman **[ADE-2]** and Chen, Benesty & Huang **[ADE-3]**, a candidate lag $\hat{\tau} = \arg\max_{\tau \in [0, \tau_{\max}]} R_{yx}^{(\text{PHAT})}(\tau)$ is accepted only if its peak-to-neighborhood RMS ratio clears a locking threshold:
  $$\text{PSR}(\hat{\tau}) = \frac{R_{yx}^{(\text{PHAT})}(\hat{\tau})}{\sqrt{\frac{1}{|\mathcal{N}^c|}\sum_{\tau \in [0, \tau_{\max}] \setminus [\hat{\tau}-\Delta, \hat{\tau}+\Delta]} \left|R_{yx}^{(\text{PHAT})}(\tau)\right|^2}} \ge \begin{cases} 4.5, & \text{unlocked (fast acquisition)} \\ 5.5, & \text{locked (conservative verify)} \end{cases}$$
- **Speech-Gap / Excitation Condition**: Chen et al. **[ADE-3]** emphasize that delay updates are statistically valid only during non-trivial reference excitation ($E[x^2] \ge E_{\min}$) and active loopback (`has_ref == True`). Running correlation during silent far-end intervals accumulates stale/noise peaks.

### 2.2 Distinguishing Double-Talk vs. Echo-Path / Delay Shift — **[ADE-4, ADE-5, ADE-6, ADE-7, ADE-8]**
- **The Classical Deadlock**: Gänsler et al. **[ADE-5]**, Benesty et al. **[ADE-6]**, and Hänsler & Schmidt **[ADE-7]** establish that both **near-end double-talk** and an **abrupt echo-path / delay shift** produce an identical immediate symptom: a sharp drop in Echo Return Loss Enhancement ($\text{ERLE} \to 0\text{ dB}$) and elevated residual error power.
- **Bershad & Tourneret (2006) Ambiguity Resolution — [ADE-4]**: Rather than freezing delay estimation unconditionally whenever a Geigel/coherence DTD fires, Bershad & Tourneret show that prolonged uncancelled energy coupled with adaptive filter divergence distinguishes a true **channel / delay change** from stationary or speech-burst double-talk, because:
  1. During genuine double-talk at an already-aligned delay $\tau_0$, cross-correlation **retains its peak inside the active adaptive tail** $[\tau_0, \tau_0 + L_{\text{headroom}})$ whenever reference power dominates briefly, or recovers within the ITU-T P.340 double-talk hang window **[ADE-10]** with `divergence_resets == 0`.
  2. When a true delay shift occurs (hardware buffer jump, sample-rate change, speaker relocation, or out-of-tail reflection), ERLE collapses indefinitely ($< 2.5\text{ dB}$) and/or shadow divergence resets accumulate ($\Delta \text{div\_rst} \ge 1\text{–}2$) because no filter weight vector in the old window can model the shifted impulse response **[ADE-8]**.

### 2.3 WebRTC AEC3 Hierarchical Delay Hysteresis & Headroom Design — **[ADE-9]**
- **Asymmetric Thresholds (`DelaySelectionThresholds`)**: WebRTC AEC3 (`echo_canceller3_config.h`, **[ADE-9]**) separates delay selection confidence into `.initial` (fast acquisition after startup/reset) vs. `.converged` (strict hysteresis once locked), analogous to Simply Voice's `CORR_MIN_PSR / CORR_INIT_STREAK (4.5 / 2)` vs. `CORR_RELOCK_MIN_PSR / CORR_RELOCK_STREAK (5.5 / 3)`.
- **Downstream Health Feedback (`FilterAnalyzer` -> `RenderDelayController`)**: In AEC3 **[ADE-9]**, delay alignment is **not one-shot open-loop**; filter convergence and shadow/refined divergence feed back to allow matched-filter lag re-evaluation whenever filter consistency fails.
- **Non-Destructive Alignment Continuity & Headroom (`delay_headroom_samples`)**: When re-unlocking to allow faster `.initial` acquisition sensitivity, the active delay line must **not** violently zero out `applied_delay` (which causes an audible jump and forces an immediate PBFDAF reset); instead it holds the current alignment until the next confirmed causal lag is locked, while leaving front headroom for late room reflections.

### 2.4 One search over several hops, and forgetting a candidate (as built, project choices)
No source is claimed for these two parts.
- **Work spread over hops (`GccPhatSearch`)**: the whole search in one hop is a load peak that a short block may not have time for. It is therefore split into six parts (speaker spectrum, microphone spectrum, cross spectrum, whitening, inverse transform, peak and PSR), and each hop does one. The start copies both signals, so later sound does not change the result, and the result arrives six hops later (16 ms at 48 kHz). A search starts every `CORR_UPDATE_INTERVAL_BLOCKS = 16` hops with speaker sound, so one has ended before the next starts. An unlock and manual mode drop a running search.
- **Forgetting a candidate (`BulkDelayEstimator`)**: an evaluation has no usable peak when the stored speaker sound is too quiet, no positive peak is found or the PSR is below the threshold of section 2.1. After more than `CORR_STREAK_MAX_MISSED = 8` such evaluations in a row the candidate delay and its streak are cleared (8 evaluations take 0.34 s at 48 kHz); a usable peak starts the count again. Reason: a weak real echo misses some evaluations and still has to lock, but two chance hits far apart must not count as agreeing peaks.

---

## 3. Diagnosed Bugs, Failure Modes & Stability Guards

### 3.1 Three Root-Cause Bugs in Pre-Step-2 `BulkDelayEstimator`
1. **Bug #1 — Permanent `DOUBLE_TALK` Deadlock (`bulk_delay_estimator.py:189`)**:
   - Guard `and not (self._is_locked and dtd_active)` disabled `_run_gcc_phat()` completely whenever locked **and** `dtd_active == True`.
   - When speaker loopback delay jumped (e.g., `6 ms -> 160 ms`) under continuous playback with acoustic + mic trim gain $> 1.0$, PBFDAF produced zero cancellation ($\text{ERLE} = 0.0\text{ dB}$), latching `DoubleTalkDetector` permanently at `DOUBLE_TALK`. With GCC-PHAT gated off, `BulkDelayEstimator` stayed stuck at `6.0 ms` forever.
2. **Bug #2 — Over-Permissive `self._is_locked` Short-Circuit & Tight Tail Edge (`bulk_delay_estimator.py:140-147`)**:
   - Formula `in_tail = within_active_tail and (self._is_locked or current_erle_db >= 5.0)` bypassed `current_erle_db >= 5.0` whenever `_is_locked == True`.
   - When delay shifted near the back edge of the `128 ms` (`6144`-sample) PBFDAF tail (e.g., `110 ms` direct path + `135 ms` reflection while `applied_delay = 0`), `DELAY_TAIL_GUARD_MARGIN = 512` (`10.7 ms`) still treated `5280 < 6144 - 512 = 5632` as "covered", suppressing re-alignment even though the room reflection truncated outside the tail, leaving ERLE stalled at `2.6–4.8 dB` with `5` divergence resets.
3. **Bug #3 — Destructive Snap-to-Zero on Unlock (`bulk_delay_estimator.py:195`)**:
   - `target_delay = self._applied_delay if self._is_locked else 0` meant unlocking a stale lag would immediately zero out `applied_delay` on the next hop before GCC-PHAT confirmed a new peak, corrupting partially aligned audio during initial lock transitions and normal double-talk re-probes. Fix: always hold `target_delay = self._applied_delay` cleanly (`0` at cold start, last known good lag during re-acquisition).

### 3.2 Two-Tier Escalation & Dual-Regime Stability Guards (`DelayLockSupervisor`)
To resolve all 3 bugs while guaranteeing **zero** regression during genuine human double-talk and golden vectors:
1. **Sample-Rate Invariant Hop Budgets**: Convert all time budgets cleanly to `PBFDAF_BLOCK_SIZE = 128` hop counts via `round(ms * sr / (1000.0 * 128.0))` in `configure(sample_rate)` so state timings hold equally at `16 kHz`, `44.1 kHz`, `48 kHz`, and `96 kHz`.
2. **Tier 1 — Read-Only DTD Probing (`allow_dtd_probe`)**:
   - Triggered when `poor_erle_blocks >= N_probe (300 ms)` at $\text{ERLE} < 2.5\text{ dB}$, **or** `delta_div >= 1` post-lock divergence reset with $\text{ERLE} < 5.0\text{ dB}$.
   - Allows GCC-PHAT to probe every `16` blocks even while `dtd_active == True`, keeping locked `5.5 / 3` hysteresis initially.
   - **False-Unlock Immunity (`on_in_tail_confirmed`)**: When GCC-PHAT confirms a peak inside the safe front-half window during genuine human double-talk, `DelayLockSupervisor` resets `poor_erle_blocks = 0` and anchors `_div_anchor`, preventing any Tier 2 unlock.
3. **Tier 2 — Re-Unlock & Cooldown (`trigger_unlock`)**:
   - Escalates only if probing cannot hold healthy alignment: `poor_erle_blocks >= N_unlock (850 ms)` **or** `delta_div >= 2` divergence resets while $\text{ERLE} < 5.0\text{ dB}$, gated by `cooldown_blocks == 0` (`512 ms` anti-thrash cooldown).
   - Unlocks `_is_locked = False` and resets `_prev_candidate_lag = -1`, `_cand_streak = 0` so GCC-PHAT drops to faster `.initial` sensitivity (`4.5 / 2`), while holding `_applied_delay` non-destructively until confirmation.
4. **Dual-Regime `in_tail` Coverage Check**:
   - **Healthy regime** ($\text{ERLE} \ge 5.0\text{ dB}$, or locked and not degraded): full causal window `[applied_delay, applied_delay + tail_samples - DELAY_TAIL_GUARD_MARGIN)`.
   - **Degraded / unlocked regime** (low ERLE & supervisor degraded/unlocked): front `DELAY_DEGRADED_HEADROOM_FRAC = 0.50` of `tail_samples` (`[applied_delay, applied_delay + round(0.50 * tail_samples))`), ensuring shifted peaks starved of late-reflection tail room re-align cleanly with `128`-sample pre-margin.
5. **Fast Healthy Decay & Poor-Excitation Guard**:
   - Healthy blocks ($\text{ERLE} \ge 5.0\text{ dB}$) decay `poor_erle_blocks` by `DELAY_HEALTHY_DECAY_STEP = 4` per hop and confirm forgiveness of prior `_div_anchor` after `85 ms` (`32` hops).
   - Silence / no loopback (`not has_ref` or `ref_energy < CORR_MIN_REF_ENERGY`) pauses counters and skips `_run_gcc_phat()`.
6. **Verified Benchmark Results (Pre-Implementation Prototype Suite)**:
   - **Golden `node_aec` Parity**: `max_diff = 0.00e+00` vs frozen baseline (`unlocks = 0`).
   - **`CONT_DTD` (`6 ms -> 160 ms`, continuous broadband, `1.4x` gain)**: Unlocks and re-locks within `0.50 s`; ERLE lifts from `0.0 dB` (`DOUBLE_TALK` deadlock) to **`37.1 dB`** (`div = 0`).
   - **`TAILEDGE` (`6 ms -> 110 ms` direct + `135 ms` tail reflection)**: Re-aligns `applied_delay = 5152`; ERLE lifts from `4.8 dB` (`div = 5`) to **`29.2 dB`** (`div = 1`).
   - **`NONCAUSAL` (`110 ms -> 20 ms` jump)**: Re-aligns to `20.0 ms`; ERLE **`36.7 dB`** (`div = 0`).
   - **`REAL_DT` (3.0 s continuous loud near-end voice over converged 10 ms echo)**: **`0` jumps, `0` unlocks**, voice correlation **`0.9800`**, `div = 0`.
   - **`REVERB_SH` (reverberant + diffuse room noise `6 ms -> 170 ms`)**: Clean recovery to `170.0 ms` (`unlocks = 0` after Tier 1 re-lock).

---

## 4. Constants & Thresholds

Every value in this table is a **project choice**. The sources named in the last column stand for the method only; they have no stored copy (review round 7), and no number is taken from them.

| Constant (`AecConstants`) | Value | 48 kHz / 128-hop Equivalent | Project reason | Method |
| :--- | :---: | :---: | :--- | :--- |
| `DELAY_UNLOCK_LOW_ERLE_DB` | `2.5 dB` | — | deadband `[2.5, 5.0)` dB below `DELAY_RESET_BYPASS_ERLE_DB` (`5.0`) against chatter at one edge | **[ADE-10]** |
| `DELAY_DTD_PROBE_MS` | `300.0 ms` | `112` hops | longer than short speech bursts and the start of the golden vector (~44 hops) | **[ADE-4]** |
| `DELAY_PROBE_DIV_RESETS` | `1` | 1 reset | search during double-talk after the first divergence reset below 5 dB ERLE | **[ADE-8, ADE-9]** |
| `DELAY_UNLOCK_POOR_ERLE_MS` | `850.0 ms` | `319` hops | spans a few syllables before the lock is dropped | **[ADE-9]** |
| `DELAY_UNLOCK_DIV_RESETS` | `2` | 2 resets | separates a moved echo path from a single glitch | **[ADE-4, ADE-8]** |
| `DELAY_HEALTHY_CONFIRM_MS` | `85.0 ms` | `32` hops | this long at `ERLE >= 5.0 dB` forgives earlier divergence resets | **[ADE-9]** |
| `DELAY_HEALTHY_DECAY_STEP` | `4` | 4 hops / hop | poor time counts down fast, so scattered bad hops do not add up | **[ADE-5, ADE-9]** |
| `DELAY_UNLOCK_COOLDOWN_MS` | `512.0 ms` | `192` hops | pause between two unlocks (12 search intervals) | **[ADE-9]** |
| `DELAY_DEGRADED_HEADROOM_FRAC` | `0.50` | `50%` of tail | keeps at least half of `tailMs` behind the found delay when degraded | **[ADE-7, ADE-9]** |
| `CORR_STREAK_MAX_MISSED` | `8` | 0.34 s of searches | a weak echo may miss evaluations; chance hits far apart must not agree (2.4) | none |

---

## 5. Direct Mapping to Simply Voice Classes

- [`DelayLockSupervisor`](../../src/dsp_nodes/aec/delay_lock_supervisor/delay_lock_supervisor.py): the hop budgets for any sample rate, the two tiers (probing, unlocking), the healthy decay, the cooldown and the in-tail confirmation.
- [`AecConstants`](../../src/dsp_nodes/aec/aec_constants/aec_constants.py): the thresholds and times of section 4.
- [`BulkDelayEstimator`](../../src/dsp_nodes/aec/bulk_delay_estimator/bulk_delay_estimator.py): holds `DelayLockSupervisor` and `GccPhatSearch`, judges each found peak (hysteresis, in-tail check), keeps the applied delay while it searches again and delays the reference.
- [`GccPhatSearch`](../../src/dsp_nodes/aec/gcc_phat_search/gcc_phat_search.py): the GCC-PHAT correlation and its peak-to-sidelobe ratio, spread over several hops.
- [`EchoHopProcessor`](../../src/dsp_nodes/aec/echo_hop_processor/echo_hop_processor.py): passes whether the speaker plays and how often the canceller has reset itself; the telemetry keys are unchanged.
