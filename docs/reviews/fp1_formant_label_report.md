# FP1 formant label report (training step T2b)

2026-12-21. Covers the first three formants; it is extended in step T3a.

## Verdict

The first and second bands are usable. The third band is wrong for lower voices: the tracker often takes the fourth resonance (F4) for the third. A small change fixes the direction of the error; it is proposed below and not yet applied.

The fix below is now part of the revised plans (version 4.0, training step T3a).

## What was checked

157 LibriSpeech speakers, 2495 utterances (up to 16 per speaker). Praat 6.1.38 (Burg method, 5 formants, ceiling 5500 Hz when the speaker's median pitch is above 165 Hz, else 5000 Hz) ran separately on the same 20 ms hops; it is not a dependency of the project (plan D10). Praat is a second estimator, not ground truth: hand-corrected labels need the licensed TIMIT recordings.

A speaker's band runs from the 10th to the 90th percentile of each formant over their speech, plus 50 Hz. "Base" is the bottom of the band and "top" is base plus range.

## Hop by hop, voiced speech (682,647 hops)

| Formant | Median difference | Within 10 % | Within 20 % | Found by our tracker |
| :--- | --: | --: | --: | --: |
| F1 | 26 Hz | 70 % | 90 % | 92 % |
| F2 | 31 Hz | 84 % | 89 % | 94 % |
| F3 | 51 Hz | 78 % | 83 % | 90 % |

## Speaker bands: current labels against Praat (voiced hops)

| Edge | Median difference | Correlation across speakers | Same speaker, other 8 utterances |
| :--- | --: | --: | --: |
| F1 base | 24 Hz | 0.95 | 0.97 |
| F1 top | 31 Hz | 0.71 | 0.93 |
| F2 base | 81 Hz | 0.73 | 0.89 |
| F2 top | 100 Hz | 0.69 | 0.88 |
| F3 base | 223 Hz | 0.47 | 0.85 |
| F3 top | 391 Hz | -0.21 | 0.88 |

The last column shows the labels are stable: a speaker gets nearly the same bands from different sentences. Stable is not the same as right, as F3 shows.

Praat run on all speech hops puts the F1 top near 1112 Hz against our 772 Hz. That comes from consonants such as s and f, which have no first formant; on voiced hops Praat gives 792 Hz.

## The F3 fault

| Average F3 band | Higher voices | Lower voices |
| :--- | :--- | :--- |
| Current tracker | 2302 to 3412 Hz | 2230 to **3518** Hz |
| Praat | 2157 to 3250 Hz | 1936 to 2933 Hz |
| Proposed tracker | 2289 to 3310 Hz | 2195 to 3106 Hz |

Lower voices should not reach higher than higher ones. F4 sits near 3300 to 3500 Hz in lower voices, inside the tracker's F3 search range (up to 3900 Hz).

## Proposed change

Cap the F3 search by the speaker's pitch: 3300 Hz for median pitch up to 165 Hz, 3700 Hz above it.

| Edge | Against Praat: difference | Correlation | Other 8 utterances |
| :--- | --: | --: | --: |
| F3 base | 192 Hz (was 223) | 0.54 (was 0.47) | 0.86 |
| F3 top | 96 Hz (was 391) | 0.75 (was -0.21) | 0.93 |

F1 and F2 do not change. F3 base still disagrees; Praat's low values there look like second-formant contamination, but that is not verified.

- `LpcFormantTracker.m_pitch(clean)`: new, autocorrelation pitch. It puts 149 of 157 speakers in the same group as Praat (median difference 4.4 Hz).
- `LpcFormantTracker.m_track(clean, high_voice)`: new argument.
- `SpeakerBandLabeler.m_tracks`: takes the speaker's median pitch first. Signature unchanged.
- New constants for the 165 Hz split and the two caps.

Also tried: resampling to 11 kHz with a lower model order. It agreed a little better on F2 but missed a synthetic vowel by 23 %, over the 10 % limit (FP1-T-10), so it is not proposed.

## Other figures

- 90 % (F1), 82 % (F2) and 81 % (F3) of Praat's voiced formant values fall inside our current bands.
- Label noise between sentence sets is 0.07 to 0.12 in network output units (-1 to 1), against a spread between speakers of 0.15 to 0.27.
- 7 % of speakers have the F3 range at the network's limit; 1 % or less for the other outputs.
- F4 is not proposed as a node output: the input bands stop at 3500 Hz.

Reproduce with `t2b_label_check.py` in the research dossier (uncommitted).
