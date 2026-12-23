# FP1-KIND: the network says when to open and what kind of voice it hears

Status: **approved 2026-12-23, built, not tested yet.** Requests: outputs "Open", "Speech", "Whisper" and "Singing"; all previous training discarded; at least 20 % sung scenes; rewards and penalties for singing; resonances only as a reward and never a reason to refuse a network.

## 1. Outputs

| No. | Output | Meaning |
|--:|---|---|
| 0 | **Open** | Opens the gate, for any voice |
| 1 | **Speech** | yes or no |
| 2 | **Whisper** | yes or no |
| 3 | **Singing** | yes or no |
| 4 to 13 | Start and width of resonances 1 to 5 | as before |

- 14 outputs instead of 11.
- The three kinds only count while Open is on. In noise they are not judged, so they cost the network no effort there.
- The finished node reports a steady kind: a new one is taken over after 0.2 s. The switch "Let singing through", which closes the gate while the kind is singing, is built with the other sound switches. The separate singing network planned before is no longer needed.
- How the equaliser, limiter and compressor use the kind gets a plan of its own. This plan only makes it available.

## 2. What was measured

Short trainings of a GRU (40 to 50 seconds, 6,000 scenes, 400 development scenes with singers it never heard).

**One network can do both jobs.** Share of moments with the right kind, 50 % being a guess: 88 % for 2 x 96 units, **81 % for 12 units**, about the size of a NEAT network. Averaging over half a second does not help: mistakes last, they do not flicker. The most common one is a whisper called singing.

**The kind has to change within a scene.** Trained on scenes with one kind each, a network sticks to its first guess:

| Right kind | Before a change | 1 to 5 s after it |
|---|--:|--:|
| One kind per scene | 87 % | 48 % (a guess) |
| 40 % of the scenes with a change | 88 % | **79 %** |

Noticing a change still takes about a second.

**Singing has to be trained.** Without it 56 % of the singing gets through, with it 83 %. It costs about 2.5 points more noise; whispers do not suffer.

## 3. Scenes

| Scene | Now | Proposed |
|---|--:|--:|
| Speech | 35 % | 28 % |
| Whispers | 30 % | 26 % |
| Singing | none | **21 %** |
| Other sounds only | 25 % | 18 % |
| Steady noise only | 10 % | 7 % |

In 40 % of the scenes with a voice, a second kind follows after 3 to 7 seconds, drawn with the same shares.

| Singing from | Share of sung scenes | For training | Licence |
|---|--:|---|---|
| FSD50K, everyday recordings | 30 % | part of 351 clips | CC0 / CC BY |
| [VocalSet](https://zenodo.org/records/10200775), songs | 25 % | 0.65 h, 16 singers | CC BY 4.0 |
| VocalSet, exercises | 15 % | 6.0 h, the same singers | CC BY 4.0 |
| [vocadito](https://zenodo.org/records/5578807), amateurs at home | 15 % | 0.14 h, 21 singers | CC BY 4.0 |
| [EMVD](https://zenodo.org/records/17813678), clear metal vocals | 10 % | 0.53 h, 20 singers | CC BY 4.0 |
| EMVD, growls and screams | 5 % | 1.3 h, 22 singers | CC BY 4.0 |

Whole singers are kept for development: 4 of VocalSet, 8 of vocadito, 5 of EMVD.

## 4. Rating

**Accepted** is a network that passes both tests, and nothing else can block it:

| Test | Limit | Reached so far |
|---|--:|--:|
| Opening error | below 2.5 % | 7.8 % (2 x 96 units, short training) |
| Right kind, for each of the three | at least 80 % | 81 % on average with 12 units, 88 % with 2 x 96 |

**Opening error** is how often the network ranks a moment of noise above a moment of voice; speech, whispers and singing count one third each. This is the measure behind the present setting "speech at least 97.5". Counted as plain wrong moments the same network has 15 to 16 %, because quiet word endings and whispers below the noise count fully. 2.5 % by that count is out of reach for now.

| Setting in the Rating tab | Start value | Effect |
|---|--:|---|
| Importance of opening for voices only | 7 (as now) | reward |
| Importance of telling whispers from noise | 4 (as now) | reward |
| Importance of telling singing from noise | 2 | reward |
| Importance of the right kind | 4 | reward |
| Dropped whispers: free of charge, and survivable | 6 % and 20 % (as now) | penalty in between |
| Dropped singing: free of charge, and survivable | 10 % and 40 % | penalty in between |
| Reward for resonances | 5 % | adds up to 5 % for bands better than an average voice; never takes anything away |

- The penalties for noise and for size stay as they are.
- Resonances are measured and shown as before, but no longer trained for: they leave the training error of GRU and HYBRID completely.
- A GRU is judged by the three kinds of voice let through and by the right kind.
- The first second after a change of kind does not count for the right kind.

## 5. Discarding the previous training

- Rounds 1 to 10, winners, liked networks, own and pretrained designs move to `data/vad/fp1/runs_eleven_outputs` (3.9 GB). Nothing is deleted. The window starts empty with round 1.
- Settings of the runners and of the Rating tab stay.
- The voice type network you designed is among them. It can be brought over by renumbering its neurons, with the three new outputs still empty. This is not planned unless you ask for it.

## 6. Changes

| Class or function | Change |
|---|---|
| new `VoiceKind(IntEnum)` in `dsp_core` | `NONE = 0`, `SPEECH = 1`, `WHISPER = 2`, `SINGING = 3`; the number is also the output's place |
| `FormantVadConstants` | `OUTPUT_COUNT = 14`, `BAND_FIRST = 4`, `SCHEMA_KINDS = 3`; files with 11 outputs are refused with a clear message (none was ever shipped) |
| `FormantDecision` | `m_open_probability`, `m_kind_probabilities: np.ndarray (3)` |
| `FormantDecisionEngine` | `m_get_voice_kind() -> VoiceKind`, steady for `KIND_HOLD_MS = 200`, without allocation |
| `FormantSceneMixer` | Sung scenes and changes of kind; `m_mix` returns a `VoiceKind` per hop (int8) |
| new `Formant_Source_Shares(entries) -> np.ndarray` | Chance of each clip: source first, then singer |
| `Formant_Whisper_Entries`, `Formant_Fsd50k_Entries` | Also list singing |
| `Rating_Measure` | New facts `opening_error`, `kinds` (three shares), `singing`, `singing_apart`, `open_singing` |
| `Rating_Whispers_Dropped`, `Rating_Whispers_Apart` | Take the marked moments; used for whispers and singing |
| `TrainingRating` | `m_accept_error = 0.025`, `m_accept_kinds = 0.80`, `m_singing_power = 2.0`, `m_kinds_power = 4.0`, `m_free_singing = 0.10`, `m_survive_singing = 0.40`, `m_resonance_bonus = 0.05`; `m_problems` checks two things only |
| `TeacherRating`, `Teacher_Losses`, `FormantGradientTrainer`, `PopulationEvaluator` | Kinds and singing in score and error, bands out of the error |
| `FormantGenome`, `GenomeEditor`, `Network_Names`, `NetworkCanvas` | Places of the band outputs; the four decisions are named and drawn larger |
| `RatingTab`, overview and home tab | The settings above; opening error and the three kinds in the lists |

## 7. Two additions of 2026-12-23

**Rounds of about 30 minutes** (your decision, because most progress comes in the first 5 to 10 minutes). 15 minutes for all GRUs together, then 15 for HYBRID and NEAT together, plus the copy of the best GRU (2.5 to 4 minutes). Runs that have to take turns share the 15 minutes.

| Class or function | Change |
|---|---|
| new `RoundClock(store, governor)` | `m_get()`, `m_set(minutes)`, `m_minutes(kind, kinds, slots, room)`, `m_limit(plan, slots, active)`: the time of a part divided by the turns its runs need. Stored in `round.json` |
| new `RoundLengthBar` | The two numbers in the Rounds tab |
| `GruGenerationTrainer`, `FormantGradientTrainer` | Time limit for all GRUs, an equal part per generation; `m_press(used, left)` |
| `FormantTensorData(..., near=False)` | HYBRID keeps the training scenes in main memory, so more runs fit on the card |
| Standard settings | NEAT 15 minutes and 512 networks instead of 60 and 1,024; HYBRID 15 minutes, 48 networks and 12 s of training per generation. In round 10 the runs with fast generations led |

**The best network in every NEAT batch** (your decision). One unchanged and one mutated copy in every batch of every generation of every run.

| Class | Task |
|---|---|
| new `LeaderWatch(folder, rating)` | Finds the best rated network of all NEAT and HYBRID runs of the round and of the round before: `m_begin(parents, measure)`, `m_find()` |
| new `LeaderBreeder(config)` | Puts the copies into the next generation: `m_follow(mark, genome, batches)`, `m_breed(...)`, `m_get_placed()` |

**Nothing comes in front of your work** (your rule). The training window and every test window open behind all others and never take the keyboard or the mouse. Training programs run below normal priority.

| Class | Task |
|---|---|
| new `QuietWindow` | `s_Hold()`, before the first window is created: tkinter's own call that activates it does nothing until the window is shown (measured: without it the program in use loses the keyboard while the window is still hidden). `s_Release()` ends that. `s_Calm(window)` replaces the call that raises a new window; `s_Show(window)`; `BACKGROUND`: start flags for programs without a console and below normal priority |

## 8. Order and checks

1. Outputs in the node and in the training tools. Test: card, trainer and node agree to 1e-4; under 1 ms per pass.
2. Scenes. Test: shares, changes of kind, no singer in both parts.
3. Rating and training error. Test: worse resonances never lower a rating; only the two tests can refuse a network.
4. Window. Test on the second screen.
5. Full checks, documents (D10 and D13 changed), docs deck, separate signed commits.
6. Move the old training, build 30,000 and 400 scenes, open the window. **Round 1 waits for your click.**

## 9. Limits

- **2.5 % opening error is far from what was reached.** Until a network gets there, none is accepted, but training and the choice of the best go on as usual.
- Songs with vocals from the loudspeakers count as singing.
- Humming and rap are not in the recordings.
- Quick changes between kinds within a second will be missed.
- With 2 HYBRID runners each of the five runs trains only 5 minutes. Fewer runs, or more runners, give each one longer.
- Copies of one network in every batch make a population more alike. If progress stalls after some rounds, this is the first thing to look at.
