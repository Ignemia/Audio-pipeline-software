# M15 Live Spectrum: research dossier

Grounds the analyzer behind the equalizer curve. Plan: [`m15_live_spectrum_plan.md`](../plans/m15_live_spectrum_plan.md).

## 1. Bibliography
| Source | Used for | How far read |
|---|---|---|
| Heinzel, Rüdiger, Schilling, "Spectrum and spectral density estimation by the DFT", 2002. https://holometer.fnal.gov/GH_FFT.pdf | Scaling, noise bandwidth, Hann | In part |
| IEC 61260-1:2014, fractional-octave-band filters. https://webstore.iec.ch/en/publication/5063 | Octave ratio $G = 10^{3/10}$, band edges | Public preview |
| IEC 61672-1, sound level meters. https://cdn.standards.iteh.ai/samples/10129/775315f9a8db4fb282eb00a978dbba8e/IEC-61672-1-2002.pdf | "Fast" weighting | Public sample (2002 edition); the 125 ms value from a secondary source |
| EBU Tech 3205-E, 1979. https://tech.ebu.ch/docs/tech/tech3205.pdf | Programme meters fall 24 dB in 2.8 s | In part |
| Holighaus et al., "A framework for invertible, real-time constant-Q transforms", 2013. https://doi.org/10.1109/tasl.2012.2234114 | Constant-Q trades delay for resolution | In part |
| Fitz, Fulop, "A unified theory of time-frequency reassignment", 2009. https://arxiv.org/abs/0903.3080 | Reassignment does not add resolution | In part |
| Javed, McDonnel, Elmqvist, "Graphical perception of multiple time series", 2010. https://doi.org/10.1109/tvcg.2010.162 | Overlaid curves compare fastest locally | In part |
| L'Yi, Jo, Seo, "Comparative layouts revisited", 2021. https://doi.org/10.1109/tvcg.2020.3030419 | Same | In part |
| FabFilter Pro-Q help. https://www.fabfilter.com/help/pro-q/using/analyzer and Voxengo SPAN. https://www.voxengo.com/product/span/ | Common ranges and tilt | Vendor text |

Not read, nothing rests on them: Welch 1967 (https://doi.org/10.1109/TAU.1967.1161901), Harris 1978
(https://doi.org/10.1109/PROC.1978.10837), Tylka et al. 2017 (https://doi.org/10.17743/jaes.2016.0053).

## 2. Method
- **Frames:** Hann window; 8192 and 2048 samples at 48 kHz (nearest power of two at other rates), ending at the same sample.
- **Bands:** centres $1000 \cdot G^{k/12}$ from 20 Hz to 20 kHz, each 1/6 octave wide and at least 4 bins.
- **Power:** $P_N = \frac{4}{N S_2} \sum_{k \in band} |X_k|^2$, $S_2 = \sum w_j^2$. A full-scale sine reads 0 dB.
- **Join:** $u = clip(\log_2(f / 1131), 0, 1)$, $P = (1-u) P_{8192} + u P_{2048}$, $L = 10 \log_{10} P$.
- **Fall:** $y_t = \max(L_t, y_{t-1} - 35 \Delta t)$: rises at once, falls at most 35 dB/s.

## 3. Measured
Synthetic signals, and six recordings of three speakers (clean and noisy) at 48 kHz.

| Setup | 100 Hz voice: dip between harmonics 1 and 2 | Rise of a 150 Hz tone to -3 dB | Same at 5 kHz |
|---|---|---|---|
| 2048 (old spec) | none, they merge | 23 ms | 22 ms |
| 4096 | 14 dB | 46 ms | 43 ms |
| **8192 + 2048** | 59 dB | 91 ms | 22 ms |

| Join | Step between neighbours at the join, median / 95 % | Typical pair of neighbours |
|---|---|---|
| Hard switch at 1.6 kHz | 3.7 / 12.0 dB | 1.9 / 7.3 dB |
| **Blend 1131 to 2263 Hz** | no longer stands out | 1.9 / 7.2 dB |

| Fall | Change per picture (median) | Direction changes over 3 dB, per second and band | Dip between harmonics 2 and 3 of a voice gliding half an octave per second |
|---|---|---|---|
| 60 dB/s (old spec) | 2.0 dB | 5.0 | 26 dB |
| **35 dB/s** | 1.2 dB | 3.7 | 16 dB |
| 20 dB/s | 0.7 dB | 2.5 | 9 dB |

- 35 dB/s matches the IEC "Fast" weighting (34.7 dB/s, derived from 125 ms).
- A pure tone reads within 0.4 dB at 12 rates from 8 to 192 kHz. With bands 1/12 octave wide it read up to 3 dB low.
- A power sum beats the strongest bin per band, which reads tones up to 1.4 dB low and steps 3.9 dB at the join.
- Speech bands lie between about -76 and -13 dB: the range -90 to 0 fits without a tilt, and the labels stay true.
- The section 9 formula of the old spec reads a full-scale sine at -12 dB.
- "After" computed per FFT bin (old spec) differs from the really filtered voice by up to 3.0 dB for 95 % of the bands, with
  rare outliers of 43 dB, on a curve with a removed band. Measuring also shows bypass and curve changes as they happen.
- Before and after taken 480 samples apart show a flat +6 dB gain wrong by up to 3.9 dB (95 %). Aligned they are exact.
- Both FFTs with the band sums cost about 0.14 ms per side.

## 4. Rejected
A third FFT (only gains 40 ms around 1 kHz), constant-Q and filter banks (no faster at low frequencies), reassignment (more
than doubles the scatter of noise), a tilt (made for music, falsifies the labels).

## 5. Limits
- Below about 200 Hz the 4-bin minimum is wider than 1/6 octave, so noise reads high: +2.9 dB at 100 Hz, +5.9 dB at 50 Hz.
  Tones read right.
- No study of how calm a moving spectrum should be was found. 35 dB/s needs a look by the user.
- A display, not an IEC class 1 or 2 instrument.
