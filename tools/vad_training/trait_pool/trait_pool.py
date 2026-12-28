"""The traits of a NEAT training: found, watched, and passed on."""

from pathlib import Path
from typing import Any

import numpy as np

from tools.app_log import AppLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.training_settings import TrainingSettings
from tools.vad_training.trait import Trait
from tools.vad_training.trait_breeder import TraitBreeder
from tools.vad_training.trait_finder import TraitFinder
from tools.vad_training.trait_reader import TraitReader
from tools.vad_training.trait_store import TraitStore


class TraitPool:
    """Lives on neat's reproduction settings during a training and in traits.json of it for the
    window; what a runner keeps from round to round is in its TraitStore.
    """

    PLACE: str = "traits"  # on neat's settings
    FILE: str = "traits.json"
    NEWER: float = 0.5  # what a generation counts beside all earlier ones

    def __init__(self) -> None:
        """Begin without traits."""
        try:
            self.m_traits: list[Trait] = []
            self.__m_carriers: dict[str, dict[int, tuple[int, ...]]] = {}
            self.__m_chance: float = 0.0
        except Exception as exc:
            raise RuntimeError("Failed to initialize TraitPool") from exc
        finally:
            pass

    @staticmethod
    def s_Of(rules: Any) -> "TraitPool":
        """Return the pool of a training, a new one when it has none."""
        try:
            pool = getattr(rules, TraitPool.PLACE, None)
            if not isinstance(pool, TraitPool):
                pool = TraitPool()
                setattr(rules, TraitPool.PLACE, pool)
            return pool
        except Exception:
            raise
        finally:
            pass

    def m_look(
        self, members: list[Any], quality: np.ndarray, settings: TrainingSettings,
        generation: int, store: TraitStore | None = None,
    ) -> int:
        """Look for traits in a generation; returns how many the runner knows now.

        A runner's traits are read from its store and written back. One stays until it has
        given no advantage for too many generations in a row, however few networks have it.
        """
        try:
            self.__m_chance = settings.m_get("trait_chance") / 100.0
            if not self.__m_chance:
                self.m_traits, self.__m_carriers = [], {}
                return 0
            sure, patience = settings.m_get("trait_sure"), settings.m_get("trait_give_up")
            finders = {job: TraitFinder(members, quality, job)
                       for job in TraitReader.s_Jobs(members[0])}
            kept: list[tuple[Trait, dict[int, tuple[int, ...]]]] = []
            for known in store.m_load() if store is not None else self.m_traits:
                if known.m_job not in finders:
                    kept.append((known, {}))  # this training cannot judge it
                    continue
                trait, places = self.__m_again(finders[known.m_job], known, generation)
                if trait.m_misses < patience:
                    kept.append((trait, places))
            for job, finder in finders.items():
                for trait, places in finder.m_find(
                    int(settings.m_get("trait_links")), int(settings.m_get("trait_neurons")),
                    sure, generation,
                ):
                    if not any(trait.m_key() == known.m_key() or known.m_job == job
                               and finder.s_IsAlike(places, theirs) for known, theirs in kept):
                        kept.append((trait, places))
            kept.sort(key=lambda one: -abs(one[0].m_sure))
            most = int(settings.m_get("trait_most"))
            bad = [one for one in kept if one[0].m_effect <= 0.0][: max(1, most // 4)]
            kept = [one for one in kept if one[0].m_effect > 0.0][: most - len(bad)] + bad
            self.m_traits = [self.__m_sampled(members, quality, trait, places)
                             for trait, places in kept]
            self.__m_carriers = {trait.m_key(): {
                members[place].key: neurons for place, neurons in places.items()}
                for trait, places in kept}
            AppLog.s_Info("traits", generation=generation, known=len(kept),
                          carriers=[len(places) for _, places in kept])
            if store is not None:
                store.m_save(self.m_traits)
            return len(self.m_traits)
        except Exception as exc:  # breeding works without them
            AppLog.s_Failed(exc, "no traits were found")
            self.m_traits, self.__m_carriers = [], {}
            return 0
        finally:
            pass

    def __m_sampled(
        self, members: list[Any], quality: np.ndarray, trait: Trait,
        places: dict[int, tuple[int, ...]],
    ) -> Trait:
        """Return the trait with the sample of the best network that has it."""
        try:
            if not places:
                return trait
            best = max(places, key=lambda place: quality[place])
            return TraitReader.s_Sample(members[best], trait, places[best])
        except Exception:
            raise
        finally:
            pass

    def __m_again(
        self, finder: TraitFinder, trait: Trait, generation: int
    ) -> tuple[Trait, dict[int, tuple[int, ...]]]:
        """Return a known trait with what this generation says about it, and who has it.

        When nearly all or nearly no networks have it, or they are all copies, there is nothing to
        compare: it stays as it is. A generation in which it does not work its way counts
        against it.
        """
        try:
            effect, sure, places = finder.m_again(trait)
            seen = generation if places else trait.m_seen
            share = len(places) / max(1, len(finder.m_graphs))
            if not sure:
                return trait.m_changed(m_seen=seen, m_share=share), places
            if effect * trait.m_effect <= 0.0:
                return trait.m_changed(
                    m_misses=trait.m_misses + 1, m_seen=seen, m_share=share), places
            old = 1.0 - self.NEWER
            return trait.m_changed(
                m_effect=old * trait.m_effect + self.NEWER * effect,
                m_sure=old * trait.m_sure + self.NEWER * sure, m_misses=0, m_seen=seen,
                m_share=share), places
        except Exception:
            raise
        finally:
            pass

    def m_breeder(self, genes: Any) -> TraitBreeder | None:
        """Return who passes the traits on in this generation; None: there are none."""
        try:
            if not self.m_traits:
                return None
            return TraitBreeder(
                self.m_traits, self.__m_carriers, self.__m_chance,
                genes.get_new_node_key, genes.innovation_tracker.get_innovation_number)
        except Exception:
            raise
        finally:
            pass

    def m_save(self, folder: Path, generation: int, times: tuple[float, ...]) -> bool:
        """Write the traits for the window; times are how far the networks look back."""
        try:
            return StepFolder.s_Store(Path(folder) / self.FILE, {
                "generation": generation, "times": list(times),
                "traits": [one.m_to_dict() for one in self.m_traits]}).is_file()
        except OSError as exc:
            AppLog.s_Failed(exc, "the traits were not stored")
            return False
        finally:
            pass

    @staticmethod
    def s_Folder(folder: Path) -> Path:
        """Return where the traits of a training lie; the best network of a sound names its own."""
        try:
            folder = Path(folder)
            if (folder / TraitPool.FILE).is_file():
                return folder
            status = StepFolder.s_Json(folder / EvolutionRunFolder.STATUS) or {}
            step = str(status.get("step", ""))
            return folder / step if step else folder
        except OSError as exc:
            return AppLog.s_Expected(exc, Path(folder))
        finally:
            pass

    @staticmethod
    def s_Read(folder: Path) -> dict[str, Any]:
        """Return the traits of a training as Trait, with "generation" and "times"."""
        try:
            raw = StepFolder.s_Json(Path(folder) / TraitPool.FILE)
            if raw is None:
                return {"generation": -1, "times": (), "traits": []}
            return {"generation": int(raw["generation"]),
                    "times": tuple(float(time) for time in raw["times"]),
                    "traits": [Trait.s_FromDict(one) for one in raw["traits"]]}
        except (KeyError, TypeError, ValueError) as exc:
            return AppLog.s_Expected(exc, {"generation": -1, "times": (), "traits": []})
        finally:
            pass
