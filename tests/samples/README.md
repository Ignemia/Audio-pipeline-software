# Test samples

Six 20 s mono WAV files (48 kHz, 16-bit PCM) used by the smoke, integration and DSP regression tests. They come in three pairs. Each pair is the same recording, once clean and once with noise added.

| Pair | Clean | Noisy |
|---|---|---|
| 1 | `speaker_1_clean_48k.wav` | `speaker_1_noisy_48k.wav` |
| 2 | `speaker_2_clean_48k.wav` | `speaker_2_noisy_48k.wav` |
| 3 | `speaker_3_clean_48k.wav` | `speaker_3_noisy_48k.wav` |

`speaker_1_clean_48k.wav` is the default sample behind `SampleAudio` in `tests/support/sample_audio/`.

## Source and licence

The speech comes from the **clean** part of:

> Valentini-Botinhao, Cassia. (2017). *Noisy speech database for training speech enhancement algorithms and TTS models*, 2016 [sound]. University of Edinburgh. School of Informatics. Centre for Speech Technology Research (CSTR). https://doi.org/10.7488/ds/2117

The database took the speech from the [CSTR VCTK Corpus](https://doi.org/10.7488/ds/1994). It is licensed under the
[Creative Commons Attribution 4.0 International licence (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/); the licence file on the dataset page was read on 2026-12-29. The six clips here are changed versions under the same licence. The authors do not endorse this project. No noise of the database is used.

## What was changed

| Clip | Speaker | Sentences, each with its start in the clip | Noise below the speech |
|---|---|---|---|
| 1 | `p232`, low voice | `001` 0.65 s, `002` 2.40 s, `010` 5.20 s, `007` 7.65 s, `017` 11.70 s, `016` 14.70 s | -3.5 dB (louder than the speech) |
| 2 | `p257`, higher voice | `010` 0.50 s, `004` 2.80 s, `007` 6.65 s, `012` 10.20 s, `011` 14.55 s | -2.5 dB (louder than the speech) |
| 3 | `p226`, low voice | `001` 0.74 s, `007` 2.50 s, `010` 7.00 s, `013` 10.40 s, `014` 14.90 s | 8 dB |

Speakers `p232` and `p257` are from `clean_testset_wav.zip`, `p226` from `clean_trainset_28spk_wav.zip`. The files were 48 kHz, 16 bit, mono already.

1. Each sentence: rumble below 70 Hz removed (4th order Butterworth high-pass, run forwards and backwards), then cut from 0.1 s before the first to 0.15 s after the last 5 ms frame within 20 dB of its loud speech (95th percentile), 10 ms fades, and all brought to the same RMS level.
2. The sentences stand on 20 s of silence, at -23 dBFS RMS over the whole clip. Clips 1 and 3 have a quiet calculated hiss of -60 dBFS under everything; the pauses of clip 2 are digital silence.
3. The noisy twin is the clean clip plus calculated noise: random numbers (NumPy `default_rng`, seed = number of the clip) shaped to a low rumble that falls by about 20 dB from 80 to 630 Hz and by more than 50 dB to 2.5 kHz.

## Use as labelled recordings

`tests/validation/test_gate_labeled_corpus.py` cuts speech pieces out of the clean files and joins them with pauses of known length, under generated noise or the noise of the noisy twin. The times stand in `tests/support/spliced_speech_constants/`; they come from the level curve of the clean files and were not labelled by hand. The recordings are made during the test and not stored.

## Use as a denoising reference

Each clean file is the ground truth for its noisy twin. To judge AI Denoise (M16: DPDFNet, FastEnhancer, Inworld), run it on every `*_noisy_48k.wav` and compare the result with the matching `*_clean_48k.wav`, for example by SNR improvement and spectral distance. Do not use the clean files as inputs to the noisy-path tests. A model may have been trained on this public database, so a good result here says little about unknown voices.
