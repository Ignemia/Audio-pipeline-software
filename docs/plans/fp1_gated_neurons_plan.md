# FP1-GATE: gated neurons for NEAT and HYBRID, GRUs built from the best networks

Status: **approved and built** (2026-12-23), with the order of a round added by you: GRU, then HYBRID, then NEAT (decision D65 of the training plan). What differs from this plan is listed in section 7. Research and measurements: [`formant_voice_detection.md`, section 2.6](../dsp_research/formant_voice_detection.md). Requests: gated neurons in NEAT and HYBRID; GRUs that start from the best NEAT and HYBRID networks; at most 10 % loss when a network is converted; every stored winner rated again and the best placed into round 10; the voice type network converted and pretrained again.

## 1. The neuron

Two gates, as in a GRU. For neuron j at each 20 ms step:

- `hold   = sigmoid(-logit(1 / memory) + sum(hold weights x sources))`: how much of the old value stays
- `reset  = sigmoid(reset bias + sum(reset weights x sources))`, or 1 without reset weights: how much of the past is heard
- `new    = tanh(bias + sum(weights x present sources) + reset x sum(weights x sources from the step before))`
- `value  = hold x old value + (1 - hold) x new`

Without gate weights this is exactly today's neuron, so every stored network keeps its answers and none is thrown away. Two gates and not one, because only then a GRU can be copied without loss.

| Class | Change |
|---|---|
| `SpeechNetworkWeights` (src) | `m_hold`, `m_reset`, `m_reset_bias` (optional; JSON keys `hold_links`, `reset_links`, `reset_bias`). Files without them load as before; schema version stays 1 for them and is 2 for gated ones |
| `EvolvedSpeechNetwork.m_step_into` (src) | The four lines above, without allocation. Layers without gates use today's path |
| new `FormantConnectionGene`, `FormantNodeGene` | `hold_weight`, `reset_weight` (0 = no link to that gate); `reset_bias`. Old genes are converted when a file is read |
| `FormantGenome` | New mutation "gate link": a link gets, loses or changes a gate weight. Standard: 12 % of the children for new ones (setting "Links to the gates, %", 0 turns gates off) |
| `PopulationEvaluator`, `EvolvedTorchNetwork` | The same step on the graphics card; both must agree with `EvolvedSpeechNetwork` to 1e-4 |
| `HybridBreeder`, `NetworkPruner`, `NetworkSimplifier`, `PretrainMutation`, `ChildMutation`, `PairBreeder`, `PopulationLog` | Carry, change, remove and store gate weights |
| `Population_Size` | Every gate weight that is not 0 counts as a connection |
| `GenomeEditor`, `DesignInspector`, `NetworkCanvas` | A selected link has three strengths: value, hold, reset. Gated neurons get a ring |

## 2. GRU to HYBRID: copied, not taught

New class `GruConverter`:

- `s_ToEvolved(gru, pattern) -> genome`: copies every weight of a GRU into gated neurons. Measured loss: at most 0.1 %.
- `m_shrink(genome, gru, limit=0.10) -> genome`: HYBRID needs a smaller base than 139 neurons and 14,000 links. The weakest links go in steps, with a short training on the GRU's answers in between. The last version that is at most 10 % worse than the GRU by its own rule is handed on.

This replaces the 8 minutes of teaching (`ChampionTranslator`). If nothing smaller passes, the full copy is handed on, so the limit always holds.

**The translation in use now breaks your limit**: it lets 56 % of the noise through, the original 27 %; that is 99 % worse by the GRU rule. You asked not to translate again; copying makes a new one without that work.

## 3. NEAT and HYBRID to GRU

`GruConverter.s_FromEvolved(networks, units, base) -> gru`: each GRU run 1 to 4 starts from

1. the best GRU, in its own units, unchanged;
2. one of the best NEAT and one of the best HYBRID networks beside it, fitted onto the remaining units (another pair for each run);
3. random values in every unit that is left, as now.

The size grows to 128 units per layer. Run 5 is the control and starts as today. A converted network that is more than 10 % worse than its original gets a short training on the answers of the original; if that does not help, the next best one takes its place.

| Start (128 units, 1,200 steps, one run each) | Error at the start | Error after |
|---|--:|--:|
| Best GRU and a converted HYBRID | 0.336 | **0.323** |
| Best GRU alone (now) | 0.408 | 0.329 |
| Random | 1.166 | 0.440 |

Converted networks without the best GRU started at a rating of 0.53 to 0.61 against 0.79 for the GRU and reached 0.69 to 0.73 after 480 steps. That is why the best GRU stays in.

## 4. Round 10

**Winners.** All 3,556 different winners of all rounds were rated with the present rule on 300 development and 384 training scenes. Chosen by rating and error together, at most two per run, clearly different from each other:

| NEAT | Error | HYBRID | Error |
|---|--:|---|--:|
| Round 1, NEAT 3, generation 534 | 2.43 | Round 7, HYBRID 5, generation 8 | 2.94 |
| Round 9, NEAT 4, generation 18 | 3.11 | Round 7, HYBRID 5, generation 32 | 3.01 |
| Round 9, NEAT 5, generation 203 | 3.17 | Round 10 (stopped), HYBRID 1, generation 3 | 3.03 |
| Round 9, NEAT 4, generation 16 | 3.20 | Round 9, HYBRID 3, generation 16 | 3.04 |
| Round 9, NEAT 1, generation 83 | 3.00 | Round 9, HYBRID 5, generation 5 | 3.07 |
| Round 8, NEAT 5, generation 1 | 2.91 | Round 9, HYBRID 4, generation 48 | 3.06 |
| Round 9, NEAT 3, generation 18 | 3.25 | Round 9, HYBRID 5, generation 28 | 3.07 |
| Round 8, NEAT 5, generation 18 | 3.09 | Round 10 (stopped), HYBRID 1, generation 9 | 2.93 |

**Refit.** They were trained under older rules and let 48 to 64 % of the noise through (the first one 24 %). A training of 36 seconds on the present rule, links unchanged, lowered that to 24 to 40 % and the error to 2.34 to 2.63; the rating moved by -0.06 to +0.02. The refitted versions are placed, the originals stay in the files.

**Placement.** They enter like liked networks: unchanged, with children and changed copies, the NEAT ones in NEAT, the HYBRID ones in HYBRID. Your two liked networks of round 9 stay in.

**Voice type network.** It is converted, fitted with its gates, pretrained for 150 generations and sent to NEAT 1 to 5 (5 best, 5 copies each). The versions still waiting for NEAT 3 to 5 are withdrawn.

**GRU settings.** Runs 1 to 4 train with a stronger random sound level (0.375, 0.375 with 48 % dropout, 0.75, 0.1875).

## 5. Order and checks

1. Neuron in `src`, evaluator and trainer; test: old networks give the same answers, all three programs agree, speed below 1 ms.
2. Evolution, pruning, editor, drawing; test: gates off gives the same run as today.
3. `GruConverter` in both directions; test: the 10 % limit holds for five real GRUs and the 16 winners.
4. Full checks, documents, docs deck, separate signed commits.
5. Voice type network, winners, settings; then the window opens and round 10 starts with 2-2-2.

## 6. Risks

- The literature finds GRU cells unreliable in evolution, and small networks gained nothing from gates here. Gates are therefore an option evolution may use, not something every neuron must have. "Links to the gates" at 0 for one runner shows whether they help.
- Training steps of HYBRID take longer with gates. If the number of steps per network falls by more than half, the group size is reduced.
- The differences in section 3 come from one run each; the direction is clear only against random starts.

## 7. Built differently

- Shrinking a GRU (`ChampionTranslator`): not step by step but as seven sizes that train side by side for 2.5 minutes. Afterwards each one gets the bias of the speech output that suits its opening limit best, which wins back about 6 % of the rating. Round 7, GRU 2: 32 neurons and 1,024 connections, 9.7 % lost.
- Joining networks to a GRU has its own class, `GruFounder`. No converted network needed a repair training, so there is none; the next best network takes the place of one that loses too much.
- Runs 1 to 4 have 192 units per layer instead of 128, because the three networks together need up to 190.
- Rating, opening limit and playing a GRU have their own classes: `TeacherJudge` and `GruPlayer`. The order of a round is in `RoundPipeline`.
