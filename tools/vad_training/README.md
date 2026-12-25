# tools/vad_training - ResonantVAD-CNN training toolchain (Task 13-002)

Status: **toolchain implemented** (2026-12-17, plan [`m13_002_causal_cnn_plan.md`](../../docs/plans/m13_002_causal_cnn_plan.md) v2.0 as-built). The pipeline is verified end to end on a synthetic corpus (`smoke`); the real training run waits for the compute and data decision (plan O2).
Research: [`docs/dsp_research/neural_vad_gate.md`](../../docs/dsp_research/neural_vad_gate.md).
Environment: separate venv from `requirements-training.txt` (D7). Runtime never imports `torch`.

## Dataset register (licence-aware; `shippable=False` entries are excluded from release builds, D4)

| Dataset | Role | Licence | Shippable | Source | Verified |
| :--- | :--- | :--- | :-: | :--- | :-: |
| LibriSpeech | speech | CC BY 4.0 | yes | https://www.openslr.org/12 | OpenSLR 12 fetched |
| MUSAN | noise/music/speech (~109 h: 60 s / 42.5 m / ~6 n) | CC BY 4.0 | yes | https://www.openslr.org/17 | OpenSLR 17 & arXiv:1510.08484 |
| FSD50K | hard negatives (51,197 clips / 108.3 h) | CC BY 4.0 dataset; per clip CC0/CC-BY/CC-BY-NC/Sampling+ (keep CC0 + CC-BY) | per clip | https://huggingface.co/datasets/Fhrozen/FSD50k | arXiv:2010.00475 & HF tag |
| BERSt | shouted speech (48 kHz) | CC BY 4.0 | yes | https://huggingface.co/datasets/Rosie-Lab/BERSt | HF README fetched |
| Common Voice | multilingual speech | CC0 1.0 (confirm terms on download) | yes | https://commonvoice.mozilla.org/datasets | search verified |
| EARS | whisper..yell, 7 styles (100 h / 107 spk) | CC BY-NC 4.0 | **no** (D4) | https://github.com/facebookresearch/ears_dataset | GitHub LICENSE & README fetched |
| LibriVAD | benchmark (has Forced_alignments) | CC BY-NC-SA 4.0 | **no** | https://huggingface.co/datasets/LibriVAD/LibriVAD | GitHub README & HF tag |
| DNS Challenge subsets | noise/RIR | MIT code / CC BY 4.0 repo; mixed subsets (skip DEMAND CC BY-SA 3.0) | per subset | https://github.com/microsoft/DNS-Challenge | GitHub LICENSE fetched |

Datasets are downloaded to `data/vad/` (git-ignored; never committed).

## Usage (training venv only; the app never imports torch)

```powershell
py -m venv .venv-train
.\.venv-train\Scripts\pip install -r requirements-training.txt
.\.venv-train\Scripts\python tools\vad_training\__init__.py smoke                         # synthetic end-to-end check (CPU, ~10 s)
.\.venv-train\Scripts\python tools\vad_training\__init__.py attribution --manifest data\vad\manifest.json
.\.venv-train\Scripts\python tools\vad_training\__init__.py train --manifest data\vad\manifest.json --epochs 30 --device cuda
.\.venv-train\Scripts\python tools\vad_training\__init__.py export --ckpt data\vad\checkpoints\ckpt_best.pt
.\.venv-train\Scripts\python tools\vad_training\__init__.py benchmark --model assets\models\resonant_vad_cnn.onnx --manifest data\vad\manifest.json
```

`train` and `benchmark` use Silero as the teacher (needs `onnxruntime` and the downloaded model). The manifest JSON lists clips with `path, source, licence, role, speaker_id`; only CC0 / CC-BY clips are used for release weights (`DatasetManifest`). The exported ONNX is picked up by backend `resonant_cnn` (Advanced mode of the speech gate) and cannot be selected while the file is missing. `benchmark` exits 0 when the acceptance gate is met, 3 when it is not, 1 on errors. Optional manifest field `style` (`normal`, `whisper`, `yell`) groups the scores; the gate needs whisper and yell clips.

## Formant network training (issue [#1](https://github.com/Ignemia/Audio-pipeline-software/issues/1), plan [`FP1-TRAIN`](../../docs/plans/fp1_formant_vad_training_plan.md))

### Data register additions (`data/vad/fp1/`, git-ignored)

"Shipped weights" says whether the data may influence released weights. Licences marked *unverified* were not confirmed from the downloaded files or the register above.

| Data (folder) | Role | Licence | Shipped weights | Source |
| :--- | :--- | :--- | :-: | :--- |
| LibriSpeech parts of train-clean-100 (`librispeech/train`) | training speech, formant labels | CC BY 4.0 | yes | https://huggingface.co/datasets/openslr/librispeech_asr |
| LibriSpeech dev-clean, test-clean (`librispeech/dev`, `test`) | dev split | CC BY 4.0 | dev only | same mirror |
| LibriSpeech word alignments (`dl/librispeech_alignments.zip`) | speech/silence labels | unverified | unverified | unverified (not recorded in the fetch scripts) |
| Further archives in `dl/` (`dev-clean`, `dev-other`, `test-clean`, `train-clean-5` `.tar.gz`, `musan.tar.gz`) | not read by the CLI | unverified | unverified | unverified |
| MUSAN noise (`musan/noise`) | steady noise | per file: Public Domain (free-sound), CC BY 3.0 (sound-bible); corpus CC BY 4.0 | yes | https://huggingface.co/datasets/FluidInference/musan |
| FSD50K picks (`fsd50k/dev`, `eval`) | whisper, singing, object sounds, ambient noise, music; dev clips train, eval clips are dev split | per clip | CC0 / CC BY clips only | https://huggingface.co/datasets/Fhrozen/FSD50k |
| Whispered English Dictation (`whisper/dictation`) | whisper, 334 clips, 32 min, one speaker | CC BY 4.0 | yes | https://www.kaggle.com/datasets/danielrosehill/whispered-english-dictation-speech |
| Claris Whispered Hindi (`whisper/claris_hindi`) | whisper, 2,681 clips, 9.1 h, nine speakers; `sp7` and `sp9` are dev split, `sp6` is left out (hiss) | MIT | yes | https://huggingface.co/datasets/neilshahnms/Claris-Whispered-Hindi |
| Parallel whisper dataset, whispered half (`whisper/isiplab`) | whisper, 969 clips, 1 h, one speaker | CC BY 4.0 | yes | https://zenodo.org/records/17084973 |
| VocalSet, songs and exercises (`singing/vocalset-songs`, `singing/vocalset-exercises`) | singing, 0.65 h and 6.0 h, 16 singers; 4 more are dev split | CC BY 4.0 | yes | https://zenodo.org/records/10200775 |
| vocadito (`singing/vocadito`) | singing, amateurs at home, 0.14 h, 21 singers; 8 more are dev split | CC BY 4.0 | yes | https://zenodo.org/records/5578807 |
| EMVD, clear vocals and growls or screams (`singing/emvd-clear`, `singing/emvd-harsh`) | metal singing, 0.53 h and 1.3 h, 20 and 22 singers; 5 more are dev split | CC BY 4.0 | yes | https://zenodo.org/records/17813678 |
| Simulated room responses (`rirs/RIRS_NOISES/simulated_rirs`) | reverberation | Apache 2.0 per the OpenSLR 28 page; unverified, the archive READMEs state no licence for them | yes per plan | https://openslr.trmal.net/resources/28/rirs_noises.zip |
| ESC-50 (`esc50/`) | study test set; the CLI only reads its CSV to exclude the source clips from FSD50K | CC BY-NC 3.0 (ESC-10 subset CC BY 3.0) | **no** | https://github.com/karoldvl/ESC-50 |
| EARS, 16 speakers (`ears/`) | dev/study only; not collected by the CLI | CC BY-NC 4.0 | **no** | https://github.com/facebookresearch/ears_dataset |
| Sealed: 16 other EARS speakers (`sealed/ears`) | final test | CC BY-NC 4.0 | **no** | same EARS releases |
| Sealed: LibriSpeech test-other (`sealed/librispeech`) | final test | CC BY 4.0 | **no** (test only) | LibriSpeech mirror above |
| Sealed: 600 unused FSD50K eval clips (`sealed/fsd50k`) | final test | per clip (picked CC0 / CC BY) | **no** (test only) | FSD50K mirror above |

Whisper recordings are read from `whisper/<source>/<train or dev>/<speaker>/*.flac` (16 kHz, one channel) and singing in the same way from `singing/<source>/...`, so a speaker or singer is never in both parts. `source.json` in the folder of a source holds `name`, `licence` and `author`.

**Scenes.** Speech 28 %, whispers 26 %, singing 21 %, other sounds only 18 %, steady noise only 7 %. In 40 % of the scenes with a voice another kind of voice takes over after 3 to 7 seconds: without that a network sticks to its first guess (48 % right after a change, with it 79 %). Every moment of 20 ms is labelled as speech, whisper, singing or no voice.

Nothing under `sealed/` is read by `prepare` or `evolve`. The fetch scripts are kept in the uncommitted research dossier (`agent_memory/artifacts/dossiers/formant_voice_detection/tools/`).

### Usage (run from the repository root)

```powershell
.\.venv-train\Scripts\python tools\vad_training\formant_training_cli\__init__.py seal      # SHA-256 of sealed/ into sealed_manifest.json
.\.venv-train\Scripts\python tools\vad_training\formant_training_cli\__init__.py prepare   # mix train/dev scenes, cache into <data>\features
.\.venv-train\Scripts\python tools\vad_training\formant_training_cli\__init__.py evolve --seed 0
.\.venv-train\Scripts\python tools\vad_training\formant_training_cli\__init__.py monitor   # training window: start, watch, pause, edit; --run <folder>
.\.venv-train\Scripts\python tools\vad_training\formant_training_cli\__init__.py studio    # "Voice specialists": one network per sound
.\.venv-train\Scripts\python tools\vad_training\formant_training_cli\__init__.py gradient --kind gru --seed 0
.\.venv-train\Scripts\python tools\vad_training\formant_training_cli\__init__.py gradient --kind hybrid --seed 0 --genome data\vad\fp1\runs\neat_seed0\front_runner.pkl
```

Run `seal` only after the sealed downloads have finished; it hashes whatever is there.

| Option (default) | Used by | Meaning |
| :--- | :--- | :--- |
| `--data` (`data/vad/fp1`) | all | data folder |
| `--train-scenes` (30000), `--dev-scenes` (400), `--workers` (8) | `prepare` | scene counts and worker processes |
| `--seed` (0), `--population` (1024) | `evolve` | NEAT seed and population |
| `--minutes`, `--generations` (0 = time cap only) | `evolve` | stop limits |
| `--run` (`data/vad/fp1/runs/neat_seed<seed>`) | `evolve` | output folder |
| `--checkpoint` (empty) | `evolve` | neat-python checkpoint file to resume from |

`evolve` uses CUDA when available, otherwise the CPU, and writes `best_model.json`, `history.jsonl`, `front_runner.pkl` and a checkpoint every ten generations and at the end into the run folder. The model and front runner are rewritten at every improvement, so an interrupted run keeps its best network; a folder that already holds a run is refused unless `--checkpoint` resumes it (a resumed run gets a new time budget). Only releasable clips (CC0, CC BY) enter the train split; the dev split is not licence-filtered.

### Training window

`monitor` opens it. Without a `phases.json` in the runs folder it offers the standard plan (five runs each of NEAT and HYBRID, six of GRU).

- **What a network decides**: fourteen values every 20 ms. "Open" opens the gate, for any kind of voice. "Speech", "Whisper" and "Singing" say what kind it is and only count while a voice is there; the largest one wins. The other ten are the start and width of five resonances. Networks from before 2026-12-23 had eleven outputs and cannot be mixed with new ones; they are kept in `runs_eleven_outputs`.
- **Overview**: progress of every phase, time left, best network so far, methods compared. A GRU is never the best network; its score is shown as "helper".
- **One tab per method**: runs, front runner, error curve, every generation and its winner; start, pause, continue, stop. A GRU keeps only its best version: a click on any of its steps shows that step's error and draws the best version.
- **Automatic view** (button next to the tabs): the window goes by itself to the best network of this round and shows that run's front runner. While a NEAT or HYBRID run is running or paused, that is the best rated NEAT or HYBRID network, also one from a run that has ended; it changes only for a better one. Otherwise, and until one of them has a rating, it is the best GRU. GRUs are rated by their own rule and are only compared with each other. Clicking a tab, a run, a generation, a view or "Training settings", or opening a network in Design, switches it off. Whether it is on is remembered.
- **Population** (third view of a NEAT or HYBRID run, next to "Front runner" and "Generation winner", also for earlier rounds): one dot for every network of every generation, by its error. Yours are yellow, liked ones and their descendants green. Click a dot to see the network, its place, its parents and children; blue lines lead to its ancestors, orange ones to its descendants. "Only mine" hides all others. A picked network can be liked or modified like any other. All results are kept, but only networks that bred, are yours or liked, or were among the best 24 of their generation can still be drawn. Runs from before 2026-12-23 kept less: the winners, and for NEAT the networks that lived on in every tenth generation, without parents.
- **Length of a round**: about 45 minutes. The Rounds tab holds its minutes, changeable between rounds: the GRUs (15), the minute at which the best GRU is copied (9.5), the search over smaller versions of that copy (5), a HYBRID or NEAT run (15) and the most for HYBRID 5 and NEAT 1 (35). "Longest training per run" in the settings of a runner can only shorten a run. Runs that do not fit into the memory of the graphics card, or have no runner, wait, and the round then takes longer. A run that is started by hand, or continued, is not limited by the round.
- **Round settings** (Rounds tab, changeable between rounds): the minutes above and after how long a silent run is ended; for the copy of the best GRU its minute, the search time, the share used for screening, the number of versions, their sizes, the batch and the finalists; how many networks a HYBRID best becomes in a NEAT run, for how long they are protected and up to which size it enters unchanged; the limit for the graphics card and the memory reserved for each new run. How fast the chances of a stuck HYBRID run rise is in its runner settings. The order of the round is fixed.
- **Rounds**: pick any round, current or earlier, and see its runs and networks. "New round" files the current one away and plans fresh runs. After "Start training" this happens by itself: when every run of a round has ended, the next round starts, until a network of the round meets all acceptance limits, the finish time is reached or you stop. Without a finish time only an accepted network or you end it. If no run of a round finished, no new one starts.
- **Design**: "New design" starts with only the inputs and outputs; or edit a copy of any NEAT network. The switch "Connect / Move" says what dragging does: connect two neurons, or move any neuron, input or output. Moved neurons stay where they are, also in saved designs; "Tidy up" arranges everything again. You can change neurons, layers, links, strength, bias and memory (undo and redo), score the network (a new design against the best NEAT network), and send it into the next generation of one NEAT runner or of every NEAT runner. Runners that are not training get it when they start next, also in a new round; waiting designs can be taken back. Every edit is kept as a draft, and saved designs can be reopened. With more than one copy the first stays exact and the others are mutated as you choose: change weights, flip weights, links on, links off, add neuron, remove neuron, each with its own switch, plus how far weights move and what share of weights and links is hit. A neuron that no input reaches and that reaches no output, also not over other neurons, is removed when the design is inserted; links that are switched off do not count. A run with a hand-made network is marked as edited and does not count when methods are compared. With "Pretrain first" switched on, Send does not insert the design itself. In the background 100 to 200 short generations (150 as standard) first look for good weights and links; closing the window does not stop that, "Cancel pretraining" does. Then the 5 best networks are saved in "Your designs" and sent as if you had pressed Send for each of them with the same settings: six copies per batch become 30 networks, 5 originals and 25 mutations. A pretrained design may always have up to 6 copies per batch. "Show the 5 networks" then shows each of them with its error, its size and the runners it was sent to; "Edit this one" puts a copy on the drawing board.

- **Run cards** show the training time a run has left ("12 min left"; only with a set training time, pauses do not count), the hidden neurons and connections of the best network, and why a run ended before its generations or steps: time limit, no improvement, stopped by you or at the finish time, closed or crashed.
- **Rating**: what counts as a good network. The rating is a weighted geometric mean, 100 being perfect. Importance is adjustable (standard in brackets): opening for voices only (4), telling whispers from noise (4), telling singing from noise (2), and the right kind of voice (4, a third each for speech, whispers and singing).
  - **Opening error**: how often a moment of noise scores above a moment of voice; speech, whispers and singing count a third each, and 50 % is guessing. The parts for whispers and singing are measured the same way.
  - **Right kind**: how often the kind is named correctly, measured for each kind. The first second after a change does not count.
  - **Accepted** is a network with an opening error below 2.5 % that names each of the three kinds correctly at least 80 % of the time. Nothing else can block it.
  - **Dropped whispers and singing** cut the whole rating along a cubic curve between two settings: nothing up to the free share (standard 2 % of the whispers, 10 % of the singing), all of it at the most a network survives (50 % and 40 %). With way = (dropped - free) / (survivable - free) the cut is 0.589 way + 0.411 way^3. A free share of 100 % turns it off. A voice is dropped when less than half of it is heard at the setting that finds 90 % of all speech.
  - **Noise** costs in training only: a scene without a voice that opens at all (standard 0.1), and the share of all noise time that is let through at the fixed limit of the app, also between words (standard 6).
  - **Resonances** are measured and shown, but not trained for. Bands better than those of an average voice add up to 5 % to the rating; worse ones never take anything away.
  - **Size** of NEAT and HYBRID networks is judged by zones, once for hidden neurons and once for active connections; the two costs add up. Goldilocks zone, no cost: 12 to 32 neurons, 32 to 256 connections. Acceptable zone: 8 to 64 neurons, 24 to 768 connections; the cost rises evenly from 0 to 5 % of the rating at its edge. Outside it is very steep: 5 % plus 2 x (distance past the edge / edge). The cost has no cap in training, so a smaller excess is always better there; in the shown rating at least 1 % is left. GRU sizes are a training setting and are not rated.
  - Every method trains on the logarithm of this rule. Changes apply to new runs. A `rating.json` from before keeps the values that still exist.
- **Training settings** (in every method tab): each run has its own. What is saved for NEAT 1 is used by NEAT 1 in every later round and by no other run. Number 5 of each method is the control: always the standard settings, not changeable. Standard values that are not times are powers of two or three times one (1024, 96, 24, 0.0029296875); times stay round numbers, and you can type any value within the limits. They cover generations, time, candidates, batches, generations per batch and the mutation rates. A batch is a group of candidates tested on its own sound scenes. NEAT runs also accept changes while they run.
- **I like this one** (for the front runner, any generation's winner or any network of the population, of NEAT and HYBRID runs): one click makes that network a parent of the next round. Every NEAT and HYBRID run of the next round contains it unchanged, with children and changed copies (see the recipe below). A like counts for that one round only; a second click in the same round takes it back. If its runner is training, the network also breeds there at once. A liked network stays unchanged for 48 generations and breeds whatever its score: 12 % of the children come from liked (in NEAT also inserted) networks. Half of these have two parents, the network and the winner of the generation; the others grow from the network or its best descendants (weights change, links or a neuron are added). An inserted network breeds in the same way for 10 generations, or for as long as it is protected. Nothing gets a better score for being liked. Both numbers are training settings of NEAT and HYBRID. A liked HYBRID network of 400 connections or more enters NEAT only through children. A run with a like counts as edited. A **GRU** can be liked too: HYBRID runs that start from then on learn from it, and new GRU runs start from it, even when another GRU scores higher. With several liked GRUs the last one teaches HYBRID and the GRU runs share them. This lasts until you take the like back.
- **Finish by**: `10:45` stops at that time. `-8:00` trains for 8 hours: the time only runs while every runner that has something to do is training, so starting runs, planning a round and copying a GRU for waiting HYBRID runs do not count. A method that waits for its turn does not count as standing still. The end has some leeway. In the last 10 minutes (2 minutes before a time of day) nothing new starts, and if everything is done by then, training ends. Runs that would be done within 30 minutes after the limit may finish; longer ones save and stop at the limit and can be continued. For short times the leeway is a tenth before and a quarter after. **Runners** sets how many runs of each method train at once.

**Size and training material.** Networks may be as large as they need to be while one pass (20 ms of sound) stays under 10 ms on the processor. A GRU with two layers of 1,024 units measured 1.5 ms (99th percentile, one thread), so size is limited by the material instead: with 4,000 scenes larger networks memorised the 77 training voices. The standard is now 30,000 scenes, a quarter of the speech scenes with a voice shifted to a smaller or larger virtual speaker, plus random sound colour and unit gaps during training. GRU and HYBRID train for their whole time.

**Long runners and card memory.** HYBRID 5 starts from the best GRU at about minute 10 and NEAT 5 once HYBRID 5 has trained 5 minutes. Neither has a time limit: both end when all other HYBRID and NEAT runs are over. Each keeps one runner place of its method all that time, so with three runners HYBRID 5 and NEAT 5 train beside two of runs 1 to 4, which take the places in order of their number. So that all set HYBRID runners fit on the card, a training step that would take more than 1 GB ("Card memory for one training step") keeps only the values between segments of the hops and calculates each segment again on the way back: the same result, but such a step takes about twice as long. The GRU process may take 40 % of the card; a large GRU goes through it a few scenes at a time in the same way, so that GRUs and the GRU copy for HYBRID fit together.

**Runners.** The set number holds also during a round: with fewer, the runs started last save and stop, and go on when a place is free. A run that does not fit on the graphics card no longer holds up smaller runs behind it, and a time waiting for the card counts as training time.

**Best network of all.** It is copied into every batch of a NEAT run, and the run judges those copies next to its batch winners, so it takes the network over as its own best when it rates higher, even with a higher error.

**The champion stays.** The front runner of a HYBRID or NEAT run is the best rated network it has found, not the one with the lowest error: only a higher rating replaces it (at an equal rating, a lower error). So a worse generation, a smaller network with a slightly higher error or a slimmer version that costs rating points never pushes it out of the window or the files. A HYBRID run puts an exact copy of it into every next population; NEAT deals the best network of all into every batch. The setting "Rating points the final cutting may cost" now only steers which versions are tried next.

**GRU crossing and wider newcomers.** Between the generations only the best GRU stays as it is; every other one is a cross of two different GRUs, an average or both side by side, and every GRU gets to be a parent. While the lowest error stands still for one generation, each cross also gets many fresh units (32 to 64 at first, more with every wave, at most 384 per layer), and the best of these newcomers is bred with the best GRU in the next one. All of this is in the GRU runner settings ("Grow: ..."), read from GRU 1. Each round starts its random GRUs anew. See the [plan](../../docs/plans/fp1_gru_surge_plan.md).

**HYBRID.** The step between GRU and NEAT: it takes what the best GRU has learned and makes it simple. Its neurons and those of NEAT can have the two gates of a GRU (see below). Every network is also trained. In every generation all networks train briefly on the graphics card, side by side in groups, on the same scenes and with the same number of steps. Then they are rated and the best breed. 64 % of the children get simpler: they lose 10 to 48 % of their links at once, weakest first, and sometimes neurons or a layer. 16 % grow, and the rest only change their values. Children keep what their parents have learned, so training repairs what can be repaired. When two networks differ by less than 2 % in error, the smaller one wins. While they evolve, the networks also learn from the answers of the best GRU, less and less over time. In the last part of the time (standard 25 %) the winner trains alone and is cut down: a fifth of its links go, it trains again, and the smaller version stays if the rating is at most 2 points below the best one so far and the error at most 2 % above it. After a refusal the next cut is half as large. A stopped run continues from its last whole generation. Every share is a setting; the population is 48, with 12 seconds of training per network and generation and 1 to 8 hidden layers. 48 networks take 1 to 2.5 GB on the card, depending on their size. After 5 generations without a lower error the run is stuck: every child then gets a new neuron with a chance of 32 % (5 points more per further generation, twice the value at most) and loses one with 12 % (2 points more). A new neuron gets about half of the possible connections.

**How hard networks are changed.** In NEAT and HYBRID the parents of a generation are ranked twice: by their error and by their final score. The worse the error, the more their children change in structure (neurons and links); the worse the score, the more their weights change; both up to "Strongest change" times the usual rate (standard 4; 1 turns it off). A network with a good score and a bad error is rebuilt, one with a good error and a bad score gets other weights. The best networks still pass on unchanged.

**GRU.** Raw material for HYBRID, so it has a rule of its own. Speech, whispers and singing let through at the fixed limit of the app count, and the right kind of voice; it need not tell whispers from noise, that is the task of HYBRID. Noise let through costs little up to 40 % (at most 10 % of the score) and the full penalty for time open on noise above that. A version that lets through 40 % or more can never be the best one, and after 8 such checks in a row the run goes back to an earlier version and changes it by 25 to 50 %. A GRU is never the best network of a round and never accepted as the final one. It trains in generations (see below). A setback is allowed: only when the error is more than 24 % above the best one and stays there for 6 more checks does the GRU go back. It then takes one of its five best versions by chance, changes about a third of the values by 5 to 50 % (another strength each time) and trains on. The best version of all is what counts. Limit and number of checks are settings. A run starts from the best GRU so far or from the best of 96 changed copies of it. When its settings ask for fewer layers or units than that GRU has, it starts from random values; for more layers, new ones are put in front that only hand the bands on. With "Add the best NEAT and HYBRID network" on 1 the best evolved networks may join it: one NEAT and one HYBRID network are fitted onto memory units of their own beside the best GRU, another pair for each run. A network joins only when, as GRU units, it scores higher than that GRU by the GRU's own rule on the same scenes. The best GRU stays whole and says half of every answer, the two others share the rest, and every unit left over is random. "Memory units per layer" must leave room for them; one network needs about 40 to 80 units. A network that loses more than 10 % of its rating on the way is left out and the next best one is tried.

**Generations of GRUs.** All GRUs train in one program, one step each in turn, so the training scenes are in its memory only once. A generation is 1,000 steps for each GRU, or less when its part of the time for all GRUs is used up (3 of the 15 minutes). One that is done leaves its time to the others, and all wait until the last one is done. Then the best GRU goes on unchanged, and the others become combinations of the best ones: averages of networks with the same shape, or two or three networks side by side as one GRU of at most 256 units per layer. At minute 9:30 of the round the best one goes to HYBRID. Combining lowers the error at once, while more training of a good GRU only makes it memorise the training scenes ([measurements](../../docs/plans/fp1_gru_generations_plan.md)).

The runners start with different shapes: GRU 1 has one layer, GRU 2 two, GRU 3 three, GRU 4 three narrow ones (12, 8, 10), and GRU 5 is the control with standard settings. 

**The best network is in every batch.** Every batch of every generation of every NEAT run holds one unchanged copy of the best network and one mutated copy of it. "Best" is the highest rating among all NEAT and HYBRID runs of this round and the best one of the round before; each run looks again after every generation. The copies compete like all others, and a run also gets them when it continues from a checkpoint.

**The recipe for a new round.** NEAT and HYBRID runs start from the networks of the round before. With five runners per method and two likes:

| Networks | Count |
|---|---|
| Unchanged: the best one, each liked one, each runner's best and its last winner (the same network counts once) | up to 13 |
| Best x each runner's best, 2 children each | 10 |
| Each liked x best: 2 children, 5 changed copies of each child | 24 |
| Each liked x each runner's best: 1 child, 2 changed copies of it | 30 |
| Changed copies of the best one | 10 |
| Changed copies of each runner's best, 5 each | 25 |
| Changed copies of each liked one, 5 each | 10 |
| Best x best HYBRID, 5 changed children | 5 |
| Each liked x best HYBRID, 5 changed children each | 10 |
| Best x each HYBRID runner's best, 1 changed child each | 5 |

That is 142 networks, or 66 without likes. Random small networks (8 to 12 hidden neurons, so that their size is acceptable) fill every other place, so there are more of them when nothing is liked. A population smaller than the recipe keeps the unchanged networks and gives every other row the same share. A network that would meet itself is changed instead. "Best" means the best network of the method itself. The first winner of HYBRID in the same round is the partner in the last three rows; with at most 64 hidden neurons it also enters unchanged and with 10 changed copies. A larger one, and those of earlier rounds, enter NEAT only through children, which take at most three neurons from them. Unchanged networks are protected for 10 generations in NEAT. Random networks score far below grown ones, so for the first 20 generations of NEAT 6 % of the children are the winner plus a few neurons of a network from the random pool. A method that did not train in the last round is represented by the last round in which it did; likes only count from the last round.

HYBRID uses the same recipe. In the last three rows it breeds with the copied GRU instead. That copy also enters unchanged and with 10 changed copies, because it is the base of HYBRID.

**How a design is pretrained.** The 5 best networks of a generation stay and get 50 changed copies. Nearly all of them get other weights, in large steps at first, because the weights of a design are placeholders, and in small ones at the end. A third gets links added, removed or switched. Only 2 % gain or lose a neuron, never more than two away from the design, and they only stay when they beat their parent on the same scenes. The score is simpler than in a real training: 256 scenes per generation, new ones every ten generations, and no cut for size or short openings; the time open on noise counts. A plausible network is enough, because a NEAT run breeds inserted networks by force for at least ten generations and judges their descendants fully. Whispers stay in the score: without them the pretrained networks had three times the error in a NEAT run. The final five are chosen on 512 other scenes and must differ from each other by at least a tenth of their weights, as long as enough networks beat the design. The window shows the error before and after on those scenes. It takes about two minutes on the GPU; `pretrain --run <folder>` is the command the window starts.

**Growth surge.** When the rating of a HYBRID run has not risen for 2 generations, or that of a NEAT run for 3, much larger networks join: copies of the best one with many new neurons (16 to 32 at first, 16 more with every further generation, after 8 waves small again; at most 160 neurons in all), 24 % of the population. In the next generation the best 4 of them are bred with the best network, 3 children each, half way in size (see below); the rest make way for the next, larger ones. A higher rating ends it. Growth by ordinary mutation now adds 1 to 15 neurons at once. All of these are runner settings ("Grow: ..."). The size rule of the Rating tab still applies: a network past its acceptable size loses rating.

**Parents of different size.** A child is half way between its parents: 14 and 28 neurons give 21, and the links are counted the same way. The better parent is the frame. Missing neurons come from the other parent, but each is wired like the neuron of the frame it resembles most, with its trained strengths where both have the link. What is above the middle is removed, untrained and weak links first and neurons that only the frame has first. This holds for HYBRID, NEAT, the growth surge and pairs from different runs. Liked networks and the first population of a round still take turns in giving the frame, and a random network of the pool still only adds neurons to the best one. The usual mutations follow afterwards. A large network therefore lasts only when its size pays off in the rating.

**The order of a round.** A round takes about 45 minutes with 15 minutes set for the GRUs and 15 for HYBRID and NEAT:

1. GRU 1 to 5 train together, 15 minutes at most.
2. At minute 9:30 the best GRU so far is copied, as it is, for HYBRID 5. HYBRID 5 first tries smaller versions of it (5 minutes or 500 versions), keeps the best rated one and trains it until the round ends.
3. The handover comes when HYBRID 5 beats the best NEAT or HYBRID network of the round before (in the first round: with its first network), at the latest when the GRU time is up. GRUs that still train end. HYBRID 1, HYBRID 2 and NEAT 1 start.
4. When HYBRID 1 and 2 end, HYBRID 3 and 4 go on from their networks and NEAT 2 to 5 start.
5. When those have ended, HYBRID 5 and NEAT 1 end too.

The minutes of a round are limits: a run that reaches its number of generations or passes ends earlier. Every new best network of HYBRID goes into the next generation of every running NEAT run: unchanged, protected for 10 generations, with 19 changed copies, and as 20 children with the best NEAT network. A network with more than 64 hidden neurons sends only the children, because it would slow NEAT down. "Best" ignores the cost of size here. NEAT runs that start later begin with the best one so far.

When a NEAT run ends with a better network than one still under way, that network is sent there too, with 19 changed copies. A method with 0 runners, or whose runs have all ended or were stopped, holds nobody up. Waiting methods never lend their runners to others.

**From GRU to HYBRID.** A GRU is copied into gated neurons, weight by weight; nothing has to be learned again, and the copy answers like the original (`translate`, kept in `champions/`). With thousands of connections it is too large to breed with. So up to 500 smaller versions are made of its most important units and strongest connections, with 8 to 96 neurons and 256 to 4,096 connections. Each batch of them trains for a moment on the GRU's answers; the best six train longer. The version with the best rating, size included, goes to HYBRID, however much of the GRU's rating it lost. The leading GRU is the one you liked last, otherwise the best rated one. Once a GRU is copied, only one that trained later and scores higher takes its place. A stopped copy is repeated; one that fails is repeated once, then HYBRID starts without it.

**Gated neurons.** The sound of one moment depends on the one before, so neurons of NEAT and HYBRID can have two gates, like those of a GRU. The hold gate decides how much of its old value a neuron keeps, the reset gate how much of the past it hears. A connection then has up to three strengths: to the value, to the hold gate and to the reset gate; each counts as a connection for the size. A neuron without gates works exactly as before, so older networks keep their answers. "Links to the gates, %" sets how many children get, lose or change such a strength (standard 12, 0 turns it off). In the Design tab a selected connection has three sliders, and a neuron with gates has a ring.

**Without anybody at the computer.** The window may be closed and the screen may switch off; the computer does not go to sleep while a queue works. What goes wrong is written to `queue.log` in the runs folder:

- A run that crashes, or that cannot be started, is tried once more. NEAT goes on from its last readable checkpoint, HYBRID from its last generation, a GRU starts again. A run that broke off before its first save gets your inserted designs again. After a second crash the round goes on without it.
- A run that says nothing for 15 minutes (or 10 of its generations, if that is longer; 45 minutes in its first generation) is ended and tried once more.
- A file that is in use is waited for. After any other error the queue looks again 10 seconds later; it gives up after 30 errors within 15 minutes. Runs that are training then still finish.
- Only one queue works at a time, however often "Start training" is clicked. "Stop training" and the finish time also reach runs that are just starting.
- Time in which the computer slept does not count as training time.
- A restart of Windows, for example for an update, ends all training. Nothing starts again by itself: press "Start training", and the runs that were under way continue from their last save (a GRU starts again).

**Runners.** The number of runners is a hard maximum for each method: with 2-2-2 never more than two runs of a method train at once, and an idle runner does not help another method. A method set to 0 is not trained. The numbers can be changed while training runs. For the GRUs on the graphics card it says how many train at a time; GRU 6 only trains beside them with 6 runners, otherwise after them. When a run finishes, the next unfinished run of its method starts, until all are finished; a run stopped by hand rests until another one of its method finishes.

The runs folder keeps everything: `rating.json` and `settings.json` hold what new runs use, `window.json` the runners, finish time, open tab and unsaved changes. Typed values count only after "Save for new ... runs"; if one value is refused, none is saved and the reason stays above the fields. A training time of 0 means no time limit (NEAT and GRU, with a number of generations or steps). Each run has its own copy of rule and settings. "Apply to started runs" moves NEAT runs to a new rule; GRU and HYBRID runs train again.

The window never comes before your work: it opens behind all other windows, without taking the keyboard or the mouse, and all training programs have a lower priority than games and other programs. Click its button in the task bar to bring it to the front.

Runs are separate processes: closing the window does not stop them. Stop saves the population first, so NEAT and HYBRID runs continue where they were; GRU runs start over. Training takes at most 80 % of the graphics card: every program rests as long as needed to keep the total load just below that, and a new run starts only when its memory fits under 80 % too. A run that has just started counts with the memory it is expected to need. HYBRID gets its place before NEAT. The window needs `customtkinter` (CC0) and `pillow` (MIT-CMU).

### Voice specialists (application of its own)

One network each for Speech, Whisper, Singing and Noise, then all four joined into one, then that one made smaller. Plans: [application and stages](../../docs/plans/fp1_specialist_studio_plan.md), [networks](../../docs/plans/fp1_specialist_networks_plan.md), [methods and lookback](../../docs/plans/fp1_round_designer_plan.md).

Open it with a double click on `tools/vad_training/voice_specialists.cmd` or with the command `studio`. Training goes on when the window is closed.

**Tab "Settings".** A program is a table. A row is a stage, a column a network, a filled cell a step. Click a cell to change it, or a + to add a step. In a stage every network trains round after round until it has reached its goals. When all have, the next stage begins.

| Setting | Holds for | Meaning |
|---|---|---|
| Method | step | NEAT (finds the structure), HYBRID (structure and weights) or GRU (a normal GRU, copied into a small network in the last quarter of the time) |
| Minutes of a round | step | A round ends earlier when its goals are reached |
| Starts from | step | The best network of this sound so far, or a new start |
| Order in the stage | step | The same number starts side by side, as far as runners are free |
| Repeats until | step | Goals in %: right overall, own sound, other voices, noise; for the whole network rating and size. 0: not asked. Without a goal it trains one round |
| Gives up after rounds | step | 0: never |
| Looks back | sound | The network also hears the average and the movement of every band within that time (0 = off, at most 2000 ms) |
| Tells voices apart after | sound | Until then, taking one voice for another costs nothing |
| Own sound, other voices | sound | What counts how much. Refusing noise counts the rest |
| Sure voice | all | From this certainty on, a voice opens the gate whatever the noise network says |

**Tab "Models".** The cards show the best result within the current program, the stage and the goal of each network. On the left are all its trainings, on top "Newest, followed" and "Front runner". Below the drawing: "Progress" (all rounds of the program, dashed the goal), "Generations" (the winner of each) and "Population" (every network). A click draws the network. Until the first generation of a training is complete, the network it starts from is drawn, with how much of that generation is done. The switch above the drawing says whose best network is drawn. "Best of runner" is the best one of the whole training. "Best of generation" is the best one tested so far in the newest generation, whether that has ended or not.

**Priority.** While a network trains, its card has the button "Prioritize". That training then gets most of the graphics card. The others go on slowly, and have the card for themselves whenever the prioritized one does not use it. The limit of the card stays. A network with priority is also the next one to start when a runner is free. It keeps the priority from round to round until you press the button again or choose another network.

**Tab "General and data".** Card limit, what is kept, the numbers of the methods, and which scenes each network trains with: shares by the first voice of a scene, and how many. A line counts once it adds up to 100 %. The scenes that judge a network never change.

- **Programs**: "NEAT, then HYBRID, then GRU", "HYBRID only" and "Short test" come with it. "Save" keeps your own under a name in `<runs>/specialists/programs/`.
- **Start**: only by the button. It is refused while the normal rounds train, and the other way round. "Go on" continues where it was stopped, inside a round too. "From the beginning" starts the program anew and keeps the old networks. Goals, minutes and stages that are not over can be changed while it trains; the lookback cannot.
- **Numbers**: "right" is how often a network is right. For a voice, recognising its own sound counts 60 %, refusing other voices 30 % and refusing noise 10 %, because the noise network handles noise. For the noise network it is half and half. Always saying "no" therefore gives 40 % or 50 %. The target is 95 %. The joined networks show the usual rating.
- **Better only**: a round that ends farther from the goals than the best network of its sound, or equally far with a lower rating, does not replace it.
- **The gate**: a voice above the "sure" level (80 %) always opens it. Between 50 and 80 % a noise network that is sure keeps it closed. Noise alone never closes it against a sure voice. This is built into four neurons that training and shrinking leave alone.
- **Smaller**: the goal is 30 % of the neurons and connections with at least 90 % of the quality, counted from 0.5 (guessing). What the answers miss least goes first (`AnswerEffects`), and its average stays behind as bias. If "Joined" was trained as a GRU too and that is better, it is the teacher.
- **Files**: `<runs>/specialists/round<N>/` is one start of a program, `<sound>/stage<S>-<R>/` in it one round, `<sound>/` itself holds the best network with `exam.json` (how it handles every other sound), `program.json` is the table. In `specialists/` itself: `studio.json` (data and what is kept), `settings.json` (methods), `round.json` (card) and `queue.log`.
- **Commands**: `specialists --runners 3` plays the program, `step --run <step folder>` trains one round. The window starts them.

## Layout (as built)
Formant training packages: `formant_training_cli/`, `formant_training_constants/`, `formant_scene_mixer/`, `formant_feature_store/`, `formant_neat_trainer/`, `formant_gradient_trainer/`, `specialist_feature_store/`, `specialist_rule/`, `specialist_founder/`, `specialist_exam/`, `specialist_readout/`, `specialist_joiner/`, `specialist_slimmer/`, `answer_effects/`, `specialist_round/`, `training_program/`, `program_step/`, `step_goals/`, `program_progress/`, `scene_mix/`, `studio_settings/`, `candidate_log/`, `sound_plan/`, `program_library/`, `step_folder/`, `method_handover/`, `sound_trainer/`, `network_assembler/`, `network_shape/`, `formant_genome/`, `guided_reproduction/`, `manual_child_request/`, `genome_editor/`, `network_trial/`, `training_run_queue/`, `run_measurer/`, `champion_seeder/`, `champion_translator/`, `gru_converter/`, `gru_player/`, `gru_founder/`, `gru_stack/`, `gru_tailor/`, `gru_child/`, `gru_recombiner/`, `gru_generation_trainer/`, `gpu_governor/`, `teacher_judge/`, `gene_gates/`, `formant_connection_gene/`, `formant_node_gene/`, `round_pipeline/`, `round_clock/`, `round_schedule/`, `run_watch/`, `neuron_mutation/`, `growth_surge/`, `middle_size_breeder/`, `gru_surge/`, `runner_places/`, `network_groups/`, `automatic_view/`, `view_chooser/`, `leader_watch/`, `leader_breeder/`, `evolved_torch_network/`, `layer_depth_builder/`, `hybrid_trainer/`, `hybrid_breeder/`, `network_simplifier/`, `network_pruner/`, `regression_watch/`, `round_recipe/`, `round_parents/`, `round_founders/`, `random_pool_breeder/`, `formant_tensor_data/`, `training_rating/`, `training_settings/`,
window: `evolution_monitor_app/`, `monitor_pages/`, `specialist_studio/`, `stages_page/`, `models_page/`, `general_page/`, `model_history/`, `model_card/`, `pick_list/`, `field_sheet/`, `mix_table/`, `program_table/`, `program_cell/`, `step_editor/`, `progress_chart/`, `quiet_window/`, `evolution_home_tab/`, `evolution_overview_tab/`, `network_design_tab/`, `design_inspector/`, `child_options/`, `child_mutation/`, `design_store/`, `design_library/`, `training_clock/`, `pretrain_panel/`, `pretrain_job/`, `design_pretrainer/`, `pretrain_mutation/`, `liked_network/`, `liked_network_store/`, `liked_breeder/`, `pair_breeder/`, `liked_bar/`, `network_canvas/`, `score_chart/`, `run_card/`, `rating_tab/`, `rounds_tab/`, `round_length_bar/`, `settings_panel/`, `window_memory/`, `value_slider/`, `monitor_theme/`, `evolution_run_store/`, `evolution_run_folder/`, `population_evaluator/`, `word_alignment_reader/`, `lpc_formant_tracker/`, `speaker_band_labeler/`.

One directory per class (`tools/` is a STRICT root): `torch_module_host/`, `manifest_entry/`, `dataset_manifest/`, `vad_dataset/`, `vad_augmenter/`, `teacher_labeler/`,
`separable_conv_block/`, `resonant_vad_cnn/`, `vad_trainer/`, `onnx_exporter/`, `vad_benchmark/`, `synthetic_vad_corpus/`, `synthetic_energy_runner/`, `webrtc_vad_runner/`, `vad_training_cli/`, `vad_training_constants/`; enums in `enums.py`.
Explicit return types, Hungarian notation, try/except/finally - same rules as `src/`. The code stays type-checked in CI;
`torch` is reached only through a lazy-import `torch_module_host/` facade (Q3). Sample data (`data/vad/`) is excluded from scans
and will move to Git LFS (CC0/CC-BY clips with attribution only; never NC/NC-SA sources).

Licence/label rules (plan v2.1): FSD50K clips CC0 + CC-BY only; voice classes never used as negatives; MUSAN vocal music and FSD50K Singing
are kept and labelled **singing** (two-head net, UI toggle `singingOpensGate`).
