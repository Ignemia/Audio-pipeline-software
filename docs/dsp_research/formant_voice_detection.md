# Formant-band speech detection with a small NEAT network (issue #1): feasibility research

Status: **feasibility research complete, 2026-12-21.** Research only: no code under `src/` changed, and no network is delivered.
Issue: [#1](https://github.com/Ignemia/Audio-pipeline-software/issues/1). Original plan: [`fp1_formant_vad_research_plan.md`](../plans/fp1_formant_vad_research_plan.md).

The idea: measure activity in 12 bands over the formant ranges (cubed averages), let a very small NEAT-evolved network decide speech or no speech, whisper included, use it as default and fallback detector, and optionally output the formant ranges as separate streams.

## 1. Verdict

| Question | Answer | Confidence |
| :--- | :--- | :--- |
| Are 12 formant bands plus a tiny network enough to detect speech? | **Yes**, if the network has memory. | High: published tiny detectors and our measurement agree |
| Better than the current fallback? | **Yes**, on ranking accuracy in every condition and on rejecting sounds. | High |
| Good enough to replace Silero as default? | **Not shown.** It lets through far more steady noise at 10 dB. | Medium |
| Better than Silero on whisper? | **Probably yes.** This is the strongest argument for the idea. | Medium: 8 test speakers |
| Is NEAT a suitable way to make the network? | **Possible, not proven.** It is not the obvious choice for labelled data. | Low: no finished test |
| Has exactly this been done? | Formant detectors, tiny networks and NEAT for audio all exist separately. The searches found **no NEAT speech detector**. | Medium: not a systematic review |
| Any blocker? | **A US patent family covers simple "two formant bands are active" detectors.** See section 5. | Needs legal advice |

## 2. Existing research

"Read" says how much was checked: **F** full text or relevant passages, **S** abstract or search summary only.

### 2.1 Formant and vowel-based detectors

| Source | Finding | Read |
| :--- | :--- | :-: |
| Yoo, Lim & Yook (2015), [10.1109/TASLP.2015.2476762](https://doi.org/10.1109/TASLP.2015.2476762) | Formant peaks survive noise; closest to the original issue. | S |
| Yoo & Yook (2009), [10.4218/etrij.09.0209.0104](https://doi.org/10.4218/etrij.09.0209.0104) | Vowel spectral-peak templates: 95.4 % average accuracy, 0-30 dB SNR, against 81.9 % (AMR2) and 65.2 % (G.729B). | F |
| Graph-based VAD for transients (2023), [10.1186/s13636-023-00282-x](https://doi.org/10.1186/s13636-023-00282-x) | Transients with formant-like structure mislead the formant method. | S |
| Drugman et al. (2015), [10.1109/LSP.2015.2495219](https://doi.org/10.1109/LSP.2015.2495219) | Voicing features carry more information than spectral-envelope features; coughs, laughter and cooking are the hard cases. | F |
| Sadjadi & Hansen (2013), [10.1109/LSP.2013.2237903](https://doi.org/10.1109/LSP.2013.2237903) | Unsupervised detector from voicing measures and spectral flux. | S |

### 2.2 How small can a detector be?

| Detector | Weights | Result | Read |
| :--- | :-: | :--- | :-: |
| [AtomicVAD](https://github.com/ajsoto/AtomicVAD) (2025) | about 300 | 0.903 AUC on AVA-Speech; 0.869 when it may not look ahead (per kiloVAD) | S |
| [kiloVAD, "VAD to the Bone"](https://arxiv.org/abs/2607.25870) (Interspeech 2026) | 2,100 | 0.850 AUC on AVA-Speech, causal, 200 ms context | F (abstract, introduction) |
| [Stanford CS230 project](http://cs230.stanford.edu/projects_winter_2020/reports/32224732.pdf) (2020) | 3,200 | 14.1 % error, better than WebRTC VAD in noise | F (passages) |

So a few hundred to a few thousand weights is an established size. These use mel or raw-audio inputs, not formant bands.

### 2.3 NEAT

| Source | Finding | Read |
| :--- | :--- | :-: |
| Stanley & Miikkulainen (2002), [10.1162/106365602320169811](https://doi.org/10.1162/106365602320169811) | The method: evolves connections and weights together, starting small. | S |
| Kroos & Plumbley, [DCASE 2017](https://dcase.community/documents/workshop2017/proceedings/DCASE2017Workshop_Kroos_191.pdf) | **Closest precedent.** A NEAT variant for sound-event detection placed first on F1 (44.9 %) and 15th of 34 on error rate. On development data a minimal hand-designed trained network beat it; on unseen data NEAT did better. | F (passages) |
| Valenti et al., [Odyssey 2018](https://www.isca-archive.org/odyssey_2018/valenti18_odyssey.pdf) | NEAT applied to raw audio for speaker verification. | S |
| [neat-python FAQ](https://neat-python.readthedocs.io/en/latest/faq.html) | Suggests NEAT for about 2-20 inputs and compact networks, and gradient training for large labelled sets. | F |

Twelve inputs and one output is inside NEAT's stated comfort zone. The labelled data is what favours gradient training.

### 2.4 Whisper

| Source | Finding | Read |
| :--- | :--- | :-: |
| Carlin et al. (2006), [10.21437/Interspeech.2006-240](https://doi.org/10.21437/Interspeech.2006-240) | F1 shifts were found in Serbian vowels but not consistently in English; F2-F4 show no consistent trend. | F (passages) |
| Jovičić (1998), Acta Acustica 84, 739-743 | First three formants measured in whispered vowels; they shift upward. | S |
| [Streaming dictation failure study](https://arxiv.org/abs/2611.16919) (2026) | Silero calls 37 % of whispered 32 ms windows speech, TEN VAD 79 %. Lowering Silero's threshold did not fix it. | F (passages) |

### 2.5 Would a transformer be better at remembering previous state?

Raised by the maintainer as a consideration. **Awareness of the past is essential (section 4.3), but a transformer is not the best fit here.** A recurrent network already does this: it carries a small memory from frame to frame. A transformer has no running memory. It keeps a window of past frames and compares against all of them for every decision.

One study retrained four low-latency detectors on the same data ([Cohen et al., Arm, 2026](https://arxiv.org/abs/2609.11110), full table read):

| Detector | Type | Compute time | LibriSpeech score | LibriSpeech onset delay | AVA-Speech score | AVA-Speech onset delay |
| :--- | :--- | :-: | :-: | :-: | :-: | :-: |
| ResectNet | recurrent | 0.6 ms | **0.980** | 51.6 ms | 0.823 | 237.6 ms |
| MarbleNet | convolution | 1.3 ms | 0.974 | 55.4 ms | **0.866** | 160.3 ms |
| S4VAD (the authors' own) | state space | **0.3 ms** | 0.972 | **39.3 ms** | 0.846 | **114.3 ms** |
| TrVAD | **transformer** | 2.7 ms | 0.950 | 52.7 ms | 0.851 | 124.7 ms |

The transformer was the slowest to compute and had no accuracy lead, though its onset delay was competitive and it beat the recurrent model on real-world audio. Transformers do win when very large and pre-trained: [Karan et al. (2024)](https://www.dsp.sun.ac.za/~trn/reports/karan+jansenvanvuren+niesler-interspeech24.pdf) reached 96.2 % AUC on AVA-Speech against 81.9 % for Silero, using 316 million weights against 0.18 million.

If something beyond a recurrent network is wanted, a **state-space model** is the better candidate: it keeps a running state and was fastest in both compute and onset. NEAT can evolve recurrent links itself, but it does not evolve attention.

### 2.6 Gated neurons in evolved networks

Added 2026-12-23, before the plan [`fp1_gated_neurons_plan.md`](../plans/fp1_gated_neurons_plan.md). Read: F = full text or large parts, S = summary only.

| Source | Finding | Read |
| :--- | :--- | :-: |
| ElSaid et al. 2019, [arXiv 1909.09502](https://arxiv.org/abs/1909.09502) | Networks evolved with different memory cells for time series. Delta-RNN was best. GRU cells were "highly unreliable", though they can give good networks. The cell with one gate (UGRNN) was worst. Simple neurons did "rather well" with links over several time steps. | F (large parts) |
| Ororbia, ElSaid & Desell 2019, [arXiv 1902.02390](https://arxiv.org/abs/1902.02390) | A new node is a simple neuron or a memory cell at random. Allowing simple neurons as well can have "dramatic effects": much better with MGU cells, worse with GRU cells. | F |
| Rawal 2018, [thesis](https://nn.cs.utexas.edu/downloads/papers/AdityaRawalThesis.pdf) | NEAT with LSTM units instead of plain neurons beat plain recurrent networks on memory tasks. | S |
| Khadka, Chung & Tumer 2019, [10.1162/evco_a_00239](https://doi.org/10.1162/evco_a_00239) | Gated memory units trained by evolution and by gradient on tasks with long memory. | S |
| Ravanelli et al. 2018, [arXiv 1803.10225](https://arxiv.org/abs/1803.10225) | For speech recognition the reset gate of a GRU is largely redundant; without it accuracy did not change significantly. | F (large parts) |
| Tallec & Ollivier 2018, [arXiv 1804.11188](https://arxiv.org/abs/1804.11188) | Gates generalise a fixed memory: a network with gates can follow changes of speed. The gate's bias sets the usual length of the memory. | S |
| Lyu et al. 2021, [arXiv 2009.09644](https://arxiv.org/abs/2009.09644) | Children that inherit their parents' weights beat freshly drawn weights and need less training. | S |
| Chen et al. 2016, [arXiv 1511.05641](https://arxiv.org/abs/1511.05641) | A larger network can start as an exact copy of a smaller one, which speeds up its training. Shown for feed-forward networks. | S |

No source compares gated neurons with neurons of fixed memory for speech detection, so this was measured (2026-12-23, our scenes and rule, 450 training steps, one run each):

| Network | Fixed memory (now) | One gate | Two gates (GRU) |
| :--- | --: | --: | --: |
| 32 neurons, 1,888 links, from random values | 2.577 | **2.311** | 2.317 |
| 13 neurons, 34 links (HYBRID, round 9) | 2.477 | 2.471 | 2.471 |
| 38 neurons, 93 links (NEAT, round 9) | **2.428** | 2.433 | 2.445 |

(Error on the development scenes, lower is better.) Gates help large networks and do nothing for small ones that keep their links. Small networks can only gain if evolution may also place links on the gates.

Copying a trained GRU into such neurons, judged by the GRU rule: with two gates the four GRUs tested lost at most 0.1 %, with one gate 11 to 54 %. A network with today's neurons is a special case of a gated one and gives the same answers (largest difference 0.002, caused by a limit in the test).

### 2.7 Combining trained networks

Added 2026-12-23 for [`fp1_gru_generations_plan.md`](../plans/fp1_gru_generations_plan.md). Read: S = summary only.

| Source | Finding used here | Read |
|---|---|---|
| Izmailov et al. 2018, [arXiv 1803.05407](https://arxiv.org/abs/1803.05407) | Averaged weights of one training run generalise better than the last version | S |
| Wortsman et al. 2022, [arXiv 2203.05482](https://arxiv.org/abs/2203.05482) | Averaging several networks trained from the same start is better than the best single one | S |
| Huang et al. 2017, [arXiv 1704.00109](https://arxiv.org/abs/1704.00109) | A learning rate that falls in cycles gives several good networks in one run, which are better together | S |
| Loshchilov & Hutter 2016, [arXiv 1608.03983](https://arxiv.org/abs/1608.03983) | The falling learning rate with restarts itself | S |
| Jaderberg et al. 2017, [arXiv 1711.09846](https://arxiv.org/abs/1711.09846) | Networks that train together and replace the weak ones by changed copies of the good ones | S |

Our own measurements agree: averaging two related GRUs lowered the error from 0.338 to 0.316, two side by side as one GRU reached 0.322, and 1,000 more steps for the best one lowered nothing.

### 2.8 One network per sound, then combined

Added 2026-12-25 for [`fp1_specialist_networks_plan.md`](../plans/fp1_specialist_networks_plan.md). Read: S = summary only.

| Source | Finding used here | Read |
|---|---|---|
| Rifkin & Klautau 2004, [JMLR 5:101-141](https://www.jmlr.org/papers/v5/rifkin04a.html) | One classifier per class against all others is about as accurate as other schemes when each is well tuned | S |
| Anand et al. 1995, [doi 10.1109/72.363444](https://doi.org/10.1109/72.363444) | One small network per class learned faster than one for all, on speech data too; sometimes only the separate ones learned at all | S |
| Wolpert 1992, [doi 10.1016/S0893-6080(05)80023-1](https://doi.org/10.1016/S0893-6080(05)80023-1) | A second, small stage trained on the answers of finished models combines them | S |
| Molchanov et al. 2016, [arXiv 1611.06440](https://arxiv.org/abs/1611.06440) | Remove what changes the result least, estimated from gradients, and train in between; better than going by the size of the weights | S |
| Molchanov et al. 2019, [arXiv 1906.10771](https://arxiv.org/abs/1906.10771) | The same estimate per neuron agrees over 93 % with its true importance (ImageNet networks) | S |

The last two are used to make the joined network smaller. None of them tested gated networks this small, so a better result than one network for everything is not shown yet.

### 2.9 How long one must listen

Added 2026-12-25 for [`fp1_round_designer_plan.md`](../plans/fp1_round_designer_plan.md). Read: S = summary only.

| Source | Finding used here | Read |
|---|---|---|
| Ohishi et al. 2006, [ICMPC](https://staff.aist.go.jp/m.goto/PAPER/ICMPC2006ohishi.pdf) | Listeners told singing from speaking in 70.0 % of 200 ms signals and 99.7 % of one-second signals | S |

Own measurement on the training scenes (linear test, asked from 200 ms on, guessing is 50 %): the average and the movement of every band over the last 400 to 1200 ms raise the share right from 68.9 to 76.8 % for speech, 63.0 to 70.0 % for whisper, 62.3 to 72.2 % for singing and 70.6 to 73.1 % for noise. The full table is in the plan. It shows what the inputs hold, not what trained networks reach.

## 3. What people say online

Anecdotal, but useful. Reddit and Stack Overflow could not be searched with the tools available.

| Where | Point |
| :--- | :--- |
| [RealtimeVAD README](https://github.com/KoljaB/RealtimeVAD) | On Silero: "Whisper is mostly not detected. Laughter, coughs and sneezes often are." |
| [xhisper-local, pull request 13](https://github.com/chrispiccaro18/xhisper-local/pull/13) | Silero "scores such vocal sounds as speech (0.5 or more)": it stops clicks and room tone, not coughs. |
| [Hacker News on NEAT](https://news.ycombinator.com/item?id=42294737) | "NEAT can't leverage a GPU effectively at scale", with a reply disputing it. |
| [TensorNEAT](https://github.com/EMI-Group/tensorneat) | A GPU implementation of NEAT exists. |
| [backprop-neat-js](https://github.com/hardmaru/backprop-neat-js) | Its author notes classification is usually solved with bigger gradient-trained networks; the project combines NEAT with gradient training. |
| [comp.dsp, 2006](https://www.dsprelated.com/showthread/comp.dsp/59747-1.php) | Energy-only detection is unreliable; one poster kept only the region below 2 kHz because the first two formants hold most voiced energy. |

## 4. Feasibility measurements

### 4.1 Setup

- Speech: LibriSpeech with independent word alignments; training, tuning and test speakers are separate. Whisper: EARS, 8 test speakers, anechoic recordings.
- Sounds: FSD50K for training; ESC-50 (2,000 clips) and EARS coughs, sneezes, eating, yawning and throat clearing for testing. Freesound clips shared by FSD50K and ESC-50 were removed from training.
- Every detector is set to find 90 % of speech frames on the same tuning set, then compared.
- Small gradient-trained networks served as probes of what the 12 bands contain. They are not proposed for use.

### 4.2 Results

Score is the area under the ROC curve (1.00 perfect, 0.50 guessing). The probe is a recurrent network with 537 weights on the 12 proposed bands.

| | Current fallback | WebRTC | Silero | 12-band probe |
| :--- | :-: | :-: | :-: | :-: |
| Speech, clean | 0.93 | 0.95 | **0.99** | **0.99** |
| Speech, noise at 10 dB | 0.75 | 0.72 | **0.97** | 0.94 |
| Speech, noise at 0 dB | 0.69 | 0.63 | **0.96** | 0.88 |
| Whisper, clean | 0.88 | **0.97** | 0.86 | 0.93 |
| Whisper, noise at 10 dB | 0.59 | 0.66 | 0.69 | **0.73** |
| Whispered frames found, clean | 76 % | 88 % | 32 % | 53 % |
| Noise frames passed at 10 dB (lower is better) | 49 % | 51 % | **3 %** | 21 % |
| ESC-50 clips that open it (lower is better) | 100 % | 99 % | 17 % | **16 %** |
| Coughs, sneezes, eating etc. that open it (lower is better) | 98 % | 100 % | 73 % | **40 %** |

On two 5-minute recordings of the maintainer's room with real false triggers (KD-018, raw microphone), Silero opened 8 times and the probe 15 times.

### 4.3 What mattered in the design

| Choice | Result |
| :--- | :--- |
| **Memory** | Decisive. At 10 dB: 0.87 without, 0.93 with 200 ms of history, 0.95 with recurrence. |
| **Training on object sounds** | Decisive. ESC-50 openings fell from 73 % to 16 %, at some cost to whisper (0.97 to 0.93 clean). |
| Band layout | Not important. The proposed bands (F1 100-500 Hz) scored the same as my "corrected" ones, so that correction was unnecessary in practice. |
| Cubing | No measurable effect: powers 1, 2 and 3 scored within 0.002. Magnitudes must be used; raw samples cancel out. |
| Adding whisper to training | Raised clean whisper from 0.93 to 0.98 but let more sounds through (16 % to 25 %). The data used is non-commercial. |
| Extra 4-7 kHz band | Helped whisper, but far more sounds opened it (51 %). |

### 4.4 The whisper hypothesis

The proposal assumed whisper lacks the third formant and is distinctive in the second. Measured on the same text read both ways (7 speakers):

| | F1 | F2 | F3 |
| :--- | :-: | :-: | :-: |
| Found in loud frames, normal | 81 % | 93 % | 87 % |
| Found in loud frames, whisper | **55 %** | 85 % | 80 % |
| Whisper frequency relative to normal | 1.82x | 1.10x | 1.05x |

**It is the first formant that fades, not the third.** Energy moves upward: 3-3.6 kHz gains 11 dB and 4-7 kHz gains 16 dB relative to the total. The F1 ratio is partly a tracking effect, because a missing F1 lets a higher peak take its place.

### 4.5 Speed

Silero took 0.06 ms per 32 ms hop on one thread of the development machine, a 12-band prototype 0.04 ms. In a separate test, slowing the detector to one second per hop left the audio delay unchanged, because detection runs beside the audio path. Speed alone is therefore a weak reason to replace Silero. Better reasons are whisper, coughs, and working without a downloaded model or `onnxruntime`.

### 4.6 NEAT

Evolution was tried only briefly before the work was limited to research. A 40-second run produced a 6-neuron, 18-connection network scoring 0.86 at 10 dB, above the current fallback (0.75), but 89 % of ESC-50 clips opened it. This shows the approach runs. It says nothing about how good NEAT could become.

### 4.7 Limits

- Recurrent results are single runs. Spread between runs was not measured.
- Variants were compared on the test sets, so the best one looks slightly better than it would on new data.
- Whisper labels come from signal level, which favours level-based detectors such as WebRTC on clean audio.
- No reverberation, no overlapping talkers, English only.
- The published results in section 2.2 use a different test set and cannot be compared with these numbers.

## 5. Patent risk

Analog Devices holds [US 10,360,926](https://patents.google.com/patent/US10360926B2/en) and [US 10,964,339](https://patents.google.com/patent/US10964339B2/en). Google Patents lists both as active, the first until July 2035. Paraphrased, the independent claims for general speech detection cover:

- **'926:** activity in two vowel-formant bands together with no activity in a third, out-of-band channel.
- **'339:** tracking energy peaks and quiet periods in two formant bands, comparing each difference with a threshold, and deciding from both.

The original wording of issue #1 ("if we have enough activation, call it speech") is close to this. A trained network reading 12 bands decides differently, but whether that avoids the claims is a legal question. Only the US documents were read. **Get legal advice before release.**

## 6. Formant streams

The maintainer decided on 2026-12-21 that the detector becomes its own node with three optional formant outputs, whose bands the network adapts to the speaker. What the research says about that:

- **Fixed bands would not isolate formants.** The ranges overlap and formants move, so bands that adapt to the speaker are the better design.
- **Following every vowel exactly is hard.** On vowels, published errors for F1 / F2 / F3 are 52 / 94 / 156 Hz for WaveSurfer, 101 / 158 / 219 Hz for Praat and 46 / 56 / 79 Hz for a specialised neural tracker ([Dai et al. 2020](https://www.isca-archive.org/interspeech_2020/dai20_interspeech.pdf)). A tiny network reading 12 coarse bands should not be expected to match that. Learning each speaker's overall range is a more realistic target.
- **Reference data:** the hand-corrected VTR database covers 516 TIMIT recordings ([Schiel & Zitzelsberger 2018](https://aclanthology.org/L18-1449.pdf), [Deng et al. 2006](https://www.microsoft.com/en-us/research/wp-content/uploads/2006/05/2006-deng-icassp.pdf)), but the TIMIT audio must be licensed.
- **The pipeline runs all nodes in one line today**, whatever the cables show. Separate streams need real branching first.
- Shifting formants, rather than separating them, would still need source-filter (LPC) processing.

### 6.1 Laughing, crying, raspberries and clapping

Requested by the maintainer on 2026-12-21: each sound gets its own let-through setting.

- **Laughter is hard to detect.** A ResNet reached a per-frame F1 of 0.75 on telephone speech and 0.56 on everyday recordings ([Gillick et al. 2021](https://people.ischool.berkeley.edu/~kimiko/papers/Gillick.2021.Interspeech.pdf)).
- **Releasable clips in FSD50K** (training / test): laughter 738 / 206, clapping 356 / 157, crying 81 / 34. For raspberries there are about 30, from one uploader, so new recordings are needed.
- In the study, the 12-band probe opened on 47 % of ESC-50 laughing clips, 35 % of baby crying and Silero on 45 % and 17 %, without any control over it.

- **Users do want such sounds through.** A [streaming guide](https://www.arthurtully.com/blog/obs-noise-suppression-guide) reports that Krisp removes laughter and advises switching it off. Published collections list 10 to 45 kinds of nonverbal sounds ([NonverbalTTS](https://arxiv.org/abs/2507.13155): breathing, laughter, sighing, sneezing, coughing, throat clearing, groaning, grunting, snoring, sniffing).
- **Whisper data:** FSD50K also holds 153 / 67 releasable whispering clips, from 23 people in the training part. Some are single sounds or crowds. This was overlooked in the first version of this study.

### 6.2 Recognising one person's different voices

Voice actors change their whole formant structure, so the node should remember several voices. Test without any trained network: 16 EARS speakers, four voices each (normal, high, low, whisper), learned from one text and recognised in another. A profile was the mean and spread of the 12 band shapes.

| Speech heard | 12 bands | 12 bands + pitch | Pitch only |
| :--- | :-: | :-: | :-: |
| 0.25 s | 55 % | 57 % | 43 % |
| 0.5 s | 61 % | 62 % | 46 % |
| 1 s | 69 % | 70 % | 48 % |
| 2 s | 79 % | 79 % | 51 % |

Guessing gives 25 %. After 1 s, whisper was right in 88 % and the high voice in 84 % of cases, normal and low only in about 55 %: these speakers hardly changed pitch for "low" (181 against 170 Hz). Limits: anechoic recordings, amateur speakers, no noise. The per-voice figures are from the version with pitch.

### 6.3 Further training per user

A 2026 study of personal voice detection improved from 0.9605 to 0.9641 and got worse with more training steps ([summary only](https://doi.org/10.3390/electronics15143111)). Speech recognition studies report that networks forget general skills when trained on one person. Any such feature needs small, reversible changes and a check against the original network. The maintainer decided on 2026-12-21 to handle it in a separate proposal, together with a guided setup for the whole chain.

The adapting bands and the sound recognition have not been measured in this project yet. Plans: [implementation](../plans/fp1_formant_vad_implementation_plan.md), [training](../plans/fp1_formant_vad_training_plan.md).

### 6.4 Fourth and fifth formants

Added 2026-12-21. The node's plan now covers five formants; the fourth and fifth are off until a trained network uses them.

Praat (Burg) on voiced speech of 157 LibriSpeech speakers, mean over speakers of each speaker's median:

| Formant | Higher voices (pitch above 165 Hz) | Lower voices | Moves with Praat's settings |
| :--- | --: | --: | :--- |
| F4 | 3940 Hz | 3480 Hz | under 40 Hz |
| F5 | 4660 to 4890 Hz | 4210 to 4390 Hz | about 230 Hz |

- There is no reference to check these against: the hand-corrected VTR database covers the first three formants only ([Schiel & Zitzelsberger 2018](https://aclanthology.org/L18-1449.pdf)).
- The same study finds that trackers not set for the speaker's sex can take F4 for F3 in male voices, and recommends adjusting the settings to the speaker. Our tracker showed that fault.
- The first 12 input bands stop at 3500 Hz, so four bands up to 5500 Hz are added. Audio that stops at 4 kHz carries neither formant.

## 7. Recommendation

1. **Worth pursuing as the fallback.** The evidence supports it, and the current fallback is weak.
2. **Do not plan on it as the default yet.** Steady-noise rejection has to improve first.
3. **Aim for whisper and coughs.** That is where Silero is weak and where new results would matter.
4. **Require memory** in any design, and train on object sounds. Prefer recurrent or state-space memory over a transformer at this size.
5. **If NEAT is used, compare it with a gradient-trained network of equal size.** That comparison, for speech detection, is the open research question.
6. **Settle the patent question** before shipping.

Open questions: spread between training runs, whisper data with a licence that allows release, reverberant rooms, and results on the maintainer's own whisper.

## 8. Data and licences

| Data | Licence | Use |
| :--- | :--- | :--- |
| LibriSpeech and its alignments, MUSAN | CC BY 4.0 | May train released weights |
| FSD50K, only CC0 and CC BY clips | per clip | May train released weights, with attribution |
| ESC-50, [EARS](https://arxiv.org/abs/2406.06185) | non-commercial | Testing only |

Scripts, raw results, papers and the step log are kept locally in `agent_memory/artifacts/` and are not in git.
