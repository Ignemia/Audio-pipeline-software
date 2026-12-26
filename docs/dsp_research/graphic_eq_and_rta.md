# M14 Visual Equalizer: research dossier

Grounds `DSP_SPECIFICATION.md` section 8. The analyzer (M15) has its own dossier, [`realtime_spectrum.md`](./realtime_spectrum.md). Design discussion:
[`m14_visual_eq_proposal.md`](../plans/m14_visual_eq_proposal.md).

## 1. Verified bibliography
| Source | How far read |
|---|---|
| Välimäki, Reiss, "All about audio equalization", Appl. Sci. 6(5):129, 2016. https://doi.org/10.3390/app6050129 | Relevant section |
| Välimäki, Liski, "Accurate cascade graphic equalizer", IEEE SPL 24(2), 2017. https://doi.org/10.1109/LSP.2016.2645280 | Abstract; method as restated below |
| Rämö, Välimäki et al., "Neurally controlled graphic equalizer", IEEE/ACM TASLP 27(12), 2019. https://doi.org/10.1109/TASLP.2019.2935809 | Relevant sections |
| Rämö, Liski, Välimäki, "Third-octave and Bark graphic-equalizer design", Appl. Sci. 10(4):1222, 2020. https://doi.org/10.3390/app10041222 | Method sections |
| Vicanek, "Matched second order digital filters", 2016 (not peer reviewed). https://www.vicanek.de/articles/BiquadFits.pdf | Read; re-checked numerically |
| Bristow-Johnson, Audio EQ Cookbook, W3C. https://www.w3.org/TR/audio-eq-cookbook/ | Relevant sections |
| Wishnick, "Time-varying filters for musical applications", DAFx-14. https://dafx14.fau.de/papers/dafx14_aaron_wishnick_time_varying_filters_for_.pdf | Read |
| Orfanidis, "Lecture notes on elliptic filter design", 2006, listed at https://www.ece.rutgers.edu/~orfanidi/ece521/ | Not read; located by search. The design itself uses SciPy `ellipord` / `ellip` |
| Bolton, "Biarc curves", Computer-Aided Design 7(2), 1975. https://doi.org/10.1016/0010-4485(75)90086-X | Not read; citation from secondary indexes |
| Fritsch, Carlson, "Monotone piecewise cubic interpolation", SIAM J. Numer. Anal. 17(2), 1980. https://doi.org/10.1137/0717021 | Not read; citation from secondary indexes |

## 2. Foundations
- **Interaction:** neighbouring peaking filters add in dB, so gains are solved, not copied (Välimäki & Reiss).
- **Fit:** least squares on the measured band overlap, after Välimäki & Liski, rebuilt numerically because band
  frequencies are free.
- **Cramping:** RBJ bells are 2.5 / 6.2 / 6.5 dB off the analog shape at 10 / 16 / 20 kHz (+12 dB, Q 1.41,
  48 kHz); matched bells 0.4 / 0.3 / 0.7 dB.
- **Removal:** Butterworth is only 3 dB down at a removed band's edges; elliptic designs reach 48 dB across the
  whole band with 3-9 sections per region.

Equations and constants: `DSP_SPECIFICATION.md` section 8.

## 3. Failure modes and guards
- float32 state is only -64 dB accurate at 31 Hz: coefficients and state are float64.
- A biarc turns back when a segment climbs steeper than its drawing scale: the scale follows the steepest slope.
- A zigzag cannot be followed by one filter per band: the reported response shows the truth.
- Filter gains can exceed point gains: limited to ±24 dB.
- A fit takes 0.6-2.8 ms, a 64-sample block 1.33 ms: design runs off the audio thread.
- Bands closer than 1/6 octave: removal depth is not guaranteed.

## 4. Defaults
Flat in every environment. Task 14-002 replaced the old presets (including the former close-mic curve) with the ten voice presets in [`eq_voice_presets.md`](./eq_voice_presets.md). Vocal ranges from vendor guides, not peer reviewed: mud 200-500 Hz, presence 1.5-5 kHz, sibilance 5-10 kHz.

## 5. Mapping to classes
`src/dsp_math`: section designer, response evaluator, elliptic design, curve interpolators, gain fitter.
`src/dsp_nodes/eq`: parameters, layout, designer, worker, filter bank, node. See
[`m14_visual_eq_plan.md`](../plans/m14_visual_eq_plan.md).

## 6. Not measured
Click level while dragging, listening quality, very uneven custom layouts.
