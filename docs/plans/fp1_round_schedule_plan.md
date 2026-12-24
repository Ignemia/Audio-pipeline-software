# FP-1: 45-minute round schedule

Status: ordered by the user on 2026-12-23 (memory entries 031 to 033), built and tested on the processor.

## Timeline of a round

| Minute | What happens |
|---|---|
| 0 | GRU 1 to 5 train together (15 minutes at most). The GRU on the processor is removed |
| 9:30 | The best GRU so far goes, as it is, to HYBRID 5. It tests slimmed versions (500 at most, 5 minutes at most), keeps the best rated one and trains until the round ends |
| HYBRID 5 + 5 | NEAT 5 starts (HYBRID 5 has trained 5 minutes) |
| handover | The first of: HYBRID 5 beats the best NEAT or HYBRID network of the previous round; or the GRU time is up. GRU stops. HYBRID 1 and 2 start |
| handover + 15 | HYBRID 1 and 2 end. HYBRID 3 and 4 go on from their networks. NEAT 1 to 4 start |
| handover + 30 or later | When NEAT 1 to 4 and HYBRID 1 to 4 are over, HYBRID 5 and NEAT 5 end. They have no time limit of their own |

In round 1 there is no previous round, so the first HYBRID 5 network brings the handover.
Every new best HYBRID network goes into the next generation of every running NEAT run.

## HYBRID when stuck

After 5 generations without a lower error, every child gets a new neuron with a chance of 32 %
(5 points more with each further generation, 64 % at most) and loses one with 12 % (2 points more,
24 % at most). A new neuron gets half of the possible links, not all of them.

## Classes

| Class | Task |
|---|---|
| new `RoundSchedule` | Says which runs may start or must end; replaces the sharing of `RoundClock` |
| `ChampionTranslator` | Tries up to 500 slimmed versions of the copied GRU |
| new `NeuronMutation`, `RunWatch` | New neurons with some links; ending hung processes |
| `HybridBreeder`, `HybridTrainer` | Count generations without a new best; boost; partial links |
| `EvolutionRunStore` | Five GRUs |
| trainers | A command that ends a run as finished |

## Open

Three HYBRID and five NEAT runs together may not fit under 80 % of the graphics card (estimate 10 to
12 GB of 9.8 GB). Unused memory is given back after every generation; a run that still does not fit
waits, which makes the round longer. To be measured when nothing trains.
