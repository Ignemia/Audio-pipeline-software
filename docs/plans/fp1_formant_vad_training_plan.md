# Formant Activation VAD: Training and Evaluation (FP #1)

Status: **v4.0, approved 2026-12-21.** Five formants and 16 bands. T1, T2 and T3a are done and a 5-generation check run works; T3b (the training window) and T4 are done, T5 is partly done. The label report awaits review.

Issue: [#1](https://github.com/Ignemia/Audio-pipeline-software/issues/1). Companion: [`fp1_formant_vad_implementation_plan.md`](./fp1_formant_vad_implementation_plan.md). Interactive view: docs deck, milestone M13, Plan tab.

Evolves one small network with NEAT on the GPU that gives all fourteen outputs: open, the kind of voice (speech, whisper, singing), and base and range of five formants. Compares it fairly with a gradient-trained network of equal size, and decides by fixed gates whether the node may ship and whether it may join the default chain. One further tiny network per sound learns laughing, crying, clapping and others.

## Data

| Role | Source | Licence | Have it? |
| :--- | :--- | :--- | :-: |
| Speech | LibriSpeech, part of train-clean-100, with word alignments | CC BY 4.0 | yes |
| Steady noise | MUSAN noise | CC BY 4.0 | yes |
| Object sounds, music | FSD50K, only CC0 and CC BY clips | per clip | yes |
| Room responses | [OpenSLR 28](https://openslr.org/28), room responses only, not its noise files | Apache 2.0 | no |
| Formant targets | computed from the LibriSpeech clips above | CC BY 4.0 | no |
| Laughing | FSD50K, about 740 training and 210 test clips | CC0 / CC BY | not downloaded |
| Clapping | FSD50K, about 360 and 160 clips, plus applause | CC0 / CC BY | partly |
| Crying | FSD50K, about 80 and 35 clips; few, so results will be less certain | CC0 / CC BY | not downloaded |
| Other sounds | FSD50K: singing 351, shouting 195, cheering 181, screaming 218, gasps 56, sighs 62, finger snaps 112, throat clearing about 50, coughs 239, sneezes 60, burps 207 | CC0 / CC BY | partly |
| Whisper for training | FSD50K whispering, 153 clips from 23 people (development: 67 clips); since 2026-12-23 also 9.3 hours from nine speakers, and 1.4 hours from two others for development (D71) | CC0 / CC BY / MIT | yes |
| Singing for training | FSD50K singing; since 2026-12-23 also VocalSet, vocadito and EMVD, 8.6 hours in all (D74) | CC0 / CC BY | yes |
| Raspberries, whistling, humming, beatboxing | almost nothing usable | - | later, see BACKLOG.md |
| Whisper and coughs for testing | EARS | CC BY-NC 4.0, test only | partly |
| Real false triggers | KD-018 captures | private, test only, never committed | yes |

**Narrow audio.** Some scenes are band-limited, so formants four and five can be missing from the sound (D23).

**Splits.** The study's test sets become development data (D6). The sealed test uses LibriSpeech test-other, 16 EARS speakers not downloaded so far, and unused FSD50K evaluation clips. Speakers, noise files and Freesound ids never cross splits.

Data lives in `data/vad/fp1` (git-ignored, currently 24 GB). Do not delete it if this plan is approved.

## Method

1. **Scenes.** 10 s each: 28 % speech at -5 to 30 dB signal-to-noise, 26 % whisper, 21 % singing, 18 % object sounds only, 7 % steady noise only. In 40 % of the scenes with a voice another kind of voice takes over (D74). Levels, rooms and band limits vary.
2. **Loss.** For Open: cross-entropy per hop, balanced between noise and each kind of voice, plus penalties for noise let through. For the three kinds: cross-entropy where a voice is. The ten band values are measured, but not trained for (D75).
3. **NEAT.** The data always has 16 bands and labels for five formants. Networks start with the first 12 bands wired to activate, formants 1 to 3 and 2 hidden nodes. Formants 4 and 5 are off: their outputs and the four high bands have no links. Each new child has a 10 % chance that one of them is switched on, which links its two outputs and the high bands (D24). Evolution adds and removes links and nodes, and changes weights, biases and time constants. All 1,000 networks of a generation are scored together on the RTX 4070 Ti. A brief CPU trial ran about 10 generations per second with 240 networks. T3 measures the GPU rate; if the GPU is not faster, the CPU version is used.
4. **Fair comparison.** NEAT, HYBRID and GRU get the same features, scenes, size limit (800 trained values), time cap (60 minutes per seed) and five seeds. The cap adds up to at most 15 hours and can run overnight. The sound networks are smaller and capped at 15 minutes per seed: 10 sounds, two methods and three seeds add at most 15 hours.
5. **Reporting.** Mean and spread over seeds, with 95 % intervals resampled by speaker. Every run logs its settings, seed, data list and code version.

## Evolution monitor (step T3b)

**Removed on 2026-12-27 (your decision).** What follows is how it was planned. The training window is "Voice specialists" (`tools/voice_specialists/voice_specialists.cmd`); normal rounds train with the command `queue`.

A simple Python window to follow and steer the evolution. Start it with the command `monitor`; it opens running and finished runs.

**Overview tab**

```
+- Run 3 of 5 - NEAT - generation 1,240 - running -------- [Pause] [Stop] -+
| score per generation        |  Front runner (gen 1,198)   [Edit a copy]  |
|      ____----~~~~~~         |  development score, size, age, parents     |
|  __--                       |  picture of the network                    |
|-----------------------------+--------------------------------------------|
| gen 1240  score  size  species | Winner of the selected generation       |
| gen 1239  ...                  | picture, difference to the front runner |
+--------------------------------------------------------------------------+
```

- **Generation winner:** best on that generation's random batch, so it jumps around a little.
- **Front runner:** best so far on the same fixed development scenes. This is the one to trust.
- Hand-made networks and their descendants are marked, so you can see whether your ideas survive.

**Design tab**

1. **Pause.** Training stops after the current generation.
2. **Pick a network:** the front runner, any generation winner, or an earlier design of yours.
3. **Edit it:** add or remove neurons, layers and links (also links back in time), and change weights, biases and time constants. Undo and redo are available.
4. **Try it:** scores the edited network on the development scenes and compares it with the original, before you commit to it.
5. **Send it** into the next generation and resume.

| Option | Default | Effect |
| :--- | :-: | :--- |
| Copies | 1 | More than one: the first is exact, the others get small random changes |
| Keep for N generations | 0 | Protects it from dying out for that long |
| Replaces | children of the lowest-scoring parents | Can be set to a random child instead |

**By default your network is just one more child:** exactly one copy, no protection, in place of a child of the lowest-scoring parents. The population stays at 1,024.

Limits still apply: at most 160 neurons, twenty hidden layers and 6,000 trained values. NEAT itself knows no layers; they follow from the links (at most three hidden ones), so adding a layer means adding neurons between two others and connecting them. Networks from HYBRID carry their own layer plan (D29).

## Gates

Each detector is set to find 90 % of speech hops on the development set, then compared on the sealed test. The study columns are single runs on what is now development data.

### Detection

| Measure | Study: fallback | Study: Silero | Study: probe | **Gate A: node may ship** | **Gate B: default chain** |
| :--- | :-: | :-: | :-: | :-: | :-: |
| Speech score at 20 / 10 / 0 dB | 0.80 / 0.75 / 0.69 | 0.98 / 0.97 / 0.96 | 0.96 / 0.94 / 0.88 | above the fallback in each | within 0.03 of Silero in each |
| Whisper score, clean / 10 dB | 0.88 / 0.59 | 0.86 / 0.69 | 0.93 / 0.73 | above the fallback | at least 0.03 above Silero |
| Noise hops passed at 10 dB | 49 % | 3 % | 21 % | at most 25 % | at most 6 % |
| Object clips that open it | 100 % | 17 % | 16 % | at most 25 % | no more than Silero |
| Coughs, eating etc. that open it | 98 % | 73 % | 40 % | at most 60 % | at most 50 % |
| Openings on the KD-018 recordings (10 min) | not comparable, stays open | 8 | 15 | at most 20 | no more than Silero |
| Speech onsets found late | 2 % | 21 % | 23 % | at most 25 % | at most 2 points above Silero |
| p99 time per hop, slowest target PC | not measured | not measured | not measured | under 0.5 ms | under 0.5 ms |

The probe would already pass gate A on these numbers, but it only had to give one output, not eleven. **Gate B is a stretch**, mostly because of steady noise.

### Formant bands (gate F, decided for each of the five outputs)

Nothing here has been measured yet, so these limits are provisional. They are fixed after T4, before the sealed test is opened.

| Measure | Limit |
| :--- | :--- |
| Coverage: speech hops whose true formant lies inside its band, for each formant | at least 85 % |
| Gain over fixed average-voice bands of the same average width | at least 5 points of coverage |
| Settling time for a new speaker | under 5 s of speech |

**If a formant fails gate F**, adapting its band adds nothing over a fixed one. That output then ships with a fixed band or not at all; you decide. The fourth and fifth are the most likely to fail.

**What to expect:** on vowels, published errors against hand-corrected labels are about 50 / 90 / 160 Hz (F1 / F2 / F3) for WaveSurfer, 100 / 160 / 220 Hz for Praat, and 50 / 60 / 80 Hz for a specialised neural tracker ([Dai et al. 2020](https://www.isca-archive.org/interspeech_2020/dai20_interspeech.pdf)). Statistics over a speaker's whole speech even out much of that, which is another reason for speaker-level bands. Those figures and the hand-corrected data cover only the first three formants. On our data Praat puts the fourth near 3900 Hz in higher voices and 3500 Hz in lower ones, and the fifth near 4900 and 4400 Hz. The fifth moves by about 230 Hz with Praat's settings, so it is the weakest label.

### Recognised sounds (gate E, decided for each sound on its own)

Not measured yet, so these limits are provisional too.

| Measure | Limit |
| :--- | :--- |
| Switch on: clips of that sound that open the gate | at least 80 % |
| Switch off: clips of that sound that still open it | at most 20 % |
| Normal speech blocked because it was mistaken for that sound | at most 1 % of speech |
| Other object sounds let through because of a switch | at most 5 % |

**A sound that fails is left out of the node**, and the others still ship.

**What to expect:** this is hard. A far larger network (ResNet) reached an F1 of 0.75 per frame for laughter on telephone speech, but only 0.56 on everyday recordings ([Gillick et al. 2021](https://people.ischool.berkeley.edu/~kimiko/papers/Gillick.2021.Interspeech.pdf)). Opening on a whole laugh is easier than marking every frame of it, but laughing and crying sound much like speech. Clapping is probably the easiest.

### Voice profiles (gate V)

| Measure | First test | Limit (provisional) |
| :--- | :-: | :--- |
| Right voice after 1 s, four voices of one person | 69 % | at least 80 % |
| Right voice after 2 s | 79 % | at least 90 % |
| Switches to a wrong voice while the speaker does not change | not measured | at most 1 per minute |

The first test only compared averages. Better weighting of the bands should help, by an unknown amount. **If gate V fails**, voices can still be saved and chosen by hand, but are not switched automatically.

### If NEAT falls short

NEAT ships if its detection score is within 0.01 of the best model. Otherwise HYBRID is considered, then the better network ships (D15). If nothing passes gate A, nothing ships and the result is written up.

## Risks

| Risk | Answer |
| :--- | :--- |
| Eleven outputs are harder to evolve than one | Two-stage evolution (D8) |
| Formant labels are only as good as the tracker | Whole-speaker statistics, cross-checked with Praat |
| NEAT stalls on small networks, as the brief trial did | Settings are tuned in T4; HYBRID and GRU run anyway |
| Laughing or crying is mistaken for speech, or the other way round | Speech always wins in the node; gate E limits blocked speech to 1 % |
| Few whisper clips | The probe already beat Silero on whisper without any, by less in noise |
| Too many manual changes push evolution into a dead end | Changes are single children by default, marked and logged; untouched runs exist beside them |
| Tuning to the test set | Sealed test, opened once |
| Training gets in the way of normal PC use | One GPU job at a time; checkpoints allow stopping at any moment |

## Steps

| Step | Work | Tests | Done when |
| :-: | :--- | :--- | :--- |
| T1 | Turn the research scripts into tested tools (after I3 and I4); add neat-python to the training requirements | FP1-T-01, FP1-T-02, FP1-T-03 | pytest tests/test_tools -q |
| T2 | Complete the data and seal a new test set | FP1-T-04 | licence and overlap check passes |
| T2b | Formant labels: track clean speech, build each speaker's bands, cross-check a sample with Praat | FP1-T-10, FP1-T-11 | label report reviewed |
| T3 | GPU population scoring and NEAT trainer; short smoke run | FP1-T-05, FP1-T-06 | pytest tests/test_tools -q |
| T3a | Widen to 16 bands and 11 outputs: five-formant tracker and labels, per-formant band loss, rebuild features, repeat the short run | FP1-T-03, FP1-T-05, FP1-T-10, FP1-T-11, FP1-T-17, FP1-T-18 | pytest tests/test_tools -q and the label report reviewed |
| T3b | Evolution monitor: overview tab, design tab, manual children | FP1-T-14, FP1-T-15, FP1-T-16 | pytest tests/test_tools -q, then a look at the window together |
| T4 | Tune NEAT settings on development data only, choose one-stage or two-stage evolution, then freeze | none | settings fixed before T5 |
| T5 | Main runs: NEAT, HYBRID and GRU, five seeds each | none | 15 finished runs logged |
| T6 | Choose on development data, open the sealed test once, apply the gates | FP1-T-07, FP1-T-08 | gates A and F decided, gate B reported |
| T6b | Sound networks: one per sound, NEAT and GRU, three seeds each, gate E for each sound | FP1-T-12 | gate E decided for each sound |
| T6c | Voice profiles: tune the matching on EARS voices, apply gate V | none | gate V decided |
| T7 | Export, calibrate, attribute and write up | FP1-T-09 | handed to implementation step I8 |

## Decisions

- **D1**: NEAT is the main method. neat-python handles evolution, our own PyTorch code scores the population on the GPU. TensorNEAT is the alternative if this is too slow, but it is built on JAX, whose GPU support on Windows probably needs WSL (to be confirmed).
- **D2**: A GRU of equal size is always trained beside it. That shows what the bands can give and answers the open research question: NEAT against gradient training for speech detection.
- **D3**: HYBRID (evolve the links, then tune the weights by gradient) is the planned rescue if pure evolution falls short.
- **D4**: No transformer. A state-space network is noted as a later option only.
- **D5**: Speech labels come from word alignments, not from Silero, which would pass on Silero's blind spots.
- **D6**: The study's test sets were used to choose designs, so they become development data. A new sealed test set is opened once.
- **D7**: Steady noise is trained explicitly, because passing it was the probe's main weakness.
- **D8**: One network gives all outputs, as requested (fourteen since D74). If the bands make detection worse, evolution runs in two stages: first Open, then the ten band outputs are added while the first part stays fixed. Since D75 the bands no longer influence the training.
- **D9**: The target for base and range is the speaker's own range over all their clean speech, matching the slow adaptation in O1 of the implementation plan. Fast tracking of each vowel would need a different label and probably finer input bands.
- **D10**: Formant labels come from our own LPC tracker. Praat's Python package is GPL, so Praat is only run separately to cross-check a sample. The hand-corrected VTR labels need the TIMIT recordings, which must be licensed.
- **D11**: Band loss counts only during speech, and not for whisper, where the first formant is often missing.
- **D12**: The sound networks train after the main one, on the same bands. If 16 bands are not enough, two inputs may be added in T6b: the level at 5.5 to 7 kHz (claps) and the flutter within a hop.
- **D13**: Laughing and crying are neither speech nor noise for the speech network: hops with them are left out of its training, and the sound networks decide about them. The same applies to shouting, gasping and sighing. Singing is a voice of its own kind since D74.
- **D17**: Manual changes are allowed at any time (your decision). A run with at least one manual child is marked GUIDED. It can win and ship like any other, but only untouched runs count when NEAT is compared with normal training. Otherwise that comparison would measure your skill, not NEAT's.
- **D18**: A manual child is an ordinary child: it is scored, grouped into species and bred like the rest, and it dies out if it scores badly. Only 'keep for N generations' protects it.
- **D19**: The window shows development scores only. The sealed test is never visible there, so nobody can steer towards it.
- **D20**: The window is a tkinter app that is also shipped to users (your decision, 2026-12-22). It uses customtkinter (CC0) and Pillow (MIT-CMU) for its look, runs separately from the trainers, and also starts, continues and queues runs.
- **D21**: Five formants and 16 bands (your decision, 2026-12-21). Hand-corrected reference tracks exist only for the first three formants, so labels for the fourth and fifth are checked against Praat alone.
- **D22**: The tracker's search ranges depend on the speaker's pitch. Without this it took the fourth formant for the third in lower voices.
- **D23**: A formant above the cut-off of band-limited audio has no label in that scene, so the network is not punished for it.
- **D24**: Formants 4 and 5 start switched off (your decision). Every network is still scored on all five: a switched-off output can only give one fixed band, so switching it on pays only if it follows the voice better than that.
- **D25**: One rating for every method (your decision, 2026-12-22): speech to the 4th power times resonance, both on a scale where 50 is worthless and 100 perfect. Before, resonance counted so little that GRU networks gave out a fixed average band. The rule can be changed in the window.
- **D26**: The window gives full control over a run: generations, candidates, batches, generations per batch, mutation rates, runners per method, and how many copies of a hand-made network enter each batch (your decision, 2026-12-22).
- **D28**: Networks may be as large as they need to be, as long as one pass takes at most 10 ms (your decision, 2026-12-22). This replaces the limit of 800 trained values and the equal size of the three methods. Standard GRU: two layers of 64 units.
- **D27**: Between rounds and between phases the best network is passed on to NEAT, GRU and HYBRID: one original and 99 slightly varied copies (your decision, 2026-12-22). A GRU is translated for NEAT and HYBRID by imitation. Runs of one round are therefore no longer independent, so seeds only show how much the last stretch of training varies.
- **D29**: HYBRID is evolution of trained networks (your decision, 2026-12-22): about 100 networks grown from the best one, each trained briefly in every generation, then bred, with neurons, links and layers added and removed. Children inherit the trained values. The number of hidden layers stays between a minimum and a maximum, 1 and 8 by default. The networks carry a layer plan, because the layers no longer follow from the links alone; the app accepts up to twenty hidden layers. While evolving they also learn from the best GRU's answers, which replaces a perfect copy that is not possible.
- **D30**: Every run has its own training settings; number 5 of each method always uses the standard ones as a control (your decision, 2026-12-22).
- **D31**: When a run finishes, the next unfinished run of its method starts, until all are finished (your decision, 2026-12-22).
- **D32**: Whispers dropped as noise are a criterion of their own (your decision, 2026-12-22): at most 2 % for acceptance. The best networks so far dropped about 30 %. The first penalty (0.4 times the share) was replaced by D33.
- **D33**: The whisper penalty is cubic between two settings (your decision, 2026-12-22): no penalty up to the accepted share (2 %), the whole rating gone (1 % is left) at the most a network survives (50 %). With way = (dropped - accepted) / (survivable - accepted) the cut is 0.589 way + 0.411 way^3. A plain cube would cost 0.5 % at 10 % dropped; the linear part makes it the 10 % you asked for. Training and NEAT selection add the same cut to their error; past the survivable share it rises in a straight line, so bad networks can still learn.
- **D34**: The size of evolved networks is part of the rating (your decision, 2026-12-22): 8 to 50 hidden neurons and 50 to 2,000 active connections are free. Too few cost a little (up to 5 % for neurons and 5 % for connections), too many cost 0.5 x (excess / most)^2 each. NEAT selection and HYBRID breeding add the same cut to their error. A GRU is left out: its size is a setting, and our best one has about 40,000 weights.
- **D35**: Designed networks belong to you, not to one run (your decision, 2026-12-22): they are saved, can be reopened, and go to one NEAT runner or to all of them, at once or at the runner's next start. Copies after the first are mutated by switches: change weights, flip weights, links on, links off, add neuron, remove neuron.
- **D36**: Only your click starts training, and the number of runners is a hard maximum for each method (your decision, 2026-12-22). Idle runners no longer help another method.
- **D37**: A training time of 0 minutes means no time limit for NEAT and GRU; a number of generations or steps must then be set (2026-12-22). HYBRID always needs a time, because its final training is a share of it. Up to twenty hidden layers are allowed instead of twelve. The control runs (number 5) of all three methods train for 60 minutes (your decision, 2026-12-22).
- **D38**: One click starts a series of rounds (your decision, 2026-12-22): when a round is over, the next one starts by itself until a network is accepted or the finish time is reached. Acceptance is checked at the end of a round, so the other runs of that round are completed. A round in which no run finished ends the series.
- **D39**: Your taste may steer NEAT with one click (your decision, 2026-12-22): a liked network is kept unchanged for 50 generations and takes part in the breeding of every one of them. Its score is not raised, because the front runner must stay comparable. The like is repeated at every start of that runner until it is taken back. GRU and HYBRID have no likes.
- **D40**: Every NEAT and HYBRID runner carries its own work into the next round (your decision, 2026-12-22): variants of the winner of its last generation, its best network over the whole run, and every liked network. Before, all runners started from the one best network only, which threw away what each of them had found.
- **D41**: Liked and inserted networks are forced into the breeding (your decision, 2026-12-22): 10 % of the children are theirs, half of them together with the winner of the generation. neat's own crossing drops every neuron that only the weaker parent has, so these children are made differently: one parent gives the frame, the other the values of shared neurons and up to three of its own neurons with their links. A network from another run gets new neuron numbers first.
- **D42**: A round starts from a fixed recipe of the round before (your decision, 2026-12-22), listed in `tools/vad_training/README.md`: unchanged networks, crosses with every runner's best, crosses with liked networks and changed copies; 142 networks with two likes, 66 without. Random small networks fill the rest, more of them when nothing is liked. HYBRID networks enter NEAT only through children. A like counts for the next round only, but for every NEAT and HYBRID run. This replaces the like that was repeated until taken back (D39) and the start networks of D40. Added by us: 5 % of the children of the first 20 NEAT generations take neurons from the random pool, because these networks would otherwise die out before they breed.
- **D43**: GRU is a stepping stone for HYBRID and HYBRID one for NEAT (your decision, 2026-12-22). The best GRU is therefore always translated and always the teacher and base of HYBRID, even when other methods rate higher. Before, round 7 would have received nothing from the GRUs.
- **D44**: GRU works by "go fast and break things" (your decision, 2026-12-22): a high learning rate all the time, and a return to a changed earlier version only after a setback of more than 25 % that lasts for 5 further checks. In round 6 four of five GRUs had their best result within the first 14 of 230 to 750 checks; afterwards the error doubled or tripled and never recovered. Why it rises is not known yet.
- **D45**: HYBRID simplifies (your decision, 2026-12-22): 60 % of the children lose 10 to 50 % of their links, 15 % grow, 25 % only change values. Nearly equal networks are decided by size, and the winner is cut down at the end while it costs at most 2 rating points. Before, growing and shrinking were equally likely and a cut took about 2 %; the leading network of round 6 had grown from 1,592 to 2,584 connections.
- **D46**: A designed network can be pretrained before it is sent (your decision, 2026-12-22): 100 to 200 generations of 50 changed copies, mostly other weights and links, at most two neurons more or less, and those only when they are better. The five best are then inserted as if each had been sent by hand. They are scored more simply than in a real training (your decision, 2026-12-22): a plausible network is enough, because it is bred by force afterwards. Few scenes are used, and size and short openings do not count. Whispers still do: without them the pretrained networks had an error of 3.3 instead of 1.05 in a NEAT run and their descendants would have died out. In two trials the error of a real training went from 1.05 to 1.00 (your design) and from 5.1 to 1.08 (the same design with all weights set to 1).
- **D47**: Network size is judged by zones (your decision, 2026-12-22), because the old rule was too permissive. Goldilocks, no cost: 12 to 32 hidden neurons and 32 to 256 active connections. Acceptable: 8 to 64 neurons and 24 to 768 connections, with a cost rising evenly to 5 % of the rating at its edge. Outside: 5 % plus 2 x the distance past the edge as a share of the edge, without a cap, so evolution always has a direction (the shown rating keeps at least 1 %). This replaces the size rule of D34. It holds for HYBRID too.
- **D48**: Standard settings are powers of two or three times one (your decision, 2026-12-22): each value was replaced by the nearest such number by ratio (1000 became 1024, 0.003 became 0.0029296875, 0 stays 0). Times are unchanged (minutes, seconds per network, seconds of a scene, share of the final training). Limits and typed values are not restricted. Numbers named in earlier decisions are the standards of their time.
- **D49**: A training time such as `-8:00` counts training only (your decision, 2026-12-22): it runs while all runners are at work, not while networks are prepared or runs start. Runs may finish, so 8 hours end between 7:50 and 8:30. A time of day such as `10:45` stays a fixed end.
- **D50**: The final cutting of a HYBRID winner compares quality without the cut for size (2026-12-22). With the zones of D47 a network above about 1,100 connections has almost no rating left, so any loss of quality would have passed as less than 2 points.
- **D51**: The random small networks of a round start with 8 to 12 hidden neurons (your decision, 2026-12-22). With two, as before, the zones of D47 cost more than their whole rating and they would have died before they could breed. They share their neuron numbers; with numbers of their own nearly each became a species, which ended test runs. As a safeguard, species keep fewer of their best when there are very many of them.
- **D52**: Training must survive a night alone (review asked for by you, 2026-12-22). A crashed, silent or unstartable run is tried once more, a failed translation too; single errors no longer end the queue; a second click never starts a second queue; a stop reaches runs that are just starting; sleep does not count as training time and Windows is asked not to sleep. Children of a better HYBRID network reach running NEAT runs again: with the zones of D47 its size had always made it look worse, so quality without size is compared.
- **D53**: A network that joins a NEAT run from another run gets neuron and link numbers of that run (2026-12-22). A design kept its old numbers before; when the run counted up to one of them it ended, which stopped two of four NEAT runs of round 7 within minutes. Runs saved with such networks skip the taken numbers. Your rule for designs: a neuron that no input reaches and that reaches no output, also not over other neurons, is removed when the design is inserted, and the same holds for its changed copies. Links that are switched off do not count. Round 7 was reset for this and started again with 2 runners per method.
- **D54**: Being open on noise costs by its duration, and telling whispers from noise is rewarded (your decision, 2026-12-23). In rounds 7 to 9 nearly every NEAT and HYBRID winner said "speech" almost all the time: at the app's fixed limit it let 65 to 100 % of all noise through. The old penalty only asked whether a scene without speech opened at all, which happens to these networks in about three quarters of the scenes anyway, so staying open was free, while dropped whispers could cost any amount. New are a penalty for the share of noise time let through (6; noise between words counts too) and a part of the rating and of the error of its own for telling whispers from noise (4). A network may again survive up to 50 % dropped whispers instead of 20 %. Checked on six stored networks with the best possible bias each: with the old rule all but the GRU let 60 to 100 % of the noise through, with the new one 25 to 32 % (the GRU 13 %), at 73 to 80 % of the speech heard. A larger value for the old penalty alone (3 instead of 0.8) changed little.
- **D55**: Runner settings after round 9 (2026-12-23). NEAT: the networks were split over 12 to 16 batches; in a test with eight batches only 44 to 72 % of the really best 12 % were found (one batch of 128 scenes: 73 to 86 %, in less time), so every runner uses one batch. GRU: the rule for setbacks (24 %, 6 checks) fired about every 7 checks all night, 50 to 250 times per run, because single lucky checks set the mark; runners 1 to 4 now wait for 192 to 384 % over 48 to 96 checks and learn at a sixteenth to a quarter of the rate they had. HYBRID: 256 to 384 scenes per step left 5 to 26 training steps per network and generation; 64 scenes give several times as many, and as many children grow as shrink. Number 5 of each method keeps the standard settings.
- **D56**: Your network of voice types joins every NEAT run of round 10 (your design, 2026-12-23). For each formant one neuron per voice type (masculine, androgynous, feminine) reads the input bands around its neutral frequency and one band more on each side. The frequencies are those of a uniform tube of 17.5, 16 and 14.75 cm. They lead to speech and to the width of their formant. One neuron per formant combines the three types and leads to speech, place and width. One neuron per voice type is a barrier: its own five neurons open it, those of the other two close it, and it leads only to speech. All inputs also lead straight to speech and to the outputs of their formant. That makes 23 hidden neurons and 247 connections. Five pretrained versions with five copies each enter every NEAT runner.
- **D57**: A GRU is judged as a teacher (your decision, 2026-12-23). It is never the final network, so it need not tell whispers from noise; HYBRID learns that. Its rating is the share of speech and of whispers let through at the fixed limit (geometric mean) with the resonances, less a small cost for noise. At 40 % noise or more the full penalty for time open on noise applies, such a version is never kept as the best, and if it lasts 8 checks the run goes back and changes an earlier version by 25 to 50 %. The training error weighs noise at an eighth of speech and whispers and steers back from 32 % on. The eight GRUs of rounds 8 and 9 that keep the limit let through 92 to 95 % of the speech, 83 to 89 % of the whispers and 25 to 29 % of the noise. A stronger random sound level in training (0.375 instead of 0.09375) improved both speech and whispers on unknown voices. This changes D42 for GRUs only.
- **D58**: The worse a network, the harder its children are changed (your decision, 2026-12-23): the rank by error drives changes of the structure, the rank by final score those of the weights, each up to 4 times the usual rate (setting "Strongest change"). Among 123 parents of a real generation the two ranks agreed only partly (rank correlation 0.48), so all four cases occur. The score is measured on 128 training scenes for the networks that breed.
- **D59**: Every generation is logged with error, score, size and parents of all its networks (2026-12-23), so that the window can show how networks bred. The networks themselves are kept when they bred, are yours or liked, or were among the best 24; without this limit one NEAT generation took 1.2 MB.
- **D60**: HYBRID networks and GRUs can be liked (your decision, 2026-12-23), which ends the exception of D39. A liked HYBRID network is kept, breeds, and the next round is built from it. A liked GRU cannot breed: it teaches HYBRID and new GRU runs start from it until the like is taken back.
- **D61**: Designs can start from nothing, neurons can be placed freely, and the pretrained networks can be looked at and edited (your decision, 2026-12-23). Places are stored as shares of the drawing, so they fit every window size.
- **D62**: Neurons of NEAT and HYBRID can have a hold gate and a reset gate, as in a GRU (your decision, 2026-12-23), because the sound frames follow each other. Plan and measurements: `fp1_gated_neurons_plan.md`. A neuron without gates is unchanged, so no network is lost. Gates are an option of evolution, not a duty: small networks gained nothing from them in the tests.
- **D63**: A GRU is copied into gated neurons instead of being imitated (your decision, 2026-12-23). The full copy differs by at most 0.4 % of the rating. The smallest copy that lost at most 10 % by the rule of the GRU is the base of HYBRID, otherwise the full one. This ends the 8 minutes of teaching; the last network taught that way let 56 % of the noise through against 27 % of its GRU. Copies of up to 416 neurons load in the app; evolution itself still stops at 160.
- **D64**: GRUs start from the best GRU with one NEAT and one HYBRID network beside it (your decision, 2026-12-23), run 5 from the best GRU alone as the control. The 16 chosen winners lost at most 2.4 % when they became GRUs of 39 to 79 units. A network that loses more than 10 % is replaced by the next one; a short training to repair it, as first planned, was never needed.
- **D65**: A round has an order (your decision, 2026-12-23): GRU, then HYBRID from the copy of the best GRU, then NEAT from the first winner of HYBRID after a tenth of its time. Every new best network of HYBRID enters the next generation of NEAT. This ends the rule of D42 that HYBRID networks enter NEAT only through children, except for those with more than 64 hidden neurons.
- **D66**: GRU runs train for 10 minutes instead of 60 (your decision that GRU goes fast, 2026-12-23), also the control, which changes D37 for GRU. Tests from the best GRU improved within the first 1,200 steps, about 2 minutes, or not at all.
- **D67**: GRUs train together in five generations of 1,000 steps and are recombined after each (your decision, 2026-12-23). This replaces the 10 minutes of D66. All five share one program, because five separate ones need about 23 GB of the card's 12. Plan and measurements: `fp1_gru_generations_plan.md`.
- **D68**: Training takes at most 80 % of the time and memory of the graphics card (your decision, 2026-12-23, after a crash of Windows during training).
- **D69**: Every GRU runner starts with another shape, and a sixth one trains outside the graphics card (your decision, 2026-12-23). The integrated graphics unit cannot be used by PyTorch, so it trains on the processor. Its copy joins HYBRID as a whole.
- **D70**: The control GRU 5 keeps standard settings but is recombined like the others (2026-12-23), so from the second generation on it no longer shows what a GRU without the new steps would reach.
- **D71**: 30 % of the scenes are whispers instead of 10 % (your decision, 2026-12-23: 25 to 35 %), and three more sets are used: the whispered dictation (one speaker), the Claris Hindi whispers and the parallel whisper set of the ISIP laboratory (one speaker). Two Hindi speakers are kept for development; one is left out because the hiss covers the whispering. A speaker is drawn by the root of their number of clips, so the largest voice has about a sixth of the whispers. Whispers now also get rooms and shifted voices like speech. There are 400 development scenes instead of 300, so that whispers are judged on about 130 scenes instead of 27. Ratings of rounds up to 10 were measured on the old scenes and cannot be compared directly.
- **D72**: A pause full of hiss is no longer labelled as whisper (2026-12-23). The old rule marked everything within 25 dB of a clip's loudest parts. Most new recordings have only 9 to 20 dB between whisper and background, so it marked all of their pauses. Now a moment counts when it lies at least a quarter of the way from the clip's background to its whisper, measured from 300 to 7,000 Hz. Tested on 117 clean clips with hiss added 6 to 40 dB below the whisper: 71 to 99 % of the whisper is found and at most 1 % of the pauses are marked; the old rule marked 27 to 100 % of them.
- **D73**: Resonances are scored only on normal speech, never on whispers or singing (your decision, 2026-12-23). For whispers this was already so: the resonance score is an average over moments of normal speech only, so more whispers do not water it down. Singing will need a mark of its own, because a scene with a voice but without resonance labels counts as whisper today.
- **D74**: The network says when to open and what kind of voice it hears (your decision, 2026-12-23): outputs Open, Speech, Whisper and Singing instead of one Activate. Singing is trained with at least 20 % of the scenes, so that it can be told from speech. Changes of the kind within a scene are needed, or a network keeps its first guess. All training before this is set aside in `runs_eleven_outputs`, and the rounds start again at 1. Plan and measurements: `fp1_voice_kinds_plan.md`.
- **D75**: A network is accepted with an opening error below 2.5 % and at least 80 % right for each kind of voice (your decision, 2026-12-23). Resonances only add to a rating, never take away or block, and are not trained for. This replaces the limits for speech, noise, whispers and resonances, and ends the part of D25 and D57 about resonances.
- **D76**: A round lasts about 30 minutes (your decision, 2026-12-23): 15 for the GRUs together, 15 for HYBRID and NEAT together. Most progress comes in the first minutes, and more rounds give more variety. This changes D37 and D67.
- **D77**: Every batch of every NEAT generation holds the best network of all NEAT and HYBRID runs, once unchanged and once mutated (your decision, 2026-12-23). The rating with the cost for size decides which one is the best. This comes on top of the networks D65 sends.
- **D78**: The training window, its test windows and all training programs never take the focus, the mouse or the front, and run below normal priority (your rule, 2026-12-23).
- **D79**: The final shrinking of a HYBRID winner (D45) also stops when the training error rises by more than 2 %. The rating alone missed it when the opening level moved: in a trial the error rose from 2.56 to 3.69, the app's own setting let 84 % of the noise through, and the rating stayed within its 2 points.
- **D80**: Memory of the graphics card is kept for 30 seconds for a run that starts, and HYBRID starts before NEAT. In a trial round five NEAT runs started within 12 seconds, before the memory of the first showed up, and the card reached 83 % instead of the 80 % at most. Measured per run: NEAT 0.9 GB, HYBRID 1.5 to 2.3 GB.
- **D81**: A round follows a fixed timetable of about 45 minutes ([plan](fp1_round_schedule_plan.md)) instead of runs sharing 15 minutes: NEAT got about 3 minutes per run that way (your decision). The GRU on the processor is removed.
- **D82**: The copied GRU is slimmed by a search over up to 500 versions and the best rated one goes on; this replaces the limit of at most 10 % lost rating (your decision).
- **D83**: A HYBRID run without a lower error for 5 generations adds and removes neurons much more often, and new neurons get half of the possible connections (your decision).
- **D84**: While the rating of a HYBRID run stands still for 2 generations (NEAT: 3), ever larger networks join and the best of them are bred with the best network ([plan](fp1_growth_surge_plan.md)) (your decision).
- **D85**: A child of two networks of different size is half way between them in neurons and links, wired like the better one (your decision). Size has to pay off in the rating.
- **D86**: GRUs are really crossed: only the best one stays, every other child has two different parents; while the error stands still the crosses get fresh units ([plan](fp1_gru_surge_plan.md)) (your decision).
- **D87**: A run keeps the best rated network it has found as its front runner and in its population, not the one with the lowest error. In rounds 6 to 10 better rated networks were overwritten (77.9 by one of 73.1) (your correction).
- **D88**: The set number of runners holds during a round: with fewer, the runs started last save and stop. A run that does not fit on the card no longer holds up smaller ones, and waiting for the card counts as training time.
- **D89**: A NEAT run judges the pushed-in best network of all next to its batch winners, so it takes it over as its own best when it rates higher. The HYBRID final training measures its smaller versions against the champion's own error.
- **D90**: A NEAT or HYBRID network becomes part of a GRU run only when it beats that GRU in the GRU's own score (your decision). Running HYBRID runs do not take NEAT's best network (your decision).
- **D91**: HYBRID 5 and NEAT 5 are the long runs: no time limit, they end when all other HYBRID and NEAT runs are over. NEAT 5 starts once HYBRID 5 has trained 5 minutes; NEAT 1 is an ordinary run that starts with NEAT 2 to 4 (your decision, replaces NEAT 1 as long run).
- **D92**: A HYBRID training step keeps only the values between segments of the hops when all of them would take more than 1 GB of the card (same results, such a step takes about twice as long), and freed memory is given back after every group, so that three HYBRID runs start and stay under 80 %.
- **D93**: HYBRID 5 and NEAT 5 keep one runner place of their method each; runs 1 to 4 share the other places in order (your decision). NEAT 5 starts once HYBRID 5 has trained 5 minutes and has a network.
- **D94**: Speech, whisper, singing and noise each get a network of their own; the four are joined whole and linked to the gate and kind outputs ([plan](fp1_specialist_networks_plan.md)) (your decision, 2026-12-25).
- **D95**: In the joined network noise only helps to keep the gate closed while no voice is detected; any detected voice overrides it. Target for every specialist: 95 % of the moments right, better 98 % (your decision, 2026-12-25).
- **D96**: The joined network then evolves smaller. Goal: 70 % fewer neurons and connections with at least 90 % of its quality above guessing (your decision, 2026-12-25; "above guessing" is the reading used here).
- **D97**: The specialists are trained by a program that you design: rounds, order, minutes and method per step, lookback per sound ([plan](fp1_round_designer_plan.md)) (your decision, 2026-12-25).
- **D98**: For a voice specialist letting noise through counts little, because the noise network handles it: own sound 60 %, other voices 30 %, noise 10 % (your decision; the numbers are the reading used here). A voice above 80 % certainty opens the gate whatever noise says; below that a sure noise network can keep it closed. This refines D95.
- **D99**: A program has stages instead of fixed repeats. Every network trains round after round until it reaches the goals of its step; the next stage begins when all have. Goals are set per stage and network ([plan](fp1_specialist_studio_plan.md)) (your decision, 2026-12-25).
- **D100**: The specialists have an application of their own with three tabs: settings, models viewer, general settings with the training data. The training window no longer shows them (your decision, 2026-12-25).
- **D101**: Specialist runs keep every network, so that each one can be looked at. For GRU candidates that is a drawing with the error, not the weights.
- **D102**: The composition of the training data is picked from the prepared scenes when a round begins. The scenes that judge a network stay the same for all (needed so that results can be compared).
- **D103**: A specialist is judged by points for how close it comes to the goals of its stage: much for getting closer, little beyond a goal (your decision, 2026-12-25). The points are shown and are the fitness of NEAT, HYBRID and GRU. Each goal counts the same.
- **D104**: A NEAT round of a specialist begins with the best networks of all generations of all earlier trainings of its sound, judged again; they breed, and about 50 % of the first generation are new random networks (your decision, 2026-12-25). The share is a setting.
- **D105**: When saved networks are judged again, the bias of their answer is adjusted to the goals. Noise also starts from networks cut from the normal rounds, because its own ones have one layer only (found 2026-12-25: under the earlier score "always noise" was worth 80 %, exactly the goal).
- **D106**: Networks of favoured trainings come first in the starting population and are 75 % of the parents. Favoured now: round 5 of stage 1, the first one judged by the points (your decision, 2026-12-25). With them come the 5 best networks of each of their last 5 generations.
- **D107**: "Right overall" also earns points, half as many as the other goals (your decision, 2026-12-26). Before, a stage waited for it although nothing rewarded it. This changes D103, where each goal counted the same.
- **D108**: A value beyond its goal earns up to 200 points, 20 % of the goal, instead of 50: 5 % after 30 % of the way from the goal to 100 %, 10 % after half, 15 % after 80 % (your decision, 2026-12-26). This replaces the "little beyond a goal" of D103.
- **D109**: A network that is perfect in everything has exactly 5,000 points. The goals share them, by default 1,430 each and 710 for "Right overall"; the split is a setting. A goal that is just reached brings five sixths of its points (your decision, 2026-12-26).
- **D110**: Values that share a sum are set with sliders that adjust each other, each with a lock (your decision, 2026-12-26). It holds for the points, the scene mix, the weights of a sound and the children of HYBRID in the specialists' application.
- **D111**: "Start over" puts all specialists into legacy models that nothing shows or breeds from (your decision, 2026-12-26). It only resets; training begins with the start button, from new networks. Nothing is deleted.
- **D112**: A network has two ratings of up to 5,000 points: as a whole, against goals that never change with the stage, and in its stage, which trains it. Split and curve can be set for both (your decision, 2026-12-26).
- **D113**: GRUs can have a split and a curve of their own, and the noise limits of the joined network's GRU are settings (your decision, 2026-12-26).
- **D114**: The priority of the runners is a share per sound; combined networks have goals per voice, for noise and for telling voices apart (your decision, 2026-12-26).
- **D115**: The evaluation can be changed while a program trains. A change must be confirmed; then the trainings it concerns stop, the kept networks are judged again (your decision, 2026-12-26), and those trainings go on by themselves.
- **D116**: Settings in the specialists' application never scroll; what does not fit gets a tab (your decision, 2026-12-26). Lists of trainings, networks and stages may still scroll.
- **D117**: What large networks cost is set in the specialists' application, for neurons and for connections, and for single and for combined networks separately (your decision, 2026-12-26). The standard is the size rule of the training window, unchanged.
- **D118**: "Stop training" ends all trainings at once (your decision, 2026-12-26). At most the generation in progress is lost.
- **D119**: Goals reached at the same time bring rewards on top of the points, and the curve of a goal can have up to 6 points on each side of it (your decision, 2026-12-26). The rewards are 0 until they are set.
- **D120**: The last 5 changes in the specialists' window can be taken back and done again (your decision, 2026-12-26). Networks and trainings are no part of it.
- **D14**: No recordings are made for now (your decision). Whisper is trained with the freely licensed whispering clips in FSD50K. Raspberries, whistling, humming and beatboxing wait until samples can be collected from people.
- **D15**: If the GRU clearly beats NEAT and HYBRID, the better network ships. This is your decision. It needs one more runtime class.
- **D16**: The gate limits are accepted (your decision). Gates F, E and V are still provisional and are fixed after T4.

## Classes

| Class | Kind | Change | File |
| :--- | :--- | :--- | :--- |
| `DatasetManifest` | class | existing | `tools/vad_training/dataset_manifest/dataset_manifest.py` |
| `VadAugmenter` | class | existing | `tools/vad_training/vad_augmenter/vad_augmenter.py` |
| `TorchModuleHost` | class | existing | `tools/vad_training/torch_module_host/torch_module_host.py` |
| `FormantBandAnalyzer` | class | existing | `src/dsp_math/formant_band_analyzer/formant_band_analyzer.py` |
| `SpeechNetworkWeights` | class | existing | `src/dsp_nodes/formant_vad/speech_network_weights/speech_network_weights.py` |
| `FormantModelKind` | enum | new | `tools/vad_training/enums.py` |
| `FormantGateId` | enum | new | `tools/vad_training/enums.py` |
| `FormantTrainingConstants` | constants | new | `tools/vad_training/formant_training_constants/formant_training_constants.py` |
| `WordAlignmentReader` | class | new | `tools/vad_training/word_alignment_reader/word_alignment_reader.py` |
| `LpcFormantTracker` | class | new | `tools/vad_training/lpc_formant_tracker/lpc_formant_tracker.py` |
| `SpeakerBandLabeler` | class | new | `tools/vad_training/speaker_band_labeler/speaker_band_labeler.py` |
| `VocalEventClipSelector` | class | new | `tools/vad_training/vocal_event_clip_selector/vocal_event_clip_selector.py` |
| `FormantSceneMixer` | class | new | `tools/vad_training/formant_scene_mixer/formant_scene_mixer.py` |
| `FormantFeatureStore` | class | new | `tools/vad_training/formant_feature_store/formant_feature_store.py` |
| `PopulationEvaluator` | class | new | `tools/vad_training/population_evaluator/population_evaluator.py` |
| `FormantGenome` | class | new | `tools/vad_training/formant_genome/formant_genome.py` |
| `FormantNeatTrainer` | class | new | `tools/vad_training/formant_neat_trainer/formant_neat_trainer.py` |
| `ManualChildRequest` | class | new | `tools/vad_training/manual_child_request/manual_child_request.py` |
| `GuidedReproduction` | class | new | `tools/vad_training/guided_reproduction/guided_reproduction.py` |
| `EvolutionRunStore` | class | new | `tools/vad_training/evolution_run_store/evolution_run_store.py` |
| `GenomeEditor` | class | new | `tools/vad_training/genome_editor/genome_editor.py` |
| `NetworkCanvas` | class | new | `tools/vad_training/network_canvas/network_canvas.py` |
| `EvolutionOverviewTab` | class | new | `tools/vad_training/evolution_overview_tab/evolution_overview_tab.py` |
| `NetworkDesignTab` | class | new | `tools/vad_training/network_design_tab/network_design_tab.py` |
| `EvolutionMonitorApp` | class | new | `tools/vad_training/evolution_monitor_app/evolution_monitor_app.py` |
| `FormantGradientTrainer` | class | new | `tools/vad_training/formant_gradient_trainer/formant_gradient_trainer.py` |
| `FormantNetworkExporter` | class | new | `tools/vad_training/formant_network_exporter/formant_network_exporter.py` |
| `FormantBenchmark` | class | new | `tools/vad_training/formant_benchmark/formant_benchmark.py` |
| `FormantTrainingCli` | class | new | `tools/vad_training/formant_training_cli/formant_training_cli.py` |

```mermaid
classDiagram
  FormantSceneMixer ..> DatasetManifest
  FormantSceneMixer ..> WordAlignmentReader
  FormantSceneMixer ..> VadAugmenter
  FormantFeatureStore ..> FormantSceneMixer
  FormantSceneMixer ..> SpeakerBandLabeler
  SpeakerBandLabeler ..> LpcFormantTracker
  FormantSceneMixer ..> VocalEventClipSelector
  FormantFeatureStore ..> FormantBandAnalyzer
  FormantNeatTrainer *-- PopulationEvaluator
  FormantNeatTrainer ..> FormantFeatureStore
  FormantNeatTrainer ..> TorchModuleHost
  FormantNeatTrainer ..> FormantTrainingConstants
  FormantNeatTrainer *-- GuidedReproduction
  FormantNeatTrainer ..> FormantGenome
  GuidedReproduction ..> ManualChildRequest
  FormantNeatTrainer ..> EvolutionRunStore
  EvolutionMonitorApp ..> EvolutionRunStore
  EvolutionMonitorApp *-- EvolutionOverviewTab
  EvolutionMonitorApp *-- NetworkDesignTab
  NetworkDesignTab *-- GenomeEditor
  NetworkDesignTab *-- NetworkCanvas
  EvolutionOverviewTab *-- NetworkCanvas
  NetworkDesignTab ..> ManualChildRequest
  FormantTrainingCli ..> EvolutionMonitorApp
  PopulationEvaluator ..> TorchModuleHost
  FormantGradientTrainer ..> FormantFeatureStore
  FormantGradientTrainer ..> FormantModelKind
  FormantNetworkExporter ..> SpeechNetworkWeights
  FormantBenchmark ..> FormantGateId
  FormantBenchmark ..> FormantSceneMixer
  FormantTrainingCli ..> FormantNeatTrainer
  FormantTrainingCli ..> FormantGradientTrainer
  FormantTrainingCli ..> FormantNetworkExporter
  FormantTrainingCli ..> FormantBenchmark
```

## Signatures

### `FormantModelKind` (new)

NEAT, GUIDED (NEAT with manual changes), HYBRID (evolved links, gradient-tuned weights), GRU.

### `FormantGateId` (new)

SHIP (gate A), STREAMS (gate F), EVENTS (gate E, per sound), VOICES (gate V), DEFAULT (gate B).

### `FormantTrainingConstants` (new)

Budgets, mixing shares and gate limits.

- `SEEDS: tuple[int, ...] = (0, 1, 2, 3, 4)`
- `MAX_TRAINED_VALUES: int = 800`
- `POPULATION: int = 1024` (training window: 512, D76)
- `MINUTES_PER_SEED: int = 60` (training window: 15, D76)
- `BATCH_SCENES: int = 128`
- `SCENE_SECONDS: float = 10.0`
- `VOICE_SPLIT_HZ: float = 165.0`
- `HIGH_FORMANT_ON_PROBABILITY: float = 0.10`
- `SCENE_MIX: speech 0.28, whisper 0.26, singing 0.21, sounds only 0.18, steady noise only 0.07` (D74)
- `loss weights: see TrainingRating`
- `GATE_LIMITS: dict[FormantGateId, dict[str, float]] (values in section Gates)`

### `WordAlignmentReader` (new)

Independent speech labels from LibriSpeech word alignments.

- `m_read(text_grid: str) -> list[tuple[float, float]]`: Word intervals in seconds.
- `m_label_frames(words: list[tuple[float, float]], frames: int) -> np.ndarray`: One label per hop; gaps under 200 ms are filled.

### `LpcFormantTracker` (new)

Measures F1 to F5 on clean speech, offline. The search ranges follow the speaker's pitch.

- `m_pitch(clean: np.ndarray) -> np.ndarray`: Pitch in Hz of every voiced 40 ms frame (autocorrelation).
- `m_track(clean: np.ndarray, high_voice: bool = True) -> np.ndarray`: (hops, 5) frequencies in Hz; NaN where no clear formant is found.

### `SpeakerBandLabeler` (new)

Turns all clean recordings of one speaker into five target bands. Takes the speaker's median pitch first.

- `m_label(tracks: list[np.ndarray]) -> ServiceResult[np.ndarray]`: (5, 2) base and range in Hz: from the 10th to the 90th percentile, plus a margin.
- `s_AverageBands(speakers: list[np.ndarray]) -> np.ndarray`: Fixed bands of an average voice: start values and baseline.

### `VocalEventClipSelector` (new)

Picks releasable clips of each sound and marks where the sound is.

- `m_select(split: str) -> ServiceResult[dict[str, list[str]]]`: Clip paths per sound; at most 10 % of a sound from one uploader.
- `m_label_frames(audio: np.ndarray) -> np.ndarray`: Hops where the sound is actually present.

### `FormantSceneMixer` (new)

Builds reproducible 10 s scenes from speech, noise, sounds and room responses.

- `m_make_scene(index: int) -> ServiceResult[tuple[np.ndarray, np.ndarray, np.ndarray]]`: Audio, speech labels and the speaker's target bands; the same index always gives the same scene.

### `FormantFeatureStore` (new)

Runs scenes through FormantBandAnalyzer once and caches the result.

- `m_build(split: str, scenes: int) -> ServiceResult[str]`: Compute and save features and labels.
- `m_get(split: str) -> ServiceResult[tuple[np.ndarray, np.ndarray, np.ndarray]]`: Load features, speech labels and target bands.

### `PopulationEvaluator` (new)

Scores a whole NEAT generation on the GPU as padded tensors.

- `m_compile(genomes: list[Any]) -> bool`: Pack networks into tensors with layer masks.
- `m_evaluate(features: np.ndarray, labels: np.ndarray, bands: np.ndarray) -> np.ndarray`: Activation loss plus weighted band loss, per network; a formant without a label is left out on its own.

### `FormantGenome` (new)

neat-python genome in which formants 4 and 5 start switched off: no links to their outputs or from the four high bands. A mutation switches one on.

- `configure_new(config: Any) -> bool`: Normal start, then remove the links of the switched-off parts.
- `mutate(config: Any) -> bool`: Normal mutation that never links a switched-off part, then with 10 % probability switch one formant on.
- `m_get_active_formants() -> tuple[int, ...]`: Which of the five formants this genome drives.

### `FormantNeatTrainer` (new)

neat-python population with GPU scoring and checkpoints.

- `m_evolve(seed: int) -> ServiceResult[str]`: Run to the time cap; return the path of the best network.

### `ManualChildRequest` (new)

One hand-made network on its way into the next generation.

- `m_genome: Any (the edited network)`
- `m_parent_id: int`
- `m_copies: int = 1`
- `m_mutate_copies: bool = True (every copy after the first)`
- `m_keep_generations: int = 0`
- `m_note: str`

### `GuidedReproduction` (new)

neat-python's reproduction plus manual children; the population size never changes.

- `m_queue(request: ManualChildRequest) -> bool`: Take part in the next generation.
- `reproduce(config: Any, species: Any, pop_size: int, generation: int) -> dict[int, Any]`: Normal reproduction, then each manual child replaces a child of the lowest-scoring parents. Protected winners are never replaced.

### `EvolutionRunStore` (new)

The run folder shared by trainer and window: history, winners, checkpoints, commands.

- `m_write_generation(summary: dict[str, Any], winner: Any) -> bool`: Trainer: append one generation.
- `m_read_since(generation: int) -> list[dict[str, Any]]`: Window: new generations only.
- `m_send_command(command: dict[str, Any]) -> bool`: Window: pause, resume, stop, or a manual child.
- `m_take_commands() -> list[dict[str, Any]]`: Trainer: called between generations.

### `GenomeEditor` (new)

Changes a copy of a network, with undo and checks. Knows nothing about the window.

- `m_add_node(layer: int) -> ServiceResult[int]`: New neuron in a layer.
- `m_add_layer(after_layer: int, nodes: int) -> ServiceResult[list[int]]`: New layer; crossing links are routed through it when asked.
- `m_add_link(source: int, target: int, weight: float) -> ServiceResult[bool]`: Forward or back in time.
- `m_set_weight(source: int, target: int, weight: float) -> ServiceResult[bool]`: Within the allowed limits.
- `m_set_node(node: int, bias: float, time_constant: float) -> ServiceResult[bool]`: Neuron settings.
- `m_remove(item: tuple[int, ...]) -> ServiceResult[bool]`: Neuron or link.
- `m_undo() -> bool`: One step back; m_redo steps forward.
- `m_check() -> ServiceResult[bool]`: Size limits, connected outputs, no dead neurons.

### `NetworkCanvas` (new)

Draws a network and reports clicks and drags; used in both tabs.

- `m_show(genome: Any) -> bool`: Draw or redraw.

### `EvolutionOverviewTab` (new)

Score curve, generation list, winner and front runner.

- `m_refresh() -> bool`: Show new generations.

### `NetworkDesignTab` (new)

Pause, edit, try out and send a network.

- `m_load(genome: Any) -> bool`: Start editing a copy.
- `m_send() -> ServiceResult[bool]`: Queue the manual child.

### `EvolutionMonitorApp` (new)

The window (tkinter). Runs apart from the trainer, so closing it never stops training.

- `m_run(run_folder: str) -> int`: Open the window on a running or finished run.

### `FormantGradientTrainer` (new)

Trains the GRU reference, or fine-tunes the weights of an evolved network.

- `m_train(kind: FormantModelKind, seed: int, genome_path: str) -> ServiceResult[str]`: Return the checkpoint path.

### `FormantNetworkExporter` (new)

Writes the model file, calibrated so that 0.5 is the chosen working point.

- `m_export(checkpoint: str, out: str) -> ServiceResult[float]`: Return the largest difference from the training output.

### `FormantBenchmark` (new)

Runs every detector on the same scenes and applies the gates.

- `m_run(split: str) -> ServiceResult[dict[str, Any]]`: Scores, noise passed, openings, late onsets, band coverage, confidence intervals.
- `m_check_gate(report: dict[str, Any], gate: FormantGateId) -> ServiceResult[bool]`: Pass, or the failed limits.

### `FormantTrainingCli` (new)

Commands: prepare, evolve, monitor, gradient, benchmark, export, smoke.

- `s_Main(argv: list[str] | None = None) -> int`: Exit code 0, or 3 when a gate fails.

## Tests (written before the code)

| Id | Test | Checks | Limit |
| :--- | :--- | :--- | :--- |
| FP1-T-01 | `tests/test_tools/test_word_alignment_reader.py`: `test_labels_follow_words` | Labels match word times; short gaps are filled, long ones are not. |  |
| FP1-T-02 | `tests/test_tools/test_formant_scene_mixer.py`: `test_scenes_reproduce_and_hit_snr` | Same index, same scene; the measured noise ratio matches the request. | 0.5 dB |
| FP1-T-03 | `tests/test_tools/test_formant_feature_store.py`: `test_features_equal_runtime_analyzer` | Cached features equal the app's analyzer run hop by hop. | 1e-6 |
| FP1-T-04 | `tests/test_tools/test_formant_scene_mixer.py`: `test_splits_do_not_overlap` | No speaker, noise file or Freesound id is in two splits; non-commercial clips never train a released model. |  |
| FP1-T-05 | `tests/test_tools/test_population_evaluator.py`: `test_batch_equals_single_network` | Batched scoring equals EvolvedSpeechNetwork run one network at a time. | 1e-5 |
| FP1-T-06 | `tests/test_tools/test_formant_neat_trainer.py`: `test_smoke_evolution_improves` | A few generations on synthetic data lower the loss; a run resumes from its checkpoint. |  |
| FP1-T-07 | `tests/test_tools/test_formant_benchmark.py`: `test_metrics_on_known_scores` | Perfect, random and always-open detectors get the expected numbers. |  |
| FP1-T-08 | `tests/test_tools/test_formant_benchmark.py`: `test_gate_reports_each_failed_limit` | A report just outside one limit fails and names that limit. |  |
| FP1-T-09 | `tests/test_tools/test_formant_network_exporter.py`: `test_export_parity_and_calibration` | The exported model matches the training output; 0.5 is the working point. | 1e-5 |
| FP1-T-10 | `tests/test_tools/test_lpc_formant_tracker.py`: `test_finds_known_formants` | On synthetic vowels with five known formants at several pitches, the tracker finds each and never takes the fourth for the third. | 10 % |
| FP1-T-11 | `tests/test_tools/test_speaker_band_labeler.py`: `test_bands_cover_the_speaker` | Bands cover most of that speaker's formants, and a higher voice gives higher bands. |  |
| FP1-T-17 | `tests/test_tools/test_population_evaluator.py`: `test_unlabelled_formant_is_left_out` | A scene without a label for one formant still trains the other four and the activation. |  |
| FP1-T-18 | `tests/test_tools/test_formant_genome.py`: `test_high_formants_start_off_and_switch_on` | A new genome has no link to formants 4 and 5 or from the high bands; over many mutations about one child in ten switches one on; ordinary mutation never does. |  |
| FP1-T-14 | `tests/test_tools/test_guided_reproduction.py`: `test_manual_child_rules` | One request gives exactly one child, in place of a child of the lowest-scoring parents; copies are slightly mutated; kept networks survive the set number of generations; the population size stays the same; no request means exactly normal NEAT. |  |
| FP1-T-15 | `tests/test_tools/test_genome_editor.py`: `test_edits_undo_and_checks` | Every edit gives a network the trainer can score and cross with others; undo restores it exactly; edits beyond the limits are refused with a reason. |  |
| FP1-T-16 | `tests/test_tools/test_formant_neat_trainer.py`: `test_pause_child_and_stop_commands` | Pause takes effect between generations and resume continues identically; closing or crashing the window never disturbs training. |  |
| FP1-T-12 | `tests/test_tools/test_vocal_event_clip_selector.py`: `test_selection_and_marks` | Only releasable clips, no uploader dominates, no clip is in two splits, and silence around a sound is not marked. |  |

## Sources

- [Feasibility study (issue #1)](../../docs/dsp_research/formant_voice_detection.md)
- Stanley & Miikkulainen 2002 (NEAT): <https://doi.org/10.1162/106365602320169811>
- Kroos & Plumbley 2017 (NEAT for sound events): <https://dcase.community/documents/workshop2017/proceedings/DCASE2017Workshop_Kroos_191.pdf>
- TensorNEAT 2024 (NEAT on the GPU; search summary only): <https://arxiv.org/abs/2404.01817>
- Cohen et al. 2026 (recurrent, transformer and state-space detectors): <https://arxiv.org/abs/2609.11110>
- kiloVAD 2026 (ultra-tiny detectors): <https://arxiv.org/abs/2607.25870>
- Dai et al. 2020 (formant tracking error of common tools): <https://www.isca-archive.org/interspeech_2020/dai20_interspeech.pdf>
- Deng et al. 2006 (hand-corrected formant database): <https://www.microsoft.com/en-us/research/wp-content/uploads/2006/05/2006-deng-icassp.pdf>
- Schiel & Zitzelsberger 2018 (formant trackers compared): <https://aclanthology.org/L18-1449.pdf>
- Gillick et al. 2021 (laughter detection): <https://people.ischool.berkeley.edu/~kimiko/papers/Gillick.2021.Interspeech.pdf>
- Nonverbal vocalization categories (NonverbalTTS 2025): <https://arxiv.org/abs/2507.13155>
