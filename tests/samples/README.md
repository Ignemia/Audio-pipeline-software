# Test samples

Six 20 s mono WAV files (48 kHz, 16-bit PCM) used by the smoke, integration and DSP regression tests. They come in three pairs. Each pair is the same recording, once clean and once with noise added.

| Pair | Clean | Noisy |
|---|---|---|
| 1 | `speaker_1_clean_48k.wav` | `speaker_1_noisy_48k.wav` |
| 2 | `speaker_2_clean_48k.wav` | `speaker_2_noisy_48k.wav` |
| 3 | `speaker_3_clean_48k.wav` | `speaker_3_noisy_48k.wav` |

`speaker_1_clean_48k.wav` is the default sample behind `SampleAudio` in `tests/support/sample_audio/`.

## Source and licence

The clips were cut to 20 s from the Kaggle dataset
[Speech Noise Dataset](https://www.kaggle.com/datasets/abdullahhaydarkadolu/speech-noise-dataset)
and resampled from 44.1 kHz to 48 kHz (polyphase, 160/147) so they match the pipeline rate. Nothing else was changed. Check the dataset page for its licence terms before redistributing them.

## Why these clips, and an apology

These clips were picked only because they were freely downloadable. Pair 3 is a recording of a right-wing politician, and I am sorry for putting that voice into this repository. It is placeholder data, not an endorsement.

They will be replaced as soon as better data exists. Until then they are test inputs and nothing more.

## Use as labelled recordings

`tests/validation/test_gate_labeled_corpus.py` cuts speech pieces out of the clean files and joins them with pauses of known length, under generated noise or the noise of the noisy twin. The times stand in `tests/support/spliced_speech_constants/`; they come from the level curve of the clean files and were not labelled by hand. The recordings are made during the test and not stored.

## Use as a denoising reference

Each clean file is the ground truth for its noisy twin. To judge AI Denoise (M16: DPDFNet, FastEnhancer, Inworld), run it on every `*_noisy_48k.wav` and compare the result with the matching `*_clean_48k.wav`, for example by SNR improvement and spectral distance. Do not use the clean files as inputs to the noisy-path tests.
