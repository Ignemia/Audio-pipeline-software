# FP-1: "Voice specialists", an application of its own

Status: **ordered by the user and built** (2026-12-25). It replaces the tab "Specialists" of the training window. How a step trains and how networks change their method is described in [`fp1_round_designer_plan.md`](fp1_round_designer_plan.md).

## Goal (user, 2026-12-25)

- No fixed number of repeats. A network trains again and again until a condition is met, for example "recognises its own sound in 75 %". When every network of a stage has met its condition, the next stage begins with higher ones. Conditions are set per stage and network.
- A new application, because the networks could not be browsed. Three tabs (since 2026-12-26 the models viewer stands first): settings for rounds, stages and runners; a models viewer with progress, history, front runner and every single network; general settings with the composition of the training data.
- The training window loses its specialist page.

## Stages

A row of a program is now a **stage**. Every filled cell has goals. All goals that are not 0 must be reached.

| Goal | For | Measured on the scenes that never change |
|---|---|---|
| Right overall | the four sounds | own sound, other voices and noise by their weights |
| Recognises its own sound | the four sounds | share of the moments in which it says yes |
| Refuses other voices, refuses noise | the voices; Noise has only the first | share of the moments in which it says no |
| Rating | Joined, Smaller | the usual rating of a whole network |
| Size | Smaller | share of the joined network, at most |

1. A **round** is one training of one network. The next round starts from the best network so far.
2. The networks of a stage do not wait for each other. Whoever has had fewer rounds goes first, up to the number of runners.
3. A training ends as soon as the goals of its step are reached, not only after its minutes.
4. The stage is over when every sound has reached its goals and the whole network has been joined.
5. When "Joined" misses its goal, the sounds of its stage train one more round; then it is joined again.
6. "Gives up after rounds" ends a step that never gets there; 0 means never. Three failed rounds in a row also end it. A step without a goal trains one round.

Goals, minutes and method can be changed while it trains. Stages that are over stay as they were. A complete program goes on when stages are added.

**Standard program**: NEAT until 75 %, HYBRID until 85 %, GRU until 92.5 %, 20 minutes per round, all four sounds; joined at the end of every stage; at the end made smaller until 30 % of the size. The values are a proposal. In the round stopped on 2026-12-25 speech, whisper and singing recognised their own sound in 72 to 82 % of the moments, so a later stage may repeat for a long time.

## The three pages

All numbers in these pictures are made up.

![Settings](assets/fp1_specialist_studio_settings.png)

![Models](assets/fp1_specialist_studio_models.png)

![General and data](assets/fp1_specialist_studio_general.png)

- **Models**: a card per network shows its most points within the current program and its goal. The list holds all trainings of all programs, also those from before there were programs. "Generations" shows the winner of every generation, "Population" every single network. A click draws it. "Prioritize" on a card lets that training go first. A switch above the drawing chooses between "Best of runner" (the whole training) and "Best of generation" (the newest generation, also while it is still tested).
- **Every network is kept** (switch, on). Before, only parents and the best stayed. GRU trainings keep a drawing with the error of each candidate, not its weights.
- **Training data**: per network the shares of noise-only, speech, whisper and singing scenes, and how many scenes. They are picked from the 30,000 prepared scenes (24 % noise only, 28 % speech, 26 % whisper, 21 % singing, by the first voice of a scene). When a kind is short, its scenes are used several times. The scenes that judge a network never change. A change counts from the next round on.
- Card limit and method numbers are copied once from the training window, then they are separate.

Both applications refuse to train at the same time. Nothing starts without the button.

## Classes

| Class | Change | What it does |
|---|---|---|
| `StepGoals` | new, frozen | the goals of a step, what is missing, and in words |
| `ProgramProgress` | new | stage, rounds, what is over and why, and what trains next |
| `ProgramStep`, `TrainingProgram`, `StepFolder` | changed | goals and stages instead of repeats; folders `stage<S>-<round>` |
| `SpecialistRound` | changed | plays stages; ends a training that has reached its goals |
| `SceneMix` | new, frozen | shares and number of scenes; picks them |
| `StudioSettings` | new | what holds for every program: mixes, keeping networks |
| `CandidateLog` | new | the candidates of a GRU training |
| `PopulationLog`, `SpecialistSlimmer`, `GruGenerationTrainer` | changed | keep everything when asked to |
| `ModelHistory` | new | all trainings of a network |
| `SpecialistStudio` | new, window | header, pages, Start and Stop |
| `GoalPoints` | new | what a value is worth for a goal |
| `TrainingRating`, `SpecialistRule`, `StepGoals` | changed | goals in the rule; points as rating and fitness |
| `PopulationEvaluator`, `HybridTrainer`, `TeacherJudge`, `MethodHandover` | changed | compare networks by the points |
| `StagePause` | new | a pause that the user asks for at the end of the present stage |
| `WinnerArchive` | new | the best networks of all generations of a sound, judged again, as the start of a NEAT round |
| `RoundParents`, `RoundFounders` | changed | a start from the archive, with a share of random networks |
| `GpuPriority` | new | the network whose training goes first on the graphics card |
| `GpuGovernor` | changed | rests earlier while another training has priority |
| `GenerationLeader` | new, trainers | tells the window how many networks of a generation are tested and which one leads, after every tested part |
| `StagesPage`, `ModelsPage`, `GeneralPage` | new, window | the three tabs |
| `FieldSheet`, `MixTable`, `ModelCard`, `PickList` | new, window | their parts |
| `ProgramTable`, `ProgramCell`, `StepEditor`, `ProgressChart` | changed | stages, goals, a goal line per round |
| `SpecialistsTab`, `StepProgress` | removed | replaced by the application |

## Tests

Stages repeat and move on, giving up, sounds going back after a bad joining; shares of scenes and that judging scenes stay; every network kept for NEAT and GRU; the real window on an invisible desktop: every page, editing, refusals, browsing down to one network.

**Not tested yet**: a real program on the graphics card. "Short test" (1 minute per round, at most 2 rounds) is there for that and waits for the user's start.
