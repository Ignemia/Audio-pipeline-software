# DSP Research Dossier Addendum: `CompressorNode` Numerical Validation (`Task 12-001`)

> **Target**: `src/dsp_nodes/compressor/` (`CompressorNode`, `SoftKneeGainComputer`, `CompressorBallisticsSmoother`, `CompressorSidechainFilter`, `CompressorLevelDetector`, `CompressorMacroMapper`)
> **Parent Dossier**: [`compressor_and_limiter.md`](./compressor_and_limiter.md) (equations §3, presets §7, mapping §8) · **Primitives**: [`dynamics_primitives.md`](./dynamics_primitives.md)
> **Status**: Complete — every equation the node implements was prototyped in Python 3.12 (`numpy` / `scipy`, 48 kHz) and benchmarked before implementation. Prototype source: session scratch script `comp_proto.py` (not shipped).

This addendum does **not** replace the parent dossier. It records what was empirically confirmed, and **three corrections** the implementation must apply.

---

## 1. Bibliography (additions to parent `[CL-*]` / `[DP-*]` references)

All equations remain governed by `[CL-1]` Giannoulis, Massberg & Reiss (2012) *Digital Dynamic Range Compressor Design — A Tutorial and Analysis*, JAES 60(6):399–408 (soft knee §3.4, log-domain ballistics §3.5), `[CL-7]`/`[CL-14]` (parallel-RC program-dependent release), and `[DP-1]` ITU-R BS.1770 (K-weighting for LUFS telemetry, already implemented as `KWeightingLoudnessMeter`). No new external source was introduced.

---

## 2. Confirmed Results (reproducible with the parent-dossier equations)

| # | Check | Observed | Verdict |
| :-: | :--- | :--- | :--- |
| 1 | $C^1$ soft knee, $T=-20$, $R=3.5$, $W=6$ | max slope step `1.19e-5` (grid artifact); slope `1.0` below the knee, `0.2857 = 1/R` above | **Confirmed** (§3.4) |
| 2 | Static in→out monotonicity, `-70..+6 dBFS` @ `0.25 dB`, presets `balanced`/`uniform`/`whispers` (compressor + upward lift + makeup) | strictly monotonic for all three | **Confirmed** (§7.6) |
| 3 | Reproduction of §7.6 table (`-60/-36/-18/-8/+6 dBFS`) | `balanced`: `-57.5/-29.0/-16.99/-14.07/-10.07`; `uniform`: `-56.0/-26.0/-18.67/-16.44/-13.33`; `whispers`: `-54.64/-26.36/-19.21/-16.36/-12.36` | **Matches the dossier to 0.01 dB** |
| 4 | Upward compression driver: instantaneous $\lvert x\rvert$ vs `28 ms` RMS on a `150 Hz`, `-30 dBFS` tone | harmonic distortion **`-23.7 dB`** (instantaneous) vs **`-58.3 dB`** (`28 ms` RMS) | **Confirmed** (§3.6): the slow RMS driver is mandatory (`+34.6 dB` improvement) |
| 5 | Sidechain 2nd-order Butterworth HPF (`100 Hz`) + `10 ms` causal RMS + dB, 128-sample block | `24.5 µs` / block | Fits the real-time budget (`2667 µs` @ 48 kHz) |
| 6 | Per-sample dual-stage ballistics loop in pure Python (`tolist()` loop, as `SafetyLimiter`), 128-sample block | `20.1 µs` / block (`~0.8 %` of budget) | No vectorized recursion is needed |

---

## 3. Corrections the Implementation MUST Apply

### 3.1 Dual-stage PDR: the slow branch must NOT use the instantaneous `max(x_L, …)` form

The parent dossier §3.5 item 3 writes the slow detector as $y_{1,\text{slow}}[n] = \max(x_L[n],\ \alpha_{R,\text{slow}} y_{1,\text{slow}}[n-1] + (1-\alpha_{R,\text{slow}})x_L[n])$. Prototyping it (`τ_R,fast = 100 ms`, `τ_R,slow = 450 ms`, `τ_A = 12 ms`, `x_L = 12 dB` burst, gain reduction measured after the burst) shows the **`max(x_L, …)` makes the slow branch jump to the peak instantly**, so a `3 ms` spike is indistinguishable from a `500 ms` shout:

| Burst | `single` release, GR @ +100 / +300 ms | **Draft form** (`max` on slow branch) | **Charge form** (below) |
| :-: | :-: | :-: | :-: |
| `3 ms` | `5.01 / 0.68 dB` | `9.87 / 6.33 dB` | `6.19 / 4.66 dB` |
| `20 ms` | `5.01 / 0.68 dB` | `9.87 / 6.33 dB` | `7.10 / 5.27 dB` |
| `100 ms` | `5.01 / 0.68 dB` | `9.87 / 6.33 dB` | `10.07 / 7.18 dB` |
| `500 ms` | `5.01 / 0.68 dB` | `9.87 / 6.33 dB` | `11.26 / 7.94 dB` |

The draft form is **identical for every burst length** (no program dependence) and also ducks isolated plosives for `~300 ms`. The **charge form** — already stated in parent §8.1 item 1 for the compressor — is the one to implement:

$$a = \begin{cases}\alpha_{\text{charge}}, & y_{1,\text{fast}}[n] > y_{1,\text{slow}}[n-1]\\ \alpha_{R,\text{slow}}, & \text{otherwise}\end{cases}\qquad y_{1,\text{slow}}[n] = a\,y_{1,\text{slow}}[n-1] + (1-a)\,y_{1,\text{fast}}[n],\qquad y_{\text{comb}}[n]=\max(y_{1,\text{fast}}[n],\,y_{1,\text{slow}}[n])$$

with $\tau_{\text{charge}} = \max(35\text{ ms}, 0.5\,\tau_R)$ and $\tau_{R,\text{slow}} = 4.5\,\tau_R$. Charge-form GR at `+300 ms` rises monotonically with burst length (`4.66 → 5.27 → 7.18 → 7.94 dB`), which is the required program-dependent behaviour. **Test contract**: GR@`+300 ms` for a `500 ms` burst must exceed GR@`+300 ms` for a `3 ms` burst.

> The `0.5 · τ_R` charge ratio was only exercised at `τ_R = 100 ms`. The implementation plan should treat `τ_charge` as the single tunable if the short/long gap needs widening; the unit test above is the acceptance criterion.

### 3.2 Basic macro makeup anchor check (`-16.71 dBFS`)

With the canonical §7.2 Basic macro formula (`T_down = -16.0 - 0.06·yt`, `R_down = 2 + 2(yt/100) + 4(yt/100)²`, `W = 6.0`) at `yt = 45 %`, `tv = 0`, `wb = 0`: `T_down = -18.70 dBFS`, `R_down = 3.71`, `GR(-18) = 0.833 dB`, `makeup = 0.75·0.833 + 1.5 = 2.125 dB`, landing `-18 dBFS` speech at **`-16.71 dBFS`** (within `0.21 dB` of the quoted `-16.5 dBFS` anchor). *(An earlier prototype run accidentally substituted `-20 - 0.06·yt` and got `-17.36 dBFS`; the implementation uses the canonical `-16.0 - 0.06·yt` formula and asserts `-16.71 ± 0.2 dBFS`.)*

### 3.3 Reuse, don't duplicate

- RMS detector, dB conversion: `DspUnitConverter.power_to_db_into` (floor `-120`), no new `log10` outside `dsp_math`.
- Sidechain HPF: `BiquadDesigner.butter_sos(FilterKind.HIGHPASS, 2, wn)` + `BiquadSosCascade` (as the gate does).
- RMS smoothing: single-pole `scipy.signal.lfilter` with persistent `zi` (no per-sample Python loop).
- Makeup/total gain to linear: `DspUnitConverter.db_to_linear_into`; LUFS telemetry: `KWeightingLoudnessMeter`.
- Only the branching ballistics recursion needs a per-sample loop (`20.1 µs` / block measured).

---

## 4. Verification Targets Derived From This Addendum

1. Soft knee: value and slope continuity at `T ± W/2`; `W = 0` hard knee; `R = 1` is exact bypass (`GR = 0`).
2. Static monotonicity across `-70..+6 dBFS` for all `6` presets, whisper at `-36 dBFS` stays `7–12 dB` below speech at `-18 dBFS`, silence at `-60 dBFS` receives `≤ +1 dB` lift.
3. THD of a `150 Hz`, `-30 dBFS` tone under `uniform` stays below `-50 dB` (prototype: `-58.3 dB`).
4. PDR program dependence: GR@`+300 ms` (`500 ms` burst) `>` GR@`+300 ms` (`3 ms` burst).
5. Basic macro `balanced` @ `yt=45` settles speech at `-17.4 ± 0.2 dBFS`.
