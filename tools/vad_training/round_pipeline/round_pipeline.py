"""The order of a round: GRU, then HYBRID, then NEAT, each built on the one before."""

from pathlib import Path
from typing import Any

from tools.vad_training.champion_seeder import ChampionSeeder
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.manual_child_request import ManualChildRequest
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.round_parents import RoundParents
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_settings import TrainingSettings


class RoundPipeline:
    """All GRU runs train first. HYBRID starts from the best GRU once they are over. NEAT starts
    from the first winner of HYBRID as soon as one HYBRID run has used a tenth of its time.

    From then on every new best network of HYBRID goes into the next generation of every NEAT run.
    A method without runners, or whose runs are all over, holds nobody up.
    """

    HEAD_START: float = 0.10  # of a HYBRID run, before NEAT begins
    HEAD_SECONDS: float = 360.0  # the same for a run without any limit
    LIVE: tuple[str, ...] = ("running", "paused")
    SHARED: int = 20  # networks sent into a running NEAT run at once
    PROTECTED: int = ChampionSeeder.PROTECTED

    def __init__(self, store: EvolutionRunStore) -> None:
        """Bind the runs."""
        try:
            self.__m_store: EvolutionRunStore = store
            self.__m_sent: set[tuple[str, str]] = set()
        except Exception as exc:
            raise RuntimeError("Failed to initialize RoundPipeline") from exc
        finally:
            pass

    def m_goes_on(
        self, kind: str, rows: list[dict[str, Any]], ready: list[dict[str, Any]], active: set[str]
    ) -> bool:
        """True while a method trains, or has runs that could start now (ready)."""
        try:
            open_runs = {row["folder"] for row in ready} | active
            return any(
                row["spec"].get("kind") == kind
                and (row["state"] in self.LIVE or row["folder"] in open_runs) for row in rows
            )
        except Exception:
            raise
        finally:
            pass

    def m_turns(
        self, rows: list[dict[str, Any]], ready: list[dict[str, Any]], active: set[str],
        translating: bool = False,
    ) -> list[dict[str, Any]]:
        """Return those of the ready runs whose method may start now, in the order to start them.

        HYBRID comes before NEAT: a round's time counts on it getting its memory first.
        While the best GRU is translated, its base, HYBRID counts as going on but starts no run.
        """
        try:
            turns, began = {"gru"}, ready
            if translating:
                began = [row for row in ready if row["spec"].get("kind") != "hybrid"
                         or row["state"] != "waiting"]
            if not self.m_goes_on("gru", rows, ready, active):
                turns.add("hybrid")
                hybrid = translating or self.m_goes_on("hybrid", rows, ready, active)
                if not hybrid or any(self.m_is_ahead(row) for row in rows):
                    turns.add("neat")
            return sorted(
                (row for row in began if row["spec"].get("kind") in turns),
                key=lambda row: (row["spec"]["kind"] == "neat",
                                 row["state"] in ("stopped", "interrupted")),
            )
        except Exception as exc:
            raise ValueError(f"nobody knows whose turn it is: {exc}") from exc
        finally:
            pass

    def m_is_ahead(self, row: dict[str, Any]) -> bool:
        """True for a HYBRID run of this round with a winner and a tenth of its time used."""
        try:
            if row["spec"].get("kind") != "hybrid" or not row["facts"]:
                return False
            winner = Path(row["folder"]) / EvolutionRunFolder.FRONT_RUNNER
            trained = float(row["status"].get("trained_seconds", 0.0))
            begun = row["progress"] >= self.HEAD_START or trained >= self.HEAD_SECONDS
            return begun and winner.is_file()
        except (KeyError, OSError):
            return False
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
            print(f"no network could be passed on: {exc}", flush=True)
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
            affordable = Population_Size(genome)["neurons"] <= ChampionSeeder.GUEST_NEURONS
            if partner is None or affordable:
                count += link.m_send_command(link.CHILD, self.s_Request(genome, plan))
            mate = None if partner is None else ChampionSeeder.s_Best(partner)
            if mate is not None:
                count += link.m_send_command(link.CHILD, self.s_Request(genome, plan, mate))
            if count:
                self.__m_sent.add(mark)
            return count
        except OSError:  # it is being replaced right now: next time
            return 0
        finally:
            pass

    @staticmethod
    def s_Request(genome: Any, plan: TrainingSettings, mate: Any = None) -> ManualChildRequest:
        """One original, protected at first, and changed copies; with a mate only children."""
        try:
            return ManualChildRequest(
                genome, genome.key, RoundPipeline.SHARED, hand_made=False, mate=mate,
                keep_generations=RoundPipeline.PROTECTED,
                variant_step=max(1e-6, plan.m_get("seed_step") / 100.0),
            )
        except Exception:
            raise
        finally:
            pass
