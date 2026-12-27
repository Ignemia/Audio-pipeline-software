"""The traits of a NEAT round: found, watched, and passed on. A new round begins without any."""

from pathlib import Path
from typing import Any

import numpy as np

from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.training_settings import TrainingSettings
from tools.vad_training.trait import Trait
from tools.vad_training.trait_breeder import TraitBreeder
from tools.vad_training.trait_finder import TraitFinder


class TraitPool:
    """Lives on neat's reproduction settings, so checkpoints carry it, and in traits.json of the
    training for the window.
    """

    PLACE: str = "traits"  # on neat's settings
    FILE: str = "traits.json"
    NEWER: float = 0.5  # what a generation counts beside all earlier ones
    WEAK: float = 0.5  # of what is asked of a new one; below that a trait is forgotten
    GONE: int = 5  # generations without a network that has it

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
        generation: int,
    ) -> int:
        """Look for traits in a generation; returns how many are known now."""
        try:
            self.__m_chance = settings.m_get("trait_chance") / 100.0
            if not self.__m_chance:
                self.m_traits, self.__m_carriers = [], {}
                return 0
            finder, sure = TraitFinder(members, quality), settings.m_get("trait_sure")
            kept = [(trait, places) for trait, places in (
                self.__m_again(finder, known, generation) for known in self.m_traits)
                if abs(trait.m_sure) >= self.WEAK * sure and generation - trait.m_seen < self.GONE]
            for trait, places in finder.m_find(
                int(settings.m_get("trait_links")), int(settings.m_get("trait_neurons")), sure,
                generation,
            ):
                if not any(trait.m_key() == known.m_key() or finder.s_IsAlike(places, theirs)
                           for known, theirs in kept):
                    kept.append((trait, places))
            kept.sort(key=lambda one: -abs(one[0].m_sure))
            kept = kept[: int(settings.m_get("trait_most"))]
            self.m_traits = [trait for trait, _ in kept]
            self.__m_carriers = {trait.m_key(): {
                members[place].key: neurons for place, neurons in places.items()}
                for trait, places in kept}
            return len(self.m_traits)
        except Exception as exc:  # breeding works without them
            print(f"no traits were found: {exc}", flush=True)
            self.m_traits, self.__m_carriers = [], {}
            return 0
        finally:
            pass

    def __m_again(
        self, finder: TraitFinder, trait: Trait, generation: int
    ) -> tuple[Trait, dict[int, tuple[int, ...]]]:
        """Return a known trait with what this generation says about it, and who has it.

        When nearly all or nearly no networks have it, or they are all copies, there is nothing to
        compare: it stays.
        """
        try:
            effect, sure, places = finder.m_again(trait)
            seen = generation if places else trait.m_seen
            share = len(places) / max(1, len(finder.m_graphs))
            if not sure:
                return trait.m_changed(m_seen=seen, m_share=share), places
            old = 1.0 - self.NEWER
            return trait.m_changed(
                m_effect=old * trait.m_effect + self.NEWER * effect,
                m_sure=old * trait.m_sure + self.NEWER * sure, m_seen=seen, m_share=share), places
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
            print(f"the traits were not stored: {exc}", flush=True)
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
        except OSError:
            return Path(folder)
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
        except (KeyError, TypeError, ValueError):
            return {"generation": -1, "times": (), "traits": []}
        finally:
            pass
