# FP-1: growth surge for runs that stand still

Status: ordered and approved by the user on 2026-12-24, with the rule for parents of different size.

## Why

Round 6 overnight: HYBRID networks had 11 to 16 neurons, NEAT 22. A child took the shape of the fitter parent, so
new neurons of a weaker network were lost in crossover; 64 % of HYBRID children got simpler; growth added 1 to 3
neurons (NEAT: 1).

## What happens

| Step | Rule |
|---|---|
| Trigger | rating of the run's best network not higher for 2 (HYBRID) or 3 (NEAT) generations |
| Wave w | 24 % of the population: the best network plus 16w to 16(w+1) neurons, each with about half of the possible links |
| Next generation | the best 4 newcomers breed with the best network (3 children each, half way in size, about half of the shared neurons from the other parent); the others are dropped |
| Escalation | the next wave is larger; after 8 waves it starts small again |
| End | a higher rating |
| Ordinary growth | 1 to 15 neurons at once, the number drawn at random |

## Parents of different size

A child has as many hidden neurons and as many links as the mean of its parents (a half is rounded at random).

1. The better parent is the frame; the values of shared neurons come from either parent.
2. Too few neurons: take some of the other parent. Each gets the wiring of the most similar neuron of the frame in the
   same layer; a link that the other parent has too keeps its strength (halved into the frame), others start weak.
3. Too many: remove those only the frame has, the least heard first. A layer keeps its last neuron.
4. Links: remove untrained, then the weakest; or add the strongest of the other parent, then new weak ones.

Exceptions: the pairs of liked networks and of a round's first population take turns in giving the frame; a random
network of the pool only adds neurons to the best one (`s_Extend`).

## Classes

| Class | Change |
|---|---|
| new `GrowthSurge` | `m_tell(rating, get) -> int`, `m_breed(ranked, size, new_key, get, prepare) -> (dropped, fresh)` |
| new `MiddleSizeBreeder` | `m_cross(first, second) -> child`, `m_goal(first, second) -> (neurons, links)`, `m_fit(child, other, goal, shared, least)`, `s_Size` |
| `PairBreeder`, `FormantGenome`, `HybridBreeder` | crossing ends with `MiddleSizeBreeder` |
| `HybridBreeder`, `HybridTrainer` | hand the rating on; surge networks join the next population |
| `GuidedReproduction`, `FormantNeatTrainer` | the same for NEAT, with neat's numbering |
| `FormantGenome` | a growth mutation adds 1 to the set number of neurons |
| `NeuronMutation` | settable strength of the new links out |
| `TrainingSettings` | settings `grow_*`, `new_at_once`, `new_links` for NEAT and HYBRID |

## Limits and open points

- At most 160 neurons (outputs included) and 6,000 trained values.
- Measured on the graphics card on 2026-12-24 with exaggerated settings (64 more neurons per wave, after 1 generation):
  HYBRID takes 2.7 GB at most and keeps its 12 s per generation, networks up to 146 neurons and 4,449 links; NEAT (768
  networks) takes 0.85 GB and 8.7 s per generation, up to 147 neurons. The memory kept for a starting HYBRID run is now
  3,000 MB (was 2,300).
- Whether the ratings rise faster is not shown yet: a few minutes of one run say nothing. The next rounds will tell.
- The history of ratings starts anew when a run is continued.
