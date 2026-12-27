"""Training of small copies on a GRU's answers, scoped to ChampionTranslator."""

import random
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.evolved_torch_network import EvolvedTorchNetwork
from tools.vad_training.formant_neat_trainer.utils import (
    Formant_Guided_Type,
    Formant_Write_Settings,
)
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.gpu_governor import GpuGovernor
from tools.vad_training.gru_player import GruPlayer
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.round_clock import RoundClock
from tools.vad_training.teacher_rating import TeacherRating
from tools.vad_training.teacher_rating.utils import Teacher_Losses
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_settings import TrainingSettings

SCENES: int = 64
EXCERPT_HOPS: int = 150
RATE: float = 0.0078125
IMITATION: float = 2.0
VARIATION: float = 0.09375
WARM_UP_STEPS: int = 20
JOBS: float = TrainingSettings("gru").m_get("trait_jobs") / 100.0  # of the trait neurons


def Translator_Pattern(folder: Path) -> Any:
    """Return any NEAT network: it lends its genes."""
    try:
        neat = TorchModuleHost().m_require("neat")
        genomes = TorchModuleHost().m_require("tools.vad_training.formant_genome")
        config = neat.Config(
            genomes.FormantGenome, Formant_Guided_Type(), neat.DefaultSpeciesSet,
            neat.DefaultStagnation, str(Formant_Write_Settings(folder / "neat.cfg", 20)),
        )
        return next(iter(neat.Population(config).population.values()))
    except Exception:
        raise
    finally:
        pass


def Translator_Variants(
    units: int, layers: int, values: dict[str, float]
) -> list[tuple[int, int]]:
    """Return units per layer and links of the versions to try, spread over the set sizes.

    The order mixes small and large ones, so that a search cut short has seen all sizes.
    """
    try:
        dice, found = random.Random(0), []
        least, most = sorted(
            max(1, min(units, int(values[name]) // layers))
            for name in (RoundClock.NEURONS_MIN, RoundClock.NEURONS_MAX)
        )
        few, many = sorted((values[RoundClock.LINKS_MIN], values[RoundClock.LINKS_MAX]))
        for _ in range(int(values[RoundClock.VERSIONS])):
            links = round(few * (many / few) ** dice.random())
            found.append((dice.randint(least, most), links))
        return list(dict.fromkeys(found))
    except Exception as exc:
        raise ValueError(f"no sizes: {exc}") from exc
    finally:
        pass


def Translator_Exercise(
    torch: Any, family: list[Any], teacher: GruPlayer, scenes: tuple[Any, Any, Any],
    rule: TeacherRating, seconds: float, falling: bool, go_on: Callable[[], bool],
) -> tuple[list[Any], int] | None:
    """Train copies side by side; returns them and the number of steps, None when told to stop."""
    try:
        features, labels = scenes[:2]
        network = EvolvedTorchNetwork(torch, family, NetworkShape.s_Inputs(), features.device)
        optimiser = torch.optim.AdamW(network.m_get_parameters(), weight_decay=0.0)
        hops = features.shape[1]
        told = N.OPEN + 1 if rule.m_is_specialist() else N.BAND_FIRST  # not the bands
        excerpt, steps, began = min(hops, EXCERPT_HOPS), 0, time.time()
        governor = GpuGovernor()
        while not steps or time.time() - began < seconds:
            used, started = min(1.0, (time.time() - began) / seconds), time.perf_counter()
            for group in optimiser.param_groups:
                group["lr"] = RATE * min(1.0, (steps + 1) / WARM_UP_STEPS) * (
                    1.0 - 0.95 * used if falling else 1.0
                )
            pick = torch.randperm(features.shape[0])[:SCENES].to(features.device)
            first = int(torch.randint(0, hops - excerpt + 1, (1,)))
            part = slice(first, first + excerpt)
            heard = features[pick, : part.stop].float()
            heard = heard + VARIATION * torch.randn_like(heard[:, :1])
            wanted = teacher.m_answers(heard)[:, part]
            answers = network.m_forward(heard[:, part])
            losses = Teacher_Losses(torch, rule, answers, labels[pick, part], False)
            away = (answers - wanted)[:, :, K.BURN_IN_HOPS :, :told]
            losses = losses + IMITATION * (away**2).mean(dim=(1, 2, 3))
            losses = losses + network.m_job_loss(labels[pick, part], JOBS)
            optimiser.zero_grad()
            losses.sum().backward()
            network.m_clip_gradients()
            optimiser.step()
            network.m_keep_limits()
            steps += 1
            if features.device.type == "cuda":
                torch.cuda.synchronize()
                governor.m_rest(time.perf_counter() - started)
            if not go_on():
                return None
        return [network.m_genome(index) for index in range(len(family))], steps
    except Exception as exc:
        raise RuntimeError(f"copies cannot be trained: {exc}") from exc
    finally:
        pass
