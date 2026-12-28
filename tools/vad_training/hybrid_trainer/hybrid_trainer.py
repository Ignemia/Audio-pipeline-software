"""HYBRID: evolution of networks that are all trained a little in every generation."""

import pickle
import time
from pathlib import Path
from typing import Any

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.app_log import AppLog
from tools.vad_training.answer_wiring import AnswerWiring
from tools.vad_training.champion_seeder import ChampionSeeder
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolved_torch_network import EvolvedTorchNetwork
from tools.vad_training.formant_feature_store import FormantFeatureStore
from tools.vad_training.formant_gradient_trainer.utils import Formant_Losses, Formant_Pace
from tools.vad_training.formant_tensor_data import FormantTensorData
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.generation_leader import GenerationLeader
from tools.vad_training.goal_watch import GoalWatch
from tools.vad_training.gpu_governor import GpuGovernor
from tools.vad_training.gru_player import GruPlayer
from tools.vad_training.hybrid_breeder import HybridBreeder
from tools.vad_training.hybrid_breeder.utils import NEARLY, Hybrid_Choose, Hybrid_Gap, Hybrid_Scores
from tools.vad_training.hybrid_likes import HybridLikes
from tools.vad_training.hybrid_trainer.utils import (
    Hybrid_Hear,
    Hybrid_Model,
    Hybrid_Progress,
    Hybrid_Store,
    Hybrid_Write,
)
from tools.vad_training.hybrid_traits import HybridTraits
from tools.vad_training.layer_depth_builder import LayerDepthBuilder
from tools.vad_training.network_groups import NetworkGroups
from tools.vad_training.network_pruner import NetworkPruner
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.population_log import PopulationLog
from tools.vad_training.round_parents import RoundParents
from tools.vad_training.run_activity import RunActivity
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_rating.utils import Rating_Average_Voice, Rating_Measure
from tools.vad_training.training_settings import TrainingSettings


class HybridTrainer:
    """Start from the last round and the best GRU, train every candidate briefly, breed, repeat.

    Candidates train side by side in groups, on the same scenes and for the same number of steps.
    While they evolve they also learn from the answers of the best GRU, less and less over time.
    Of nearly equal networks the smaller one wins. In the last part of the time the winner trains
    alone and is cut down as far as its rating allows, because NEAT needs small partners.
    """

    HISTORY: str = "history.jsonl"
    POPULATION: str = "population.pkl"
    FINALISTS: int = 8  # judged on the dev scenes in every generation
    JUDGE_SCENES: int = 128
    DECAY: float = 0.01
    WARM_UP: float = 0.1
    SETTLED: float = 0.1
    FINAL_PARTS: int = 15  # the final training is judged this often
    REPORT_SECONDS: float = 5.0

    def __init__(
        self, store: FormantFeatureStore, run_folder: Path, watch: GoalWatch | None = None
    ) -> None:
        """Bind the data and the run folder; watch says when a specialist's goals are reached."""
        try:
            self.__m_store: FormantFeatureStore = store
            self.__m_folder: Path = Path(run_folder)
            self.__m_link: EvolutionRunFolder = EvolutionRunFolder(self.__m_folder)
            self.__m_rating: TrainingRating = TrainingRating.s_Load(self.__m_folder)
            self.__m_watch: GoalWatch | None = watch
            self.__m_plan: TrainingSettings = TrainingSettings.s_Load(self.__m_folder, "hybrid")
            self.__m_torch: Any = None
            self.__m_data: FormantTensorData | None = None
            self.__m_device: str = "cpu"
            self.__m_teacher: GruPlayer | None = None
            self.__m_best: tuple[float, Any] = (float("inf"), None)
            self.__m_lowest: float = float("inf")
            self.__m_facts: dict[str, Any] = {}
            self.__m_generation: int = 0
            self.__m_trained: float = 0.0
            self.__m_told: float = 0.0
            self.__m_stopped: bool = False
            self.__m_seed: int = 0
            self.__m_likes: HybridLikes = HybridLikes(self.__m_folder)
            self.__m_governor: GpuGovernor = GpuGovernor()
        except Exception as exc:
            raise RuntimeError("Failed to initialize HybridTrainer") from exc
        finally:
            pass

    def m_evolve(self, seed: int, genome_path: str = "") -> ServiceResult[str]:
        """Run until the time is up; a run that was stopped goes on from its last generation."""
        try:
            self.__m_torch = TorchModuleHost().m_require("torch")
            self.__m_seed = seed
            self.__m_data = FormantTensorData(self.__m_store, self.__m_torch, near=False)
            self.__m_device = self.__m_data.m_device
            self.__m_prepare()
            breeder = HybridBreeder(self.__m_plan, seed + self.__m_generation, self.__m_folder)
            self.__m_likes = breeder.m_likes
            traits = HybridTraits(
                self.__m_plan, self.__m_folder, breeder.m_new_key, breeder.m_adopt)
            family = self.__m_start(breeder, genome_path)
            if not self.__m_generation:
                family = traits.m_start(family)
            self.__m_tell("running")
            while not self.__m_is_evolved():
                family = self.__m_generate(family)
                if self.__m_stopped:
                    return ServiceResult.s_Ok(Hybrid_Model(self.__m_folder), "stopped")
                traits.m_look(family, self.__m_generation - 1)
                if self.__m_is_enough(self.__m_generation):
                    break
                RunActivity.s_Say("breeding the next generation")
                Hybrid_Hear(self.__m_link, self.__m_likes, self.__m_plan)
                wired = any(getattr(one, "answers", ()) for one in family)
                family = traits.m_pass(AnswerWiring.s_Family(breeder.m_next(
                    family, self.__m_lowest, self.__m_rating.m_rate(self.__m_facts),
                    self.__m_best[1]), self.__m_plan, self.__m_folder, wired),
                    family, self.__m_best[1])
                self.__m_keep(family)
            else:
                self.__m_finish()
            self.__m_keep(family)
            if not self.__m_stopped:
                self.__m_tell("finished")
            text = f"best dev loss {self.__m_best[0]:.3f} after {self.__m_generation} generations"
            return ServiceResult.s_Ok(Hybrid_Model(self.__m_folder), text)
        except Exception as exc:
            AppLog.s_Failed(exc)
            self.__m_link.m_write_status(state="failed")
            return ServiceResult.s_Err(f"HYBRID failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def __m_split(self, name: str) -> tuple[Any, Any, Any]:
        """Return the scenes of a split."""
        try:
            if self.__m_data is None:
                raise RuntimeError("no scenes were loaded")
            return self.__m_data.m_get(name)
        except Exception:
            raise
        finally:
            pass

    def __m_prepare(self) -> bool:
        """Set the average voice for the rating and load the GRU to learn from."""
        try:
            _, dev_labels, dev_targets = self.__m_split("dev")
            train = self.__m_split("train")[2]
            self.__m_rating.m_floor = Rating_Average_Voice(
                train.cpu().numpy(), dev_labels.cpu().numpy(), dev_targets.cpu().numpy())
            path = self.__m_folder / ChampionSeeder.GRU
            if path.is_file() and self.__m_plan.m_get("imitation") > 0.0:
                self.__m_teacher = GruPlayer(
                    self.__m_torch, GruPlayer.s_Read(self.__m_torch, path), self.__m_device)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_start(self, breeder: HybridBreeder, genome_path: str) -> list[Any]:
        """Return the saved population, or a new one built from the last round."""
        try:
            saved = self.__m_folder / self.POPULATION
            if saved.is_file():
                state = pickle.loads(saved.read_bytes())  # our own file
                self.__m_generation, self.__m_trained = state["generation"], state["trained"]
                self.__m_best = state["best"]
                self.__m_lowest = state.get("lowest", self.__m_best[0])
                self.__m_facts = self.__m_link.m_read_status().get("facts") or {}
                breeder.m_adopt(state["family"])
                breeder.m_likes.m_set_state(state.get("likes", {}))
                return list(state["family"])
            parents = RoundParents.s_Load(self.__m_folder)
            if parents.m_best is None and genome_path:
                source = Path(genome_path)
                parents.m_best = EvolutionRunFolder(source.parent).m_read_file(source.name)
            return AnswerWiring.s_Family(
                breeder.m_founders(parents), self.__m_plan, self.__m_folder, True)
        except Exception:
            raise
        finally:
            pass

    def __m_keep(self, family: list[Any]) -> bool:
        """Save the next population, so a stopped run loses at most one generation."""
        try:
            state = {"generation": self.__m_generation, "trained": self.__m_trained,
                     "best": self.__m_best, "lowest": self.__m_lowest, "family": family,
                     "likes": self.__m_likes.m_get_state()}
            EvolutionRunFolder.s_Write(self.__m_folder / self.POPULATION, pickle.dumps(state))
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_progress(self) -> float:
        """Return how much of the time for evolution is used, 0 to 1."""
        try:
            return Hybrid_Progress(self.__m_plan, self.__m_generation, self.__m_trained)
        except Exception:
            raise
        finally:
            pass

    def __m_is_evolved(self) -> bool:
        """True when it is time for the final training, unless the goals ask for more breeding."""
        try:
            left = 60.0 * self.__m_plan.m_get("minutes") - self.__m_trained
            holds = self.__m_watch is not None and self.__m_watch.m_holds()
            return self.__m_progress() >= 1.0 and (left > 0.0 or not holds)
        except Exception:
            raise
        finally:
            pass

    def __m_is_enough(self, generation: int) -> bool:
        """True when its goals are reached and nothing more is asked."""
        try:
            return self.__m_watch is not None and bool(self.__m_facts) and self.__m_watch.m_look(
                self.__m_facts, generation, self.__m_trained)
        except Exception:
            raise
        finally:
            pass

    def __m_tell(self, state: str) -> bool:
        """Write the status the window shows."""
        try:
            self.__m_told = time.time()
            return self.__m_link.m_write_status(
                state=state, kind="hybrid", seed=self.__m_seed, generation=self.__m_generation,
                trained_seconds=round(self.__m_trained, 1),
                budget_seconds=60.0 * self.__m_plan.m_get("minutes"),
                population=int(self.__m_plan.m_get("population")), liked=self.__m_likes.m_report(),
            )
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_generate(self, family: list[Any]) -> list[Any]:
        """Train and judge every network; returns the trained ones with their fitness."""
        try:
            torch, began = self.__m_torch, self.__m_trained
            train = self.__m_split("train")
            size, steps = int(self.__m_plan.m_get("group")), 0
            heard = NetworkGroups.s_Excerpt(train[0].shape[1], self.__m_plan.m_get("excerpt"))
            step = (int(self.__m_plan.m_get("scenes")), heard)
            groups = NetworkGroups(torch, NetworkShape.s_Inputs(), self.__m_device)
            # networks of similar depth share a group; the slowest group sets the pace
            family = sorted(family, key=LayerDepthBuilder.s_Depth, reverse=True)
            exam = torch.randperm(train[0].shape[0])[: self.JUDGE_SCENES]
            scenes = tuple(part[exam].to(self.__m_device) for part in train)
            luck, trained = int(torch.randint(0, 2**31, (1,))), []
            leader = GenerationLeader(self.__m_link, self.__m_generation, len(family))
            for network in groups.m_groups(
                    family, size, step, self.__m_plan.m_get("step_memory")):
                torch.manual_seed(luck)  # every group trains on the same scenes
                steps = self.__m_exercise(network, steps)
                if self.__m_stopped:
                    return []
                losses, answers = self.__m_judge(network, scenes)
                scores = Hybrid_Scores(self.__m_rating, network.m_get_sizes(), answers, scenes)
                for index, (loss, score) in enumerate(zip(losses, scores, strict=True)):
                    genome = network.m_genome(index)
                    genome.fitness, genome.score = -loss, score
                    trained.append(genome)
                leader.m_add(trained[-len(losses) :], losses)
            trained.sort(key=lambda genome: -genome.fitness)
            PopulationLog(self.__m_folder).m_write(self.__m_generation, trained, {
                "score": {genome.key: genome.score for genome in trained},
                "parents": {genome.key: genome.parents for genome in trained},
                "mark": {genome.key: PopulationLog.LIKED for genome in trained
                         if self.__m_likes.m_is_family(genome.key)},
            })
            self.__m_generation += 1
            self.__m_record(trained[: self.FINALISTS], -trained[0].fitness, steps, began)
            return trained
        except Exception:
            raise
        finally:
            pass

    def __m_exercise(self, network: EvolvedTorchNetwork, steps: int) -> int:
        """Train a group: for the set time (steps 0) or as many steps as the first group had."""
        try:
            plan = self.__m_plan
            limit, start = plan.m_get("train_seconds"), plan.m_get("learning_rate")
            optimiser = self.__m_torch.optim.AdamW(
                network.m_get_parameters(), weight_decay=self.DECAY)
            calm = 1.0 - 0.7 * self.__m_progress()
            done, began = 0, time.time()
            while True:
                share = done / steps if steps else (time.time() - began) / limit
                if share >= 1.0 and done:
                    self.__m_trained += time.time() - began
                    return done
                shape = min(1.0, (share + 0.01) / self.WARM_UP)
                pace = start * calm * shape * (1.0 - (1.0 - self.SETTLED) * share)
                self.__m_step(network, optimiser, pace)
                done += 1
                waited = self.__m_link.m_obey()
                if waited < 0.0:
                    self.__m_stopped = True
                    return done
                began += waited
                if time.time() - self.__m_told > self.REPORT_SECONDS:
                    self.__m_tell("running")
        except Exception:
            raise
        finally:
            pass

    def __m_step(self, network: EvolvedTorchNetwork, optimiser: Any, pace: float) -> bool:
        """One training step of all networks in a group on the same scenes."""
        try:
            torch, plan, began = self.__m_torch, self.__m_plan, time.perf_counter()
            features, labels, targets = self.__m_split("train")
            pick = torch.randperm(features.shape[0])[: int(plan.m_get("scenes"))]
            hops, device = features.shape[1], self.__m_device
            excerpt = NetworkGroups.s_Excerpt(hops, plan.m_get("excerpt"))
            begin = int(torch.randint(0, hops - excerpt + 1, (1,)))
            part = slice(begin, begin + excerpt)
            scenes = features[pick, : part.stop].to(device).float()
            heard = scenes[:, part]
            heard = heard + plan.m_get("variation") * torch.randn_like(heard[:, :1])
            for group in optimiser.param_groups:
                group["lr"] = pace
            answers = network.m_forward(heard)
            losses = Formant_Losses(
                torch, self.__m_rating, answers, labels[pick, part].to(device),
                targets[pick].to(device), False,
            )
            weight = plan.m_get("imitation") * (1.0 - self.__m_progress())
            if self.__m_teacher is not None and weight > 0.0:
                wanted = self.__m_teacher.m_answers(scenes)[:, part]
                away = (answers - wanted)[:, :, K.BURN_IN_HOPS :, : N.BAND_FIRST]  # no bands
                losses = losses + weight * (away**2).mean(dim=(1, 2, 3))
            losses = losses + network.m_job_loss(
                labels[pick, part].to(device), plan.m_get("trait_jobs") / 100.0)
            optimiser.zero_grad()
            losses.sum().backward()
            network.m_clip_gradients()
            optimiser.step()
            kept = network.m_keep_limits()
            if device == "cuda":
                torch.cuda.synchronize()
                self.__m_governor.m_rest(time.perf_counter() - began)
            return kept
        except Exception:
            raise
        finally:
            pass

    def __m_judge(
        self, network: EvolvedTorchNetwork, scenes: tuple[Any, ...]
    ) -> tuple[list[float], Any]:
        """Return each network's loss by the rating, and its answers."""
        try:
            (features, labels, targets), began = scenes, time.perf_counter()
            with self.__m_torch.no_grad():
                answers = network.m_forward(features.float())
                losses = Formant_Losses(self.__m_torch, self.__m_rating, answers, labels,
                                        targets, True)
            sizes = network.m_get_sizes()
            cuts = [self.__m_rating.m_size_cut(**size) for size in sizes]
            found = [
                value + cut if np.isfinite(value) else 1e9
                for value, cut in zip(losses.tolist(), cuts, strict=True)
            ]
            if features.device.type == "cuda":
                self.__m_governor.m_rest(time.perf_counter() - began)
            return Hybrid_Gap(self.__m_rating, sizes, answers, scenes, found), answers
        except Exception:
            raise
        finally:
            pass

    def __m_record(
        self, finalists: list[Any], batch_loss: float, steps: int, began: float,
        pruner: NetworkPruner | None = None,
    ) -> bool:
        """Judge the leaders on the dev scenes; keep the best network and one history line.

        In the final training the pruner decides, and the error may hardly rise; a refused
        version leaves no trace.
        """
        try:
            dev, inputs = self.__m_split("dev"), NetworkShape.s_Inputs()
            network = EvolvedTorchNetwork(self.__m_torch, finalists, inputs, dev[0].device)
            losses, answers = self.__m_judge(network, dev)
            place = Hybrid_Choose(losses, finalists)
            winner, loss = finalists[place], losses[place]
            outputs, labels = answers[place].cpu().numpy(), dev[1].cpu().numpy()
            facts = Rating_Measure(outputs, labels, dev[2].cpu().numpy(), self.__m_rating)
            facts.update(Population_Size(winner), floor=self.__m_rating.m_floor)
            facts.update(network.m_job_facts(dev[1], place))
            size = f"{facts['neurons']} neurons, {facts['links']} links"
            if pruner is not None:
                # the rating does not see when the opening level moves or a kind gets lost
                close = loss <= self.__m_lowest * (1.0 + NEARLY)
                if not pruner.m_offer(winner, self.__m_rating.m_quality(facts) if close else 0.0):
                    print(f"refused: {size}, dev loss {loss:.4f}", flush=True)
                    return self.__m_tell("running")
                self.__m_generation += 1
            self.__m_lowest = min(self.__m_lowest, loss)
            # the front runner is the best rated network, never one that only has a lower error
            known = self.__m_rating.m_worth(self.__m_facts) if self.__m_facts else -1.0
            if (self.__m_rating.m_worth(facts), -loss) > (known, -self.__m_best[0]):
                self.__m_best, self.__m_facts = (loss, winner), facts
                if self.__m_data is None:
                    raise RuntimeError("no scenes were loaded")
                Hybrid_Store(self.__m_folder, winner, self.__m_data.m_scale, loss, {
                    "seed": self.__m_seed, "generations": self.__m_generation}, facts)
                self.__m_link.m_write_status(facts=facts)
            self.__m_link.m_save_winner(self.__m_generation - 1, winner)
            record = {
                "generation": self.__m_generation - 1, "batch_loss": batch_loss, "dev_loss": loss,
                "best_dev_loss": self.__m_best[0], "dev_auc": TrainingRating.s_Opening(facts),
                "nodes": len(winner.nodes), "links": facts["links"], "facts": self.__m_facts,
                "layers": LayerDepthBuilder.s_Depth(winner),
                "steps": steps, "seconds": round(self.__m_trained - began, 1),
                "liked": self.__m_likes.m_is_family(winner.key),
            }
            Hybrid_Write(self.__m_folder / self.HISTORY, record, self.__m_generation, size)
            return self.__m_tell("running")
        except Exception:
            raise
        finally:
            pass

    def __m_finish(self) -> bool:
        """Train the winner alone and make it smaller, step by step, until the time is up."""
        try:
            budget = 60.0 * self.__m_plan.m_get("minutes")
            length = budget * self.__m_plan.m_get("final_share") / 100.0
            length = min(length, budget - self.__m_trained)
            if length <= 0.0 or self.__m_best[1] is None:
                return False
            pruner = NetworkPruner(self.__m_best[1], self.__m_plan.m_get("prune_loss"))
            pruner.m_start_from(self.__m_rating.m_quality(self.__m_facts))
            self.__m_lowest = self.__m_best[0]  # versions keep to the champion's own error
            end, part, made = self.__m_trained + length, length / self.FINAL_PARTS, 0
            watch, before = self.__m_watch, self.__m_generation
            while self.__m_trained < end or (watch is not None and watch.m_holds()):
                left = end - self.__m_trained
                self.__m_tune(pruner, min(left, part) if left > 0.0 else part)
                made += 1  # every part counts like a generation
                if self.__m_stopped or self.__m_is_enough(before + made):
                    return not self.__m_stopped
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_tune(self, pruner: NetworkPruner, length: float) -> int:
        """Train the pruner's next version alone for a while and let it be judged."""
        try:
            RunActivity.s_Say("training the winner alone and cutting it")
            first, version = self.__m_trained, pruner.m_next()
            start, inputs = 0.5 * self.__m_plan.m_get("learning_rate"), NetworkShape.s_Inputs()
            network = EvolvedTorchNetwork(self.__m_torch, [version], inputs, self.__m_device)
            optimiser = self.__m_torch.optim.AdamW(
                network.m_get_parameters(), weight_decay=self.DECAY)
            step = 0
            while self.__m_trained - first < length:
                began = time.time()
                used = (self.__m_trained - first) / length
                self.__m_step(network, optimiser, Formant_Pace(start, step, used))
                step += 1
                self.__m_trained += time.time() - began
                if self.__m_link.m_obey() < 0.0:
                    self.__m_stopped = True
                    return step
                if time.time() - self.__m_told > self.REPORT_SECONDS:
                    self.__m_tell("running")
            genome = network.m_genome(0)
            genome.fitness = version.fitness
            self.__m_record([genome], self.__m_best[0], step, first, pruner)
            return step
        except Exception:
            raise
        finally:
            pass
