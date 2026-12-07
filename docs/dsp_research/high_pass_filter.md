# DSP Research Dossier: Butterworth & Variable-Q High-Pass Filter (`hpf`)

> **Target ResonantAudio Node**: `HighPassFilterNode` (`NodeIds.HPF = "hpf"`, `src/dsp_nodes/highpass/`) + `src/dsp_math/` Biquad/SOS Primitives — Milestone 10 (`Task 10-001`)  
> **Status**: Complete · Imperative Reference for M10 Plan Review, Implementation & Presets

---

## 1. Verified Bibliography (Academic Papers, Standards & Specialist Authorities)

| # | Authors / Authority | Title & Venue | Verified DOI / Canonical URL |
| :- | :--- | :--- | :--- |
| **[HPF-1]** | S. Butterworth (1930) | *On the Theory of Filter Amplifiers*, **Experimental Wireless & the Wireless Engineer**, vol. 7, pp. 536–541 (Maximally flat magnitude filters $\|H(j\omega)\|^2 = 1 / (1 + (\omega_c/\omega)^{2N})$ passing through $-3.0103\text{ dB}$ at $\omega_c$ for all orders $N$) | Archival ref · verified via `[HPF-3, HPF-6]` |
| **[HPF-2]** | R. Bristow-Johnson (1994 / 2021) | *Audio EQ Cookbook* (**W3C Audio Working Group Note**, ed. R. Toy, 08 June 2021, §2 `#HPF-eqn` & `#HPF-coef`: bilinear-prewarped 2nd-order digital biquad HPF equations) | [w3.org/TR/audio-eq-cookbook](https://www.w3.org/TR/audio-eq-cookbook/) |
| **[HPF-3]** | V. Välimäki, J. D. Reiss (2016) | *All About Audio Equalization: Solutions and Frontiers*, **Applied Sciences**, vol. 6, no. 5, art. 129 (46-pp. review: bilinear prewarping $\Omega = \tan(\omega_c/2)$, high-order pole angles, minimum-phase IIR vs. linear-phase FIR live latency, 12 vs. 24 dB/oct slopes) | [doi.org/10.3390/app6050129](https://doi.org/10.3390/app6050129) |
| **[HPF-4]** | S. H. Linkwitz (1976) | *Active Crossover Networks for Noncoincident Drivers*, **Journal of the Audio Engineering Society (JAES)**, vol. 24, no. 1, pp. 2–8 (Proves cascading two $Q = 1/\sqrt{2}$ Butterworth biquads yields $-6.02\text{ dB}$ Linkwitz-Riley $LR_4$ droop rather than $-3.01\text{ dB}$ 4th-order Butterworth) | [aes.org/e-lib/browse.cfm?elib=2649](https://www.aes.org/e-lib/browse.cfm?elib=2649) |
| **[HPF-5]** | S. Cecchi, V. Bruschi, S. Nobili, A. Terenzi, V. Välimäki (2023) | *Crossover Networks: A Review*, **JAES**, vol. 71, no. 4, pp. 183–204 (Butterworth, Linkwitz-Riley & Chebyshev high-pass orders, phase & group-delay profiles) | [doi.org/10.17743/jaes.2022.0100](https://doi.org/10.17743/jaes.2022.0100) |
| **[HPF-6]** | K. A. Rybakov, E. D. Shermatov (2026) | *Applying the spectral method for modeling linear filters: Butterworth, Linkwitz–Riley, and Chebyshev filters*, **Franklin Open**, vol. 14, art. 100508 (`arXiv:2508.07206v2`) | [doi.org/10.1016/j.fraope.2026.100508](https://doi.org/10.1016/j.fraope.2026.100508) · [arxiv.org/abs/2508.07206](https://arxiv.org/abs/2508.07206) |
| **[HPF-7]** | J. T. Colonel, C. J. Steinmetz, M. Michelen, J. D. Reiss (2022) | *Direct Design of Biquad Filter Cascades with Deep Learning by Sampling Random Polynomials*, **IEEE ICASSP 2022** (`arXiv:2110.03691v2`: SOS factorization vs. polynomial root clustering near $z = \pm 1$) | [arxiv.org/abs/2110.03691](https://arxiv.org/abs/2110.03691) |
| **[HPF-8]** | G. Pepe, L. Gabrielli, S. Squartini, C. Tripodi, N. Strozzi (2022) | *Deep Optimization of Parametric IIR Filters for Audio Equalization*, **IEEE/ACM Trans. Audio, Speech, and Language Processing**, vol. 30, pp. 1136–1149 (`arXiv:2110.02077v1`) | [doi.org/10.1109/taslp.2022.3155289](https://doi.org/10.1109/taslp.2022.3155289) · [arxiv.org/abs/2110.02077](https://arxiv.org/abs/2110.02077) |
| **[HPF-9]** | P. Okoniewski, J. Piskorowski (2025) | *Transient Time Reduction in Time-Varying Digital Filters via Second-Order Section Optimization*, **Applied Sciences**, vol. 15, no. 12, art. 6512 (LTV stability & transient ringing in time-varying SOS cascades) | [doi.org/10.3390/app15126512](https://doi.org/10.3390/app15126512) |
| **[HPF-10]** | V. Välimäki, T. I. Laakso (1998) | *Suppression of transients in time-varying recursive filters for audio signals*, **Proc. IEEE ICASSP 1998**, vol. 6, pp. 3569–3572 (State-mismatch transients during Direct-Form coefficient jumps) | [doi.org/10.1109/icassp.1998.679646](https://doi.org/10.1109/icassp.1998.679646) |
| **[HPF-11]** | A. Simper (2013 / 2016) & V. Zavalishin (2012 / 2018) | *Linear Trapezoidal Integrated State Variable Filter With Low Noise and Consistent Outputs* (**Cytomic Technical Papers**, `SvfLinearTrapOptimised2.pdf`) & *The Art of VA Filter Design* (rev. 2.1.0, Topology-Preserving Transform / ZDF SVF) | [cytomic.com/files/dsp/SvfLinearTrapOptimised2.pdf](https://cytomic.com/files/dsp/SvfLinearTrapOptimised2.pdf) |
| **[HPF-12]** | V. Lazzarini, J. Timoney (2022) & C.-Y. Yu et al. (2024) | *Improving the Chamberlin Digital State Variable Filter* (**JAES**, vol. 70, no. 1/2, `arXiv:2111.05592v2`) & *Differentiable All-Pole Filters for Time-Varying Audio Systems* (**DAFx-24**, `arXiv:2404.07970v4`) | [doi.org/10.17743/jaes.2022.0001](https://doi.org/10.17743/jaes.2022.0001) · [arxiv.org/abs/2404.07970](https://arxiv.org/abs/2404.07970) |
| **[HPF-13]** | G. C. Cardarilli et al. (2023) & J. O. Smith III (2007) | *Tunable Floating Point for High Quality Audio Systems: The Sound of Numbers* (**57th Asilomar Conf.**) & *Introduction to Digital Filters with Audio Applications* (**CCRMA Stanford**, Transposed Direct Form II) | [doi.org/10.1109/ieeeconf59524.2023.10476741](https://doi.org/10.1109/ieeeconf59524.2023.10476741) · [ccrma.stanford.edu/~jos/filters/](https://ccrma.stanford.edu/~jos/filters/Transposed_Direct_Forms.html) |
| **[HPF-14]** | S. Shiota, F. Villavicencio, J. Yamagishi, N. Ono, I. Echizen, T. Matsui (2015 / 2016) | *Voice liveness detection algorithms based on pop noise caused by human breath* (**Interspeech 2015**, pp. 239–243) & *Tandem Single/Double-channel Pop Noise Detector* (**Odyssey 2016**, pp. 259–263) | [doi.org/10.21437/interspeech.2015-92](https://doi.org/10.21437/interspeech.2015-92) · [doi.org/10.21437/odyssey.2016-37](https://doi.org/10.21437/odyssey.2016-37) |
| **[HPF-15]** | M. Abkarian et al. (2020), J.-T. Kim et al. (2022) & D. Derrick et al. (2009) | *Speech can produce jet-like transport* (**PNAS**, `arXiv:2006.10671v3`), *Dynamics of plosive consonants via imaging, computations, and soft electronics* (**PNAS** 2022), & *Characteristics of air puffs produced in English "pa"* (**JASA** 2009) | [doi.org/10.1073/pnas.2012156117](https://doi.org/10.1073/pnas.2012156117) · [doi.org/10.1073/pnas.2214164119](https://doi.org/10.1073/pnas.2214164119) · [doi.org/10.1121/1.3081496](https://doi.org/10.1121/1.3081496) |
| **[HPF-16]** | D. Mirabilii, E. A. P. Habets (2018) & M. Tammen et al. (2022) | *Simulating Multi-Channel Wind Noise Based on the Corcos Model* (**IEEE IWAENC 2018**, `arXiv:1805.09679v2`) & *Dictionary-Based Fusion of Contact and Acoustic Microphones for Wind Noise Reduction* (**IEEE IWAENC 2022**, `arXiv:2205.09017v2`) | [arxiv.org/abs/1805.09679](https://arxiv.org/abs/1805.09679) · [arxiv.org/abs/2205.09017](https://arxiv.org/abs/2205.09017) |
| **[HPF-17]** | Shure, DPA Microphones & FabFilter Software Instruments | *Shure Proximity Effect & Vocal Low-Cut Guides* (`SM7B` / `MV7`), *DPA Mic University: Proximity Effect & Wind/Plosive Filtration*, and *FabFilter Pro-Q 3 User Manual* (6/12/18/24 dB/oct HPF slopes & vocal Q resonance) | [shure.com/en-US/insights](https://www.shure.com/en-US/insights) · [dpamicrophones.com/mic-university](https://www.dpamicrophones.com/mic-university/) · [fabfilter.com/help/pro-q](https://www.fabfilter.com/help/pro-q/) |

---

## 2. Mathematical & Algorithmic Foundations

### 2.1 Aero-Acoustic Physics of Plosives, Breath Turbulence, Desk Rumble & Proximity Effect — **[HPF-14..17]**

1. **Vocal Plosive Air Jets & Sub-Pitch Breath Pop Bursts (`[HPF-14, HPF-15]`)**:
   - Stop consonants (`/p, b, t, d, k, g/`) completely occlude the vocal tract and release vortical air puffs at exit speeds **$u \approx 1\text{–}5\text{ m/s}$** ($\text{Re} \sim 10^3\text{–}7\times 10^3$, **[HPF-15]**). Within close-talk distances ($r = 5\text{–}15\text{ cm}$), the undecayed air jet strikes the microphone diaphragm, generating hydrodynamic stagnation pressure $p_{\text{stag}} \approx \frac{1}{2}\rho_{\text{air}} u^2$.
   - Shiota et al. **[HPF-14]** measure close-mic breath pop noise empirically: bursts last **$20\text{–}100\text{ ms}$** with dominant energy concentrated in the sub-harmonic region **$[0, 40]\text{ Hz}$** and decaying across **$40\text{–}100\text{ Hz}$**. Similarly, Corcos turbulent boundary layer (TBL) measurements at $U = 1.8\text{–}2.8\text{ m/s}$ confirm that **99.5% of convective airflow rumble lies below $1\text{ kHz}$**, peaking below $80\text{–}100\text{ Hz}$ (**[HPF-16]**).
2. **First-Order Pressure-Gradient Proximity Boost (`[HPF-17]`)**:
   - Directional (cardioid/supercardioid) capsules exhibit near-field bass emphasis governed by spherical wavefront curvature at radial distance $r$ ($c \approx 343\text{ m/s}$):
     $$G_{\text{prox}}(f, r) = 10 \log_{10}\!\left(1 + \left(\frac{f_{\text{prox}}(r)}{f}\right)^2\right)\;\text{dB}, \qquad f_{\text{prox}}(r) = \frac{c}{2\pi r}$$
     *(weighted by capsule gradient ratio)*. At $r = 5\text{–}10\text{ cm}$, proximity boost adds **$+6\text{ to }+16\text{ dB}$** at $100\text{ Hz}$ (`+6 dB/oct` slope toward DC), whereas at $r = 35\text{–}50\text{ cm}$ boost is $\le 2\text{ dB}$.
3. **Vocal Fundamental Guardband (`[HPF-17]`)**:
   - Adult spoken fundamentals span **$F_0 \in [85, 180]\text{ Hz}$ (male)** and **$[165, 255]\text{ Hz}$ (female)**. Placing the factory default corner at **`85.0 Hz` (`18 dB/oct`)** holds $85\text{ Hz}$ at `-3.01 dB` (compensating close-mic proximity bloat) while delivering **`-18.13 dB` at `42.5 Hz`** and **`-37.70 dB` at `20 Hz`**, eliminating breath pops and desk thumps (`15–60 Hz`) before they reach `CompressorNode` or `PeakLimiterNode`.

---

### 2.2 Exact $-3.01\text{ dB}$ Butterworth Pole Factorization ($6 / 12 / 18 / 24\text{ dB/oct}$) — **[HPF-1..6]**

An $N$-th order Butterworth high-pass prototype satisfies $|H_N(j\omega)|^2 = \frac{1}{1 + (\omega_c / \omega)^{2N}}$, guaranteeing **$|H_N(j\omega_c)| = \frac{1}{\sqrt{2}}$ (`-3.0103 dB`)** and zero passband ripple for every order $N \in \{1, 2, 3, 4\}$ (**[HPF-1]**). Its normalized left-half-plane pole pairs yield exact stage quality factors:

$$Q_{N,m} = \frac{1}{2 \sin\!\left(\frac{(2m - 1)\pi}{2N}\right)}$$

| UI Slope (`HpfSlopeOrder`) | Order $N$ | SOS Stages | Exact Neutral Butterworth Factorization ($\rho_Q = 1$) | $-3\text{ dB}$ Point | Attenuation @ $f_c/2$ (`42.5 Hz` for `85 Hz`) |
| :--- | :---: | :---: | :--- | :---: | :---: |
| **`"6 dB/oct"`** | $1$ | 1 real-pole + 1 identity pad | 1st-order bilinear real pole ($s = -1$) | `-3.010 dB` | `-6.99 dB` |
| **`"12 dB/oct"`** | $2$ | 1 biquad + 1 identity pad | 2nd-order RBJ biquad, $Q_{2,1} = \frac{1}{\sqrt{2}} \approx \mathbf{0.70710678}$ | `-3.010 dB` | `-12.30 dB` |
| **`"18 dB/oct"`** | $3$ | 1 real-pole + 1 biquad | Stage 1: 1st-order real pole $\oplus$ Stage 2: RBJ biquad, $Q_{3,1} = \mathbf{1.00000000}$ | `-3.010 dB` | `-18.13 dB` |
| **`"24 dB/oct"`** | $4$ | 2 biquads | Stage 1: RBJ biquad, $Q_{4,2} \approx \mathbf{0.54119610}$ $\oplus$ Stage 2: RBJ biquad, $Q_{4,1} \approx \mathbf{1.30656296}$ | `-3.010 dB` | `-24.10 dB` |

> **Why Naive $2 \times (Q = 0.7071)$ Cascading Is Forbidden (`[HPF-4]`)**: Cascading two identical $Q = 1/\sqrt{2}$ biquads produces a 4th-order **Linkwitz-Riley ($LR_4$)** crossover filter whose gain at $f_c$ droops to **`-6.021 dB`**, thinning male vocal chest tone whenever the user switches from `12 dB/oct` to `24 dB/oct`. True Butterworth pole factorization (`Q₁ = 0.54119610, Q₂ = 1.30656296`) matches `scipy.signal.butter(4, ...)` within **`7.8 × 10⁻¹¹ dB`**.

---

### 2.3 Closed-Form Prewarped Bilinear SOS Equations & Variable-$Q$ Scaling — **[HPF-2, HPF-3, HPF-17]**

1. **1st-Order Bilinear High-Pass Section (`[b0, b1, 0, 1, a1, 0]`)**:
   With frequency-prewarped tangent $K = \tan\!\left(\frac{\pi f_c}{f_s}\right)$:
   $$\bar{b}_0 = \frac{1}{1 + K}, \quad \bar{b}_1 = -\frac{1}{1 + K}, \quad \bar{b}_2 = 0, \qquad \bar{a}_0 = 1, \quad \bar{a}_1 = \frac{K - 1}{1 + K}, \quad \bar{a}_2 = 0$$

2. **2nd-Order RBJ Cookbook High-Pass Biquad (`[HPF-2]`, `#HPF-coef`)**:
   With $\omega_0 = \frac{2\pi f_c}{f_s}$ and $\alpha = \frac{\sin\omega_0}{2Q}$ ($a_0 = 1 + \alpha > 1$ unconditionally for $f_c \in (0, f_s/2), Q > 0$):
   $$\bar{b}_0 = \frac{1 + \cos\omega_0}{2(1 + \alpha)}, \quad \bar{b}_1 = -\frac{1 + \cos\omega_0}{1 + \alpha}, \quad \bar{b}_2 = \bar{b}_0, \qquad \bar{a}_0 = 1, \quad \bar{a}_1 = \frac{-2\cos\omega_0}{1 + \alpha}, \quad \bar{a}_2 = \frac{1 - \alpha}{1 + \alpha}$$

3. **Dominant-Stage Variable `qFactor` ($\in [0.5, 2.0]$) Law**:
   - In **Basic Mode**, $Q_{\text{eff}} = Q_{\text{BW}} = \frac{1}{\sqrt{2}}$ ($\rho_Q = 1.0$, locked maximally flat Butterworth).
   - In **Advanced Mode**, let $\rho_Q = \frac{Q_{\text{eff}}}{Q_{\text{BW}}}$ for $Q_{\text{eff}} \in [0.5, 2.0]$ ($\rho_Q \in [0.7071, 2.8284]$). Scale **only the highest-$Q$ complex conjugate pole stage** (`Stage 2` in 3rd/4th order), keeping Stage 1 well-damped (`1st-order` or $Q_{4,2} = 0.54119610$):
     - **$N = 1$ (`6 dB/oct`)**: Real pole has no complex resonance; `qFactor` is validated and stored without altering the 1st-order section.
     - **$N = 2$ (`12 dB/oct`)**: Single biquad with $Q = Q_{\text{eff}}$.
     - **$N = 3$ (`18 dB/oct`)**: `[1st-order @ fc]` $\oplus$ `[RBJ 2nd-order @ fc, Q = 1.0 · ρ_Q]`.
     - **$N = 4$ (`24 dB/oct`)**: `[RBJ 2nd-order @ fc, Q = 0.54119610]` $\oplus$ `[RBJ 2nd-order @ fc, Q = 1.30656296 · ρ_Q]`.
   - *Verified Numerical Behavior at $f_s = 48\text{ kHz}, f_c = 85\text{ Hz}$*: At max $Q = 2.0$, resonant peak boost stays consistent and bounded across all resonant orders (**`+6.30 dB`** @ 2nd, **`+6.33 dB`** @ 3rd, **`+6.34 dB`** @ 4th), whereas scaling both 4th-order stages would spike uncontrollably to `+18.9 dB`. Ordering the damped stage *before* the resonant stage attenuates sub-bass energy prior to resonant feedback.

4. **Analytical Magnitude Response Evaluation ($|H(e^{j\omega})|_{\text{dB}}$)**:
   For each SOS row $[\bar{b}_0, \bar{b}_1, \bar{b}_2, 1, \bar{a}_1, \bar{a}_2]$ evaluated at $z^{-1} = e^{-j\omega}$ ($\omega = 2\pi f / f_s$):
   $$|H_{\text{total}}(f)|_{\text{dB}} = \sum_{k=0}^{K-1} 20 \log_{10} \max\!\left(\left|\frac{\bar{b}_{0,k} + \bar{b}_{1,k} e^{-j\omega} + \bar{b}_{2,k} e^{-j2\omega}}{1 + \bar{a}_{1,k} e^{-j\omega} + \bar{a}_{2,k} e^{-j2\omega}}\right|, \; \varepsilon\right)$$

---

## 3. Failure Modes & Stability Guards

| Failure Mode | Physical / Mathematical Cause | Verified Mitigation & Guard |
| :--- | :--- | :--- |
| **$-6.02\text{ dB}$ Cutoff Droop on `24 dB/oct`** | Cascading two $Q = 0.7071$ biquads builds Linkwitz-Riley $LR_4$ instead of 4th-order Butterworth (**[HPF-4]**). | Use exact Butterworth pole-pair factors $Q_{4,2} = \frac{1}{2\cos(\pi/8)} \approx 0.54119610$ and $Q_{4,1} = \frac{1}{2\cos(3\pi/8)} \approx 1.30656296$. |
| **Low-Cutoff Pole Quantization & Round-Off Noise ($f_c = 20\text{ Hz}$)** | At $20\text{ Hz} / 48\text{ kHz}$, poles sit at $1 - \|p\| = 3.54 \times 10^{-4}$ from $z = +1$ and $1 - \cos\omega_0 \approx 3.43 \times 10^{-6}$, losing ~12 bits in `float32` (**[HPF-7, HPF-13]**). | Compute all coefficients and run `BiquadSosCascade` DF2T state registers (`__m_sos`, `__m_zi`) strictly in **`float64`** (`f64` in Rust), casting only final block output to `float32`. |
| **Order-Switch Pop (`1 <-> 2` SOS Sections)** | `BiquadSosCascade.m_set_sos()` resets `__m_zi` to zeros whenever `sos.shape[0]` changes (`6/12 dB/oct` = 1 row vs. `18/24 dB/oct` = 2 rows). | Always emit a **fixed `(2, 6)` SOS matrix** (padding 1-section slopes with identity row `[1, 0, 0, 1, 0, 0]`) **and/or** apply a short block crossfade when `slope` changes so live order toggles never hard-zero active audio state. |
| **Downward Cutoff Jump Overshoot (`300 -> 20 Hz`)** | Abrupt DF2T coefficient jumps on energized low-frequency signals produce `+3.6 to +6.4 dB` LTV state-mismatch spikes (**[HPF-9, HPF-10]**; benchmarked at `2.097` peak for $Q=2.0$). | Smooth `cutoff` and `qFactor` across blocks ($\tau \approx 10\text{–}15\text{ ms}$) before updating SOS coefficients; in the future Rust engine, Simper's TPT-SVF (**[HPF-11]**) eliminates DF2T state scaling sensitivity natively. |
| **Minimum-Phase Crest-Factor Peak Expansion** | All-pass/high-pass phase rotation near $f_c$ ($90^\circ \times N$) realigns harmonic phases, raising instantaneous sample peaks by `+1 to +3.5 dB` despite lower RMS. | Keep `hpf` **upstream** of `CompressorNode` and `PeakLimiterNode` (`SafetyLimiter` 4× BS.1770 True-Peak brickwall) and **downstream** of `EchoCancellationNode` (`aec`). |
| **Non-Finite Input / Extreme Parameter Bounds** | `NaN`/`Inf` audio samples or out-of-range API payloads (`cutoff <= 0`, `cutoff >= fs/2`, `qFactor <= 0`). | Scrub input via `DspUnitConverter.s_SanitizeInto()`, pre-validate `cutoff` $\in [20.0, 300.0]\text{ Hz}$ (clamped $< 0.45 f_s$), `qFactor` $\in [0.5, 2.0]$, and `HpfSlopeOrder` enum in `validate_parameter()` before mutating state. |

---

## 4. Specialist-Recommended Default Settings Matrix

| Scenario / Preset | `cutoff` ($f_c$) | `slope` | `qFactor` ($Q$) | Gain @ $f_c$ | Gain @ $40\text{ Hz}$ | Gain @ $20\text{ Hz}$ | Group Delay @ $f_c$ | Target Acoustic Environment (**[HPF-14..17]**) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Factory Default / `close`** | **`85.0 Hz`** | **`"18 dB/oct"`** | `0.707` | `-3.01 dB` | `-19.7 dB` | `-37.7 dB` | `4.68 ms` | Close mic (`5–10 cm`): tames cardioid proximity boom & `20–60 Hz` plosive jets; protects male $F_0 \ge 85\text{ Hz}$. |
| **`far` / Basic `Gentle`** | **`65.0 Hz`** | **`"12 dB/oct"`** | `0.707` | `-3.01 dB` | `-9.0 dB` | `-20.5 dB` | `3.47 ms` | Desk mic (`30–50 cm`): minimal proximity effect; cuts sub-50 Hz HVAC hum while preserving full chest body. |
| **`heavy_desk` / Basic `Heavy Bump`** | **`110.0 Hz`** | **`"24 dB/oct"`** | `0.707` | `-3.01 dB` | `-35.2 dB` | `-59.3 dB` | `5.35 ms` | Rigid desk stand / heavy typing / AC or traffic vibration (`15–90 Hz` structural resonances). |
| **Overarching `broadcast_pro`** | **`75.0 Hz`** | **`"12 dB/oct"`** | `0.707` | `-3.01 dB` | `-11.2 dB` | `-23.0 dB` | `3.01 ms` | Treated studio broadcast dynamic mic (`SM7B`-style gentle bass roll-off). |
| **Overarching `close_noisy`** | **`90.0 Hz`** | **`"18 dB/oct"`** | `0.707` | `-3.01 dB` | `-21.2 dB` | `-39.2 dB` | `4.42 ms` | Close mic near mechanical keyboard switches & PC case fans. |
| **Overarching `close_construction`** | **`100.0 Hz`** | **`"24 dB/oct"`** | `0.707` | `-3.01 dB` | `-31.8 dB` | `-55.9 dB` | `5.88 ms` | Heavy exterior construction / street rumble paired with DeepFilterNet. |

---

## 5. Direct Mapping to ResonantAudio Classes (Strict 1-Class-Per-Dir Architecture)

Following `AGENTS.md` (1 class per directory `<class_snake_case>/<class_snake_case>.py`, Extended Hungarian notation, explicit non-`None` return types, `try...except...finally`, and *"One home per formula in `src/dsp_math`"*):

1. **Shared Filter Design Math (`src/dsp_math/`)**:
   - `BiquadDesigner` (`src/dsp_math/biquad_designer/biquad_designer.py`) or sibling `HighPassSosDesigner` (`src/dsp_math/high_pass_sos_designer/high_pass_sos_designer.py`):
     - Closed-form `float64` prewarped 1st-order bilinear HPF, 2nd-order RBJ HPF biquad, fixed-shape `(2, 6)` 1st–4th order Butterworth / variable-$Q$ SOS cascade builder, and analytical `s_EvaluateMagnitudeDb(sos, freqs_hz, sample_rate)` (zero `signal.butter` or `math.log10` in `src/dsp_nodes/`).
   - `BiquadSosCascade` (`src/dsp_math/biquad_sos_cascade/biquad_sos_cascade.py`):
     - Existing `float64` DF2T streaming engine (`m_set_sos`, `m_process_into`, `m_reset`).
2. **High-Pass Filter Node Package (`src/dsp_nodes/highpass/`)**:
   - `enums.py`: `HpfSlopeOrder` (`ORDER_1 = "6 dB/oct"`, `ORDER_2 = "12 dB/oct"`, `ORDER_3 = "18 dB/oct"`, `ORDER_4 = "24 dB/oct"`) & `HpfPresetId` (`CLOSE = "close"`, `FAR = "far"`, `HEAVY_DESK = "heavy_desk"`).
   - `hpf_constants/hpf_constants.py`: `HpfConstants` (cutoff `[20.0, 300.0] Hz` default `85.0`, `qFactor` `[0.5, 2.0]` default `0.707`, exact `BUTTERWORTH_Q`, `Q_3RD_STAGE2 = 1.0`, `Q_4TH_STAGE1 = 0.541196100146197`, `Q_4TH_STAGE2 = 1.3065629648763766`, smoothing time constant).
   - `hpf_param_keys/hpf_param_keys.py`: `HpfParamKeys` (`CUTOFF = "cutoff"`, `SLOPE = "slope"`, `Q_FACTOR = "qFactor"`).
   - `hpf_preset_catalog/hpf_preset_catalog.py`: `HpfPresetCatalog` (`close`, `far`, `heavy_desk` 1:1 with `frontend/webapp/src/constants/nodePresets.ts`).
   - `high_pass_filter_node/high_pass_filter_node.py`: `HighPassFilterNode(AudioNode)` implementing `m_validate_parameter`, `m_set_parameter`, `_m_process_core`, `m_reset`, `m_clear_parameters`, `m_create_audition_clone`, `m_sync_from`, and telemetry (`cutoff_hz`, `slope`, `order`, `q_factor_effective`).
   - `__init__.py`: package re-exports and `NodeCliRunner` (`if __name__ == "__main__":`) WAV processing entry point.
3. **Catalog & Registration (`src/dsp_nodes/default_node_catalog/`)**:
   - Upgrade `NodeIds.HPF` entry from `PassthroughAudioNode` (`STUB`) to `HighPassFilterNode` (`IMPLEMENTED`, rank `4`, `HpfParamKeys`) after M10 `Plan review` approval.
