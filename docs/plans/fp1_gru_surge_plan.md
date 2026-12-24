# FP-1: GRUs are really crossed, and grow while they stand still

Status: ordered by the user on 2026-12-24.

## What was wrong

All three logs checked (rounds 7 to 10): in generation 2 every child was a copy, a change or an average of one GRU with
itself, and no two different GRUs were ever joined. Combinations were scored before training; a cross with a weaker GRU
starts worse, so the champion's descendants won every place. From generation 3 on all descended from its line. The
champion was 256 units wide, the most that joining allowed, and GRU 1 to 4 started from the same random seeds in every
round.

## Rules now

| | Rule |
|---|---|
| Unchanged | only the best GRU |
| Every other child | a cross of two different GRUs; pairs whose parents have bred least go first |
| Way of crossing | the average or side by side, whichever scores better before training |
| Different width | the child is half way between them, with units of both |
| Stall | lowest error not down by 0.5 % for 1 generation: every cross gets 32 to 64 fresh units (more per wave, 3 waves) |
| Widest | 384 units per layer; there the least important units are replaced instead |
| Next generation | the best newcomer is bred with the best GRU (which says 75 %) |
| Rounds | random GRUs start anew in every round |

## Classes

| Class | Change |
|---|---|
| `GruRecombiner` | `m_breed` gives the best one and crosses; new `m_final(pool, joins)` for after the last generation |
| new `GruSurge` | `m_note(handed)`, `m_next(pool, bred, get)` |
| `GruGenerationTrainer` | uses both; seeds by round |
| `TrainingSettings` | GRU settings `grow_after`, `grow_gain`, `grow_units`, `grow_waves`, `grow_most`, `grow_shake` |

## Open

- A cross with a weaker GRU needs training before it pays off; whether the error gets below 0.224 is not shown yet. The
  data may set that limit.
- GRU size is not rated, so a wider GRU takes over with any gain. HYBRID slims it afterwards.
