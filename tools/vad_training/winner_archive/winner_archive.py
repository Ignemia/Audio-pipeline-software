"""Keeps the best networks of every generation of a sound, for the start of the next training."""

import copy
import json
import pickle
from collections.abc import Callable
from fnmatch import fnmatch
from pathlib import Path
from typing import Any

import numpy as np

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.app_log import AppLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.liked_network import LikedNetwork
from tools.vad_training.method_handover import MethodHandover
from tools.vad_training.population_evaluator.utils import (
    Population_Size,
    Population_Trained_Values,
)
from tools.vad_training.population_log import PopulationLog
from tools.vad_training.specialist_founder import SpecialistFounder
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.training_rating.utils import Rating_Measure
from tools.vad_training.winner_archive.utils import Archive_Shift


class WinnerArchive:
    """Lives in <runs>/specialists/archive, one file per sound, best network first. Networks
    of favoured trainings (StudioSettings) stand before all others.

    The winners of all generations and the front runners of all rounds and programs come in. Each
    time all of them are judged again, because goals and scenes may have changed since.
    """

    FOLDER: str = "archive"
    MOST: int = 256  # networks that stay
    AT_ONCE: int = 16  # judged together
    LAST: int = 5  # generations of a favoured training from which more than the winner comes
    TRIED: int = 16  # networks of each of them that are judged
    TOP: int = 5  # networks of each of them that stay
    GENERATION: str = "/generation "  # in the origin of these networks

    def __init__(self, root: Path, column: str) -> None:
        """Bind the specialists' folder, whose settings say how to start, and the sound."""
        try:
            settings = StudioSettings(root)
            self.m_random: float = settings.m_get(StudioSettings.RANDOM)  # percent of a start
            self.m_favour: float = settings.m_get(StudioSettings.FAVOUR)  # percent of the parents
            self.__m_favoured: list[str] = settings.m_get(StudioSettings.FAVOURED)
            self.m_networks: list[tuple[float, Any, str]] = []  # points as a share, where from
            self.__m_root: Path = Path(root)
            self.__m_column: str = column
            self.__m_path: Path = self.__m_root / self.FOLDER / f"{column}.pkl"
            self.__m_seen: set[str] = set()
            self.__m_marks: set[str] = set()
        except Exception as exc:
            raise RuntimeError("Failed to initialize WinnerArchive") from exc
        finally:
            pass

    def m_collect(self) -> int:
        """Read what is kept and add every winner that is not known yet; returns how many."""
        try:
            if self.__m_path.is_file():
                kept = pickle.loads(EvolutionRunFolder.s_Read(self.__m_path))  # our own file
                self.__m_seen, self.m_networks = kept["seen"], kept["networks"]
            self.__m_marks = {LikedNetwork.s_Mark(genome) for _, genome, _ in self.m_networks}
            for sound in sorted(self.__m_root.glob(f"round*/{self.__m_column}")):
                files = [*sound.rglob(f"{EvolutionRunFolder.WINNERS}/*.pkl"),
                         *sound.rglob(EvolutionRunFolder.FRONT_RUNNER)]
                for path in sorted(files):
                    name = path.relative_to(self.__m_root).as_posix()
                    known = f"{name}|{path.stat().st_mtime_ns}"
                    if known in self.__m_seen:
                        continue
                    self.__m_seen.add(known)
                    run = path.parent.parent if path.parent.name == (
                        EvolutionRunFolder.WINNERS) else path.parent
                    self.__m_take(EvolutionRunFolder(path.parent).m_read_file(path.name),
                                  run.relative_to(self.__m_root).as_posix())
                for run in sorted({path.parent for path in sound.rglob(PopulationLog.FOLDER)}):
                    if self.__m_is_favoured(run.relative_to(self.__m_root).as_posix()):
                        self.__m_dig(run)
            return len(self.m_networks)
        except Exception as exc:
            raise ValueError(f"the best networks cannot be collected: {exc}") from exc
        finally:
            pass

    def __m_dig(self, run: Path) -> int:
        """Add the networks with the lowest errors of a training's last generations."""
        try:
            added, log = 0, PopulationLog(run)
            name = run.relative_to(self.__m_root).as_posix()
            pattern = EvolutionRunFolder(run).m_read_file(EvolutionRunFolder.FRONT_RUNNER)
            for generation in log.m_list()[-self.LAST :]:
                origin = f"{name}{self.GENERATION}{generation}"
                page = log.m_read(generation)
                if origin in self.__m_seen or not page:
                    continue
                self.__m_seen.add(origin)
                best = page["key"][np.argsort(page["error"], kind="stable")[: self.TRIED]]
                for key in best.tolist():
                    added += self.__m_take(log.m_network(generation, key, pattern), origin)
            return added
        except Exception:
            raise
        finally:
            pass

    def __m_thin(self) -> bool:
        """Keep only the TOP best ones of every generation; the networks are sorted already."""
        try:
            counts: dict[str, int] = {}
            kept = []
            for one in self.m_networks:
                counts[one[2]] = counts.get(one[2], 0) + 1
                if self.GENERATION not in one[2] or counts[one[2]] <= self.TOP:
                    kept.append(one)
            self.m_networks = kept[: self.MOST]
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_take(self, genome: Any, origin: str) -> bool:
        """Add a network, unless it is known or larger than evolution allows."""
        try:
            if genome is None:
                return False
            genome = MethodHandover.s_Fit(genome)
            mark = LikedNetwork.s_Mark(genome)
            if (mark in self.__m_marks or len(genome.nodes) > K.MAX_NEURONS
                    or Population_Trained_Values(genome) > K.MAX_TRAINED_VALUES):
                return False
            self.__m_marks.add(mark)
            self.m_networks.append((0.0, genome, origin))
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_is_favoured(self, origin: str) -> bool:
        """Return whether a network comes from a training that the user puts first."""
        try:
            return any(fnmatch(origin, pattern) for pattern in self.__m_favoured)
        except Exception:
            raise
        finally:
            pass

    def m_first(self) -> int:
        """Return how many networks are favoured; after m_rank they stand before all others."""
        try:
            return sum(self.__m_is_favoured(origin) for _, _, origin in self.m_networks)
        except Exception:
            raise
        finally:
            pass

    def m_cut(self, runs: Path) -> int:
        """Add specialists cut from the best networks of the normal rounds; returns how many.

        For Noise: its own networks have a single layer, because the first ones with several were
        lost while the rating rewarded a network that nearly always said "noise".
        """
        try:
            added, kind = 0, MethodHandover.s_Kind(self.__m_column)
            for path in sorted(Path(runs).rglob(EvolutionRunFolder.FRONT_RUNNER)):
                name = path.parent.relative_to(runs).as_posix()
                known = f"{name}|{path.stat().st_mtime_ns}"
                if self.__m_root in path.parents or known in self.__m_seen:
                    continue
                self.__m_seen.add(known)
                genome = EvolutionRunFolder(path.parent).m_read_file(path.name)
                if genome is not None:
                    added += self.__m_take(SpecialistFounder.s_Make(genome, kind), f"normal {name}")
            return added
        except Exception as exc:
            raise ValueError(f"no networks of the normal rounds: {exc}") from exc
        finally:
            pass

    def m_rank(self, judge: tuple[Any, Any, tuple[Any, Any, Any], Any]) -> Any:
        """Judge all networks again, keep and store the best ones; returns the first one.

        judge is an evaluator, the rule, the scenes that judge, and the average voice. Where another
        bias of the answer brings more points, the network gets it.
        """
        try:
            judged = self.__m_judge(self.m_networks, judge)
            moved = [place for place, (_, shift) in enumerate(judged) if shift]
            for place, (tuned, _) in zip(
                moved, self.__m_judge([self.s_Moved(*judged[k]) for k in moved], judge),
                strict=True,
            ):
                if tuned[0] > judged[place][0][0]:
                    judged[place] = tuned, 0.0
            self.m_networks = sorted((one for one, _ in judged),
                                     key=lambda one: (not self.__m_is_favoured(one[2]), -one[0]))
            self.__m_thin()
            self.__m_store()
            return self.m_networks[0][1] if judged else None
        except Exception as exc:
            raise ValueError(f"the best networks cannot be judged: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Moved(one: tuple[float, Any, str], shift: float) -> tuple[float, Any, str]:
        """Return a copy that says yes more easily or more seldom."""
        try:
            made = copy.deepcopy(one[1])
            made.nodes[N.OPEN].bias += shift
            return one[0], made, one[2]
        except Exception:
            raise
        finally:
            pass

    def __m_judge(
        self, networks: list[tuple[float, Any, str]],
        judge: tuple[Any, Any, tuple[Any, Any, Any], Any],
    ) -> list[tuple[tuple[float, Any, str], float]]:
        """Return every network with its rating, and which bias of the answer would be better."""
        try:
            evaluator, rule, (features, labels, bands), floor = judge
            left, judged = sorted(networks, key=lambda one: len(one[1].nodes)), []
            for first in range(0, len(left), self.AT_ONCE):
                group = left[first : first + self.AT_ONCE]
                if not evaluator.m_compile([genome for _, genome, _ in group]):
                    raise RuntimeError("networks could not be compiled")
                for (_, genome, origin), answers in zip(
                    group, evaluator.m_outputs(features), strict=True
                ):
                    facts = Rating_Measure(answers, labels, bands, rule)
                    facts.update(Population_Size(genome), floor=floor)
                    judged.append(((rule.m_rate(facts), genome, origin),
                                   Archive_Shift(answers, labels, rule)))
            return judged
        except Exception:
            raise
        finally:
            pass

    def __m_store(self) -> bool:
        """Write the networks, and a list that people can read."""
        try:
            self.__m_path.parent.mkdir(parents=True, exist_ok=True)
            page = {"seen": self.__m_seen, "networks": self.m_networks}
            EvolutionRunFolder.s_Write(self.__m_path, pickle.dumps(page))
            table = [{"rating": round(rating, 4), "from": origin, **{
                name: count for name, count in Population_Size(genome).items() if name != "wiring"}}
                for rating, genome, origin in self.m_networks]
            text = json.dumps(table, indent=1).encode("utf-8")
            EvolutionRunFolder.s_Write(self.__m_path.with_suffix(".json"), text)
            return True
        except OSError as exc:  # the training can begin without it
            AppLog.s_Failed(exc, "the best networks were not stored")
            return False
        finally:
            pass

    def m_renew(self, renew: Callable[[Any], Any]) -> bool:
        """Replace every network by its copy for a new run."""
        try:
            self.m_networks = [(rating, renew(genome), origin)
                               for rating, genome, origin in self.m_networks]
            return True
        except Exception:
            raise
        finally:
            pass
