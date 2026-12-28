"""NEAT settings, dev measurements and model files scoped to FormantNeatTrainer."""

import copy
import json
import pickle
import random
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from src.dsp_nodes.formant_vad import SpeechNetworkWeights
from tools.app_log import AppLog
from tools.vad_training.batch_log import BatchLog
from tools.vad_training.champion_seeder import ChampionSeeder
from tools.vad_training.champion_seeder.utils import Champion_Vary
from tools.vad_training.chance_breeder import ChanceBreeder
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.generation_leader import GenerationLeader
from tools.vad_training.growth_surge import GrowthSurge
from tools.vad_training.liked_network import LikedNetwork
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.pair_breeder import PairBreeder
from tools.vad_training.population_evaluator import PopulationEvaluator
from tools.vad_training.population_evaluator.utils import Population_Outliers, Population_Size
from tools.vad_training.population_log import PopulationLog
from tools.vad_training.round_founders import RoundFounders
from tools.vad_training.round_parents import RoundParents
from tools.vad_training.run_activity import RunActivity
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_rating.utils import Rating_Apart, Rating_Measure
from tools.vad_training.training_settings import TrainingSettings

SCORED: int = 128  # networks of a generation, the best ones, that get a final score
SCORED_SCENES: int = 128  # for that
SCORED_AT_ONCE: int = 64

NEAT_SETTINGS: str = """
[NEAT]
fitness_criterion = max
fitness_threshold = 1e9
no_fitness_termination = True
pop_size = {population}
reset_on_extinction = True

[FormantGenome]
activation_default = tanh
activation_mutate_rate = 0.0
activation_options = tanh
aggregation_default = sum
aggregation_mutate_rate = 0.0
aggregation_options = sum
bias_init_mean = 0.0
bias_init_stdev = 0.5
bias_init_type = gaussian
bias_max_value = 6.0
bias_min_value = -6.0
bias_mutate_power = 0.4
bias_mutate_rate = 0.2
bias_replace_rate = 0.03
response_init_mean = 1.0
response_init_stdev = 0.0
response_init_type = gaussian
response_max_value = 1.0
response_min_value = 1.0
response_mutate_power = 0.0
response_mutate_rate = 0.0
response_replace_rate = 0.0
time_constant_init_mean = 3.0
time_constant_init_stdev = 2.0
time_constant_init_type = gaussian
time_constant_max_value = 60.0
time_constant_min_value = 1.0
time_constant_mutate_power = 2.0
time_constant_mutate_rate = 0.15
time_constant_replace_rate = 0.02
compatibility_disjoint_coefficient = 1.0
compatibility_weight_coefficient = 0.5
compatibility_excess_coefficient = auto
compatibility_enable_penalty = 0.0
compatibility_include_node_genes = True
conn_add_prob = 0.32
conn_delete_prob = 0.04
enabled_default = True
enabled_mutate_rate = 0.01
enabled_rate_to_false_add = 0.0
enabled_rate_to_true_add = 0.0
feed_forward = False
initial_connection = full_direct
node_add_prob = 0.16
node_delete_prob = 0.02
num_hidden = {hidden}
num_inputs = {inputs}
num_outputs = {outputs}
single_structural_mutation = False
structural_mutation_surer = default
weight_init_mean = 0.0
weight_init_stdev = 0.5
weight_init_type = gaussian
weight_max_value = 8.0
weight_min_value = -8.0
weight_mutate_power = 0.375
weight_mutate_rate = 0.24
weight_replace_rate = 0.01

[DefaultSpeciesSet]
compatibility_threshold = 3.0

[DefaultStagnation]
species_fitness_func = max
max_stagnation = 200
species_elitism = 3

[GuidedReproduction]
elitism = 6
survival_threshold = 0.12
min_species_size = 4
"""


def Formant_Write_Settings(path: Path, population: int) -> Path:
    """Write the NEAT settings file of one run."""
    try:
        path.write_text(
            NEAT_SETTINGS.format(
                population=population,
                hidden=K.NEAT_HIDDEN_LEAST,
                inputs=NetworkShape.s_Inputs(),
                outputs=N.OUTPUT_COUNT,
            ),
            encoding="utf-8",
        )
        return path
    except Exception as exc:
        raise RuntimeError(f"cannot write NEAT settings: {exc}") from exc
    finally:
        pass


def Formant_Apply_Settings(config: Any, settings: TrainingSettings) -> bool:
    """Put a run's settings into neat-python's own configuration; works between generations."""
    try:
        config.pop_size = int(settings.m_get("population"))
        setattr(config.reproduction_config, ChanceBreeder.ADVANTAGE, settings.m_get("advantage"))
        config.reproduction_config.elitism = int(settings.m_get("elites"))
        config.reproduction_config.liked_share = settings.m_get("liked_share") / 100.0
        config.reproduction_config.liked_keep = int(settings.m_get("liked_keep"))
        config.reproduction_config.random_share = settings.m_get("random_share") / 100.0
        genes = config.genome_config
        genes.weight_mutate_rate = settings.m_get("weight_rate") / 100.0
        genes.weight_mutate_power = settings.m_get("weight_step")
        genes.conn_add_prob = settings.m_get("add_link") / 100.0
        genes.node_add_prob = settings.m_get("add_neuron") / 100.0
        genes.conn_delete_prob = settings.m_get("remove_link") / 100.0
        genes.node_delete_prob = settings.m_get("remove_neuron") / 100.0
        genes.gate_add_prob = settings.m_get("gate_links") / 100.0
        genes.new_neurons = int(settings.m_get("new_at_once"))
        config.reproduction_config.growth = {
            name: settings.m_get(name) for name in GrowthSurge.NAMES
        }
        K.HIGH_FORMANT_ON_PROBABILITY = settings.m_get("high_formant") / 100.0
        return True
    except Exception as exc:
        raise ValueError(f"settings cannot be used: {exc}") from exc
    finally:
        pass


def Formant_Found(
    population: Any, folder: Path, settings: TrainingSettings, judge: tuple[Any, ...] = (),
) -> int:
    """Put the networks of the last round into a new population; returns how many.

    They replace random small networks, which fill all other places. The best network of all
    runs, if any is known yet, joins them. judge is for WinnerArchive.m_rank.
    """
    try:
        parents, breeding = RoundParents.s_Load(folder), population.reproduction
        genes, tracker = population.config.genome_config, breeding.innovation_tracker
        noise = np.random.default_rng(random.getrandbits(32))
        step = settings.m_get("seed_step") / 100.0

        def Renewed(genome: Any, names: dict[int, int]) -> Any:
            """Copy a network and number it for this run."""
            child = copy.deepcopy(genome)
            PairBreeder.s_Renumber(child, names, genes, tracker)
            return child

        def Mutated(genome: Any) -> Any:
            """Change values and, by NEAT's own rules, the shape."""
            child = copy.deepcopy(genome)
            Champion_Vary(child, step, noise)
            child.mutate(genes)
            return child

        if parents.m_archive is not None:
            parents.m_best = parents.m_archive.m_rank(judge)
        parents.m_renew(Renewed)
        founders = RoundFounders(
            lambda first, second: PairBreeder.s_Cross(first, second, tracker), Mutated,
            copy.deepcopy, random.Random(random.getrandbits(32)),
        ).m_build(parents, len(population.population))
        keys = sorted(population.population)
        for key, (genome, original) in zip(keys, founders, strict=False):
            genome.key, genome.fitness = key, None
            population.population[key] = genome
            if original is None:
                continue
            breeding.m_found(genome, ChampionSeeder.PROTECTED)
            if any(original is like for like in parents.m_likes):
                breeding.m_likes.m_like(LikedNetwork(genome, "last round"), genome)
        config, everyone = population.config, population.population
        spare = keys[len(founders) :] or keys[::-1]
        breeding.m_leaders.m_breed(breeding, genes, everyone, list(spare), {})
        breeding.m_randoms.m_start(set(keys[len(founders) :]) & set(everyone))
        population.species = config.species_set_type(
            config.species_set_config, population.reporters
        )
        population.species.speciate(config, population.population, 0)
        print(f"{len(founders)} networks come from earlier ones, others are random", flush=True)
        return len(founders)
    except Exception as exc:
        raise ValueError(f"the first generation cannot be built: {exc}") from exc
    finally:
        pass


def Formant_Deal(dice: np.random.Generator, members: int, count: int) -> list[np.ndarray]:
    """Split a complete generation into batches, only by chance: no network has a place of its own.

    Returns the places of the members of every batch; the sizes differ by one at most.
    """
    try:
        if not 1 <= count <= members:
            raise ValueError(f"{members} networks in {count} batches")
        order = dice.permutation(members)
        return [order[start::count] for start in range(count)]
    except Exception as exc:
        raise ValueError(f"candidates cannot be dealt: {exc}") from exc
    finally:
        pass


def Formant_Errors(
    evaluator: PopulationEvaluator, members: list[Any], groups: list[np.ndarray],
    batches: list[tuple[np.ndarray, np.ndarray, np.ndarray]],
    link: EvolutionRunFolder | None = None, cuts: np.ndarray | None = None,
) -> np.ndarray:
    """Return the error of every candidate on the scenes of its batch.

    With the run's folder the window learns how far it is and which network leads. cuts are what
    the sizes cost: with them the errors come without, and only the window gets both together.
    """
    try:
        evaluator.m_sized = cuts is None
        errors, large = np.zeros(len(members)), Population_Outliers(members)
        began, leader, log = time.perf_counter(), None, None
        if link is not None:
            number = int(link.m_read_status().get("generation", 0))
            leader, log = GenerationLeader(link, number, len(members)), BatchLog(
                link.m_path, number)
        for done, (group, batch) in enumerate(zip(groups, batches, strict=True)):
            RunActivity.s_Say(f"testing batch {done + 1} of {len(groups)}")
            if link is not None:
                pace = (time.perf_counter() - began) / max(1, done)
                link.m_write_status(tested=done, batch_seconds=round(pace, 1))
            for part in (group[~large[group]], group[large[group]]):
                if not part.size:
                    continue
                if not evaluator.m_compile([members[index] for index in part]):
                    raise RuntimeError("population could not be compiled")
                errors[part] = evaluator.m_evaluate(*batch)
            lost = errors[group] >= evaluator.INVALID_LOSS  # all of one part were unusable
            if lost.any() and not lost.all():
                worst = errors[group[~lost]].max()
                errors[group[lost]] = worst + evaluator.INVALID_MARGIN
            if leader is not None and log is not None:
                part = [members[index] for index in group]
                told = errors[group] if cuts is None else errors[group] + cuts[group]
                log.m_add(part, told)
                leader.m_add(part, told, True)
        return errors
    except Exception:
        raise
    finally:
        evaluator.m_sized = True


def Formant_Read_Best(folder: Path, runner: str, model: str) -> tuple[tuple[float, Any], float]:
    """Return the front runner of a run that goes on, and its opening score (our own files)."""
    try:
        if not (folder / runner).is_file():
            return (float("inf"), None), 0.0
        best = pickle.loads((folder / runner).read_bytes())
        document = json.loads((folder / model).read_text(encoding="utf-8"))
        return best, float(document[N.KEY_METADATA].get("dev_auc", 0.0))
    except Exception as exc:
        raise ValueError(f"the best network cannot be read: {exc}") from exc
    finally:
        pass


def Formant_Tell(record: dict[str, Any]) -> bool:
    """Write a line about a generation into the log."""
    try:
        AppLog.s_Info("generation", **{key: value for key, value in record.items()
                                       if isinstance(value, bool | int | float | str)})
        print(
            f"generation {int(record['generation']):4d}  batch loss {record['batch_loss']:.3f}  "
            f"dev loss {record['dev_loss']:.3f}  best {record['best_dev_loss']:.3f}  "
            f"nodes {int(record['nodes'])}  {record['seconds']:.1f} s", flush=True)
        return True
    except (KeyError, TypeError, ValueError) as exc:
        return AppLog.s_Expected(exc, False)
    finally:
        pass


def Formant_Scores(
    evaluator: PopulationEvaluator, rating: TrainingRating, genomes: list[Any],
    scenes: tuple[np.ndarray, np.ndarray, np.ndarray],
) -> list[float]:
    """Return the final score of every network on a part of the given training scenes."""
    try:
        features, labels, targets = (part[:SCORED_SCENES] for part in scenes)
        scores: list[float] = []
        for first in range(0, len(genomes), SCORED_AT_ONCE):
            group = genomes[first : first + SCORED_AT_ONCE]
            evaluator.m_compile(group)
            for genome, outputs in zip(group, evaluator.m_outputs(features), strict=True):
                facts = Rating_Measure(outputs, labels, targets, rating)
                scores.append(rating.m_rate({**facts, **Population_Size(genome)}))
        return scores
    except Exception as exc:
        raise ValueError(f"networks cannot be scored: {exc}") from exc
    finally:
        pass


def Formant_Judged(losses: np.ndarray, members: list[Any], placed: list[int]) -> list[int]:
    """Return who is judged on the dev scenes: the 8 lowest errors, then the pushed-in networks.

    The best network of all runs seldom has one of the lowest errors of a generation.
    """
    try:
        order = [int(place) for place in np.argsort(losses)[:8]]
        pushed = [place for place, member in enumerate(members) if member.key in placed]
        return order + [place for place in pushed if place not in order]
    except Exception as exc:
        raise ValueError(f"the judged networks cannot be named: {exc}") from exc
    finally:
        pass


def Formant_Rate_Winners(
    evaluator: PopulationEvaluator, rating: TrainingRating, genomes: list[Any],
    scenes: tuple[np.ndarray, np.ndarray, np.ndarray], floor: dict[str, Any],
) -> list[float]:
    """Return what networks the evaluator already holds are worth, on the dev scenes."""
    try:
        features, labels, targets = scenes
        rated: list[float] = []
        for genome, outputs in zip(genomes, evaluator.m_outputs(features), strict=True):
            facts = Rating_Measure(outputs, labels, targets, rating)
            rated.append(rating.m_worth({**facts, **Population_Size(genome), "floor": floor}))
        return rated
    except Exception as exc:
        raise ValueError(f"winners cannot be rated: {exc}") from exc
    finally:
        pass


def Formant_Look_Back(
    population: Any, parents: list[Any], scores: list[float]
) -> dict[str, dict[int, Any]]:
    """Return what the log keeps besides the errors, by network number."""
    try:
        breeding, marks = population.reproduction, {}
        fresh = set(breeding.m_get_newest())
        for key in population.population:
            mark = PopulationLog.MINE if breeding.m_is_descendant(key) else 0
            mark += PopulationLog.LIKED if breeding.m_likes.m_is_family(key) else 0
            marks[key] = mark + (PopulationLog.FRESH if key in fresh else 0)
        return {
            "score": {genome.key: score for genome, score in zip(parents, scores, strict=True)},
            "parents": breeding.ancestors, "species": population.species.genome_to_species,
            "mark": marks,
        }
    except Exception as exc:
        raise ValueError(f"generation cannot be described: {exc}") from exc
    finally:
        pass


def Formant_Guided_Type() -> Any:
    """Return GuidedReproduction; loaded late because it needs neat-python."""
    try:
        name = "tools.vad_training.guided_reproduction"
        return TorchModuleHost().m_require(name).GuidedReproduction
    except Exception:
        raise
    finally:
        pass


def Formant_Make_Guided(population: Any) -> bool:
    """Let a checkpoint from before manual children existed accept them."""
    try:
        guided, old = Formant_Guided_Type(), population.reproduction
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


def Formant_Band_Targets(bands: np.ndarray) -> np.ndarray:
    """Map (scenes, 5, 2) bands in Hz to (scenes, 10) network targets; NaN stays NaN."""
    try:
        targets = np.full((bands.shape[0], K.FORMANT_LOSS_OUTPUTS), np.nan)
        for formant in range(N.FORMANT_COUNT):
            for part, limits in enumerate((N.BASE_LIMITS_HZ, N.RANGE_LIMITS_HZ)):
                low, high = limits[formant]
                position = np.log(bands[:, formant, part] / low) / np.log(high / low)
                targets[:, 2 * formant + part] = np.clip(2.0 * position - 1.0, -1.0, 1.0)
        return targets
    except Exception as exc:
        raise ValueError(f"bad bands: {exc}") from exc
    finally:
        pass


def Formant_Activation_Auc(outputs: np.ndarray, labels: np.ndarray) -> float:
    """Return how well the first output ranks voices above noise (1.0 perfect).

    Speech, whispers and singing count the same. This is 1 less the rating's opening error.
    """
    try:
        burn = K.BURN_IN_HOPS
        ranks = Rating_Apart(outputs[:, burn:, N.OPEN], labels[:, burn:].astype(np.int8))
        known = [rank for rank in ranks if rank is not None]
        return sum(known) / len(known) if known else float("nan")
    except Exception as exc:
        return AppLog.s_Handled(exc, float("nan"))
    finally:
        pass


def Formant_Write_Model(path: Path, weights: SpeechNetworkWeights, note: dict[str, Any]) -> Path:
    """Write a model file the app can load."""
    try:
        document = {
            N.KEY_SCHEMA: N.SCHEMA_LOOKBACK if weights.m_lookback_ms else N.SCHEMA_VERSION,
            N.KEY_METADATA: {key: str(value) for key, value in note.items()},
            N.KEY_NETWORKS: {N.MAIN_NETWORK: weights.m_to_dict()},
        }
        path.write_text(json.dumps(document), encoding="utf-8")
        return path
    except Exception as exc:
        raise RuntimeError(f"cannot write model: {exc}") from exc
    finally:
        pass


def Formant_Restore(restore: Callable[[str], Any], newest: Path) -> Any:
    """Return the population of a checkpoint, or of an earlier one when it is damaged.

    A checkpoint is damaged when the computer was switched off while it was written.
    """
    try:
        def Number(path: Path) -> int:
            """Return the generation in a checkpoint's name."""
            return int(path.name.split("-")[1])

        files = sorted(newest.parent.glob("checkpoint-*"), key=Number, reverse=True)
        for path in [path for path in files if Number(path) <= Number(newest)]:
            try:
                return restore(str(path))
            except Exception as exc:
                AppLog.s_Failed(exc, f"{path.name} cannot be read, trying an earlier one")
        raise RuntimeError("no checkpoint of this run can be read")
    except Exception:
        raise
    finally:
        pass
