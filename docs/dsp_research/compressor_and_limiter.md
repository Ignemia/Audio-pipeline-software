# DSP Research Dossier: Dynamic Range Compressor, Uniform Vocal Leveler & Lookahead True-Peak Limiter

> **Target Simply Voice Nodes**: Dynamic Range Compressor (`comp`) & Lookahead Brickwall Peak Limiter (`limiter`) — Milestone 12  
> **Status**: Complete (Mathematics, Physics & Analog Mechanics) · Imperative Reference for M12 Architecture & Implementation  
> **Scope Note**: Per M12 planning directive, this dossier strictly establishes peer-reviewed mathematics, acoustic physics, psychoacoustics, and analog circuit mechanics. Software class design and code implementation are intentionally omitted and deferred to the M12 Architecture/UML phase.

---

## 1. Verified Bibliography (Academic Papers, Standards & Specialist Authorities)

| # | Authors / Authority | Title & Venue | Verified DOI / Canonical URL |
| :- | :--- | :--- | :--- |
| **[CL-1]** | D. Giannoulis, M. Massberg, J. D. Reiss (2012) | *Digital Dynamic Range Compressor Design—A Tutorial and Analysis*, **Journal of the Audio Engineering Society (JAES)**, vol. 60, no. 6, pp. 399–408 | AES E-Library [elib=16354](https://www.aes.org/e-lib/browse.cfm?elib=16354) *(the DOI `10.17743/jaes.2012.0001` previously listed here does not resolve (404 via doi.org handle API, 2026-12-09); no DOI registered for this paper was found)* |
| **[CL-2]** | D. Giannoulis, M. Massberg, J. D. Reiss (2013) | *Parameter Automation in a Dynamic Range Compressor*, **JAES**, vol. 61, no. 10, pp. 716–726 | [aes.org/e-lib/browse.cfm?elib=16965](https://www.aes.org/e-lib/browse.cfm?elib=16965) |
| **[CL-3]** | G. W. McNally (1984) | *Dynamic Range Control of Digital Audio Signals*, **JAES**, vol. 32, no. 5, pp. 316–327 | [aes.org/e-lib](https://www.aes.org/e-lib/) (home page only; no direct link recorded) |
| **[CL-4]** | J. S. Abel, D. P. Berners (2003) | *On Peak-Detecting and RMS Feedback and Feedforward Compressors*, **JAES**, vol. 51, no. 10 | [Semantic Scholar CorpusID: 109885560](https://api.semanticscholar.org/CorpusID:109885560) |
| **[CL-5]** | U. Zölzer (Ed.) (2011) | *DAFX: Digital Audio Effects* (2nd ed.), **John Wiley & Sons**, Ch. 4 (*Dynamic Range Control*) | ISBN 978-0-470-66599-2 · [doi.org/10.1002/9781119991298](https://doi.org/10.1002/9781119991298) |
| **[CL-6]** | J. D. Reiss, A. P. McPherson (2014) | *Audio Effects: Theory, Implementation and Application*, **CRC Press**, Ch. 6 (*Dynamic Range Control*) | ISBN 978-1-4665-6028-4 · [doi.org/10.1201/b17593](https://doi.org/10.1201/b17593) |
| **[CL-7]** | THAT Corporation | *Design Note 01A (AN101A): The Mathematics of Log-Based Dynamic Processors*, *Design Note 114: Adaptive Attack and Release Rates Using THAT Corporation RMS Detectors (Non-Linear Capacitor)*, *Design Note 115: A Fully Adjustable Compressor / Limiter* | [thatcorp.com/design-notes](https://www.thatcorp.com/design-notes/) |
| **[CL-8]** | P. Raffensperger (2012) | *Toward a Wave Digital Filter Model of the Fairchild 670 Limiter*, **Proc. 15th Int. Conf. on Digital Audio Effects (DAFx-12)**, York, UK | [dafx.de](https://www.dafx.de/) (home page only; no direct link recorded) |
| **[CL-9]** | S. H. Nielsen, T. Lund (2000 / 2003) | *0 dBFS+ Levels in Digital Mastering* (**AES 109th Conv.**, Preprint 5251, 2000) & *Overload in Signal Conversion* (**AES 23rd Int. Conf.**, Copenhagen, May 2003) | [aes.org/e-lib](https://www.aes.org/e-lib/) (home page only; no direct link recorded) |
| **[CL-10]** | ITU-R Recommendation BS.1770-4 / BS.1770-5 | *Algorithms to Measure Audio Programme Loudness and True-Peak Audio Level* (K-weighting biquad stages & Annex 2 4× 48-tap polyphase FIR true-peak measurement) | [itu.int/rec/R-REC-BS.1770](https://www.itu.int/rec/R-REC-BS.1770) |
| **[CL-11]** | EBU R128 / EBU Tech 3341 & AES TD1008 | *Loudness Metering: EBU Mode* (**EBU Tech 3341**) & *Recommendations for Loudness of Internet Audio Streaming and On-Demand Distribution* (**AES TD1008**) | [tech.ebu.ch/publications/r128](https://tech.ebu.ch/publications/r128) · [aes.org TD1008](https://www.aes.org/technical/documentDownloads.cfm?docID=731) |
| **[CL-12]** | G. Luff / Signalsmith Audio (2021 / 2022) | *Designing a Straightforward Limiter*, *Cascaded Box-Filter Smoothing Filters*, and *Box-Filters Without Accumulating Errors* | [signalsmith-audio.co.uk/writing/2022/limiter](https://signalsmith-audio.co.uk/writing/2022/limiter/) · [cascaded-box-filter-smoothing](https://signalsmith-audio.co.uk/writing/2022/cascaded-box-filter-smoothing/) · [box-sum-cumulative](https://signalsmith-audio.co.uk/writing/2021/box-sum-cumulative/) |
| **[CL-13]** | FabFilter Software Instruments | *FabFilter Pro-C 2 & Pro-L 2 Official Technical Manuals* (Auto-Release, Lookahead, Sidechain Filtering, True-Peak Limiting) | [fabfilter.com/help/pro-c](https://www.fabfilter.com/help/pro-c/) · [fabfilter.com/help/pro-l](https://www.fabfilter.com/help/pro-l/) |
| **[CL-14]** | Classic Analog Hardware Topologies | Teletronix LA-2A (T4B EL + CdS photocell), UREI 1176LN (JFET ohmic shunt + $V_{DS}/2$ linearization), SSL G-Series Bus Compressor (dual parallel RC auto-release), Fairchild 670 (remote-cutoff Vari-Mu & 6-position RC time constants) | Hardware schematics & service documentation (no public link recorded) |
| **[CL-15]** | *Sound On Sound*, iZotope, Shure & Sweetwater Engineering Guides | *Vocal Compression & Broadcast Voiceover Gain-Staging Guidelines* (`-18 dBFS` RMS / `-12 dBFS` peak staging, `2:1–4:1` ratio, `3–6 dB` average GR, `5–15 ms` consonant-safe attack, `50–200 ms` release, serial `1176 -> LA-2A` vocal chain) | [soundonsound.com](https://www.soundonsound.com/) · [izotope.com](https://www.izotope.com/) · [shure.com](https://www.shure.com/) · [sweetwater.com](https://www.sweetwater.com/) (home page only; no direct link recorded) |
| **[CL-16]** | Broadcast & Creator Hardware / Plugin Benchmarks | dbx 286s (*OverEasy* soft knee), Symetrix 528E (`2:1–4:1`, `5–10 ms` att, `100–200 ms` rel), RødeCaster Pro II (`-24 dB` thresh, `3:1` ratio), Waves MV2 (dual downward + upward compression), OBS / GoXLR / Elgato Wave Link streaming chains | [dbxpro.com](https://dbxpro.com/) · [rode.com](https://rode.com/) · [waves.com](https://www.waves.com/) · [obsproject.com](https://obsproject.com/) (home page only; no direct link recorded) |
| **[CL-17]** | Streaming, Podcast & Audiobook Delivery Specifications | Apple Podcasts (`-16 LUFS` stereo / `-19 LUFS` mono, `-1.0 dBTP`), Spotify & YouTube (`-14 LUFS`, `-1.0` to `-2.0 dBTP`), Amazon Music (`-14 LUFS`, `-2.0 dBTP`), ATSC A/85 (`-24 LKFS`, `-2.0 dBTP`), Audible ACX (`-18 to -23 dB RMS`, strict `-3.0 dBTP` max peak), Discord / Twitch (raw pass-through, `-1.0` to `-2.0 dBTP` Opus/AAC margin) | Platform loudness & QC specs (no public link recorded) |

---

## 2. Vocal Acoustics, Psychoacoustics & Analog Audio Processing Mechanics

### 2.1 Human Speech Physics & Psychoacoustic Constraints
- **Dynamic Range of Unprocessed Voice (`30–50 dB`)**: Live vocal delivery spans from soft whispers or off-axis murmurs (`~35–45 dB SPL` at a desk/boom microphone) to sudden laughs, plosives, or gaming shouts (`~95–110 dB SPL`). Without dynamic control, either whispers fall below conversational intelligibility in noisy mixes/games or yells saturate the virtual microphone bus (`> 0 dBFS`).
- **Crest Factor ($\text{CF}_{\text{dB}}$)**: Defined as the peak-to-RMS amplitude ratio:
  $$\text{CF}_{\text{dB}} = 20 \log_{10}\!\left(\frac{x_{\text{peak}}}{x_{\text{rms}}}\right)$$
  Unprocessed close-mic speech typically exhibits `12–18 dB` crest factor—short, high-amplitude consonant plosives (*p, t, k, b, d*) and glottal pulses sit well above sustained vowel formant energy (`100–3,000 Hz`), which carries most perceived loudness.
- **Vocal Fundamental Period vs. Ballistics Ripple ($T_0 = 1 / f_0$)**: Adult vocal fundamental frequencies span $f_0 \in [85, 255]\text{ Hz}$, giving pitch periods $T_0 \in [3.9, 11.8]\text{ ms}$ (and half-wave rectified peak intervals $T_0 / 2 \approx 2.0\text{–}5.9\text{ ms}$). If a compressor or limiter's release time approaches $T_0 / 2$, the gain envelope partially discharges between adjacent vocal cycles, amplitude-modulating the waveform at $2 f_0$ and injecting audible odd-order harmonic distortion (THD) and "gritty" buzz into vowel sustains.
- **Weber-Fechner Logarithmic Perception**: Human loudness perception scales approximately logarithmically with acoustic intensity. Both precision analog VCA hardware (`[CL-7]`) and modern digital dynamics processors (`[CL-1]`) evaluate static transfer curves and gain smoothing directly in the logarithmic (decibel) domain so equal increments of control voltage or numerical state produce perceptually uniform steps in loudness.

### 2.2 The Four Classic Analog Gain-Reduction Topologies (Device Physics & Character)
Understanding how analog hardware attenuates audio explains *why* certain compression curves and ballistics sound musical on human voice while naive digital formulas sound harsh or lifeless:

1. **VCA / Blackmer Gain Cell (dbx 160, SSL G-Bus, THAT 2180 / 4301) — `[CL-7]`**:
   - **Device Physics**: Exploits the exponential collector-current law of matched bipolar junction transistors (BJTs), $I_C = I_S \exp(V_{BE} / V_T)$, arranged in a complementary log-antilog Class-AB quad. Because the thermal voltage $V_T = k_B T / q$ cancels across thermally coupled transistor pairs, linear control voltage $V_c$ maps to an exact **decibel-linear** gain law:
     $$\text{Gain}_{\text{dB}} = K \cdot V_c$$
   - **Blackmer Log-Domain RMS Detector**: Rather than squaring and root-extracting in the linear voltage domain (which suffers severe dynamic-range compression of dynamic headroom across `> 80 dB`), the Blackmer detector log-compresses the full-wave rectified current, integrates on a timing capacitor inside a negative-feedback antilog loop, and outputs a DC voltage proportional to $\log_{10}(\text{RMS})$. This delivers true energy-weighted loudness tracking independent of phase shifts across `> 100 dB` dynamic range.
   - **Acoustic Character**: Clean, fast, mathematically predictable ratios (`1:1` to $\infty:1$), low harmonic distortion, ideal foundation for transparent digital vocal leveling.

2. **FET (UREI 1176LN) — `[CL-14]`**:
   - **Device Physics**: Places an N-channel Junction Field-Effect Transistor (JFET) in its **ohmic (triode) region** as the variable lower shunt leg of a resistive voltage divider ($V_{\text{out}} = V_{\text{in}} \frac{r_{DS}}{R_{\text{series}} + r_{DS}}$):
     $$I_D = \frac{2 I_{DSS}}{V_P^2}\left[(V_{GS} - V_P) V_{DS} - \frac{V_{DS}^2}{2}\right] \implies r_{DS} \approx \frac{V_P^2}{2 I_{DSS}\left[(V_{GS} - V_P) - \frac{V_{DS}}{2}\right]}$$
   - **Nonlinearity & $V_{DS}/2$ Linearization**: Because $V_{DS}$ is the instantaneous AC audio signal across the JFET, the $-\frac{V_{DS}}{2}$ term causes channel resistance $r_{DS}$ to vary asymmetrically over positive and negative wave halves, generating 2nd-harmonic distortion. Classic "LN" (Low-Noise) revisions add drain-to-gate AC feedback so $V_{GS} = V_C + \frac{V_{DS}}{2}$:
     $$I_D \propto \left[\left(V_C + \frac{V_{DS}}{2} - V_P\right)V_{DS} - \frac{V_{DS}^2}{2}\right] = (V_C - V_P)V_{DS}$$
     algebraically canceling the quadratic distortion term! (Engaging "All-Buttons-In" shifts DC bias out of this linearized sweet spot, reintroducing asymmetric crunch and faster effective ratios.)
   - **Acoustic Character**: Pure electric-field depletion control enables **ultra-fast attacks ($20\text{–}800\;\mu\text{s}$)** with zero thermal or optical lag, making FET topologies excel at catching sharp vocal transients.

3. **Optical / Opto (Teletronix LA-2A — T4B Module) — `[CL-14]`**:
   - **Device Physics**: Sidechain audio drives an electroluminescent (EL) panel optically coupled to a Cadmium Sulfide (CdS) photoresistor forming a passive shunt attenuator.
   - **Acoustic Character**: (a) EL turn-on voltage produces a naturally gentle soft knee; (b) phosphor emission + carrier recombination in CdS produces a smooth `~10 ms` attack; (c) **nonlinear, memory-dependent two-stage release**—an initial fast recovery (`~40–80 ms` for the first `~50%` of attenuation recovery) followed by a long persistence tail (`0.5–5.0 s`) proportional to the intensity and duration of prior illumination. This self-adapting tail prevents vocal pumping on sustained phrases.

4. **Variable-Mu / Vacuum Tube (Fairchild 670) — `[CL-8, CL-14]`**:
   - **Device Physics**: Push-pull remote-cutoff vacuum tubes whose transconductance $g_m(V_{gc})$ decreases smoothly and continuously as rectified sidechain voltage biases the control grid $V_{gc}$ more negatively.
   - **Acoustic Character**: Absence of a sharp semiconductor turn-on breakpoint yields a continuous, level-dependent compression ratio that climbs smoothly from `1.5:1` near threshold toward `10:1–20:1` on heavy peaks—the physical archetype of a wide, **ultra-soft knee**.

### 2.3 Feed-Forward vs. Feedback Control Loop Algebra (`[CL-4, CL-5, CL-7]`)
In the logarithmic (decibel) domain above threshold, let $G > 0$ be the sidechain proportional gain factor:

| Topology | Detector Tap | Output-to-Input Gain Law (dB above $T$) | Effective Ratio $R = \frac{\Delta \text{dB}_{\text{in}}}{\Delta \text{dB}_{\text{out}}}$ | Lookahead Capable? | Physical Behavior |
| :--- | :--- | :--- | :--- | :---: | :--- |
| **Feed-Forward** | **Input** (pre-gain cell) | $\text{dB}_{\text{out}} = (1 - G)\,\text{dB}_{\text{in}}$ | $R_{\text{FF}} = \dfrac{1}{1 - G}$ | **Yes** | Unconditionally stable; reaches exact $\infty:1$ brickwall limiting as $G \to 1$. |
| **Feedback** | **Output** (post-gain cell) | $\text{dB}_{\text{out}} = \text{dB}_{\text{in}} - G\,\text{dB}_{\text{out}} \implies \frac{\text{dB}_{\text{out}}}{\text{dB}_{\text{in}}} = \frac{1}{1 + G}$ | $R_{\text{FB}} = 1 + G$ | **No** | Ratio scales linearly with $G$ (cannot brickwall without $\infty$ loop gain); inherently self-softening and gentler on peaks. |

**Engineering Verdict for Simply Voice**: Both the **Compressor** and **Lookahead Peak Limiter** MUST use **Log-Domain Feed-Forward** control loops so ratio accuracy, brickwall limiting ($R \to \infty$), and lookahead transient anticipation remain exact and unconditionally stable, while importing analog smoothness via $C^1$ quadratic soft knees, sidechain filtering, and dual-RC program-dependent ballistics.

### 2.4 Analog RC Ballistics Physics & Dual-Capacitor Program-Dependent Release (`[CL-1, CL-2, CL-7, CL-14]`)
- **Single-RC Charge/Discharge Law**: An analog envelope capacitor $C$ charging/discharging through resistor $R$ obeys $V(t) = V_{\text{target}} + (V_0 - V_{\text{target}})e^{-t/\tau}$ with $\tau = RC$.
- **Critical Time-Constant Convention Standardization (`63.2%` vs. `10%–90%`)**:
  - **Exponential Time Constant ($1 - 1/e \approx 63.2\%$ step convergence, Giannoulis et al. `[CL-1]`)**:
    $$\alpha = \exp\!\left(-\frac{1}{f_s \cdot \tau}\right)$$
  - **Analog Bench Settling Time ($10\%\text{–}90\%$ step transition, $T_{10\text{–}90} = \ln(9)\,\tau \approx 2.19722\,\tau$)**:
    $$\alpha = \exp\!\left(-\frac{\ln 9}{f_s \cdot T_{10\text{–}90}}\right) \approx \exp\!\left(-\frac{2.19722}{f_s \cdot T_{10\text{–}90}}\right)$$
  - Resolving this `2.20×` convention difference explicitly is mandatory: using $\ln(9)$ when the UI specifies `10 ms` attack yields a `~2.2×` faster real settling time than `1 - 1/e` (or vice versa). Simply Voice standardizes on the **Giannoulis et al. `[CL-1]` $1 - 1/e$ exponential $\tau$ convention** (`exp(-1 / (fs * tau))`) across all dynamics nodes (matching `NoiseGateNode` in M11/M11.1), while noting the `2.20×` mapping when comparing against analog hardware spec sheets.
- **Dual-RC Program-Dependent Release (SSL G-Bus Auto / Fairchild TC 5–6 / THAT DN114)**:
  - A single RC constant forces an impossible trade-off between **pumping/THD** on sustained notes (demanding slow release) and **recovery speed** after isolated plosives (demanding fast release).
  - The SSL G-Bus "Auto" circuit places a fast RC branch ($91\text{ k}\Omega \,/\, 6.8\;\mu\text{F}$) in parallel with a slow RC branch ($750\text{ k}\Omega \,/\, 0.47\;\mu\text{F}$). Short vocal transients charge only the fast capacitor and recover briskly before the next syllable; sustained loud speech charges the slow capacitor, automatically stretching release smoothly without abrupt slope kinks.
  - Giannoulis, Massberg & Reiss (2013) `[CL-2]` formalize an alternative continuous automation law from smoothed spectral flux / crest metric $S_{F,\text{smooth}}[n]$:
    $$\tau_A[n] = \frac{2\tau_{A,\max}}{S_{F,\text{smooth}}[n]}, \qquad \tau_R[n] = \frac{2\tau_{R,\max}}{S_{F,\text{smooth}}[n]} - \tau_A[n]$$

---

## 3. Mathematical & DSP Foundations — Dynamic Range Compressor & Uniform Vocal Leveler

### 3.1 Sidechain High-Pass Filtering (`SC-HPF`) — `[CL-5, CL-13]`
- **Principle**: Apply a **2nd-order Butterworth High-Pass Filter (`-12 dB/oct`, $Q = 1/\sqrt{2}$, default $f_c = 100\text{ Hz}$, vocal tuning range `80–150 Hz`)** strictly to the **detector sidechain signal** $x_{\text{sc}}[n]$, leaving the main audio path $x[n]$ full-bandwidth.
- **Physical Justification**:
  1. Prevents sub-`100 Hz` desk bumps, HVAC rumble, and plosive air blasts from pushing down vocal mid-range intelligibility (`300 Hz–4 kHz`).
  2. Attenuates low vocal fundamentals ($85\text{–}120\text{ Hz}$) in the detector so the envelope smoother does not ride individual half-cycles (suppressing low-frequency AM ripple THD).

### 3.2 Canonical Log-Domain Feed-Forward Architecture (`[CL-1]`, Fig. 7)
Per Giannoulis, Massberg & Reiss (2012) `[CL-1]`, placing the **static gain computer BEFORE the attack/release ballistics smoother** in the log domain is strictly superior to linear-domain or pre-curve peak detection:
1. **Zero Attack Lag**: Pre-curve smoothing wastes attack time climbing from `-60 dBFS` up to Threshold $T$ before any compression starts; post-gain-computer smoothing activates the instant $x_G[n]$ crosses $T - W/2$.
2. **Constant Slew Rate in dB/ms**: Exponential RC smoothing in linear amplitude produces level-dependent attack distortion; smoothing in dB produces smooth, musically uniform gain trajectories.

Signal flow:
$$x[n] \xrightarrow{\text{SC-HPF}} x_{\text{sc}}[n] \xrightarrow{\text{Level Detector}} x_G[n] \xrightarrow{\text{Soft-Knee Gain Computer}} x_L[n] \xrightarrow{\text{Ballistics Smoother}} y_L[n]$$
$$\text{Total Gain (dB)} = -y_L[n] + G_{\text{up}}[n] + G_{\text{makeup}}, \qquad y[n] = x_{\text{del}}[n] \cdot 10^{\text{Total Gain (dB)} / 20}$$

### 3.3 Level Detection: Causal IIR RMS vs. Peak (`[CL-1, CL-4, CL-6]`)
- **Causal Exponential RMS Detector** (default for musical vocal compression & loudness leveling):
  $$P[n] = \alpha_{\text{rms}} P[n-1] + (1 - \alpha_{\text{rms}}) \, x_{\text{sc}}^2[n], \qquad \alpha_{\text{rms}} = \exp\!\left(-\frac{1}{f_s \cdot \tau_{\text{rms}}}\right)$$
  $$x_G[n] = 10 \log_{10}\!\left(\max(P[n], \, 10^{-12})\right) \in [-120.0, \, +\infty)\text{ dBFS}$$
  with $\tau_{\text{rms}} \in [5.0, 15.0]\text{ ms}$ (default `10.0 ms`) for downward speech compression, smoothing intra-cycle vocal ripple while tracking syllabic loudness (`[CL-6]`).
- **Peak Detector** (available for aggressive transient taming):
  $$x_G[n] = 20 \log_{10}\!\left(\max(|x_{\text{sc}}[n]|, \, 10^{-6})\right)$$

### 3.4 Static Gain Computer — $C^1$ Quadratic Soft Knee (`[CL-1, CL-5]`)
Given input level $x_G$ (dBFS), threshold $T \in [-60, 0]\text{ dBFS}$, ratio $R \in [1, 20]$, and knee width $W \in [0, 20]\text{ dB}$:

$$y_G(x_G) = \begin{cases}
x_G, & 2(x_G - T) < -W \\[4pt]
x_G + \dfrac{\left(\frac{1}{R} - 1\right)\left(x_G - T + \frac{W}{2}\right)^2}{2W}, & 2|x_G - T| \le W \\[8pt]
T + \dfrac{x_G - T}{R}, & 2(x_G - T) > W
\end{cases}$$

- **Exact $C^1$ Continuity Proof**: Inside the transition zone $|x_G - T| \le W/2$:
  $$\frac{dy_G}{dx_G} = 1 + \frac{\left(\frac{1}{R} - 1\right)\left(x_G - T + \frac{W}{2}\right)}{W}$$
  - At the lower boundary $x_G = T - W/2$: $y_G = x_G$ and $\frac{dy_G}{dx_G} = 1$.
  - At the upper boundary $x_G = T + W/2$: $y_G = T + \frac{W}{2R}$ and $\frac{dy_G}{dx_G} = \frac{1}{R}$.
  Both value and first derivative match seamlessly on both sides, eliminating harmonic clicks when speech hovers near threshold. When $W = 0$ (hard knee), the middle branch is omitted (`if x_G <= T: x_G else T + (x_G - T)/R`).
- **Non-Negative Gain Reduction Demand**: $x_L[n] = x_G[n] - y_G[n] \ge 0$.

### 3.5 Log-Domain Ballistics Filters & Dual-Stage Program-Dependent Release (`[CL-1, CL-2, CL-7, CL-14]`)
1. **Smooth Branching Peak Detector (`[CL-1]`)** — Exact independent $\tau_A$ and $\tau_R$:
   $$y_L[n] = \begin{cases} \alpha_A \, y_L[n-1] + (1 - \alpha_A) x_L[n], & x_L[n] > y_L[n-1] \\ \alpha_R \, y_L[n-1] + (1 - \alpha_R) x_L[n], & x_L[n] \le y_L[n-1] \end{cases}$$
2. **Smooth Decoupled Peak Detector (`[CL-1]`)** — Rounded attack-to-release crest transition:
   $$y_1[n] = \max\!\left(x_L[n], \; \alpha_R \, y_1[n-1] + (1 - \alpha_R) x_L[n]\right)$$
   $$y_L[n] = \alpha_A \, y_L[n-1] + (1 - \alpha_A) y_1[n]$$
   *(Exhibits slight effective release elongation $\approx \tau_A + \tau_R$, negligible when $\tau_A \ll \tau_R$, while removing sharp turnaround corners on peak crests.)*
3. **Dual-Stage Program-Dependent Release (Digital Parallel-RC Model)**:
   Run a fast release detector ($\tau_{R,\text{fast}} = \tau_R$) and a slow auxiliary release detector ($\tau_{R,\text{slow}} \approx 4\times \text{ to } 6\times \tau_R$, e.g., `400–600 ms`) concurrently on $x_L[n]$, combining via smooth envelope dominance:
   $$y_{1,\text{fast}}[n] = \max\!\left(x_L[n], \; \alpha_{R,\text{fast}} y_{1,\text{fast}}[n-1] + (1 - \alpha_{R,\text{fast}}) x_L[n]\right)$$
   $$y_{1,\text{slow}}[n] = \max\!\left(x_L[n], \; \alpha_{R,\text{slow}} y_{1,\text{slow}}[n-1] + (1 - \alpha_{R,\text{slow}}) x_L[n]\right)$$
   - Isolated transient spikes barely charge $y_{1,\text{slow}}$, so recovery tracks the fast branch without ducking the next word.
   - Sustained loud shouting drives $y_{1,\text{slow}}$ up, holding a smooth, pump-free decay.
   - **Implementation correction (Task 12-001 validation)**: the `max(x_L, …)` slow-branch form above charges instantly and shows no program dependence when prototyped; implement the charge form of §8.1 item 1 instead. See [`compressor_node_validation.md`](./compressor_node_validation.md) §3.1.

### 3.6 Uniform Vocal Leveler ("Boost Whispers & Limit Yells") — Upward Compression Mechanics
- **Critical Terminology Fix**: Boosting quiet signals **below** a threshold *reduces* dynamic range from the bottom up—this is **Upward Compression** (NOT "upward expansion", which acts *above* threshold to increase dynamic range, nor "downward expansion", which attenuates *below* threshold like a noise gate).
- **Mandatory Slow RMS Envelope ($\tau_{\text{rms,up}} \in [20, 40]\text{ ms}$)**: Upward whisper gain MUST NEVER be driven by instantaneous $|x[n]|$. Every AC vocal cycle passes through zero $2 f_0 \approx 170\text{–}500+$ times per second; instantaneous $|x[n]|$ causes whisper boost to surge at every zero-crossing of normal/loud speech, severely distorting waveforms. Reading a slow `25–30 ms` SC-HPF RMS level $L_{\text{rms}}[n]$ guarantees whisper gain tracks only genuine syllabic quietness.
- **Noise-Safe Three-Zone Upward Compression Law**:
  Let $T_{\text{up}}$ be the upward activation ceiling (aligned to or below downward threshold $T$), $T_{\text{floor}}$ be the lower vocal whisper floor (`-50 dBFS` nominal, or anchored above upstream ambient noise $\hat{F}_{\text{amb}} + 6\text{ dB}$), $T_{\text{cut}}$ be the ambient silence cutoff (`-60 dBFS`), and $G_{\text{up,max}} \in [0, 12]\text{ dB}$ be the maximum whisper boost cap:
  1. **Active / Loud Speech ($L_{\text{rms}} \ge T_{\text{up}}$)**: $G_{\text{up,target}} = 0.0\text{ dB}$.
  2. **Whisper Compression Band ($T_{\text{floor}} < L_{\text{rms}} < T_{\text{up}}$)**:
     $$G_{\text{up,raw}}(L_{\text{rms}}) = \min\!\left(G_{\text{up,max}}, \; \left(1 - \frac{1}{R_{\text{up}}}\right)(T_{\text{up}} - L_{\text{rms}})\right)$$
     where upward ratio $R_{\text{up}} \in [1.5, 3.0]$ lifts quiet syllables naturally without flattening breath nuance.
  3. **Noise-Safe Raised-Cosine Silence Taper ($T_{\text{cut}} < L_{\text{rms}} \le T_{\text{floor}}$)** & **Silence Cutoff ($L_{\text{rms}} \le T_{\text{cut}}$)**:
     $$w(L_{\text{rms}}) = \frac{1}{2}\left(1 - \cos\!\left(\pi \frac{L_{\text{rms}} - T_{\text{cut}}}{T_{\text{floor}} - T_{\text{cut}}}\right)\right), \qquad G_{\text{up,target}}(L_{\text{rms}}) = w(L_{\text{rms}}) \cdot G_{\text{up,raw}}(L_{\text{rms}})$$
     and $G_{\text{up,target}} = 0.0\text{ dB}$ for $L_{\text{rms}} \le T_{\text{cut}}$, guaranteeing $C^1$ smooth decay to zero lift in room pauses so background hiss never swells.
- **Inverted Safety Ballistics for Upward Boost**:
  - **Slow Entry Into Boost ($\tau_{\text{up,in}} \approx 60\text{–}100\text{ ms}$)**: Prevents brief inter-syllable dips or inhalations from being pumped upward.
  - **Fast Exit Out of Boost ($\tau_{\text{up,out}} \approx 5\text{–}15\text{ ms}$)**: Ensures a sudden yell immediately drops positive whisper boost back to `0.0 dB` instead of adding `+6 to +12 dB` onto the front of a scream!

### 3.7 Loudness Target & ITU-R BS.1770-4 / BS.1770-5 K-Weighting (`48 kHz`, `[CL-10, CL-11]`)
To calibrate output loudness in **LUFS** (Loudness Units relative to Full Scale) against AES TD1008 (`-18 LUFS` spoken internet stream), Apple Podcasts (`-16 LUFS`), and Discord/YouTube (`-14 LUFS`), ITU-R BS.1770-4 defines a two-stage **K-weighting** filter prior to mean-square integration over a `400 ms` momentary window:
$$H(z) = \frac{b_0 + b_1 z^{-1} + b_2 z^{-2}}{1 + a_1 z^{-1} + a_2 z^{-2}}$$
- **Stage 1 (Spherical Head High-Shelf @ `48 kHz`)**:
  $$b_0 = 1.53512485958697, \quad b_1 = -2.69169618940638, \quad b_2 = 1.19839281085285$$
  $$a_1 = -1.69065929318241, \quad a_2 = 0.73248077421585$$
- **Stage 2 (RLB High-Pass @ `48 kHz`)**:
  $$b_0 = 1.0, \quad b_1 = -2.0, \quad b_2 = 1.0, \quad a_1 = -1.99004745483398, \quad a_2 = 0.99007225036621$$
- **Mono Momentary Loudness**:
  $$L_K = -0.691 + 10 \log_{10}\!\left(\max\!\left(\frac{1}{N_{400\text{ms}}} \sum_{m=0}^{N_{400\text{ms}}-1} z_K^2[n - m], \; 10^{-12}\right)\right)\text{ LUFS}$$

---

## 4. Mathematical & DSP Foundations — Lookahead Brickwall True-Peak Limiter

### 4.1 Physics of Inter-Sample Peaks (ISPs) & Codec Overload (`[CL-9, CL-10, CL-11]`)
By the Shannon-Whittaker reconstruction theorem, an ideal DAC reconstructs discrete samples $x[n]$ into the continuous-time analog voltage waveform:
$$x_c(t) = \sum_{n=-\infty}^{\infty} x[n] \, \operatorname{sinc}(f_s t - n)$$
Discrete sample-peak checking ($|x[n]| \le C_{\text{lin}}$) **cannot prevent DAC or lossy-codec clipping**:
1. **$f_s / 4$ Sinusoid Worst Case (`+3.01 dBTP`)**: A `12 kHz` tone at `48 kHz` sampled at phases $\{45^\circ, 135^\circ, 225^\circ, 315^\circ\}$ has discrete samples $\pm \frac{\sqrt{2}}{2} \approx \pm 0.7071$ (`-3.01 dBFS`), yet its continuous peak between samples reaches `1.000` (`0.0 dBTP`). If samples sit at $\pm 1.0$, the reconstructed analog wave hits `1.414` (`+3.01 dBTP`), overloading oversampling DAC reconstruction filters.
2. **Gibbs Ringing on Clipped Transients (`+3 to +6+ dBTP`)**: Alternating full-scale bursts (`[+1, +1, -1, -1]`) reconstruct with sinc overshoot exceeding `+3.01 dBTP`.
3. **Lossy Codec Headroom Margin (`-1.0` to `-2.0 dBTP`)**: Real-time communication codecs (Opus in Discord, AAC/MP3 in streaming) quantize spectral subbands, introducing `+0.5` to `+1.5 dB` of additional reconstruction overshoot. Per **EBU R128** (`[CL-11]`) and **AES TD1008**, setting the True-Peak ceiling to **`-1.0 dBTP`** (or **`-2.0 dBTP`** for hot/codec-heavy feeds) prevents both DAC and Opus/AAC clipping.

### 4.2 4× Oversampled Polyphase FIR True-Peak Detection (`[CL-10, CL-11]`)
- **Why 4-Point Catmull-Rom Interpolation Is Insufficient**: Local cubic polynomials roll off high frequencies and underestimate high-frequency ($f_s/4 \dots f_s/2$) inter-sample peaks by **`1.0–2.0 dBTP`**, while introducing an uncompensated fractional causal shift relative to the delayed audio sample.
- **ITU-R BS.1770-4 / BS.1770-5 Annex 2 Specification**: Uses a **48-tap, 4-phase polyphase interpolating FIR filter** (12 taps per phase, upsampling `48 kHz` $\to$ `192 kHz`). For each base sample $n$, Phase $p \in \{0, 1, 2, 3\}$ evaluates fractional instant $n + p/4$:
  $$y_p[n] = \sum_{k=0}^{11} h_p[k] \, x[n - k], \qquad p_{\text{TP}}[n] = \max\!\left(|y_0[n]|, |y_1[n]|, |y_2[n]|, |y_3[n]|\right)$$
- **Normative ITU-R BS.1770-4 / BS.1770-5 Table 3 Coefficients** (Phase 3 = reverse of Phase 0; Phase 2 = reverse of Phase 1):

| Tap $k$ | Phase 0 ($\Delta = 0.00$) | Phase 1 ($\Delta = 0.25$) | Phase 2 ($\Delta = 0.50$) | Phase 3 ($\Delta = 0.75$) |
| :---: | :---: | :---: | :---: | :---: |
| `0` | `+0.0017089843750` | `-0.0291748046875` | `-0.0189208984375` | `-0.0083007812500` |
| `1` | `+0.0109863281250` | `+0.0292968750000` | `+0.0330810546875` | `+0.0148925781250` |
| `2` | `-0.0196533203125` | `-0.0517578125000` | `-0.0582275390625` | `-0.0266113281250` |
| `3` | `+0.0332031250000` | `+0.0891113281250` | `+0.1015625000000` | `+0.0476074218750` |
| `4` | `-0.0594482421875` | `-0.1665039062500` | `-0.2003173828125` | `-0.1022949218750` |
| `5` | `+0.1373291015625` | `+0.4650878906250` | `+0.7797851562500` | `+0.9721679687500` |
| `6` | `+0.9721679687500` | `+0.7797851562500` | `+0.4650878906250` | `+0.1373291015625` |
| `7` | `-0.1022949218750` | `-0.2003173828125` | `-0.1665039062500` | `-0.0594482421875` |
| `8` | `+0.0476074218750` | `+0.1015625000000` | `+0.0891113281250` | `+0.0332031250000` |
| `9` | `-0.0266113281250` | `-0.0582275390625` | `-0.0517578125000` | `-0.0196533203125` |
| `10` | `+0.0148925781250` | `+0.0330810546875` | `+0.0292968750000` | `+0.0109863281250` |
| `11` | `-0.0083007812500` | `-0.0189208984375` | `-0.0291748046875` | `+0.0017089843750` |

- **Exact Linear-Phase Group Delay**: The symmetric 48-tap prototype filter at `4×` rate has group delay $23.5$ oversampled taps, corresponding to $\Delta_{\text{TP}} = \frac{23.5}{4} = 5.875$ base samples (`~0.122 ms` @ `48 kHz`): Phase 0 centers between $n - 6$ and $n - 5$ (specifically anchored at $n - 6$ / $n - 5.875$, bracketing sample $n - 6$ across Phases 0–3).
- **Empirical Refutation of Per-Phase Table 3 Normalization & Mandatory Impulse Guard (see [`dynamics_primitives.md`](./dynamics_primitives.md) §2.1)**:
  - Although Phases 1 & 2 of unmodified BS.1770-4 Table 3 sum to `0.9730225` (`-0.2375 dB` DC gain), scaling Phases 1/2 independently by $1 / \sum_k h_p[k]$ skews high-frequency inter-phase symmetry and drives a `12 kHz` $45^\circ$ ISP sine to **`+0.2822 dBTP`** — exceeding EBU Tech 3341's `+0.2 dBTP` upper tolerance. Unmodified raw Table 3 stays strictly within `[-0.2654, +0.0447] dBTP` across `0 Hz – 20 kHz` (`+0.0138 dBTP` at DC via Phases 0/3).
  - Furthermore, because all four phases sit at half-step delays `{5.125, 5.375, 5.625, 5.875}` with max tap `0.97217` (`-0.245 dB`), evaluating true-peak requires taking the maximum alongside the `6`-sample integer-aligned base sample: $p_{\text{TP}}[n] = \max(|x[n-6]|, |y_0[n]|, |y_1[n]|, |y_2[n]|, |y_3[n]|)$ so single-sample impulses cannot leak above ceiling in discrete sample-peak checks.

### 4.3 Zero-Click, Mathematically Guaranteed Brickwall Lookahead Envelope (`[CL-3, CL-5, CL-12, CL-13]`)
- **Why Instantaneous Attack + Hard Clipping Fails**: Dropping gain instantaneously (`g[n] = g_target`) creates a step edge in the gain multiplier that generates broadband clicks, while hard-clipping residual peaks creates harsh aliasing and **regenerates inter-sample peaks above the ceiling** (`[CL-9, CL-12]`).
- **Four-Stage Signalsmith / McNally Architecture**:
  1. **Instantaneous Required Gain**:
     $$g_{\text{req}}[n] = \min\!\left(1.0, \; \frac{C_{\text{lin}}}{\max(p_{\text{TP}}[n], \, \epsilon)}\right) \in (0, 1]$$
  2. **Lookahead Sliding Minimum (Peak-Hold Window of length $L_{\text{min}} = L_{\text{sm}} + N_{\text{hold}}$)**:
     $$m[n] = \min_{0 \le k \le L_{\text{min}} - 1} g_{\text{req}}[n - k]$$
     Computed in $O(1)$ amortized/worst-case time without allocations. Holding for $N_{\text{hold}} \ge 0$ (`0.5–2.0 ms`) prevents gain flutter between adjacent vocal pitch cycles (`[CL-12, CL-13]`).
  3. **Pre-Smooth Dual-Stage Release Envelope (`r[n] <= m[n]`)**:
     Placing release *before* the FIR smoother rounds off the release onset corner automatically (`[CL-12]`). Run a fast transient branch ($\tau_{R,\text{fast}} \approx 25\text{–}45\text{ ms}$) and slow sustained branch ($\tau_{R,\text{slow}} \approx 150\text{–}350\text{ ms}$):
     $$r_{\text{fast}}[n] = \min\!\left(m[n], \; \alpha_{R,\text{fast}} r_{\text{fast}}[n-1] + (1 - \alpha_{R,\text{fast}})\cdot 1.0\right)$$
     $$r_{\text{slow}}[n] = \min\!\left(m[n], \; \alpha_{R,\text{slow}} r_{\text{slow}}[n-1] + (1 - \alpha_{R,\text{slow}})\cdot 1.0\right)$$
     *(Or release in the log domain toward $0\text{ dB}$ and clamp $\le m[n]$.)* Combining via $r[n] = \min(r_{\text{fast}}[n], r_{\text{slow}}[n])$ (or weighted soft-min bounded above by $m[n]$) guarantees $r[n] \le m[n]\;\forall n$.
  4. **Finite Non-Negative Cascaded Box-Filter Smoother ($K \in \{2, 3\}$ boxes, total length $L_{\text{sm}} \le L_{\text{min}}$)**:
     Cascading $K$ uniform box averages of lengths $L_1, \dots, L_K$ yields a finite-impulse-response kernel $h[j]$ of length $L_{\text{sm}} = 1 + \sum_{i=1}^{K}(L_i - 1)$ with $h[j] \ge 0$ and $\sum_{j=0}^{L_{\text{sm}}-1} h[j] = 1$ ($K=2$ gives a $C^1$ triangular/linear-ramp kernel; $K=3$ gives a $C^2$ quadratic B-spline S-curve):
     $$\tilde{g}[n] = \sum_{j=0}^{L_{\text{sm}}-1} h[j] \, r[n - j]$$

- **Zero-Overshoot Theorem (Formal Proof)**:
  For any transient peak detected at index $n_0$ requiring gain $g_0 = g_{\text{req}}[n_0]$, the sliding minimum enforces $r[n] \le m[n] \le g_0$ across the entire interval $n \in [n_0, \; n_0 + L_{\text{min}} - 1]$. Since $L_{\text{sm}} \le L_{\text{min}}$, evaluating the smoother at $n = n_0 + L_{\text{sm}} - 1$ spans strictly indices inside $[n_0, \; n_0 + L_{\text{sm}} - 1]$:
  $$\tilde{g}[n_0 + L_{\text{sm}} - 1] = \sum_{j=0}^{L_{\text{sm}}-1} h[j] \, \underbrace{r[n_0 + L_{\text{sm}} - 1 - j]}_{\le \, g_0} \;\le\; g_0 \sum_{j=0}^{L_{\text{sm}}-1} h[j] = g_0$$
  Because $h[j] \ge 0$ and weights sum to $1$, **zero overshoot is mathematically guaranteed without any post-clipper**!
- **Log-Domain FIR Smoothing & Jensen's Inequality**: If smoothing is executed on $R_{\text{dB}}[n] = \ln r[n] \le 0$ instead of linear $r[n]$, strict convexity of $\exp(\cdot)$ yields $\exp\!\left(\sum_j h[j] R_{\text{dB}}[n-j]\right) \le \sum_j h[j] r[n-j] \le g_0$ — producing perceptually uniform dB/ms attack slopes that are even *slightly safer* against overshoot while maintaining exact brickwall guarantees.
- **Exact Audio Delay Alignment With 4× True-Peak FIR**:
  - **Sample-Peak Mode (`truePeak = False`)**: Delay audio by $\Delta_{\text{audio}} = L_{\text{sm}} - 1$ samples so sample $n_0$ exits exactly at $n_0 + L_{\text{sm}} - 1$ (peak-aligned with the bottom of $\tilde{g}$).
  - **4× True-Peak Mode (`truePeak = True`)**: Because the 48-tap polyphase detector introduces $\Delta_{\text{TP}} = 5.875$ base samples of group delay (straddling $n_0 + 5$ and $n_0 + 6$), delay audio by $\Delta_{\text{audio}} = (L_{\text{sm}} - 1) + 6$ samples and add $+1$ sample to $L_{\text{min}}$ (if $N_{\text{hold}} = 0$). Then all four fractional phases bracketing the delayed sample sit strictly inside the flat bottom of $m[n]$.
- **Gain-Modulation Bandwidth Physics**: Amplitude modulation $y(t) = x(t)\cdot \tilde{g}(t)$ convolves spectra ($Y(f) = X(f) * \tilde{G}(f)$). Using $K = 3$ cascaded box filters ($C^2$ S-curve) makes sidechain spectrum $|\tilde{G}(f)|$ roll off at $1/f^3$ (`-18 dB/octave`), suppressing ultrasonic sideband splatter that could otherwise synthesize *new* inter-sample peaks after multiplication (`[CL-12]`).

---

## 5. Joint System Physics: Serial Compressor $\rightarrow$ Peak Limiter Interaction

1. **Classic Two-Stage Division of Acoustic Labor ("Vocal Leveler $\rightarrow$ Brickwall Shield")**:
   - **Compressor** operates with musical RMS detection (`10 ms` integration), soft knee (`6–8 dB`), moderate ratio (`3:1–4.5:1`), and `10–15 ms` attack. It intentionally lets sharp initial consonant transients (*p, t, k, s*) pass briefly before settling into syllabic gain reduction, preserving crisp vocal intelligibility and avoiding a squashed "pumped" voice.
   - **Lookahead True-Peak Limiter** sits at the end of the processing chain (`1.5–3.0 ms` smooth lookahead, $\infty:1$ brickwall, 4× True-Peak). During normal speech it stays completely transparent (`0.0 dB` GR), engaging *only* to catch the compressor's brief transient overshoots, EQ boost spikes, or sudden screams/mic bumps.
2. **Gain Staging & Headroom Budget**:
   - Normalizing conversational speech RMS toward `-18` to `-14 dBFS` (`-16` to `-14 LUFS` K-weighted) with a compressed vocal crest factor of `8–12 dB` places normal vocal peaks at `-6` to `-2 dBTP`. This leaves `1–5 dB` of clean dynamic headroom beneath a `-1.0 dBTP` limiter ceiling, preventing constant limiting distortion during normal speech.
3. **Combined Algorithmic Latency (`48 kHz`)**:
   - Compressor defaults to **`0.0 ms` lookahead** when paired with the downstream Limiter (configurable `0–5 ms` if used standalone).
   - Limiter runs at **`1.5 ms` lookahead (`72` samples; `78` samples total delay with the `6`-sample `0.125 ms` BS.1770 true-peak FIR delay)** with a `0.5 ms` hold for ultra-low-latency gaming or **`3.0 ms` (`144` samples)** for ultra-transparent broadcast mastering.
4. **Canonical Pipeline Topology**:
   $$\text{Mic Input} \rightarrow [\text{HPF}] \rightarrow [\text{AEC}] \rightarrow [\text{Noise Gate}] \rightarrow [\text{AI Denoise}] \rightarrow \mathbf{[\text{Compressor}]} \rightarrow [\text{Graphic EQ}] \rightarrow \mathbf{[\text{Peak Limiter}]} \rightarrow \text{Virtual Output}$$
   - **Why Noise Gate & AI Denoise Precede Compressor**: Upward whisper boost (`+6 to +12 dB`) and makeup gain amplify everything below threshold; removing room hum and steady fan noise *before* compression ensures the compressor levels pure speech rather than pumping background noise.
   - **Why Graphic EQ Sits Between Compressor & Limiter**: Positive EQ vocal-presence boosts (`+4 to +6 dB` at `2–6 kHz`) alter peak amplitudes; keeping the Lookahead True-Peak Limiter strictly last guarantees nothing downstream can ever breach the `-1.0 dBTP` virtual-output ceiling.

> **Shipped order (maintainer's decision, 2026-12-08):** the topology above is the research result, not the default. The default chain is `input -> gate -> aec -> hpf -> speech_gate -> denoise -> eq -> limiter -> comp -> output` (`DefaultSettingsFactory`), so the compressor follows the limiter and its makeup can exceed the limiter ceiling; the output cap still applies.

---

## 6. Critical Audit of Pre-Research Draft Flaws, Failure Modes & Stability Guards

This literature audit identified **six critical physical/mathematical defects** in pre-research drafts that must be corrected before implementation:

1. **Zero-Crossing Distortion in Pre-Research Whisper Boost**:
   - *Flaw*: Earlier draft equations fed instantaneous $|x[n]|$ into the upward whisper boost curve. Every vocal fundamental crosses zero $2 f_0 \approx 170\text{–}500+$ times per second, causing upward boost to pulse on every zero-crossing of loud vowels and inject massive harmonic distortion.
   - *Fix*: Drive upward compression exclusively from a **`20–40 ms` SC-HPF RMS envelope** paired with inverted safety ballistics (`60–100 ms` slow boost-in, `5–15 ms` fast boost-out) and a raised-cosine silence taper (`-60` to `-50 dBFS`).
2. **Dynamics Terminology Error ("Upward Expansion" vs. "Upward Compression")**:
   - *Flaw*: Pre-research specs labeled quiet-speech boosting as "Upward Expansion."
   - *Fix*: Raising levels *below* threshold shrinks dynamic range = **Upward Compression** (upward expansion increases dynamic range *above* threshold).
3. **Limiter Step-Click & Hard-Clipper ISP Regeneration**:
   - *Flaw*: Earlier limiter drafts dropped `g_env = g_target` instantaneously (step discontinuity $\rightarrow$ audible click) and relied on a final per-sample hard-clamp guard (which generates aliasing harmonics and *re-creates* inter-sample peaks above ceiling).
   - *Fix*: Replace with the **Signalsmith sliding-minimum + hold + pre-smooth dual-release + $C^2$ 3-box FIR smoother**, whose zero-overshoot inequality guarantees $|y_{\text{TP}}[n]| \le C_{\text{lin}}$ smoothly with zero hard clipping.
4. **Catmull-Rom 4-Point True-Peak Error (`1–2 dBTP` Underestimation)**:
   - *Flaw*: 4-point Catmull-Rom cubic Hermite interpolation underestimates high-frequency ($f_s/4 \dots f_s/2$) inter-sample peaks by `1.0–2.0 dBTP` (`[CL-10]`) and introduces uncompensated fractional phase lag.
   - *Fix*: Use the normative **ITU-R BS.1770-4 Annex 2 48-tap 4-phase polyphase FIR** and align the audio delay by `6` base samples.
5. **Low-Frequency Modulation Ripple THD & Unfiltered Plosive Ducking**:
   - *Flaw*: Full-band sidechain peak detection reacts to sub-`100 Hz` plosives and individual `85–120 Hz` vocal cycles.
   - *Fix*: `100 Hz` 2nd-order Butterworth `SC-HPF` + `10 ms` RMS detector on Compressor; `0.5–1.5 ms` Hold + Dual-Stage Program-Dependent Release on Limiter.
6. **Floating-Point Drift in Running Box Sums & Log-Domain Singularities (`[CL-12]`)**:
   - *Flaw*: Naive `float32` running-sum box filters (`sum += new - old`) accumulate rounding error permanently over hours of streaming until `sum` drifts far from the true window average.
   - *Fix*: Compute sliding box averages using **drift-free sliding sums** (fixed-point integer scaling, periodic/block re-accumulation, or dual-stack sliding windows per `[CL-12]`), enforce `1e-12` log-power / `1e-6` linear floors, explicit `W = 0` hard-knee & `R = 1` unity bypass guards, and non-finite (`NaN`/`Inf`) scrubbing.

---

## 7. Specialist Preset Research, Delivery Standards & Calibrated Preset Matrices

### 7.1 Industry Gain-Staging Anchor & External Hardware / Plugin Benchmarks (`[CL-11, CL-13, CL-15, CL-16, CL-17]`)

Across studio, broadcast, and streaming engineering literature, threshold presets are meaningless without an explicit **pre-compressor gain-staging anchor**:
- **Normal speaking voice (RMS)**: **`-18 dBFS`** (syllabic peaks **`-12` to `-6 dBFS`**).
- **Quiet whisper (RMS)**: **`-38` to `-32 dBFS`**.
- **Ambient room/desk floor** (post-HPF/AEC, pre-Gate): **`-55` to `-48 dBFS`**.
- **Loud laugh / emphasis**: **`-8` to `-4 dBFS`**.
- **Sudden rage scream / mic clap**: **`0` to `+6 dBFS`** peak.
- **Target average Gain Reduction (`GR`) on normal speech**: **`3–6 dB`** (peaks **`6–10 dB`**; continuous reduction beyond `10–12 dB` causes audible pumping and breathiness `[CL-15]`).

#### External Hardware & Plugin Vocal Preset Benchmarks

| Reference System / Preset | Topology / Character | Ratio | Attack | Release | Knee / Style | Target GR / Ceiling | Source |
| :--- | :--- | :---: | :---: | :---: | :--- | :---: | :--- |
| **Symetrix 528E (Voiceover)** | VCA Channel Strip | `2:1 – 4:1` (`6:1` shout) | `5 – 10 ms` | `100 – 200 ms` | Soft/Moderate | `3 – 6 dB` avg GR | `[CL-16]` |
| **dbx 286s (Broadcast Mic)** | *OverEasy* VCA | Progressive (`OverEasy`) | Program-dependent | Density-scaled | *OverEasy* soft knee | `6 – 12 dB` broadcast | `[CL-16]` |
| **UREI 1176 $\rightarrow$ LA-2A (Serial)** | FET Peak + Opto Leveler | `4:1 – 8:1` $\rightarrow$ `~3:1` | `1 – 5 ms` $\rightarrow$ `~10 ms` | `100 – 300 ms` $\rightarrow$ 2-stage slow | Dual-stage analog | `3 – 6 dB` + `1 – 3 dB` | `[CL-14, CL-15]` |
| **RødeCaster Pro II (Voice)** | Digital Broadcast VCA | `3:1` (`T = -24 dB`) | Auto/Medium | Auto/Medium | Soft knee | `3 – 6 dB` avg GR | `[CL-16]` |
| **FabFilter Pro-C 2 (`Vocal` / `Clean`)** | Feed-Forward Log DSP | `2.5:1 – 4:1` | `10 – 30 ms` | `100 – 300 ms` (Auto) | Auto soft knee (`1–5 ms` LA) | `3 – 6 dB` avg GR | `[CL-13]` |
| **iZotope Nectar (Dual Comp)** | Fast Digital + Optical | `4:1` + `2:1` | `0.5 – 2 ms` + `~10 ms` | `80 ms` + slow | Parallel blend | Controlled peaks + body | `[CL-16]` |
| **Waves MV2 (Voice Leveler)** | Downward + Upward | Dual-path leveler | Auto | Auto | Upward lift below thresh | *Warning: amplifies room noise* | `[CL-16]` |
| **OBS / GoXLR / Elgato Streamer** | Digital Comp $\rightarrow$ Limiter | `3:1 – 4:1` (`T = -20..-24 dB`) | `2 – 6 ms` | `60 – 100 ms` | Soft/Medium | Limiter `-2.0 dBTP` (`50–60 ms` rel) | `[CL-16]` |
| **FabFilter Pro-L 2 (`Podcast` / `Transparent`)** | Lookahead True-Peak | $\infty:1$ brickwall | `1.0 – 3.0 ms` LA | Auto (`~40–75 ms`) | `Transparent` / `Modern` | `-1.0` to `-2.0 dBTP` (`4× TP On`) | `[CL-13]` |

#### Platform Delivery Loudness & True-Peak Ceiling Specifications

| Platform / Standard | Target Loudness (LUFS / LKFS) | True-Peak Ceiling (dBTP) | Normalization / Delivery Notes |
| :--- | :---: | :---: | :--- |
| **Apple Podcasts** | `-16 LUFS` (Stereo) / `-19 LUFS` (Mono) | **`-1.0 dBTP`** | Industry-standard spoken-word RSS delivery specification (`[CL-17]`). |
| **Spotify / YouTube** | `-14 LUFS` | **`-1.0 dBTP`** (`-2.0 dBTP` hot) | YouTube is down-only; Spotify recommends `-2.0 dBTP` for louder masters (`[CL-17]`). |
| **Amazon Music** | `-14 LUFS` | **`-2.0 dBTP`** | Extra `1 dB` margin for lossy codec encoding (`[CL-17]`). |
| **Twitch / Discord (Live Voice)** | Unnormalized (target `-16` to `-14 LUFS`) | **`-1.0` to `-1.5 dBTP`** | Raw/pass-through voice channels; Opus MDCT benefits from `-1.0` to `-1.5 dBTP` headroom (`[CL-11, CL-17]`). |
| **EBU R128 (EU Broadcast)** | `-23.0 LUFS` ($\pm 0.5$) | **`-1.0 dBTP`** | Statutory European broadcast standard (`[CL-11]`). |
| **ATSC A/85 (US TV Broadcast)** | `-24.0 LKFS` ($\pm 2.0$) | **`-2.0 dBTP`** | North American broadcast television loudness standard (`[CL-17]`). |
| **Audible ACX (Audiobooks)** | `-18` to `-23 dB RMS` | **`-3.0 dBTP`** (Strict Max) | Automated QC rejects files exceeding `-3.0 dB` peak (`[CL-17]`). |

---

### 7.2 Critical Audit of Existing Mockup Presets & Basic Macro Math (`[CL-15, CL-16, CL-17]`)

Auditing Simply Voice's pre-research preset dictionary (`design/mockup/mockup.js`) against the gain-staging math and external standards above revealed **four concrete preset bugs** that must be corrected:

1. **Makeup + Upward Whisper Boost Double-Counting & Dynamics Inversion (`whispers` & `uniform`)**:
   - *Bug*: The pre-research `whispers` preset set `thresh = -32.0 dBFS`, `ratio = 3.5:1`, `makeup = +8.5 dB`, and `whisperBoost = +11.0 dB`. For normal `-18.0 dBFS` speech, downward compression applied `-10.0 dB` GR, yielding `-28.0 + 8.5 = -19.5 dBFS` output. Meanwhile, a `-35.0 dBFS` whisper suffered `0 dB` downward GR and received both `+8.5 dB` static makeup AND up to `+11.0 dB` upward boost (`+19.5 dB` total!), pushing the whisper to `-15.5 dBFS` — **`4.0 dB` LOUDER than normal speech** while lifting `-48 dBFS` room breaths to `-28.5 dBFS`.
   - *Fix*: Keep downward threshold $T_{\text{down}}$ inside the specialist speech range (`-26` to `-15 dBFS`), calibrate static `makeup` strictly to compensate nominal `-18 dBFS` downward GR (`+1.0` to `+4.5 dB`), and rely exclusively on **noise-safe slow-RMS upward compression** below $T_{\text{up}}$ for whisper lift.
2. **Basic Mode Macro Coupling Flaw**:
   - *Bug*: Pre-research Basic macro math coupled `whisperBoost` (`wb`) to dragging downward threshold down to `-32 dBFS` (`-15 - (wb/12)*17`) while stacking static makeup (`0.55*wb + 2.5*yt/100`), causing the dynamics inversion above.
   - *Fix*: Decouple the three Basic macros cleanly:
     - `yellTame` ($yt \in [0, 100]\%$) governs **downward compression**:
       $$T_{\text{down}} = -16.0 - 0.06\,yt \in [-22.0, -16.0]\text{ dBFS}, \quad R_{\text{down}} = 2.0 + 2.0\!\left(\frac{yt}{100}\right) + 4.0\!\left(\frac{yt}{100}\right)^2 \in [2.0, 8.0], \quad \tau_A = 22.0 - 18.0\!\left(\frac{yt}{100}\right) \in [4.0, 22.0]\text{ ms}$$
     - `whisperBoost` ($wb \in [0, 12]\text{ dB}$) governs **pure noise-safe upward compression** below $T_{\text{up}} = -24.0\text{ dBFS}$:
       $$G_{\text{up,max}} = wb\text{ dB}, \qquad R_{\text{up}} = 1.0 + 0.20\,wb \in [1.0, 3.4]$$
       paired with the `-60` to `-50 dBFS` raised-cosine silence taper (Section 3.6).
     - `targetVol` ($tv \in [-12, +12]\text{ dB}$) offsets auto-calibrated nominal makeup:
       $$G_{\text{makeup}} = \operatorname{clamp}\!\left(0.75 \cdot \text{GR}_{\text{down}}(-18.0) + 1.5 + tv, \; -12.0, \; 18.0\right)\text{ dB}$$
       keeping `-18 dBFS` normal speech centered near `-16.5 dBFS` (`~-16 LUFS`) regardless of `whisperBoost`.
3. **Non-Compliant Limiter Ceilings (`-0.5 dBFS` & `0.0 dBFS`)**:
   - *Bug*: Pre-research presets set `broadcast_master`, `broadcast_pro`, `far_quiet`, and `far_noisy` ceilings to `-0.5 dBFS`, and `loud_max` to `0.0 dBFS`. Neither meets EBU R128 / Apple Podcasts (`-1.0 dBTP`) nor provides the `+0.5` to `+1.5 dB` Opus/AAC codec margin (`[CL-11, CL-17]`).
   - *Fix*: Enforce `-1.0 dBTP` on `broadcast_master` / `gamer_scream` / `far_quiet` / `broadcast_pro`, `-1.5 dBTP` on `opus_discord_safe` and noisy/construction presets, `-3.0 dBTP` on `headphone_safe` (matching Audible ACX), and `-0.3 dBTP` on `loud_max`.
4. **Excessive Stacked Gain & Noisy-Room Upward Boost (`far_quiet`, `far_noisy`, `close_construction`)**:
   - *Bug*: `far_quiet` stacked `+5.0 dB` input trim + `+6.5 dB` makeup + `+8.0 dB` whisper boost + `+6.0 dB` EQ (`+25.5 dB` combined lift), while `far_noisy` and `close_construction` applied `+6.0` to `+7.5 dB` upward whisper boost in noisy rooms, pumping traffic and drill rumble whenever speech opened the gate.
   - *Fix*: Since `input.trim` (`+4.5` to `+5.0 dB`) already normalizes far-field mics to `-18 dBFS`, keep `comp.makeup` moderate (`+2.5` to `+3.5 dB`), and curb `whisperBoost` in noisy environments (`+2.0 dB` for `close_noisy`, `+1.5 dB` for `far_noisy`, `0.0 dB` Off for `close_construction` per `[CL-15, CL-16]`).

---

### 7.3 Calibrated Compressor Node Presets (`6` Simply Voice Presets)

| Preset ID & Name | $T_{\text{down}}$ (dBFS) | $R_{\text{down}}$ | Knee $W$ | Attack $\tau_A$ | Release (Fast / Slow PDR) | SC-HPF $f_c$ | RMS Win | Makeup $G_{\text{mk}}$ | Upward Compression ($G_{\text{up,max}}$, $R_{\text{up}}$, $T_{\text{up}}$, Floor/Cut) | Basic Macros (`wb` / `yt` / `tv`) | Target LUFS & Audit Fix vs. Draft |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`balanced`** *(Factory Default · Balanced Streamer)* | `-20.0` | `3.5 : 1` | `6.0 dB` | `12.0 ms` | `100 / 450 ms` | `100 Hz` | `10 ms` | **`+2.5 dB`** *(was +4.0)* | `+4.5 dB`, `1.9:1` below `-24`, `-50/-60` | `4.5 / 45% / 0.0` | `-16.0 LUFS` · Zero over-boost; `3–6 dB` peak GR |
| **`uniform`** *(Uniform Vocal · Boost Whispers & Cap Yells)* | `-24.0` | `4.5 : 1` | `8.0 dB` | `8.0 ms` | `90 / 405 ms` | `100 Hz` | `10 ms` | **`+4.0 dB`** *(was +7.0)* | `+7.0 dB`, `2.4:1` below `-24`, `-50/-60` | `7.0 / 70% / 0.0` | `-15.0 LUFS` · Fixes `T=-28/+7 dB` saturation |
| **`whispers`** *(Late-Night Quiet Speech)* | **`-26.0`** *(was -32.0)* | `3.5 : 1` | `10.0 dB` | `12.0 ms` | `110 / 495 ms` | `100 Hz` | `12 ms` | **`+4.5 dB`** *(was +8.5)* | **`+9.0 dB`** *(was +11)*, `2.8:1` below `-24`, `-50/-60` | `9.0 / 35% / 0.0` | `-16.0 LUFS` · Eliminates `4 dB` whisper inversion |
| **`yells`** *(Gaming Scream & Laugh Tamer)* | `-16.0` | **`7.0 : 1`** *(was 8.0)* | `4.0 dB` | `4.0 ms` | `65 / 292.5 ms` | `120 Hz` | `5 ms` | **`+1.5 dB`** *(was +2.5)* | `+1.5 dB`, `1.3:1` below `-24`, `-50/-60` | `1.5 / 90% / 0.0` | `-14.0 LUFS` · Preserves consonant snap while clamping yells |
| **`broadcast`** *(Pro Broadcast Radio / Podcast)* | `-21.0` | `4.0 : 1` | `8.0 dB` | `10.0 ms` | `110 / 495 ms` | `90 Hz` | `10 ms` | **`+3.5 dB`** *(was +5.5)* | `+4.0 dB`, `1.8:1` below `-24`, `-50/-60` | `4.0 / 60% / 0.0` | `-16` to `-18 LUFS` · Matches Symetrix / Pro-C 2 Vocal |
| **`gentle`** *(Gentle Natural Voice / Audiobook)* | `-15.0` | `2.2 : 1` | `6.0 dB` | `18.0 ms` | `130 / 585 ms` | `80 Hz` | `15 ms` | **`+1.0 dB`** *(was +1.5)* | **`0.0 dB` (Off)** | `0.0 / 15% / 0.0` | `-18` to `-20 LUFS` · Transparent ACX/natural dynamics |

As built (`CompressorPresetCatalog`, `CompressorConstants`): all presets share one upward set (`UPWARD_THRESH_DB = -24`, floor/cutoff `-50/-60`), only the boost differs, with $R_{\text{up}} = 1 + 0.20\,wb$ in Basic mode; the slow release is `PDR_SLOW_RATIO = 4.5` times the preset's release. Basic mode derives $T_{\text{down}}$, $R_{\text{down}}$, attack and makeup from the macros (Section 7.2); the columns for those four are the stored values that Advanced mode uses, without upward lift.

---

### 7.4 Calibrated Lookahead True-Peak Limiter Presets (`4` Simply Voice Presets + Opus Codec Variant)

| Preset ID & Name | Ceiling ($C$) | Lookahead Smooth ($L_{\text{sm}}$) | Hold ($N_{\text{hold}}$) | Release (Fast / Slow PDR) | Reaction Mode | 4× BS.1770 True-Peak | Total Latency @ `48 kHz` | Audit Fix & Rationale |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`gamer_scream`** *(Factory Default)* | `-1.0 dBTP` | `1.5 ms` (`72 smp`, 3-box) | `0.5 ms` (`24 smp`) | `35 ms` / `175 ms` | `fast` | **On** | `~1.625 ms` (`78 smp`) | Sub-`2 ms` gaming shield; EBU `-1.0 dBTP` compliant. |
| **`opus_discord_safe`** *(Codec-Hardened Variant)* | `-1.5 dBTP` | `1.5 ms` (`72 smp`, 3-box) | `0.75 ms` (`36 smp`) | `40 ms` / `200 ms` | `fast` | **On** | `~1.625 ms` (`78 smp`) | Extra `0.5 dB` margin against Opus MDCT quantization (`[CL-11]`). |
| **`headphone_safe`** *(IEM Ear Guard & ACX)* | **`-3.0 dBTP`** *(was -2.5)* | `2.0 ms` (`96 smp`, 3-box) | `1.0 ms` (`48 smp`) | `50 ms` / `250 ms` | `fast` | **On** | `~2.125 ms` (`102 smp`) | Matches Audible ACX `-3.0 dBTP` strict peak & ear protection (`[CL-17]`). |
| **`broadcast_master`** *(Podcast / Broadcast)* | **`-1.0 dBTP`** *(was -0.5)* | **`3.0 ms`** (`144 smp`, was 1.5) | `1.0 ms` (`48 smp`) | `75 ms` / `375 ms` | `smooth` | **On** | `~3.125 ms` (`150 smp`) | Compliant with EBU R128 / Apple Podcasts; ultra-low THD (`[CL-13, CL-17]`). |
| **`loud_max`** *(Max Safe Digital Loudness)* | **`-0.3 dBTP`** *(was 0.0)* | `1.0 ms` (`48 smp`, 3-box) | `0.5 ms` (`24 smp`) | `40 ms` / `200 ms` | `fast` | **On** | `~1.125 ms` (`54 smp`) | Prevents `0.0 dBFS` DAC reconstruction overload (`[CL-9]`). |

The slow release is the one `SafetyLimiter` derives: 5 times the fast release, held within `100` to `500 ms`.

---

### 7.5 Calibrated Overarching Pipeline-Wide Presets (`comp` + `limiter` Co-Tuned to Mic Distance & Room Noise)

| Overarching Profile | Input Trim | Compressor Settings (`T`, `R`, `W`, `att`, `rel`, `makeup`, `upBoost`) | Limiter Settings (`ceiling`, `mode`, `LA`, `rel`) | Co-Tuning Rationale |
| :--- | :---: | :--- | :--- | :--- |
| **`close_balanced`** | `0.0 dB` | `T -20.0`, `R 3.2:1`, `W 6.0`, `att 14 ms`, `rel 100/450 ms`, `mk +2.5 dB`, `up +4.0 dB` | `-1.0 dBTP`, `fast`, `1.5 ms`, `35/180 ms` | Clean `5–10 cm` vocal leveling; gentle `3–5 dB` GR. |
| **`close_noisy`** *(Keyboard / Fans)* | `0.0 dB` | `T -19.0`, `R 3.5:1`, `W 6.0`, `att 10 ms`, `rel 90/400 ms`, `mk +2.5 dB`, **`up +2.0 dB`** *(was +5.5)* | `-1.0 dBTP`, `fast`, `1.5 ms`, `35/180 ms` | Curbs upward boost so residual keyboard clatter stays buried. |
| **`close_construction`** *(Heavy Noise)* | `0.0 dB` | `T -18.0`, `R 4.0:1`, `W 5.0`, `att 8 ms`, `rel 80/350 ms`, `mk +2.5 dB`, **`up 0.0 dB (Off)`** *(was +6.0)* | **`-1.5 dBTP`** *(was -1.0)*, `fast`, `1.5 ms`, `35/180 ms` | Disables upward lift completely to avoid pumping drill/traffic bleed. |
| **`far_quiet`** *(`30–50 cm`, Quiet)* | `+5.0 dB` | **`T -22.0`** *(was -26)*, **`R 3.8:1`** *(was 4.5)*, `W 8.0`, `att 12 ms`, `rel 110/480 ms`, **`mk +3.5 dB`** *(was +6.5)*, **`up +5.5 dB`** *(was +8.0)* | **`-1.0 dBTP`** *(was -0.5)*, `smooth`, `2.5 ms`, `65/300 ms` | Accounts for `+5 dB` input trim already normalizing level to `-18 dBFS`. |
| **`far_noisy`** *(`30–50 cm`, Traffic/AC)* | `+4.5 dB` | **`T -20.0`** *(was -24)*, `R 3.8:1`, `W 6.0`, `att 10 ms`, `rel 95/420 ms`, **`mk +3.0 dB`** *(was +5.5)*, **`up +1.5 dB`** *(was +7.5)* | **`-1.5 dBTP`** *(was -0.5)*, `smooth`, `2.0 ms`, `55/260 ms` | Prevents lifting distant room echo & traffic behind speech. |
| **`broadcast_pro`** *(Treated Studio)* | `0.0 dB` | `T -21.0`, `R 4.0:1`, `W 8.0`, `att 10 ms`, `rel 110/500 ms`, **`mk +3.5 dB`** *(was +5.0)*, **`up +4.0 dB`** *(was +6.5)* | **`-1.0 dBTP`** *(was -0.5)*, `smooth`, `3.0 ms`, `75/350 ms` | EBU R128 / Apple Podcasts compliant broadcast chain. |

As built: only `far_quiet` and `far_noisy` remain, as ready-made setups in `UsageProfileCatalog` (`src/config/usage_profile_catalog/`). The other four rows are history: their presets were removed with settings schema 12. Of the compressor and limiter settings in this table the two take only the ceiling and `upBoost` (`PD-001` in `KNOWN_DEFECTS.md`). Their other compressor values are their own, and the limiter's look-ahead and release are those of the reaction mode (`fast` 1.5 / 35 ms, `smooth` 3.0 / 75 ms), so both run at 3.0 ms / 75 ms.

---

### 7.6 Quantitative Static Gain-Staging & Monotonicity Verification Table

Evaluated with the static equations of Sections 3.4 & 3.6 (assuming `0 dB` input trim), per node mode, because no mode produces both a preset's stored $T$ / $R$ and the upward lift. **Basic** derives $T_{\text{down}}$, $R_{\text{down}}$ and makeup from `yellTame` / `targetVol` and adds the upward lift of `whisperBoost`; **Advanced** uses the preset's stored $T_{\text{down}}$, $R_{\text{down}}$, knee and makeup, without upward lift. The values are steady-state compressor outputs; all lie below `-1.0 dBTP`, so a `-1.0 dBTP` limiter behind the compressor leaves them unchanged.

**Basic mode**

| Input Level (dBFS) | Acoustic Role | **`balanced`** | **`uniform`** | **`whispers`** | Verified Physical Invariant |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **`-60.0 dBFS`** | Silence / Room Pause | `GR 0.0`, `Up 0.0` $\rightarrow$ `-57.88` | `GR 0.0`, `Up 0.0` $\rightarrow$ `-57.03` | `GR 0.0`, `Up 0.0` $\rightarrow$ `-57.83` | **Zero silence swell** (makeup only) |
| **`-36.0 dBFS`** | Quiet Whisper | `GR 0.0`, `Up +4.5` $\rightarrow$ `-29.38` | `GR 0.0`, `Up +7.0` $\rightarrow$ `-26.03` | `GR 0.0`, `Up +7.71` $\rightarrow$ `-26.12` *(reaches `+9.0` at `-42`)* | **Audible whisper lift** (`+4.5` to `+9.0 dB`) |
| **`-18.0 dBFS`** | Normal Speech (RMS) | `GR -0.83`, `Up 0.0` $\rightarrow$ `-16.71` | `GR -1.95`, `Up 0.0` $\rightarrow$ `-16.99` | `GR -0.89`, `Up 0.0` $\rightarrow$ `-16.72` | **Strictly monotonic**: whispers remain `9.0–12.7 dB` below normal speech |
| **`-8.0 dBFS`** | Loud Laugh / Emphasis | `GR -7.82`, `Up 0.0` $\rightarrow$ `-13.69` | `GR -9.92`, `Up 0.0` $\rightarrow$ `-14.96` | `GR -6.93`, `Up 0.0` $\rightarrow$ `-12.76` | **Uniform leveling**: `28 dB` speech swing compressed to `11–16 dB` |
| **`+6.0 dBFS`** | Sudden Scream Transient | Steady `-9.92` | Steady `-12.35` | Steady `-8.38` | A limiter behind the compressor catches the attack transient at **`-1.0 dBTP`** |

**Advanced mode**

| Input Level (dBFS) | Acoustic Role | **`balanced`** | **`uniform`** | **`whispers`** | Verified Physical Invariant |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **`-60.0 dBFS`** | Silence / Room Pause | `GR 0.0`, `Up 0.0` $\rightarrow$ `-57.5` | `GR 0.0`, `Up 0.0` $\rightarrow$ `-56.0` | `GR 0.0`, `Up 0.0` $\rightarrow$ `-55.5` | Makeup only |
| **`-36.0 dBFS`** | Quiet Whisper | `GR 0.0`, `Up 0.0` $\rightarrow$ `-33.5` | `GR 0.0`, `Up 0.0` $\rightarrow$ `-32.0` | `GR 0.0`, `Up 0.0` $\rightarrow$ `-31.5` | No upward lift in this mode |
| **`-18.0 dBFS`** | Normal Speech (RMS) | `GR -1.49`, `Up 0.0` $\rightarrow$ `-16.99` | `GR -4.67`, `Up 0.0` $\rightarrow$ `-18.67` | `GR -5.71`, `Up 0.0` $\rightarrow$ `-19.21` | Whispers remain `12.3–16.5 dB` below normal speech |
| **`-8.0 dBFS`** | Loud Laugh / Emphasis | `GR -8.57`, `Up 0.0` $\rightarrow$ `-14.07` | `GR -12.44`, `Up 0.0` $\rightarrow$ `-16.44` | `GR -12.86`, `Up 0.0` $\rightarrow$ `-16.36` | `28 dB` speech swing compressed to `15–20 dB` |
| **`+6.0 dBFS`** | Sudden Scream Transient | Steady `-10.07` | Steady `-13.33` | Steady `-12.36` | As above |

In the shipped default chain the limiter sits **before** the compressor (Section 5), so there the limiter does not guard the compressor's transients.

---

## 8. Direct Mapping to Simply Voice S3/S4 Architecture

This section maps the peer-reviewed mathematics and preset audits in Sections 2–7 onto Simply Voice's layered S3/S4 library architecture (see [`docs/plans/m12_compressor_and_limiter_plan.html`](../plans/_legacy/m12_compressor_and_limiter_plan.html)):

### 8.1 Implementation Refinements Derived From Equations & Standards

1. **Slow-Capacitor Charge Constant ($\tau_{\text{charge}}$) in Dual-Stage PDR**:
   - Real parallel-RC circuits (`[CL-7, CL-14]`) charge the slow capacitor during loud passages and discharge it during recovery. To distinguish isolated vocal plosives (`< 15 ms`) from sustained loud phrases without instant latch-up, the slow release branch tracks the fast branch with asymmetric charge/discharge ballistics:
     - **Compressor**: $\tau_{\text{charge}} = \max(35\text{ ms}, \; 0.5 \cdot \tau_R)$ when $y_{1,\text{fast}}[n] > y_{1,\text{slow}}[n-1]$; $\tau_{R,\text{slow}} = 4.5 \cdot \tau_R$ during decay, taking $y_{\text{comb}}[n] = \max(y_{1,\text{fast}}[n], \; y_{1,\text{slow}}[n])$ prior to attack smoothing.
     - **Limiter**: $\tau_{\text{charge}} = \max(35\text{ ms}, \; 0.8 \cdot \tau_{R,\text{fast}})$ when $r_{\text{fast}}[n] < r_{\text{slow}}[n-1]$; $\tau_{R,\text{slow}} = \operatorname{clamp}(5.0 \cdot \tau_{R,\text{fast}}, \; 100\text{ ms}, \; 500\text{ ms})$ during release, taking $r_{\text{dB}}[n] = \min(r_{\text{fast}}[n], \; r_{\text{slow}}[n]) \le m_{\text{dB}}[n]$ unconditionally before the FIR smoother.
2. **Phase-Bracketed True-Peak Hold Floor (`N_hold_eff`)**:
   - In `truePeak=True` mode, the 48-tap BS.1770-4 polyphase FIR (`6` base samples group delay) reconstructs 4 fractional phases between `[n-6]` and `[n-5]`. Setting $N_{\text{hold,eff}} = \max(N_{\text{hold}}, 4)$ when `truePeak=True` (zero extra audio latency, since lookahead span $S$ governs delay $\Delta_{\text{audio}} = S + 6$) guarantees the envelope stays flat below or equal to the required gain across all 4 fractional sinc phases simultaneously, mathematically preserving $|y_{\text{TP}}[n]| \le C_{\text{lin}}$ with **no hard clipper**.

### 8.2 Layer-by-Layer Architecture Mapping

| Research Spec (§) | Simply Voice Library / Package | Class / Component | Key Contract / Constraint |
| :--- | :--- | :--- | :--- |
| **§3.2 / §4.3** Log-lin arrays | `src/dsp_math/dsp_unit_converter/dsp_unit_converter.py` | `DspUnitConverter.s_DbToLinearInto()` | Single home for vectorized $10^{\text{dB}/20}$; uses `DspConstants` |
| **§4.3** Lookahead min | `src/dsp_math/sliding_window_min/sliding_window_min.py` | `SlidingWindowMin` | van Herk-Gil-Werman (`minimum_filter1d`) block path, distinct from STFT `SubWindowMinimum` |
| **§4.3 / §6** Drift-free 3-box FIR | `src/dsp_math/cascaded_box_smoother/cascaded_box_smoother.py` | `CascadedBoxSmoother` | Fixed-point `int64` (`1 << 32`) + vectorized `cumsum`, $K=3$ box stages ($C^2$ S-curve), conservative `// L` negative floor |
| **§4.2** 4× BS.1770 True-Peak | `src/dsp_math/true_peak_oversampler/true_peak_oversampler.py` | `TruePeakOversampler` | Unmodified normative 48-tap BS.1770-4/5 Table 3 polyphase FIR (`lfilter`) + aligned `\|x[n - 6]\|` impulse guard, delay `6` smp (see [`dynamics_primitives.md`](./dynamics_primitives.md)) |
| **§3.7** BS.1770 K-Weighting | `src/dsp_math/k_weighting_loudness_meter/k_weighting_loudness_meter.py` | `KWeightingLoudnessMeter` | 2-stage K-weighting `BiquadSosCascade` + `400 ms` sliding MS $\to$ Momentary LUFS |
| **§4.1–4.3** Reusable brickwall core | `src/dsp_output_controls/safety_limiter/safety_limiter.py` | `SafetyLimiter(ILevelStage)` | Fulfills reserved `SafetyLimiter` slot in `dsp_output_controls`; 4-stage Signalsmith zero-overshoot |
| **§3.1–3.6 / §7.2–7.3** Compressor | `src/dsp_nodes/compressor/` | `CompressorNode`, `UpwardBoostComputer`, `CompressorBallisticsSmoother`, `CompressorSidechainFilter`, `CompressorLevelDetector`, `CompressorMacroMapper`, `EffectiveCompressorProfile`, `CompressorConstants`, `CompressorPresetCatalog`, `CompressorParamKeys`, `CompressorTelemetryKeys`, `enums.py` | One class per file and folder; Basic decoupled macros vs. pure Advanced downward curve; `100 Hz` SC-HPF; `10 ms` / `28 ms` dual RMS; CLI `__init__.py` |
| **§4.1–4.3 / §7.4** Limiter | `src/dsp_nodes/limiter/` | `PeakLimiterNode`, `LimiterConstants`, `LimiterParamKeys`, `LimiterTelemetryKeys`, `enums.py` | Composes `SafetyLimiter` + `HeadroomMeter` from `dsp_output_controls`; CLI `__init__.py` |
| **§7.1–7.5** Registry, V4 & UI | `src/dsp_nodes/default_node_catalog/default_node_catalog.py`, `src/config/settings_schema_migrator/settings_schema_migrator.py`, `frontend/webapp/` | `DefaultNodeCatalog`, `SettingsSchemaMigrator` (V4), Vue node panels | Unlocks `comp` & `limiter` in `--test-env`; V3 $\to$ V4 topology & preset migration; decoupled Basic UI + live LUFS / True-Peak / GR telemetry |
