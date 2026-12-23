# FP1-GEN: GRUs in generations, five at once, at most 80 % of the graphics card

Status: **built** (2026-12-23). You asked for a finished round by 16:00 while you were away, so this was built without a separate approval. Section 6 lists what I decided for you. Requests: all GRU runners train at once and go first; at most 80 % of the graphics card's time and memory; five generations of 1,000 steps, recombined after each, waiting for each other, then HYBRID; a different shape for each runner; a sixth one beside the graphics card.

## 1. Why one process

Five GRU runs as five programs need about 23 GB, because each holds its own copy of the training scenes. The card has 12 GB, and five programs had just been started when Windows crashed at 12:57 on 2026-12-23 (stop code 0xC2; the cause is not proven). One program that trains all five in turn needs 2.5 GB.

`GruGenerationTrainer` therefore gives each GRU one step in turn, always to the one that has had the least time in this generation. A GRU that is done with its 1,000 steps leaves its time to the others. The next generation starts when all are done. The number of runners says how many train at a time; the others wait for their turn.

Half precision makes a step of a large GRU 1.5 to 2.8 times faster (192 units, 256 scenes: 81 ms to 29 ms). Judging stays in full precision.

## 2. A generation

1. The learning rate falls to 1 % over the 1,000 steps.
2. From every GRU its best and its last version enter the pool.
3. `GruRecombiner` tries every combination of the six best: averages of two with the same shape (25, 50, 75 %), two or three side by side as one GRU (`GruTailor`), and three changed copies of the best one. Each is judged on the development scenes before it trains.
4. The best GRU goes on unchanged. The other places go to the best combinations, at most two from the same parents, and those made in a different way.
5. The runners change places every time, so no network keeps the same settings.
6. After the last generation there is one more combination without training. The best GRU is copied for HYBRID as before.

**Networks of different shapes side by side.** A GRU with fewer layers gets new first layers that only hand the bands on. A joined GRU has at most 256 units per layer; each part first loses its least important units. Half of a large GRU can go: 192 units cut to 128 changed the error from 0.338 to 0.339.

## 3. What was measured

Error of the GRU rule on 300 development scenes, one run each, starting from the four GRUs of the interrupted round 10 after 1,000 steps:

| | Error |
|---|--:|
| Best single GRU | 0.338 |
| The same, 1,000 more steps (six variants of learning rate and sound variation) | never below 0.338 |
| Average with a related one | **0.316** |
| Joined with a related one, 384 units / cut to 256 | 0.322 / 0.328 |
| Joined with one of another shape that trained 1,000 steps from random values | 0.333 to 0.340 |

So more training of a good GRU only makes it memorise the training scenes, while combining lowers the error at once. This agrees with work on [averaged weights](https://arxiv.org/abs/1803.05407), [model soups](https://arxiv.org/abs/2203.05482), [snapshot ensembles](https://arxiv.org/abs/1704.00109) and [population based training](https://arxiv.org/abs/1711.09846). A running average of the weights during training was tested too and brought nothing.

From random values, 1,000 steps:

| Shape | Error |
|---|--:|
| 1 layer, 192 units | 0.427 to 0.443 |
| 2 layers, 192 units | 0.413 |
| 3 layers, 192 units | 0.412 |
| 12, 8, 10 | 0.568 |
| 2 layers, 64 units | 0.444 to 0.451 |

## 4. The six runners

| Runner | First generation | Starts from |
|---|---|---|
| GRU 1 | 1 layer, 192 units | random values |
| GRU 2 | 2 layers, 192 units | the best GRU with a NEAT and a HYBRID network |
| GRU 3 | 3 layers, 192 units | the same with another pair and one layer more |
| GRU 4 | 3 layers: 12, 8, 10 | random values |
| GRU 5 | control, standard settings: 2 layers | the best GRU alone |
| GRU 6 | 2 layers: 5, 3; on the processor | random values |

GRU 6 keeps its shape and is not combined with the others. With 8 units it is as small as a NEAT network, so it is copied unit by unit and joins the first HYBRID population.

**Why not on the integrated graphics unit.** AMD's PyTorch for Windows supports [separate Radeon cards and Ryzen AI chips](https://rocm.docs.amd.com/projects/radeon-ryzen/en/latest/docs/compatibility/compatibilityrad/windows/windows_compatibility.html), and the one of this processor is not listed. Microsoft's alternative [ends at PyTorch 2.3.1](https://learn.microsoft.com/en-us/windows/ai/directml/pytorch-windows); training uses 2.16. The processor itself, with 6 of its 24 threads, trains this GRU in about 2.5 minutes per generation, less than the card needs for the other five.

## 5. The limit of 80 %

`GpuGovernor` reads load and memory of the whole card from the driver. After each piece of work a training program rests as long as needed to keep the total load just under 80 %. GRU, HYBRID, NEAT, pretraining and the copying of a GRU all do this. Three heavy programs together averaged 77 %; single moments can be higher. A new run only starts when it fits under 80 % of the memory, unless nothing else trains.

## 6. Decided without you

- GRU 4: "convolutional 12 -> 8 -> 10" is built as three memory layers of these widths, not as a convolution.
- GRU 6 runs on the processor, not on the integrated graphics unit.
- GRU 5 is recombined like the others. It stays the control only in its settings and its first generation.
- The time limit of GRU runs is off; the 5,000 steps end them.

## 7. Not built

- A GRU family that breaks off starts again from the first generation.
- Pausing one GRU pauses all of them, because they share a program.
- The messages of all five are in the log of the first run.
