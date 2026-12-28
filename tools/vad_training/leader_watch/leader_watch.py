"""Knows the best network of all NEAT and HYBRID runs, of this round and the one before."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.round_parents import RoundParents
from tools.vad_training.training_rating import TrainingRating


class LeaderWatch:
    """A NEAT run asks after every generation. The rating decides, with the size of the network.

    The runs of a round lie next to each other, and each one writes down what its best network
    can do (status) before the network itself. A network leads until another one is better, so
    copies of it in other runs change nothing. The next network of the leading run only has to be
    as good: the first look may have come between its two files.
    """

    RUNS: tuple[str, ...] = ("neat_seed*", "hybrid_seed*")
    BETTER: float = 1e-6

    def __init__(self, folder: Path, rating: TrainingRating) -> None:
        """Bind the run that asks and the rule, which may change while it trains."""
        try:
            self.__m_folder: Path = Path(folder)
            self.__m_rating: TrainingRating = rating
            self.__m_mark: str = ""
            self.__m_genome: Any = None
            self.__m_facts: dict[str, Any] = {}
        except Exception as exc:
            raise RuntimeError("Failed to initialize LeaderWatch") from exc
        finally:
            pass

    def m_begin(self, parents: RoundParents, measure: Callable[[Any], dict[str, Any]]) -> bool:
        """Start with the best network of the round before; measure returns a network's facts."""
        try:
            for name in ("m_best", "m_guest", "m_base"):
                genome = getattr(parents, name)
                if genome is not None:
                    self.__m_offer(f"before|{name}", measure(genome), lambda known=genome: known)
            return self.__m_genome is not None
        except Exception as exc:
            AppLog.s_Failed(exc, "the best network of the last round cannot be compared")
            return False
        finally:
            pass

    def m_find(self) -> tuple[str, Any]:
        """Return the best network, with a mark that is another one for every new leader.

        Without any network the mark is empty.
        """
        try:
            runs = [self.__m_folder]  # its own best one too: a training of a program is alone
            for pattern in self.RUNS:
                runs += [one.parent for one in
                         sorted(self.__m_folder.parent.glob(f"{pattern}/status.json"))]
            for run in runs:
                link = EvolutionRunFolder(run)
                stored = run / link.FRONT_RUNNER
                if stored.is_file():
                    mark = f"{run.name}|{stored.stat().st_mtime_ns}"
                    self.__m_offer(
                        mark, link.m_read_status().get("facts") or {}, link.m_read_genome)
            return self.__m_mark, self.__m_genome
        except OSError as exc:  # one of them is being replaced: the next generation asks again
            return AppLog.s_Expected(exc, (self.__m_mark, self.__m_genome))
        finally:
            pass

    def __m_offer(
        self, mark: str, facts: dict[str, Any], read: Callable[[], Any]
    ) -> bool:
        """Take over a network that is better than the leading one."""
        try:
            if not facts or mark == self.__m_mark:
                return False
            score = self.__m_rating.m_worth(facts)
            known = self.__m_rating.m_worth(self.__m_facts) if self.__m_facts else -1.0
            again = mark.split("|")[0] == self.__m_mark.split("|")[0] != "before"
            genome = read() if score > known + (-self.BETTER if again else self.BETTER) else None
            if genome is None:
                return False
            self.__m_mark, self.__m_genome, self.__m_facts = mark, genome, facts
            print(f"the best network of all is from {mark.split('|')[0]}, rating "
                  f"{100.0 * self.__m_rating.m_rate(facts):.1f}", flush=True)
            return True
        except Exception:
            raise
        finally:
            pass
