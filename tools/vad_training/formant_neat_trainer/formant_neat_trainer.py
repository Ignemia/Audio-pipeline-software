"""neat-python evolution with the whole population scored by PopulationEvaluator."""

import json
import pickle
import random
import time
from pathlib import Path
from typing import Any

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.formant_feature_store import FormantFeatureStore
from tools.vad_training.formant_neat_trainer.utils import (
    Formant_Apply_Settings,
    Formant_Band_Targets,
    Formant_Checkpoint,
    Formant_Found,
    Formant_Guided_Type,
    Formant_Look_Back,
    Formant_Make_Guided,
    Formant_Parents,
    Formant_Restore,
    Formant_Scores,
    Formant_Write_Model,
    Formant_Write_Settings,
)
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.mutation_drive import MutationDrive
from tools.vad_training.population_evaluator import PopulationEvaluator
from tools.vad_training.population_evaluator.utils import (
    Population_Genome_Weights,
    Population_Size,
)
from tools.vad_training.population_log import PopulationLog
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_rating.utils import Rating_Average_Voice, Rating_Measure
from tools.vad_training.training_settings import TrainingSettings


class FormantNeatTrainer:
    """Runs one seed: batches from the training cache, the front runner judged on dev scenes."""

    BEST_MODEL: str = "best_model.json"
    FRONT_RUNNER: str = "front_runner.pkl"
    HISTORY: str = "history.jsonl"
    CHECKPOINT_PREFIX: str = "checkpoint-"

    def __init__(
        self,
        store: FormantFeatureStore,
        run_folder: Path,
        population: int = K.POPULATION,
        generations: int = 0,
        minutes: float = K.MINUTES_PER_SEED,
        batch_scenes: int = K.BATCH_SCENES,
        checkpoint: str = "",
    ) -> None:
        """Bind the data cache and the limits; generations 0 means until the time cap."""
        try:
            self.__m_store: FormantFeatureStore = store
            self.__m_folder: Path = Path(run_folder)
            self.__m_population: int = population
            self.__m_generations: int = generations
            self.__m_minutes: float = minutes
            self.__m_batch_scenes: int = batch_scenes
            self.__m_checkpoint: str = checkpoint
            self.__m_data: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]] = {}
            self.__m_rng: np.random.Generator = np.random.default_rng(0)
            self.__m_batches: list[tuple[np.ndarray, np.ndarray, np.ndarray]] = []
            self.__m_batch_number: int = 0
            self.__m_batch_since: int = 0
            self.__m_best: tuple[float, Any] = (float("inf"), None)
            self.__m_history: list[dict[str, Any]] = []
            self.__m_evaluator: PopulationEvaluator | None = None
            self.__m_generation: int = 0
            self.__m_seed: int = 0
            self.__m_link: EvolutionRunFolder = EvolutionRunFolder(self.__m_folder)
            self.__m_living: Any = None
            self.__m_auc: float = 0.0
            self.__m_rating: TrainingRating = TrainingRating()
            self.__m_floor: dict[str, Any] = {}
            self.__m_group_best: list[float] = []
            self.__m_settings: TrainingSettings = TrainingSettings("neat")
            self.__m_total: bool = False
            self.__m_facts: dict[str, Any] = {}
            self.__m_trained: float = 0.0
        except Exception as exc:
            raise RuntimeError("Failed to initialize FormantNeatTrainer") from exc
        finally:
            pass

    def m_get_history(self) -> list[dict[str, Any]]:
        """Return one record per generation of this process."""
        try:
            return list(self.__m_history)
        except Exception:
            return []
        finally:
            pass

    def __m_load_data(self) -> ServiceResult[bool]:
        """Read the train and dev caches and set the feature standardisation."""
        try:
            for split in ("train", "dev"):
                loaded = self.__m_store.m_get(split)
                data = loaded.m_get_data()
                if loaded.m_is_err() or data is None:
                    return ServiceResult.s_Err(loaded.m_get_message(), loaded.m_get_code())
                features, labels, bands = data
                self.__m_data[split] = (features, labels, Formant_Band_Targets(bands))
            flat = self.__m_data["train"][0].reshape(-1, K.BAND_COUNT)
            mean, std = flat.mean(axis=0), flat.std(axis=0) + 1e-3
            self.__m_rating = TrainingRating.s_Load(self.__m_folder)
            _, labels, bands = self.__m_data["dev"]
            self.__m_floor = Rating_Average_Voice(self.__m_data["train"][2], labels, bands)
            self.__m_rating.m_floor = self.__m_floor
            self.__m_evaluator = PopulationEvaluator(mean, std, rating=self.__m_rating)
            self.__m_data["standard"] = (mean, std, np.zeros(0))
            return ServiceResult.s_Ok(True, "data ready")
        except Exception as exc:
            return ServiceResult.s_Err(f"Data load failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def __m_scorer(self) -> PopulationEvaluator:
        """Return the evaluator made while loading the data."""
        try:
            if self.__m_evaluator is None:
                raise RuntimeError("data was not loaded")
            return self.__m_evaluator
        except RuntimeError:
            raise
        finally:
            pass

    def __m_draw_batches(self) -> bool:
        """Give every batch of candidates a new random set of training scenes."""
        try:
            features, labels, bands = self.__m_data["train"]
            count = min(int(self.__m_settings.m_get("scenes")), features.shape[0])
            self.__m_batches = []
            for _ in range(int(self.__m_settings.m_get("batches"))):
                pick = self.__m_rng.choice(features.shape[0], count, replace=False)
                self.__m_batches.append((features[pick], labels[pick], bands[pick]))
            self.__m_batch_number += 1
            self.__m_batch_since = self.__m_generation
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_split(self, members: list[Any]) -> list[np.ndarray]:
        """Deal the candidates into batches at random, new hand-made ones evenly."""
        try:
            count = len(self.__m_batches)
            fresh = self.__m_living.reproduction.m_get_newest()
            mine = [i for i, genome in enumerate(members) if genome.key in fresh]
            rest = [i for i in range(len(members)) if i not in set(mine)]
            order = mine + list(self.__m_rng.permutation(rest)) if count > 1 else mine + rest
            return [np.array(order[start::count], dtype=np.int64) for start in range(count)]
        except Exception:
            raise
        finally:
            pass

    def __m_evaluate(self, genomes: list[tuple[int, Any]], config: Any) -> bool:
        """neat-python fitness function: score a generation and remember the front runner."""
        try:
            del config
            started = time.perf_counter()
            settings = self.__m_settings
            stale = self.__m_generation - self.__m_batch_since >= settings.m_get("keep")
            if stale or len(self.__m_batches) != int(settings.m_get("batches")):
                self.__m_draw_batches()
            evaluator = self.__m_scorer()
            members = [genome for _, genome in genomes]
            losses = np.zeros(len(members))
            groups = self.__m_split(members)
            for group, batch in zip(groups, self.__m_batches, strict=True):
                if not evaluator.m_compile([members[index] for index in group]):
                    raise RuntimeError("population could not be compiled")
                losses[group] = evaluator.m_evaluate(*batch)
            self.__m_group_best = [round(float(losses[group].min()), 4) for group in groups]
            if len(groups) > 1:  # batches differ in difficulty: compare within, not across
                middles = [float(np.median(losses[group])) for group in groups]
                for group, middle in zip(groups, middles, strict=True):
                    losses[group] += float(np.mean(middles)) - middle
            for genome, loss in zip(members, losses, strict=True):
                genome.fitness = -float(loss)
            parents = Formant_Parents(self.__m_living)
            scores = Formant_Scores(evaluator, self.__m_rating, parents, self.__m_batches[0])
            MutationDrive(settings.m_get("strongest")).m_rank(parents, scores)
            self.__m_judge(members, losses, time.perf_counter() - started)
            facts = Formant_Look_Back(self.__m_living, parents, scores)
            PopulationLog(self.__m_folder).m_write(self.__m_generation, members, facts)
            self.__m_generation += 1
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_judge(self, members: list[Any], losses: np.ndarray, seconds: float) -> bool:
        """Score the batch winners on the fixed dev scenes and keep the best as front runner."""
        try:
            order = np.argsort(losses)[:8]
            winners = [members[index] for index in order]
            dev_features, dev_labels, dev_bands = self.__m_data["dev"]
            evaluator = self.__m_scorer()
            evaluator.m_compile(winners)
            dev_losses = evaluator.m_evaluate(dev_features, dev_labels, dev_bands)
            pick = int(np.argmin(dev_losses))
            score = float(dev_losses[pick])
            improved = score < min(self.__m_best[0], PopulationEvaluator.INVALID_LOSS)
            if improved:
                self.__m_best = (score, winners[pick])
                saved = self.__m_save(self.__m_generation + 1)
                if saved.m_is_err():  # the next improvement, or the end, writes it again
                    print(saved.m_get_message(), flush=True)
            record: dict[str, Any] = {
                "generation": float(self.__m_generation),
                "batch_loss": float(losses[order[0]]),
                "dev_loss": float(dev_losses[pick]),
                "best_dev_loss": float(self.__m_best[0]),
                "nodes": float(len(winners[pick].nodes)),
                "links": Population_Size(winners[pick])["links"],
                "seconds": round(seconds, 2),
                "species": float(len(self.__m_living.species.species)),
                "best_auc": self.__m_auc,
                "improved": improved,
                "batch": self.__m_batch_number,
                "batches": self.__m_group_best,
                "hand_made": self.__m_living.reproduction.m_is_descendant(members[order[0]].key),
                "liked": self.__m_living.reproduction.m_likes.m_is_family(members[order[0]].key),
            }
            self.__m_link.m_save_winner(self.__m_generation, members[order[0]])
            self.__m_history.append(record)
            with open(self.__m_folder / self.HISTORY, "a", encoding="utf-8") as handle:
                handle.write(json.dumps(record) + "\n")
            print(
                f"generation {self.__m_generation:4d}  batch loss {record['batch_loss']:.3f}  "
                f"dev loss {record['dev_loss']:.3f}  best {record['best_dev_loss']:.3f}  "
                f"nodes {int(record['nodes'])}  {seconds:.1f} s",
                flush=True,
            )
            return True
        except Exception:
            raise
        finally:
            pass

    def m_evolve(self, seed: int) -> ServiceResult[str]:
        """Evolve until the generation or time limit; returns the path of the best model."""
        try:
            neat = TorchModuleHost().m_require("neat")
            ready = self.__m_load_data()
            if ready.m_is_err():
                return ServiceResult.s_Err(ready.m_get_message(), ready.m_get_code())
            if not self.__m_checkpoint and (self.__m_folder / self.BEST_MODEL).is_file():
                return ServiceResult.s_Err(
                    f"{self.__m_folder} already holds a run: resume it with a checkpoint "
                    "or choose another folder",
                    StatusCode.INVALID_PARAMETER,
                )
            self.__m_folder.mkdir(parents=True, exist_ok=True)
            self.__m_seed = seed
            self.__m_total = (self.__m_folder / TrainingSettings.FILE).is_file()
            if self.__m_total:
                self.__m_settings = TrainingSettings.s_Load(self.__m_folder, "neat")
            else:
                self.__m_settings.m_change(
                    {"population": self.__m_population, "scenes": self.__m_batch_scenes,
                     "minutes": self.__m_minutes, "generations": self.__m_generations}
                )
            random.seed(seed)
            np.random.seed(seed)
            self.__m_rng = np.random.default_rng(seed)
            if self.__m_checkpoint:
                population = Formant_Restore(
                    neat.Checkpointer.restore_checkpoint, Path(self.__m_checkpoint)
                )
                self.__m_generation = population.generation
                self.__m_restore_best(Path(self.__m_checkpoint).parent)
                Formant_Make_Guided(population)
                self.__m_trained = float(self.__m_link.m_read_status().get("trained_seconds", 0))
            else:
                settings = Formant_Write_Settings(
                    self.__m_folder / "neat.cfg", int(self.__m_settings.m_get("population"))
                )
                genomes = TorchModuleHost().m_require("tools.vad_training.formant_genome")
                config = neat.Config(
                    genomes.FormantGenome,
                    Formant_Guided_Type(),
                    neat.DefaultSpeciesSet,
                    neat.DefaultStagnation,
                    str(settings),
                )
                population = neat.Population(config)
            prefix = str(self.__m_folder / self.CHECKPOINT_PREFIX)
            population.add_reporter(
                neat.Checkpointer(
                    generation_interval=K.CHECKPOINT_EVERY, filename_prefix=prefix
                )
            )
            self.__m_living = population
            Formant_Apply_Settings(population.config, self.__m_settings)
            self.__m_rescore()
            if self.__m_generation == 0:
                count = Formant_Found(population, self.__m_folder, self.__m_settings)
                print(f"{count} networks come from the last round, others are random", flush=True)
            state = self.__m_run(population)
            saved = self.__m_save(self.__m_generation)
            self.__m_link.m_write_status(state=state)
            return saved
        except Exception as exc:
            self.__m_link.m_write_status(state="failed")
            return ServiceResult.s_Err(f"Evolution failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def __m_restore_best(self, folder: Path) -> bool:
        """Take over the front runner of the run being resumed (our own pickle file)."""
        try:
            stored = folder / self.FRONT_RUNNER
            if not stored.is_file():
                return False
            with open(stored, "rb") as handle:
                self.__m_best = pickle.load(handle)
            model = json.loads((folder / self.BEST_MODEL).read_text(encoding="utf-8"))
            self.__m_auc = float(model[N.KEY_METADATA].get("dev_auc", 0.0))
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_rescore(self) -> bool:
        """Judge the front runner again: the rule may have changed since it was found."""
        try:
            genome = self.__m_best[1]
            if genome is None:
                return False
            evaluator = self.__m_scorer()
            evaluator.m_compile([genome])
            self.__m_best = (float(evaluator.m_evaluate(*self.__m_data["dev"])[0]), genome)
            return self.__m_save(self.__m_generation).m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def __m_is_over(self, done: int, seconds: float) -> bool:
        """True at the generation or time limit; a run with its own settings counts in total."""
        try:
            wanted = int(self.__m_settings.m_get("generations"))
            budget = self.__m_settings.m_seconds()
            if self.__m_total:
                return self.__m_trained >= budget or bool(wanted and self.__m_generation >= wanted)
            return seconds > budget or bool(wanted and done >= wanted)
        except Exception:
            raise
        finally:
            pass

    def __m_run(self, population: Any) -> str:
        """Run until a limit or a stop command; returns the final state for the window."""
        try:
            done, earlier = 0, self.__m_trained
            self.__m_tell("running")
            while True:
                if not self.__m_obey(population):
                    return "stopped"
                began = time.time()
                population.run(self.__m_evaluate, 1)
                self.__m_trained += time.time() - began
                self.__m_tell("running")
                done += 1
                if self.__m_is_over(done, self.__m_trained - earlier):
                    self.__m_checkpoint_now(population)
                    return "finished"
        except Exception:
            self.__m_tell("failed")
            raise
        finally:
            pass

    def __m_tell(self, state: str) -> bool:
        """Write the status the window shows."""
        try:
            guided = self.__m_living.reproduction.m_is_guided()
            return self.__m_link.m_write_status(
                state=state,
                kind="guided" if guided else "neat",
                seed=self.__m_seed,
                generation=self.__m_generation,
                trained_seconds=round(self.__m_trained, 1),
                budget_seconds=self.__m_settings.m_get("minutes") * 60.0,
                population=self.__m_living.config.pop_size,
                batches=int(self.__m_settings.m_get("batches")),
                liked=self.__m_living.reproduction.m_likes.m_report(),
            )
        except Exception:
            return False
        finally:
            pass

    def __m_obey(self, population: Any) -> bool:
        """Carry out the window's commands; waits while paused, False means stop."""
        try:
            link, paused = self.__m_link, False
            while True:
                for command, payload in link.m_take_commands():
                    if command == link.STOP:
                        link.m_write_status(stopped_by=payload or "")
                        self.__m_checkpoint_now(population)
                        return False
                    if command == link.SETTINGS:
                        self.__m_settings.m_change(payload)
                        self.__m_settings.m_save(self.__m_folder)
                        self.__m_total = True
                        Formant_Apply_Settings(population.config, self.__m_settings)
                        self.__m_batches = []
                        print(f"new settings: {payload}", flush=True)
                    elif command == link.RATING:
                        self.__m_rating.m_from_dict(payload)
                        self.__m_rating.m_save(self.__m_folder)
                        self.__m_rescore()
                    elif command == link.CHILD:
                        if payload.m_per_batch:
                            payload.m_copies *= int(self.__m_settings.m_get("batches"))
                        population.reproduction.m_queue(payload)
                        text = "a hand-made network" if payload.m_hand_made else "the best model"
                        print(f"{text} joins the next generation", flush=True)
                    elif command == link.LIKE:
                        population.reproduction.m_likes.m_like(payload)
                    elif command == link.FORGET:
                        population.reproduction.m_likes.m_forget(payload)
                    elif command in (link.PAUSE, link.RESUME):
                        paused = command == link.PAUSE
                        self.__m_tell("paused" if paused else "running")
                if not paused:
                    return True
                self.__m_tell("paused")
                time.sleep(0.5)
        except Exception:
            raise
        finally:
            pass

    def __m_checkpoint_now(self, population: Any) -> bool:
        """Save the population, so a resumed run loses nothing."""
        try:
            return Formant_Checkpoint(population, self.__m_folder / self.CHECKPOINT_PREFIX)
        except Exception:
            raise
        finally:
            pass

    def __m_save(self, generations: int) -> ServiceResult[str]:
        """Write the front runner as a model file the app can load, with its dev score.

        Runs at every improvement, so an interrupted run keeps its best network. Files are
        replaced whole, never left half written.
        """
        try:
            loss, genome = self.__m_best
            if genome is None:
                return ServiceResult.s_Err("No usable network was found", StatusCode.ERROR)
            mean, std, _ = self.__m_data["standard"]
            weights = Population_Genome_Weights(genome, mean, std, N.OUTPUT_COUNT)
            features, labels, bands = self.__m_data["dev"]
            evaluator = self.__m_scorer()
            evaluator.m_compile([genome])
            self.__m_facts = Rating_Measure(evaluator.m_outputs(features)[0], labels, bands)
            self.__m_facts.update(Population_Size(genome), floor=self.__m_floor)
            score = self.__m_facts["speech"]
            self.__m_auc = round(score, 4)
            guided = self.__m_living.reproduction.m_is_guided()
            note = {
                "seed": self.__m_seed,
                "generations": generations,
                "dev_loss": round(loss, 4),
                "dev_auc": round(score, 4),
                "kind": "guided" if guided else "neat",
            }
            self.__m_link.m_write_status(facts=self.__m_facts)
            path = self.__m_folder / self.BEST_MODEL
            partial = path.with_suffix(".tmp")
            self.__m_link.s_Swap(Formant_Write_Model(partial, weights, note), path)
            self.__m_link.s_Write(self.__m_folder / self.FRONT_RUNNER, pickle.dumps(self.__m_best))
            return ServiceResult.s_Ok(str(path), json.dumps(note))
        except Exception as exc:
            return ServiceResult.s_Err(f"Saving failed: {exc}", StatusCode.ERROR)
        finally:
            pass
