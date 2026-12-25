# FP-1: one specialist network per sound, joined whole into one

Status: **approved on 2026-12-25 with one change** (D95: noise only keeps the gate closed, a detected voice overrides it) and one addition (D96: the joined network is
then evolved smaller).

## Goal

Four networks are trained separately: Speech, Whisper, Singing and Noise. Each uses today's 30,000 training scenes and 16
bands and answers one question: "is this my sound?". Then all four are put side by side, complete and unchanged, into one
network. Three new neurons and a few links lead from their answers to the output that opens the gate and to the outputs
that name the sound.

## Why it is worth trying

Best networks on the 400 dev scenes, 2026-12-25:

| | GRU | NEAT | Needed |
|---|---|---|---|
| Opening error | 5.8 % | 15.0 % | below 2.5 % |
| Right kind: speech / whisper / singing | 93 / 91 / 91 % | 68 / 74 / 66 % | 80 % each |

The GRU shows that the data holds the answer. The small evolved networks have to learn four tasks at once, and the best
NEAT rating rose by only 0.7 points in the last 17 rounds (80.0 to 80.7). Whether one task each helps is not proven; the research is in
[`formant_voice_detection.md`, 2.8](../dsp_research/formant_voice_detection.md).

**Target (user): every specialist, noise included, is right in 95 % of the moments, better 98 %.** Both sides count half:
its own sound recognised, and everything else refused. Always answering "no" therefore gives 50 %, not 85 %. For
comparison, telling voice from noise this way: best GRU 83 %, best NEAT 76 %, best HYBRID 75 %. The target is a long way
up from there. A specialist below it can still be joined, but the window says so.

## Checked beforehand (throwaway test, CPU)

Four networks of earlier rounds were joined and run by the app's own network code on three dev scenes.

| Question | Result |
|---|---|
| Does each part answer as it does alone? | yes, largest difference 7e-16 |
| Time for one 20 ms hop, 170 hidden neurons | 78 microseconds |
| Limits of the app: 416 neurons, 21 layers | 184 and 7 used |

## How it works

| Step | Rule |
|---|---|
| Labels | the specialist's own sound counts as 1; everything else, the other voices included, as 0 |
| Method | HYBRID (evolution and gradient training), because its networks run in the app without conversion |
| Start | the best NEAT or HYBRID network cut down to the one answer, changed copies of it, and random small networks. A voice starts from two of its outputs together: the gate opens and this voice is named |
| Score | 1 less the error in telling its sound from everything else, less the cut for size; no costs for level or resonances |
| Size | at most 30 hidden neurons each, so that the joined network stays within the 128 of the Rating tab |
| Time | 30 minutes each, 3 at a time by default: about an hour, plus 30 minutes for shrinking |
| Joining | every neuron, link, gate and memory is copied as it is; each specialist's answer becomes a hidden neuron |
| Gate output | opens as soon as one voice is detected; noise only decides while no voice is (next section) |
| Kind outputs | speech, whisper and singing each follow their own specialist |
| Last fitting | four numbers: how sharply each voice counts, and how much noise may hold back; the specialists stay frozen |
| Shrinking | the joined network evolves smaller for as long as each specialist trained (see below) |
| Judging | by the normal rule of the Rating tab, next to the best network so far |

The 10 resonance outputs get fixed values of an average voice: no specialist learns them. That costs nothing in the
rating, but the bonus of up to 5 % cannot be earned, and the resonance display does not move.

## Noise keeps closed, a voice overrides it

An answer lies between -1 and 1; above 0 it means "detected". Per voice there is one new neuron without memory:
`d = tanh(sharpness * answer + c)`. The gate output adds up `d(speech) + d(whisper) + d(singing) + 2 - w * noise`
and is open above 0. With `c = atanh(w)` and `w` below 1 this holds for all possible answers, not only for trained ones:

| Situation | Gate |
|---|---|
| One voice detected, noise fully sure | open |
| No voice near detection, noise says "no noise" | closed: noise can never open it |
| A voice just below detection, noise sure | closed |
| A voice just below detection, noise says "no noise" | open: here noise decides |

A plain sum of the four answers cannot do this: two voices saying "no" would outvote the third one saying "yes".
The fitting tries values for `sharpness` (3 to 8) and `w` (0.125 to 0.5) on training scenes and keeps the best rated ones.

## Shrinking the joined network

**Goal (user): 70 % smaller with at least 90 % of the quality.** Smaller means neurons and connections, each on its own.

1. The full joined network is kept as it is. It is also the teacher.
2. Each generation makes versions that lose 2 % to 50 % of their neurons, half of them also other connections. What the
   four answers miss least goes first. That is measured, not read from the weights, and whatever goes leaves its average
   behind in the bias of its listeners. (Changed after test round 2: cutting the smallest weights lost whole answers at
   80 % of the size. The new way kept all of them at 55 %, before any training.)
3. All versions train briefly side by side on the normal scenes and learn to answer like the teacher.
4. The next generation comes from the smallest versions that keep the quality. Without one, the cuts get smaller.
5. The three new neurons and the links to the gate and kind outputs are put back after every step. So the rule above
   still holds in the small network. Everything else may go, even a whole specialist's neurons.

Quality is measured from 0.5, because a network that only guesses is rated 0.5. For a joined network rated 0.87, 90 % means
0.833. Counted from 0 it would be 0.783, worse than today's best NEAT. Opening, and naming speech,
whisper and singing, must each keep 90 % in the same way: in the test rounds the total hid losses in one of them. Shown are the full and the small network with size
and rating; when the goal is missed, the smallest version that kept the quality is the result.

## In the window

A new tab **Specialists**: four cards, a fifth one for the joined network, runners, minutes, and its own Start and Stop.
Training starts only by that button. It refuses while normal rounds train, and the other way round, because of the 80 %
card limit. The runs live in `data/vad/fp1/runs/specialists`, so no normal round is changed.

## Classes

| Class | Change | Signatures |
|---|---|---|
| `SpecialistFeatureStore` | new, a `FormantFeatureStore` | `(data_dir: Path, kind: VoiceKind)`, `m_get(split: str) -> ServiceResult[tuple[ndarray, ndarray, ndarray]]` |
| `SpecialistRule` | new | `s_Make(rule: TrainingRating) -> TrainingRating` |
| `SpecialistFounder` | new | `s_Make(best: Any, kind: VoiceKind) -> Any` |
| `SpecialistExam` | new | `s_Measure(outputs: ndarray, labels: ndarray, kind: VoiceKind) -> dict[str, Any]` |
| `SpecialistReadout` | new | `s_Answers(answers: ndarray, setting: dict[str, float]) -> ndarray`, `s_Fit(answers: ndarray, labels: ndarray, targets: ndarray, rule: TrainingRating) -> dict[str, float]` |
| `SpecialistJoiner` | new | `s_Join(parts: dict[VoiceKind, Any], setting: dict[str, float], bands: ndarray) -> Any` |
| `SpecialistSlimmer` | new | `(torch: Any, data: FormantTensorData, rule: TrainingRating, folder: Path)`, `m_slim(joined: Any, minutes: float) -> Any`, `s_Smaller(effects: AnswerEffects, whole: Any, neurons: float, links: float) -> Any` |
| `AnswerEffects` | new | `(torch: Any, genome: Any, features: Any, device: Any)`, `m_smaller(neurons: float, links: float, fixed: set[int], kept: set[int]) -> Any` |
| `SpecialistRound` | new, own process | `m_plan(minutes: float) -> bool`, `m_start(runners: int, minutes: float) -> str`, `m_run(runners: int) -> int`, `m_stop() -> bool`, `m_is_active() -> bool`, `m_join() -> ServiceResult[str]` |
| `SpecialistsTab` | new | `m_refresh() -> bool`, `m_start() -> bool`, `m_stop() -> bool` |
| `MonitorPages` | new, taken out of `EvolutionMonitorApp`, which is at its 500 lines | `m_build(body: Any) -> dict[str, Any]` |
| `LayerDepthBuilder`, `Hybrid_Random_Network` | changed | a network with only the gate output in use hears all 16 bands and gets no other outputs |
| `EvolvedTorchNetwork` | changed | `m_freeze(targets: set[int]) -> bool`: these neurons and their inputs do not learn; `m_effects(features: Any, outputs: int, first: int) -> tuple[dict, dict, dict]`: averages, and how far the answers move without each link and neuron |
| `TrainingRunQueue` | changed | does not start while the specialists train |
| `FormantTrainingCli` | changed | commands `specialists` and `join`; `gradient --target speech\|whisper\|singing\|noise` |

`VoiceKind` already names the four sounds (`NONE` is noise), so there is no new enum. `HybridTrainer` and the
timetable stay as they are.

Constants: `SpecialistRound.FOLDER = "specialists"`, `MINUTES = 30`, `RUNNERS = 3`, `FIT_SCENES = 1024`;
`SpecialistExam.GOAL = 0.95`, `HOPED = 0.98`; `SpecialistReadout.SHARPNESS = (3, 4, 6, 8)`,
`KEEP_CLOSED = (0.125, 0.25, 0.5)`; `SpecialistSlimmer.SIZE_LEFT = 0.3`, `QUALITY_LEFT = 0.9`,
`VERSIONS = 16`. The size limit follows from the Rating tab, so it is no constant.

## Steps

| Step | Content | Done when |
|---|---|---|
| S1 | `SpecialistFeatureStore`, `SpecialistRule`, `SpecialistFounder`, `SpecialistExam` | tests pass |
| S2 | `SpecialistJoiner` | each part answers in the joined network as alone, below 1e-6 |
| S3 | `SpecialistReadout` | the four situations above hold for random answers; same result as the joined network |
| S4 | `SpecialistRound` and commands | a test run with tiny data trains, stops, resumes and joins |
| S4b | `SpecialistSlimmer` | gate rule still holds in every small version; size and quality are reported |
| S5 | `MonitorPages`, then `SpecialistsTab` | window test on the invisible desktop |
| S6 | first real run, started by the user | the result is compared with the best network |

## Tests

- Labels: exactly the own sound is 1, on scenes with all four.
- Founder: answers like the output it was made from; for noise like the reversed gate output.
- Joining: networks with gates, self links, different depths, and links read from an output.
- Gate: for many random answers, any detected voice opens it, and noise alone never does.
- Limits: a joined network over 416 neurons or 21 layers is refused with a clear message.
- Round: never more runs than set, card memory asked before every start, a missing specialist stops the joining.
- Start is refused while the other kind of training is active, in both directions.

## Risks

- 30 neurons may be too few for one sound. The limit is a setting; more costs points in the Rating tab.
- Noise makes up most of "everything else", so whisper against speech could be learned poorly. Every card shows how well
  the sound is told from each other one. If that is low, the parts of the error get equal weight as a next step.
- Good specialists need not give a good whole. The joined network is therefore judged as a whole and accepted by the same
  two tests as every other.

## Not included

Sending the joined network into NEAT or HYBRID rounds. That is possible later.
