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
    Formant_Activation_Auc,
    Formant_Band_Targets,
    Formant_Write_Model,
    Formant_Write_Settings,
)
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.population_evaluator import PopulationEvaluator
from tools.vad_training.population_evaluator.utils import Population_Genome_Weights
from tools.vad_training.torch_module_host import TorchModuleHost


class FormantNeatTrainer:
    """Runs one seed: batches from the training cache, the front runner judged on dev scenes."""

    BEST_MODEL: str = "best_model.json"
    FRONT_RUNNER: str = "front_runner.pkl"
    HISTORY: str = "history.jsonl"
    CHECKPOINT_PREFIX: str = "checkpoint-"
    BATCH_KEEP_GENERATIONS: int = 5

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
            self.__m_batch: tuple[np.ndarray, np.ndarray, np.ndarray] | None = None
            self.__m_best: tuple[float, Any] = (float("inf"), None)
            self.__m_history: list[dict[str, float]] = []
            self.__m_evaluator: PopulationEvaluator | None = None
            self.__m_generation: int = 0
            self.__m_seed: int = 0
            self.__m_link: EvolutionRunFolder = EvolutionRunFolder(self.__m_folder)
            self.__m_living: Any = None
            self.__m_auc: float = 0.0
            self.__m_trained: float = 0.0
        except Exception as exc:
            raise RuntimeError("Failed to initialize FormantNeatTrainer") from exc
        finally:
            pass

    def m_get_history(self) -> list[dict[str, float]]:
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
            self.__m_evaluator = PopulationEvaluator(mean, std)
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

    def __m_draw_batch(self) -> bool:
        """Pick a new random batch of training scenes."""
        try:
            features, labels, bands = self.__m_data["train"]
            count = min(self.__m_batch_scenes, features.shape[0])
            pick = self.__m_rng.choice(features.shape[0], count, replace=False)
            self.__m_batch = (features[pick], labels[pick], bands[pick])
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_evaluate(self, genomes: list[tuple[int, Any]], config: Any) -> bool:
        """neat-python fitness function: score a generation and remember the front runner."""
        try:
            del config
            started = time.perf_counter()
            if self.__m_batch is None or self.__m_generation % self.BATCH_KEEP_GENERATIONS == 0:
                self.__m_draw_batch()
            evaluator = self.__m_scorer()
            batch = self.__m_batch
            if batch is None:
                raise RuntimeError("no training batch")
            members = [genome for _, genome in genomes]
            if not evaluator.m_compile(members):
                raise RuntimeError("population could not be compiled")
            losses = evaluator.m_evaluate(*batch)
            for genome, loss in zip(members, losses, strict=True):
                genome.fitness = -float(loss)
            self.__m_judge(members, losses, time.perf_counter() - started)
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
                if saved.m_is_err():
                    raise RuntimeError(saved.m_get_message())
            record = {
                "generation": float(self.__m_generation),
                "batch_loss": float(losses[order[0]]),
                "dev_loss": float(dev_losses[pick]),
                "best_dev_loss": float(self.__m_best[0]),
                "nodes": float(len(winners[pick].nodes)),
                "seconds": round(seconds, 2),
                "species": float(len(self.__m_living.species.species)),
                "best_auc": self.__m_auc,
                "improved": improved,
                "hand_made": self.__m_living.reproduction.m_is_descendant(members[order[0]].key),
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
            random.seed(seed)
            np.random.seed(seed)
            self.__m_rng = np.random.default_rng(seed)
            if self.__m_checkpoint:
                population = neat.Checkpointer.restore_checkpoint(self.__m_checkpoint)
                self.__m_generation = population.generation
                self.__m_restore_best(Path(self.__m_checkpoint).parent)
                self.__m_make_guided(population)
                self.__m_trained = float(self.__m_link.m_read_status().get("trained_seconds", 0))
            else:
                settings = Formant_Write_Settings(
                    self.__m_folder / "neat.cfg", self.__m_population
                )
                genomes = TorchModuleHost().m_require("tools.vad_training.formant_genome")
                config = neat.Config(
                    genomes.FormantGenome,
                    self.s_GuidedType(),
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
            state = self.__m_run(population)
            saved = self.__m_save(self.__m_generation)
            self.__m_link.m_write_status(state=state)
            return saved
        except Exception as exc:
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

    @staticmethod
    def s_GuidedType() -> Any:
        """Return GuidedReproduction; loaded late because it needs neat-python."""
        try:
            name = "tools.vad_training.guided_reproduction"
            return TorchModuleHost().m_require(name).GuidedReproduction
        except Exception:
            raise
        finally:
            pass

    def __m_make_guided(self, population: Any) -> bool:
        """Let a checkpoint from before manual children existed accept them."""
        try:
            guided, old = self.s_GuidedType(), population.reproduction
            if isinstance(old, guided):
                return False
            config = population.config
            config.reproduction_type = guided
            new = guided(config.reproduction_config, population.reporters, old.stagnation)
            new.genome_indexer, new.ancestors = old.genome_indexer, old.ancestors
            new.innovation_tracker = old.innovation_tracker
            population.reproduction = new
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_run(self, population: Any) -> str:
        """Run until a limit or a stop command; returns the final state for the window."""
        try:
            done, budget = 0, self.__m_minutes * 60.0
            earlier = self.__m_trained
            self.__m_tell("running")
            while True:
                if not self.__m_obey(population):
                    return "stopped"
                began = time.time()
                population.run(self.__m_evaluate, 1)
                self.__m_trained += time.time() - began
                self.__m_tell("running")
                done += 1
                out_of_time = self.__m_trained - earlier > budget
                if out_of_time or (self.__m_generations and done >= self.__m_generations):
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
                budget_seconds=self.__m_minutes * 60.0,
                population=self.__m_living.config.pop_size,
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
                        self.__m_checkpoint_now(population)
                        return False
                    if command == link.CHILD:
                        population.reproduction.m_queue(payload)
                        print("a hand-made network joins the next generation", flush=True)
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
            neat = TorchModuleHost().m_require("neat")
            prefix = str(self.__m_folder / self.CHECKPOINT_PREFIX)
            neat.Checkpointer(1, filename_prefix=prefix).save_checkpoint(
                population.config, population.population, population.species, population.generation
            )
            return True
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
            features, labels, _ = self.__m_data["dev"]
            evaluator = self.__m_scorer()
            evaluator.m_compile([genome])
            score = Formant_Activation_Auc(evaluator.m_outputs(features)[0], labels)
            self.__m_auc = round(score, 4)
            guided = self.__m_living.reproduction.m_is_guided()
            note = {
                "seed": self.__m_seed,
                "generations": generations,
                "dev_loss": round(loss, 4),
                "dev_auc": round(score, 4),
                "kind": "guided" if guided else "neat",
            }
            path = self.__m_folder / self.BEST_MODEL
            partial = path.with_suffix(".tmp")
            Formant_Write_Model(partial, weights, note).replace(path)
            stored = self.__m_folder / self.FRONT_RUNNER
            partial = stored.with_suffix(".tmp")
            with open(partial, "wb") as handle:
                pickle.dump(self.__m_best, handle)
            partial.replace(stored)
            return ServiceResult.s_Ok(str(path), json.dumps(note))
        except Exception as exc:
            return ServiceResult.s_Err(f"Saving failed: {exc}", StatusCode.ERROR)
        finally:
            pass
