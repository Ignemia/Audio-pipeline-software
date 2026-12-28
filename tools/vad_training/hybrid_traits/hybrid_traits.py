"""The traits of a HYBRID training: built into new networks, searched for and passed on."""

from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.app_log import AppLog
from tools.vad_training.answer_wiring import AnswerWiring
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.run_activity import RunActivity
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.training_settings import TrainingSettings
from tools.vad_training.trait_injector import TraitInjector
from tools.vad_training.trait_pool import TraitPool
from tools.vad_training.trait_store import TraitStore


class HybridTraits:
    """NEAT's trait logic for HYBRID, whose neurons sit in layers and have numbers of their own.

    A runner has one list of traits, so the numbers of NEAT about traits count for HYBRID too.
    adopt numbers the links of networks that got new parts, new_key numbers their neurons.
    """

    def __init__(
        self,
        plan: TrainingSettings,
        folder: Path,
        new_key: Callable[[], int],
        adopt: Callable[[list[Any]], bool],
    ) -> None:
        """Bind a training and whoever numbers its networks."""
        try:
            self.__m_plan: TrainingSettings = plan
            self.__m_folder: Path = Path(folder)
            self.__m_rules: TrainingSettings = self.s_Rules(folder)
            self.__m_adopt: Callable[[list[Any]], bool] = adopt
            self.__m_pool: TraitPool = TraitPool()
            self.__m_genes: Any = SimpleNamespace(  # adopt gives the links their numbers
                get_new_node_key=lambda _: new_key(),
                innovation_tracker=SimpleNamespace(get_innovation_number=lambda *_: 0),
            )
        except Exception as exc:
            raise RuntimeError("Failed to initialize HybridTraits") from exc
        finally:
            pass

    @staticmethod
    def s_Rules(folder: Path) -> TrainingSettings:
        """Return NEAT's numbers: those of the specialists, or those beside a lone training."""
        try:
            for place in (Path(folder), Path(folder).parent):
                try:
                    return TrainingSettings.s_Load(StepFolder(place).m_root, "neat")
                except ValueError:
                    continue  # not a training of a round
            return TrainingSettings.s_Load(Path(folder), "neat")
        except Exception:
            raise
        finally:
            pass

    def m_start(self, family: list[Any]) -> list[Any]:
        """Build the runner's dominant traits into a first population. Return it."""
        try:
            if TraitInjector.s_Start(family, self.__m_genes, self.__m_rules, self.__m_folder):
                self.__m_settle(family)
            return family
        except Exception:
            raise
        finally:
            pass

    def m_look(self, family: list[Any], generation: int) -> int:
        """Search the judged networks of a generation for traits. Return how many are known."""
        try:
            if not family:
                return 0
            RunActivity.s_Say("searching for traits")
            times = NetworkShape.s_Lookback()
            count = self.__m_pool.m_look(
                family,
                np.array([float(getattr(one, "score", 0.0)) for one in family]),
                self.__m_rules,
                generation,
                TraitStore(self.__m_folder, times),
            )
            self.__m_pool.m_save(self.__m_folder, generation, times)
            return count
        except Exception:
            raise
        finally:
            pass

    def m_pass(self, children: list[Any], parents: list[Any], champion: Any = None) -> list[Any]:
        """Give new children the traits of their parents. Return the children.

        Networks that were taken over unchanged, the champion among them, stay as they are.
        """
        try:
            breeder = self.__m_pool.m_breeder(self.__m_genes)
            if breeder is None:
                return children
            known = {one.key: one for one in parents}
            kept = None if champion is None else champion.key
            changed = []
            for child in children:
                if child.key in known or child.key == kept:
                    continue
                found = [known[key] for key in getattr(child, "parents", ()) if key in known]
                if found and breeder.m_pass(child, found[0], found[-1]):
                    changed.append(child)
            self.__m_settle(changed)
            return children
        except Exception as exc:  # a training goes on without them
            AppLog.s_Failed(exc, "traits were not passed on")
            return children
        finally:
            pass

    def __m_settle(self, genomes: list[Any]) -> bool:
        """Put new neurons into layers and number the new links."""
        try:
            for genome in genomes:
                self.s_Place(genome, int(self.__m_plan.m_get("layers_max")))
            return self.__m_adopt(genomes)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Place(genome: Any, most: int) -> bool:
        """Give every neuron without a layer one behind those that it hears. Return True.

        most is the number of layers that a network may have; trait neurons stay behind all.
        """
        try:
            plan = dict(getattr(genome, "layer_plan", None) or {})
            goals = tuple(getattr(genome, "answers", ()))
            new = sorted(
                key
                for key in genome.nodes
                if key >= N.OUTPUT_COUNT and key not in plan and key not in goals
            )
            if not plan or not new:
                return False
            top = max((place for key, place in plan.items() if key not in goals), default=0)
            last = max(top, most - 1)
            for _ in new:  # a chain of new neurons takes as many turns as it is long
                for key in new:
                    heard = [
                        plan[source]
                        for (source, target), link in genome.connections.items()
                        if target == key
                        and source != key
                        and link.enabled
                        and source in plan
                        and source not in goals
                    ]
                    plan[key] = min(last, max(heard, default=-1) + 1)
            genome.layer_plan = plan
            AnswerWiring.s_Place(genome, goals)
            return True
        except Exception as exc:
            raise ValueError(f"new neurons cannot be placed: {exc}") from exc
        finally:
            pass
