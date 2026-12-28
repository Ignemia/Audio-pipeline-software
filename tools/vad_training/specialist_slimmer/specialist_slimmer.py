"""Evolves the joined network smaller while it keeps nearly all of its quality."""

import json
import pickle
import random
import time
from pathlib import Path
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.app_log import AppLog
from tools.vad_training.answer_effects import AnswerEffects
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.evolved_torch_network import EvolvedTorchNetwork
from tools.vad_training.formant_gradient_trainer.utils import Formant_Losses, Formant_Store_Evolved
from tools.vad_training.formant_tensor_data import FormantTensorData
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.gpu_governor import GpuGovernor
from tools.vad_training.gru_player import GruPlayer
from tools.vad_training.hybrid_breeder import HybridBreeder
from tools.vad_training.layer_depth_builder import LayerDepthBuilder
from tools.vad_training.network_groups import NetworkGroups
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.network_simplifier import NetworkSimplifier
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.population_log import PopulationLog
from tools.vad_training.run_activity import RunActivity
from tools.vad_training.specialist_joiner import SpecialistJoiner
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_rating.utils import Rating_Measure
from tools.vad_training.training_settings import TrainingSettings


class SpecialistSlimmer:
    """Versions lose neurons and links, train to answer like the whole network, and are judged.

    The next versions come from the smallest ones that keep the quality. At the wanted size more
    quality counts instead. The frame of the joined network (SpecialistJoiner) never changes, so a
    detected voice still overrides noise in every version.
    """

    SIZE_LEFT: float = 0.3  # wanted, of the neurons and of the links
    QUALITY_LEFT: float = 0.9  # of what the whole network is better than guessing
    GUESSING: float = 0.5  # rating of a network that only guesses
    VERSIONS: int = 16
    PARENTS: int = 4
    CUT_MOST: float = 0.5
    CUT_LEAST: float = 0.02
    ONLY_NEURONS: float = 0.5  # of the versions lose no other links
    CALMER: float = 0.5  # the cuts, when no version kept the quality
    BOLDER: float = 1.25
    WARM_UP: float = 0.1
    SETTLED: float = 0.1
    REPORT_SECONDS: float = 5.0
    STATE: str = "slimmer.pkl"
    KEYS: int = 1000  # numbers for the versions of one generation

    def __init__(
        self, torch: Any, data: FormantTensorData, rule: TrainingRating, folder: Path,
        teacher: GruPlayer | None = None,
    ) -> None:
        """Bind the scenes, the user's rule and the folder, whose settings say how to train.

        teacher is a GRU to learn from; without one it is the joined network itself.
        """
        try:
            self.__m_torch: Any = torch
            self.__m_data: FormantTensorData = data
            self.__m_rule: TrainingRating = rule
            self.__m_teacher: GruPlayer | None = teacher
            self.__m_folder: Path = Path(folder)
            self.__m_link: EvolutionRunFolder = EvolutionRunFolder(self.__m_folder)
            self.__m_plan: TrainingSettings = TrainingSettings.s_Load(self.__m_folder, "hybrid")
            self.__m_governor: GpuGovernor = GpuGovernor()
            self.__m_dice: random.Random = random.Random(0)
            self.__m_whole: Any = None
            self.__m_size: dict[str, int] = {}
            self.__m_floor: float = 0.0  # of the quality
            self.__m_floors: list[float] = []  # of the opening and of naming each kind
            self.__m_trained: float = 0.0
            self.__m_told: float = 0.0
            self.__m_generation: int = 0
            self.__m_most: float = self.CUT_MOST
        except Exception as exc:
            raise RuntimeError("Failed to initialize SpecialistSlimmer") from exc
        finally:
            pass

    def m_slim(self, joined: Any, minutes: float) -> Any:
        """Return the best small version after so many minutes, or None when stopped before.

        A stopped one goes on from its last generation.
        """
        try:
            budget = 60.0 * minutes
            size = Population_Size(joined)
            self.__m_whole, self.__m_size = joined, {
                name: int(size[name]) for name in ("neurons", "links")}
            pool = self.__m_start()
            self.__m_link.m_write_status(
                state="running", kind="hybrid", budget_seconds=budget, population=self.VERSIONS
            )
            while self.__m_trained < budget:
                began = self.__m_trained
                RunActivity.s_Say(f"testing smaller versions, generation {self.__m_generation + 1}")
                family = self.__m_family([entry["genome"] for entry in pool])
                trained = self.__m_train(family, 1.0 - self.__m_trained / budget)
                if not trained:
                    return None
                judged = [self.m_entry(genome, facts) for genome, facts in
                          zip(trained, self.m_measure(trained), strict=True)]
                self.__m_log(judged)
                fresh = any(self.__m_is_good(entry) for entry in judged[len(pool) :])
                change = self.BOLDER if fresh else self.CALMER
                self.__m_most = min(self.CUT_MOST, max(self.CUT_LEAST, change * self.__m_most))
                pool = self.m_choose([*pool, *judged])
                self.__m_generation += 1
                self.__m_keep(pool, self.__m_trained - began)
            self.__m_link.m_write_status(state="finished")
            return pool[0]["genome"]
        except Exception as exc:
            raise RuntimeError(f"the joined network cannot be made smaller: {exc}") from exc
        finally:
            pass

    def __m_start(self) -> list[dict[str, Any]]:
        """Return the kept versions of a stopped run, or the whole network."""
        try:
            whole = self.m_entry(self.__m_whole, self.m_measure([self.__m_whole])[0])
            self.m_set_floors(whole)
            path = self.__m_folder / self.STATE
            if not path.is_file():
                return [whole]
            state = pickle.loads(path.read_bytes())  # our own file
            self.__m_generation, self.__m_trained = state["generation"], state["trained"]
            self.__m_most = state["most"]
            self.__m_dice = random.Random(self.__m_generation)
            return list(state["pool"])
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_GoOn(before: Path, folder: Path) -> bool:
        """Let a new run begin with the versions an ended one had; it has its whole time again."""
        try:
            path, own = Path(before) / SpecialistSlimmer.STATE, Path(folder)
            if not path.is_file() or (own / SpecialistSlimmer.STATE).is_file():
                return False
            state = {**pickle.loads(path.read_bytes()), "trained": 0.0}  # our own file
            own.mkdir(parents=True, exist_ok=True)
            EvolutionRunFolder.s_Write(own / SpecialistSlimmer.STATE, pickle.dumps(state))
            return True
        except Exception as exc:
            raise ValueError(f"the smaller versions cannot go on: {exc}") from exc
        finally:
            pass

    def m_set_floors(self, whole: dict[str, Any]) -> bool:
        """Bind what a smaller version must keep: the quality, the opening and every kind's name.

        The quality alone would hide a loss in one of them, because the others or the smaller size
        make up for it.
        """
        try:
            self.__m_floor = self.s_Floor(whole["quality"])
            shares = self.s_Shares(whole["facts"])
            self.__m_floors = [0.0 if share is None else self.s_Floor(share) for share in shares]
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Shares(facts: dict[str, Any]) -> list[float | None]:
        """Return how well a network opens and names each kind; 0.5 is guessing."""
        try:
            return [TrainingRating.s_Opening(facts), *facts["kinds"]]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Floor(quality: float) -> float:
        """Return the lowest quality a smaller version may have, never more than the whole has."""
        try:
            guessing = SpecialistSlimmer.GUESSING
            kept = guessing + SpecialistSlimmer.QUALITY_LEFT * (quality - guessing)
            return min(quality, kept)
        except Exception:
            raise
        finally:
            pass

    def m_entry(self, genome: Any, facts: dict[str, Any]) -> dict[str, Any]:
        """Return a version with its quality and the larger one of its two sizes, as shares."""
        try:
            size = Population_Size(genome)
            share = max(size[name] / max(1, whole) for name, whole in self.__m_size.items())
            return {"genome": genome, "facts": {**facts, **size}, "share": share,
                    "quality": self.__m_rule.m_quality(facts)}
        except Exception:
            raise
        finally:
            pass

    def __m_is_good(self, entry: dict[str, Any]) -> bool:
        """True for a version that keeps the quality and does every single task well enough."""
        try:
            tasks = zip(self.s_Shares(entry["facts"]), self.__m_floors, strict=True)
            able = all(share is None or share >= least for share, least in tasks)
            return bool(able and entry["quality"] >= self.__m_floor)
        except Exception:
            raise
        finally:
            pass

    def m_choose(self, entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Return the versions to go on with, best first; the whole network is always good."""
        try:
            good = [entry for entry in entries if self.__m_is_good(entry)]
            good.sort(key=lambda entry: (max(self.SIZE_LEFT, entry["share"]), -entry["quality"]))
            # a version that was trained on without a change must not fill the places
            different: dict[tuple[float, float], dict[str, Any]] = {}
            for entry in good:
                different.setdefault((entry["share"], entry["quality"]), entry)
            return list(different.values())[: self.PARENTS]
        except Exception:
            raise
        finally:
            pass

    def __m_log(self, judged: list[dict[str, Any]]) -> bool:
        """Keep every version of this generation for the window."""
        try:
            for entry in judged:
                entry["genome"].fitness = entry["quality"] - 1.0
            members = [entry["genome"] for entry in judged]
            return PopulationLog(self.__m_folder).m_write(self.__m_generation, members, {
                "parents": {genome.key: getattr(genome, "parents", ()) for genome in members},
                "score": {entry["genome"].key: entry["quality"] for entry in judged},
            })
        except Exception:
            raise
        finally:
            pass

    def __m_family(self, parents: list[Any]) -> list[Any]:
        """Return the parents, which train on, and smaller versions of them."""
        try:
            family = [HybridBreeder.s_Copy(parent) for parent in parents]
            scenes, device = self.__m_data.m_get("train")[0], self.__m_data.m_device
            effects = [AnswerEffects(self.__m_torch, parent, scenes, device) for parent in parents]
            while len(family) < self.VERSIONS:
                neurons, links = (
                    self.__m_dice.uniform(self.CUT_LEAST, self.__m_most) for _ in range(2)
                )
                if self.__m_dice.random() < self.ONLY_NEURONS:  # their links go with them
                    links = 0.0
                known = effects[len(family) % len(effects)]
                child = self.s_Smaller(known, self.__m_whole, neurons, links)
                parent = parents[len(family) % len(effects)].key
                child.key = self.KEYS * (self.__m_generation + 1) + len(family)
                child.parents = (parent,)
                family.append(child)
            return family
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Smaller(effects: AnswerEffects, whole: Any, neurons: float, links: float) -> Any:
        """Return a copy without what its answers miss least; the frame of whole stays."""
        try:
            fixed, asked = SpecialistJoiner.s_Frame(whole)
            child = effects.m_smaller(neurons, links, fixed, asked)
            NetworkSimplifier.s_DropUnheard(child)
            return SpecialistJoiner.s_Restore(child, whole)
        except Exception as exc:
            raise ValueError(f"no smaller version: {exc}") from exc
        finally:
            pass

    def __m_train(self, family: list[Any], calm: float) -> list[Any]:
        """Train all versions side by side for the set time; empty after a stop."""
        try:
            torch, plan = self.__m_torch, self.__m_plan
            features, labels, targets = self.__m_data.m_get("train")
            device = self.__m_data.m_device
            hops = NetworkGroups.s_Excerpt(features.shape[1], plan.m_get("excerpt"))
            step = (int(plan.m_get("scenes")), hops)
            fixed, _ = SpecialistJoiner.s_Frame(self.__m_whole)
            teacher = EvolvedTorchNetwork(torch, [self.__m_whole], NetworkShape.s_Inputs(), device)
            groups, made = NetworkGroups(torch, NetworkShape.s_Inputs(), device), []
            for network in groups.m_groups(
                family, int(plan.m_get("group")), step, plan.m_get("step_memory")
            ):
                network.m_freeze(fixed)
                optimiser = torch.optim.AdamW(network.m_get_parameters(), weight_decay=0.0)
                limit, used = plan.m_get("train_seconds"), 0.0
                while used < limit:
                    began, share = time.time(), used / limit
                    pace = min(1.0, (share + 0.01) / self.WARM_UP)
                    pace *= (1.0 - (1.0 - self.SETTLED) * share) * (0.3 + 0.7 * calm)
                    for group in optimiser.param_groups:
                        group["lr"] = plan.m_get("learning_rate") * pace
                    pick = torch.randperm(features.shape[0])[: step[0]]
                    first = int(torch.randint(0, features.shape[1] - hops + 1, (1,)))
                    part = slice(first, first + hops)
                    heard = features[pick, part].to(device).float()
                    answers = network.m_forward(heard)
                    with torch.no_grad():
                        wanted = (teacher.m_forward(heard) if self.__m_teacher is None
                                  else self.__m_teacher.m_answers(heard))
                    losses = Formant_Losses(
                        torch, self.__m_rule, answers, labels[pick, part].to(device),
                        targets[pick].to(device), False,
                    )
                    away = (answers - wanted)[:, :, K.BURN_IN_HOPS :, : N.BAND_FIRST]
                    losses = losses + plan.m_get("imitation") * (away**2).mean(dim=(1, 2, 3))
                    optimiser.zero_grad()
                    losses.sum().backward()
                    network.m_clip_gradients()
                    optimiser.step()
                    network.m_keep_limits()
                    if device == "cuda":
                        torch.cuda.synchronize()
                        self.__m_governor.m_rest(time.time() - began)
                    used += time.time() - began
                    if self.__m_link.m_obey() < 0.0:
                        return []
                    self.__m_tell(used)
                self.__m_trained += used
                made += [SpecialistJoiner.s_Restore(network.m_genome(index), self.__m_whole)
                         for index in range(network.m_get_count())]
            return made
        except Exception:
            raise
        finally:
            pass

    def __m_tell(self, used: float) -> bool:
        """Write the status the window shows, every few seconds."""
        try:
            if time.time() - self.__m_told < self.REPORT_SECONDS:
                return False
            self.__m_told = time.time()
            return self.__m_link.m_write_status(
                state="running", generation=self.__m_generation,
                trained_seconds=round(self.__m_trained + used, 1),
            )
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_measure(self, genomes: list[Any]) -> list[dict[str, Any]]:
        """Return the rating's measurements on the dev scenes, for networks of any size."""
        try:
            torch, (features, labels, targets) = self.__m_torch, self.__m_data.m_get("dev")
            kinds, wanted = labels.cpu().numpy(), targets.cpu().numpy()
            network = EvolvedTorchNetwork(torch, genomes, NetworkShape.s_Inputs(), features.device)
            with torch.no_grad():
                answers = network.m_forward(features.float()).cpu().numpy()
            return [Rating_Measure(outputs, kinds, wanted) for outputs in answers]
        except Exception as exc:
            raise ValueError(f"versions cannot be measured: {exc}") from exc
        finally:
            pass

    def __m_keep(self, pool: list[dict[str, Any]], seconds: float) -> bool:
        """Save the versions to go on with, the best one as the run's network, and a record."""
        try:
            state = {"generation": self.__m_generation, "trained": self.__m_trained,
                     "most": self.__m_most, "pool": pool}
            EvolutionRunFolder.s_Write(self.__m_folder / self.STATE, pickle.dumps(state))
            best, facts = pool[0], pool[0]["facts"]
            loss, opening = 1.0 - best["quality"], TrainingRating.s_Opening(facts)
            depth = LayerDepthBuilder.s_Depth(best["genome"])
            note = {"kind": "hybrid", "generations": self.__m_generation, "dev_auc": opening,
                    "hidden_layers": depth}
            Formant_Store_Evolved(
                self.__m_folder, best["genome"], self.__m_data.m_scale, loss, note
            )
            self.__m_link.m_save_winner(self.__m_generation - 1, best["genome"])
            record = {"generation": self.__m_generation - 1, "batch_loss": loss, "dev_loss": loss,
                      "best_dev_loss": loss, "dev_auc": opening, "links": facts["links"],
                      "nodes": len(best["genome"].nodes), "layers": depth,
                      "seconds": round(seconds, 1), "liked": False}
            history = self.__m_folder / EvolutionRunStore.HISTORY_FILE
            with open(history, "a", encoding="utf-8") as handle:
                handle.write(json.dumps(record) + "\n")
            print(f"generation {self.__m_generation:3d}  {best['share']:.0%} of the size  quality "
                  f"{best['quality']:.4f} (at least {self.__m_floor:.4f})  "
                  f"{facts['neurons']} neurons, {facts['links']} links", flush=True)
            return self.__m_link.m_write_status(
                state="running", facts=facts, generation=self.__m_generation,
                trained_seconds=round(self.__m_trained, 1), share=round(best["share"], 4),
            )
        except Exception:
            raise
        finally:
            pass
