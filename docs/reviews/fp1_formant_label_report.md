# FP1 formant label report (training steps T2b and T3a)

2026-12-21. Status: **awaiting review**. Covers all five formants with the tracker used to build the current features.

## Verdict

The labels are stable for all five formants and every band is higher for higher voices. Agreement with Praat is good for F1, F4 and F5, fair for F2 and the top of F3, and weak for the bottom of F3. There is no ground truth for any of it: Praat is a second estimate, and hand-corrected tracks exist only for F1 to F3 and need the licensed TIMIT recordings.

## Method

157 LibriSpeech speakers, up to 16 utterances each. A band runs from the 10th to the 90th percentile of a formant over a speaker's speech, widened by 50 Hz. Praat 6.1.38 (Burg) ran separately on voiced hops: 5 formants for F1 to F3 (ceiling 5500 or 5000 Hz by pitch) and 6 formants for F4 and F5 (6600 or 6000 Hz). The first 8 utterances are compared with Praat; the other 8 check that a speaker gets the same band from different sentences.

## Speaker bands

| Edge | Higher voices | Lower voices | Median difference from Praat | Correlation with Praat | Same speaker, other utterances |
| :--- | --: | --: | --: | --: | --: |
| F1 base | 233 | 204 | 34 Hz | 0.87 | 0.96 |
| F1 top | 804 | 747 | 38 Hz | 0.61 | 0.94 |
| F2 base | 1121 | 1065 | 76 Hz | 0.64 | 0.84 |
| F2 top | 2381 | 2267 | 84 Hz | 0.77 | 0.89 |
| F3 base | 2206 | 2155 | 144 Hz | 0.46 | 0.87 |
| F3 top | 3287 | 3081 | 81 Hz | 0.78 | 0.87 |
| F4 base | 3357 | 3090 | 93 Hz | 0.75 | 0.95 |
| F4 top | 4420 | 4019 | 86 Hz | 0.89 | 0.96 |
| F5 base | 4247 | 3862 | 111 Hz | 0.86 | 0.96 |
| F5 top | 5456 | 5075 | 113 Hz | 0.88 | 0.89 |

The tracker found a value in 75 % (F1), 91 % (F2), 81 % (F3), 95 % (F4) and 94 % (F5) of speech hops, unvoiced ones included.

## Tracker settings, chosen against Praat

| Setting | Value |
| :--- | :--- |
| Model order | 20 |
| Pre-emphasis | 0.85 |
| Widest accepted resonance | 500 Hz for F1 to F3, 800 Hz for F4 and F5 |
| Pitch split between lower and higher voices | 165 Hz (152 of 157 speakers land in Praat's group; median pitch difference 4.2 Hz) |
| F3 search | up to 3300 Hz (lower), 3700 Hz (higher) |
| F4 search | 2800 to 4300 Hz (lower), 3100 to 4800 Hz (higher) |
| F5 search | 3600 to 5500 Hz (lower), 4000 to 6000 Hz (higher) |

- Before the pitch-dependent ranges, the tracker took F4 for F3 and lower voices appeared to reach higher than higher ones (correlation with Praat for the F3 top: -0.21).
- Pre-emphasis 0.9 agreed slightly better with Praat on the F1 base (23 Hz) but missed one synthetic vowel by 10.5 %; 0.6 passed the vowels but agreed clearly worse (49 Hz).
- On synthetic vowels with five known resonances at pitches of 100, 160 and 220 Hz, the worst error is about 8 % (limit 10 %). A pitch of 250 Hz, outside the test, can pull F1 by about 14 %.

## In the training data

- 2010 of 4000 training scenes have speech with known bands. F1 to F3 are labelled in all of them, F4 in 99 %, F5 in 95 % (narrowed audio drops the label).
- No label sits at the network's output limits.
- Spread between speakers in network output units (-1 to 1) is 0.13 to 0.31.

Reproduce with `t2b_label_check.py` and `t3a_tracker_check.py` in the research dossier (uncommitted).
