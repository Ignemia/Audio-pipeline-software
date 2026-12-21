# Research plan: formant-band speech detector with a NEAT network (issue #1)

Status: **closed, 2026-12-21.** The maintainer limited the work to feasibility, existing research and documentation. Results: [`formant_voice_detection.md`](../dsp_research/formant_voice_detection.md).

| Stage | Outcome |
| :-: | :--- |
| 0 | Slowing the detector does not delay audio, so H0 is refuted. The delay itself was not diagnosed further, at the maintainer's request. |
| 1 | Done. |
| 2 | Done. H1 supported, H4 supported (memory plus object-sound training), band layout and cubing made no difference. |
| 3 | Stopped. H5 (NEAT against gradient training) is untested. |
| 4 | Partly done with public whisper data and the KD-018 recordings. H3 probably true, H2 not shown. No new recordings were made. |
| 5, 6 | Not started. |

The sections below are the plan as written before the results. Where they differ, the results win.

## 1. Goal

A speech detector that becomes the **default and the fallback**:

- runs on a CPU thread without delaying the output stream;
- uses 12 frequency bands placed over the formant ranges, each summarised by a cubed average;
- decides "speech" or "no speech" with a small NEAT-evolved network, including for whisper;
- when it says "speech", can feed three optional outputs carrying the individual formant ranges.

## 2. Starting facts that shape the plan

| Topic | What we know | Effect on the plan |
| :--- | :--- | :--- |
| The 3-6 s delay | Reported on computers without a GPU. The app runs Silero on the CPU only (`CPUExecutionProvider`), and one 32 ms hop took 0.057 ms (p99 0.125 ms) on a 24-thread AMD machine. Silero's authors state under 1 ms per chunk on one thread. | Silero inference is unlikely to be the cause. Find the cause first (stage 0). |
| Speed gain to expect | 12 bands plus a 60-16-1 network in NumPy took 0.040 ms, the current fallback 0.020 ms. | A small network is not automatically much faster than Silero here. Speed is a measured gate, not an assumption. |
| Value as fallback | Without the model or `onnxruntime` (Python 3.15), the app uses a heuristic that opens on every struck-object test sound. | A better fallback is worth building even if Silero stays the default. |
| F1 range | About 250-1000 Hz for adults and higher for children (Hillenbrand et al. 1995, JASA 97(5), figures via a secondary source). 120 Hz is a typical male pitch, not F1. | Bands must reach 1000 Hz, or open vowels such as /a/ are missed. |
| Whisper | No pitch, but the same vocal tract: the formants remain. F1 shifts up about 1.3-1.6 times and F2 about 1.0-1.2 times (Ito et al. 2005, Speech Comm. 45, via a citing summary). | Do not rely on F3 disappearing. |
| Cubing | Raw audio samples are positive and negative, so their cubes average to about zero. | Cube **magnitudes**: `cbrt(mean(abs(x) ** 3))`. |
| Earlier measurement | Formant presence alone cannot reject ringing objects; formant movement helps. | The network needs some memory of previous frames. |

## 3. Hypotheses

| ID | Hypothesis | Refuted if |
| :-: | :--- | :--- |
| H0 | Silero causes the multi-second delay. | The delay remains with the detector bypassed, or detector time is a small part of block time. |
| H1 | 12 cubed band averages with a tiny network beat the current fallback. | It loses in any noise condition or rejects fewer object sounds. |
| H2 | It comes close enough to Silero to be the default. | It misses gate B (section 7). |
| H3 | It detects whisper at least as well as Silero. | It finds fewer real whispered frames at the same false-alarm rate. |
| H4 | Short temporal context rejects struck objects. | Adding context does not reduce false opens. |
| H5 | NEAT matches a gradient-trained network of similar size. | It scores clearly lower on the same features and data. |

## 4. Features to compare

Frame: 32 ms window, 20 ms hop, 16 kHz.

**Band layouts**

| Layout | Bands in Hz |
| :--- | :--- |
| U (as proposed; F2/F3 split is my extension) | F1: 100-200, 200-300, 300-400, 400-500. F2: 800-1200, 1200-1600, 1600-2000, 2000-2500. F3: 2500-2750, 2750-3000, 3000-3250, 3250-3500. |
| C (corrected ranges, no gaps) | 200-300, 300-400, 400-500, 500-650, 650-800, 800-1000, 1000-1300, 1300-1700, 1700-2100, 2100-2500, 2500-3000, 3000-3600. |

Layout U leaves 500-800 Hz unseen, and its lowest bands mostly measure pitch harmonics. The comparison will show whether that matters.

**Per-band value**, each tested separately:

- 10 spectral magnitude points per band, versus a band-pass filter using every sample. With a 32 ms window, 100 Hz holds only about three independent spectral values, so 10 points are partly interpolation.
- Power 1, 2 or 3, to check that cubing is the best choice.
- Loudness removal: divide by a tracked noise floor per band, or by the frame mean. Without it the network learns volume.

**Memory:** current frame only; plus frame-to-frame differences; last 5 frames; recurrent connections.

**One extra variant:** add a 4-7 kHz band for sibilants, which formant bands cannot see.

## 5. Models

| Model | Purpose |
| :--- | :--- |
| Logistic regression | Cheap floor; ranks the feature variants. |
| Small gradient-trained network | Reference for what the features can give (H5). |
| **NEAT** (Stanley & Miikkulainen 2002, [10.1162/106365602320169811](https://doi.org/10.1162/106365602320169811)) | The proposed model. Recurrent connections allowed. |
| Current fallback, Silero | Baselines. |

The network outputs a value from 0 to 1. The yes/no answer is that value against a threshold, so the existing sensitivity slider, hysteresis and hold times keep working. Training uses a library such as `neat-python` (training environment only, licence to be checked). The app loads the exported weights and runs them in NumPy, with no new runtime dependency.

## 6. Data

Reuse `tools/vad_training` (manifest, augmentation, benchmark) and its dataset register.

| Use | Source | Note |
| :--- | :--- | :--- |
| Training speech | LibriSpeech | CC BY 4.0 |
| Noise and music | MUSAN | CC BY 4.0 |
| Object sounds (typing, knocks, glass) | FSD50K, CC0 and CC BY clips only | Filter per clip |
| Whisper, evaluation only | EARS | CC BY-NC 4.0: must not train released weights |
| Whisper, training | **Open gap** | Own recordings, or simulated whisper checked against real |
| Final test | Recordings on the target microphone: speech, whisper, keyboard, phone set down, drinking, hiccup, room noise | Local only, never committed |

Splits keep speakers separate. The existing labeller uses Silero as teacher, which would copy Silero's whisper blind spot: label whisper from the clean recording by hand or by level instead.

## 7. Measures and decision gates

Measured per condition (clean, noise at 20, 10 and 0 dB, whisper): area under the ROC curve, false opens per sound type, speech onset lost with 120 ms lookahead, and p99 time per hop on the slowest target computer.

Proposed thresholds, to be confirmed before stage 3:

| Gate | Passes when | Outcome |
| :--- | :--- | :--- |
| **A: fallback** | Beats the current fallback in every condition, rejects more object sounds, p99 under 0.5 ms per hop. | Replaces the current fallback. |
| **B: default** | Passes A; within 0.03 of Silero's score in every condition; rejects at least 90 % of object events; clips no more onsets than Silero; faster than Silero on the same machine. | Becomes the default. |

Gate B is ambitious: in the first measurement, hand-made formant features scored 0.1 to 0.4 below Silero at 10 dB noise. A trained network should narrow that, by an unknown amount.

## 8. Stages

| Stage | Work | Done when |
| :-: | :--- | :--- |
| 0 | Reproduce the delay on the affected computer with `--dev`; time each node per block; check queue growth and the saved `lookaheadMs` values (the control allows up to 4 s). | The cause is named, and a defect is logged. |
| 1 | Assemble data; add object-event and whisper tests to the benchmark. | Silero and the current fallback have baseline numbers. |
| 2 | Compare layouts, per-band values and memory with logistic regression and the gradient network (H1, H4). | One feature set is chosen. |
| 3 | Evolve NEAT networks on it, several seeds (H5). | Best genome and spread across seeds are reported. |
| 4 | Test on own recordings, whisper included (H2, H3). | Gate A or B decision. |
| 5 | Implementation plan: a new `VadModelRunner` with its own backend id, fed by the existing worker thread. | Plan approved. |
| 6 | Formant outputs: a separate plan. | Plan approved. |

## 9. Formant outputs (stage 6 sketch)

- Three band-passed streams: F1 200-1000, F2 800-2600, F3 1800-3600 Hz. The overlap is intentional, because formants do.
- Faded to silence while the detector says "no speech".
- These are fixed ranges, not tracked formants. Changing formants later needs source-filter (LPC) processing.
- Needs graph support for nodes with several outputs; today the pipeline is a serial chain.

## 10. Risks

- NEAT needs many fitness evaluations; on large audio sets it may need random subsets per generation.
- Without shippable whisper data, H3 can be tested but the released weights may not learn whisper well.
- Coughs, laughs and hiccups come from the same vocal tract and may stay indistinguishable.

## 11. Decisions needed

1. Which computer showed the 3-6 s delay, and with which settings?
2. May `neat-python` be added to the training requirements?
3. Will you record whisper and trigger sounds for training and testing?
4. Are the gate thresholds in section 7 right?
