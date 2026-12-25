# FP-1: round designer for the specialist networks

Status: **ordered by the user and built** (2026-12-25). What differs from the first plan is under [As built](#as-built). **Repeats and the tab were replaced the same day** by stages with goals and an application of its own: [`fp1_specialist_studio_plan.md`](fp1_specialist_studio_plan.md). Builds on [`fp1_specialist_networks_plan.md`](fp1_specialist_networks_plan.md).

## Goal (user, 2026-12-25)

Set the number of rounds, the order, how long each network trains and with which method. See progress and generations. Set how
far each network looks back, because a held note is what tells singing from speaking.

![Drawing of the designer; its numbers are made up](assets/fp1_round_designer.png)

## The program

A **program** is a table that is saved under a name. A row is a round, a column is Speech, Whisper, Singing, Noise, Joined or
Smaller. A filled cell is a **step**; an empty one is skipped.

| Per step | Meaning |
|---|---|
| Method | NEAT, HYBRID or GRU. "Joined" is joined only, or gets a GRU copy too. "Smaller" is always the shrinking step of HYBRID |
| Minutes | Training time |
| Ends early at ... % right | Optional, for the four sounds |
| Starts from | The best network of this sound so far (standard), or new random networks (NEAT and HYBRID) |
| Order | Place in the round. With several runners the next ones start side by side |

| Per sound, for the whole program | Standard: speech, whisper, singing, noise |
|---|---|
| Looks back | 400, 1200, 800, 200 ms (0 = off, at most 2000) |
| Tells voices apart after | 200 ms |

- A round starts when the one before is complete. A row can repeat up to 50 times.
- A step that ends worse than it began does not replace the best network of its sound.
- "Joined" always takes the best four. It needs a network for every sound; Start says so otherwise.
- While it trains, steps that have not started can still be changed. The lookback cannot: it changes what the networks hear.
- Nothing starts without the Start button. Runners stay a hard limit, and the 80 % card limit stays.

**Programs that come with it:** "NEAT, then HYBRID, then GRU" (standard: 1 round NEAT, 2 HYBRID, 1 GRU, 20 minutes each;
then Joined with GRU and Smaller, 30 minutes each), "HYBRID only", and "Short test" (1 minute per step).

## How a network changes its method

| From, to | How | Loss |
|---|---|---|
| NEAT, HYBRID | the same network | none |
| NEAT or HYBRID to GRU | `GruConverter.s_FromEvolved`, then grown to the step's size | nearly none |
| GRU to any method, Joined | the last quarter of the GRU step copies the GRU into a small network; HYBRID also gets the GRU as a teacher | some; a copy that is worse than the best network does not replace it |

The copy obeys the size limits of the specialists, so four of them always fit into the app's 416 neurons, and the GRU itself may have any size.

**The joined network and GRU.** A GRU has no place for the fixed wiring that lets a detected voice override noise. So the GRU step
trains a GRU copy of the joined network, and that copy becomes the **teacher** of the shrinking step. The final small network keeps
the wiring, and noise still cannot close the gate against a voice.

## Looking back

Each sound with a lookback of `W` ms hears 48 values instead of 16: every band now, its running average and its running movement.

    k = 20 / W
    average  += k * (band - average)
    movement += k * (|band - band_before| - movement)

This needs two stored numbers per band and no buffer. The joined network hears the 16 bands once, plus 32 values for each different
lookback.

**Tells voices apart after:** for that long after a voice begins, taking one voice for another costs nothing in training and exam.
Noise counts from the first moment, and so does opening for a voice, so the gate does not open later.

Measured on 2026-12-25 with a linear test on 1500 training and 400 dev scenes, asked from 200 ms on, share right (guessing is 50 %):

| Lookback | Speech | Whisper | Singing | Noise |
|---|---|---|---|---|
| none | 68.9 % | 63.0 % | 62.3 % | 70.6 % |
| 200 ms | 76.1 % | 67.7 % | 71.8 % | 73.1 % |
| 400 ms | 76.8 % | 68.2 % | 72.2 % | 73.0 % |
| 800 ms | 76.5 % | 69.4 % | 72.2 % | 72.7 % |
| 1200 ms | 75.8 % | 70.0 % | 71.9 % | 72.5 % |

It shows what the inputs hold, not what trained networks will reach; those have some memory of their own already.

**Limit of 200 ms.** Listeners told singing from speaking in 70.0 % of 200 ms signals and 99.7 % of one-second signals
([Ohishi et al. 2006](https://staff.aist.go.jp/m.goto/PAPER/ICMPC2006ohishi.pdf), summary read). So 95 % right 200 ms after the start is not
realistic for singing. Its card also shows the share right after one second.

## What counts for a voice specialist

User, 2026-12-25: letting noise through should count little, because the noise network handles it. Today recognising the own sound
counted 50 % and refusing everything else 50 %. Now, adjustable per sound in the designer:

| Own sound | Refusing other voices | Refusing noise |
|---|---|---|
| 60 % | 30 % | 10 % |

Refusing may not count nothing: a network that always says "yes" would then be perfect. The noise network keeps 50 / 50.

**Noise against an unsure voice.** Before, any voice above 50 % opened, whatever noise said. Now a voice above a "sure" level
(80 %) always opens; between 50 and 80 % a sure noise network closes the gate. The level is adjustable.

Measured on test round 3 (400 dev scenes): at least one voice network says "yes" in 42 % of the noise, and the noise network objects
in 47 % of those moments, but also in 21 to 37 % of real voices. Its vote lowers the mean error from 24.6 % to 23.2 % at best. So it is
a small help until it gets much better itself.

## As built

- **GRU steps** end with a copy into a small network (a quarter of the minutes). So every method can follow, and the limit of 96 units is gone.
- **A stopped step goes on.** NEAT and HYBRID continue in their population. A GRU goes on from its best state with the minutes that are left. "From the beginning" puts a new set of rounds next to the old one; nothing is deleted.
- **A step that fails** is tried twice more. After that it is left out if its sound already has a network, otherwise the program stops and says why.
- **The joined network** is a method of its own (`JOIN`) when no GRU is wanted. Its GRU copy teaches the shrinking step only if it is better than the joined network.
- **Noise vote**: four fixed neurons instead of three. Three detect the voices and one is the shutter of the noise network. Training and shrinking leave them alone.
- **neat-python** stopped a run when many small species appeared at once: it takes only one spare network from each species and then gives up. `GuidedReproduction.s_Spread` replaces that sum.
- **Not tested yet**: a real "Short test" on the graphics card. It waits for the user's start.

## Classes

| Class | Change | What it does |
|---|---|---|
| `TrainingMethod` | new enum | `NEAT`, `HYBRID`, `GRU`, `JOIN` |
| `ProgramStep`, `SoundPlan` | new, frozen | one cell; what holds for one sound in all rounds |
| `TrainingProgram`, `ProgramLibrary` | new | the table with its checks; the programs that come with it and the saved ones |
| `StepFolder` | new | the files of one step |
| `MethodHandover` | new | the best network of a sound, and what the next step starts from |
| `SoundTrainer` | new | one step of one sound with NEAT, HYBRID or GRU |
| `NetworkAssembler` | new | joining, the GRU copy, shrinking |
| `NetworkShape` | new | how many values a network hears and answers, set once per training process |
| `LookbackInputs`, `LookbackNetwork` | new, `src/dsp_nodes/formant_vad` | the 32 values per lookback; a network that hears them |
| `ProgramTable`, `ProgramCell`, `StepEditor`, `StepProgress`, `ProgressChart` | new, window | the parts of the page |
| `SpecialistRound`, `SpecialistsTab` | rewritten | plays a program; holds the parts |
| `FormantDetector`, `SpeechNetworkWeights` | changed | model file schema 4 with the lookback times; schema 3 files still load |
| `SpecialistFeatureStore`, `SpecialistExam`, `SpecialistRule`, `TrainingRating` | changed | lookback inputs, the three weights, the time before voices are told apart |
| `SpecialistReadout`, `SpecialistJoiner`, `SpecialistSlimmer` | changed | the "sure" level, different lookbacks side by side, a GRU as teacher |

## Order of work

1. Program, methods and handover, with the designer: usable on its own.
2. Lookback in training, then in the app.
3. Test with "Short test", only when you allow it.

Tests: a program survives saving; order, repeats and runners; each handover answers like the network before it; `LookbackInputs` gives the
same values in training and in the app and allocates nothing; old model files still load; noise cannot close the gate.
