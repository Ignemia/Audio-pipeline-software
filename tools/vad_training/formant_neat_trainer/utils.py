"""NEAT settings, dev measurements and model files scoped to FormantNeatTrainer."""

import json
from pathlib import Path
from typing import Any

import numpy as np
from scipy.stats import rankdata

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from src.dsp_nodes.formant_vad import SpeechNetworkWeights
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_settings import TrainingSettings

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
conn_add_prob = 0.35
conn_delete_prob = 0.04
enabled_default = True
enabled_mutate_rate = 0.01
enabled_rate_to_false_add = 0.0
enabled_rate_to_true_add = 0.0
feed_forward = False
initial_connection = full_direct
node_add_prob = 0.15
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
weight_mutate_power = 0.4
weight_mutate_rate = 0.2
weight_replace_rate = 0.01

[DefaultSpeciesSet]
compatibility_threshold = 3.0

[DefaultStagnation]
species_fitness_func = max
max_stagnation = 200
species_elitism = 3

[GuidedReproduction]
elitism = 5
survival_threshold = 0.1
min_species_size = 4
"""


def Formant_Write_Settings(path: Path, population: int) -> Path:
    """Write the NEAT settings file of one run."""
    try:
        path.write_text(
            NEAT_SETTINGS.format(
                population=population,
                hidden=K.NEAT_HIDDEN_START,
                inputs=K.BAND_COUNT,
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
        config.reproduction_config.survival_threshold = settings.m_get("survivors") / 100.0
        config.reproduction_config.elitism = int(settings.m_get("elites"))
        config.reproduction_config.liked_share = settings.m_get("liked_share") / 100.0
        config.reproduction_config.liked_keep = int(settings.m_get("liked_keep"))
        genes = config.genome_config
        genes.weight_mutate_rate = settings.m_get("weight_rate") / 100.0
        genes.weight_mutate_power = settings.m_get("weight_step")
        genes.conn_add_prob = settings.m_get("add_link") / 100.0
        genes.node_add_prob = settings.m_get("add_neuron") / 100.0
        K.HIGH_FORMANT_ON_PROBABILITY = settings.m_get("high_formant") / 100.0
        return True
    except Exception as exc:
        raise ValueError(f"settings cannot be used: {exc}") from exc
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
    """Return how well output 0 ranks speech hops above the others (1.0 perfect)."""
    try:
        score = outputs[:, K.BURN_IN_HOPS :, 0].ravel()
        truth = labels[:, K.BURN_IN_HOPS :].ravel()
        positives = int(truth.sum())
        if positives == 0 or positives == truth.shape[0]:
            return float("nan")
        ranks = rankdata(score)
        above = ranks[truth].sum() - positives * (positives + 1) / 2
        return float(above / (positives * (truth.shape[0] - positives)))
    except Exception:
        return float("nan")
    finally:
        pass


def Formant_Write_Model(path: Path, weights: SpeechNetworkWeights, note: dict[str, Any]) -> Path:
    """Write a model file the app can load."""
    try:
        document = {
            N.KEY_SCHEMA: N.SCHEMA_VERSION,
            N.KEY_METADATA: {key: str(value) for key, value in note.items()},
            N.KEY_NETWORKS: {N.MAIN_NETWORK: weights.m_to_dict()},
        }
        path.write_text(json.dumps(document), encoding="utf-8")
        return path
    except Exception as exc:
        raise RuntimeError(f"cannot write model: {exc}") from exc
    finally:
        pass
