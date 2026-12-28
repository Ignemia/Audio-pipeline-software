"""The order of a round: GRU, then HYBRID, then NEAT, each built on the one before."""

from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.champion_seeder import ChampionSeeder
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.manual_child_request import ManualChildRequest
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.round_clock import RoundClock
from tools.vad_training.round_parents import RoundParents
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_settings import TrainingSettings


class RoundPipeline:
    """Every new best network of HYBRID goes into the next generation of every NEAT run, and the
    best one of a finished NEAT run into the NEAT runs that are worse.
    """

    LIVE: tuple[str, ...] = ("running", "paused")

    def __init__(self, store: EvolutionRunStore) -> None:
        """Bind the runs."""
        try:
            self.__m_store: EvolutionRunStore = store
            self.__m_sent: set[tuple[str, str]] = set()
        except Exception as exc:
            raise RuntimeError("Failed to initialize RoundPipeline") from exc
        finally:
            pass

    def m_share(self, rows: list[dict[str, Any]]) -> int:
        """Send better networks into NEAT runs under way; returns how many requests went out.

        The best network of HYBRID goes at once, even while its run trains: itself with changed
        copies when it is no larger than the networks NEAT can afford, and always its children
        with the best NEAT network. The best NEAT network goes when its run is over, to runs that
        are worse.
        """
        try:
            ended = [row for row in rows if row["state"] in ChampionSeeder.ENDED]
            neat = self.__m_first(ended, "neat")
            hybrid = self.__m_first(
                [row for row in rows if row["state"] in (*self.LIVE, *ChampionSeeder.ENDED)],
                "hybrid",
            )
            count = 0
            for row in rows:
                if row["state"] != "running" or row["spec"].get("kind") != "neat":
                    continue
                if neat is not None and (row["rating"] or 1.0) < neat["rating"]:
                    count += self.__m_send(row, neat, None)
                if hybrid is not None:
                    count += self.__m_send(row, hybrid, neat or row)
            return count
        except Exception as exc:
            AppLog.s_Failed(exc, "no network could be passed on")
            return 0
        finally:
            pass

    def __m_first(self, rows: list[dict[str, Any]], kind: str) -> dict[str, Any] | None:
        """Return the leading run of a method; how large its network is only counts for NEAT.

        With their size, no HYBRID network would ever lead before it was cut down.
        """
        try:
            known = [row for row in rows if row["spec"].get("kind") == kind
                     and row["rating"] is not None]
            if kind == "neat":
                return max(known, key=ChampionSeeder.s_Rating, default=None)
            quality = TrainingRating.s_Load(self.__m_store.m_root).m_quality
            return max(known, key=lambda row: quality(row["facts"]), default=None)
        except Exception:
            raise
        finally:
            pass

    def __m_send(
        self, row: dict[str, Any], champion: dict[str, Any], partner: dict[str, Any] | None
    ) -> int:
        """Send a run's best network once to a NEAT run; partner: whose network it breeds with."""
        try:
            source = Path(champion["folder"]) / EvolutionRunFolder.FRONT_RUNNER
            saved = source.stat().st_mtime_ns
            mark = row["folder"], f"{champion['folder']}|{saved}"
            given = Path(row["folder"]) / RoundParents.FILE  # what the run was started with
            if mark in self.__m_sent or (given.is_file() and given.stat().st_mtime_ns >= saved):
                return 0
            genome = ChampionSeeder.s_Best(champion)
            if genome is None:
                return 0
            link = EvolutionRunFolder(Path(row["folder"]))
            plan, count = TrainingSettings.s_Load(link.m_path, "neat"), 0
            values = RoundClock(self.__m_store).m_get()
            affordable = Population_Size(genome)["neurons"] <= values[RoundClock.GUEST_NEURONS]
            if partner is None or affordable:
                count += link.m_send_command(link.CHILD, self.s_Request(genome, plan, values))
            mate = None if partner is None else ChampionSeeder.s_Best(partner)
            if mate is not None:
                count += link.m_send_command(link.CHILD, self.s_Request(genome, plan, values, mate))
            if count:
                self.__m_sent.add(mark)
            return count
        except OSError as exc:  # it is being replaced right now: next time
            return AppLog.s_Handled(exc, 0)
        finally:
            pass

    @staticmethod
    def s_Request(
        genome: Any, plan: TrainingSettings, values: dict[str, float], mate: Any = None
    ) -> ManualChildRequest:
        """One original, protected at first, and changed copies; with a mate only children."""
        try:
            return ManualChildRequest(
                genome, genome.key, int(values[RoundClock.SHARED]), hand_made=False, mate=mate,
                keep_generations=int(values[RoundClock.PROTECTED]),
                variant_step=max(1e-6, plan.m_get("seed_step") / 100.0),
            )
        except Exception:
            raise
        finally:
            pass
