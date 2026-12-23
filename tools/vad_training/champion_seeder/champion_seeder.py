"""Collects the networks of the round before for the runs that start next."""

import json
import shutil
import time
from pathlib import Path
from typing import Any

from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.liked_network_store import LikedNetworkStore
from tools.vad_training.liked_teacher_store import LikedTeacherStore
from tools.vad_training.manual_child_request import ManualChildRequest
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.round_parents import RoundParents
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_settings import TrainingSettings


class ChampionSeeder:
    """GRU makes the base for HYBRID, and HYBRID makes the partners NEAT breeds with.

    A GRU cannot be copied into HYBRID: its neurons work differently. There a translation stands
    in for it, a NEAT-style network taught to imitate the GRU (command "translate").
    The leading GRU is the one the user liked last. Without likes it is the best rated one; once
    it is translated, only a GRU that trained after that can take its place, so a change of the
    rule alone never causes a new translation.
    """

    FILE: str = "champion.json"
    GRU: str = "champion.pt"
    FOLDER: str = "champions"
    LARGE: int = 400  # links; NEAT's own networks are far smaller
    PROTECTED: int = 10
    SHARED: int = 20  # networks sent into a running NEAT run at once
    SILENT_SECONDS: float = 90.0  # a translation that says nothing for so long has ended
    ATTEMPTS: int = 2  # at a translation that fails; after that HYBRID starts without it
    ENDED: tuple[str, ...] = ("finished", "stopped", "interrupted")

    def __init__(self, store: EvolutionRunStore) -> None:
        """Bind the runs."""
        try:
            self.__m_store: EvolutionRunStore = store
        except Exception as exc:
            raise RuntimeError("Failed to initialize ChampionSeeder") from exc
        finally:
            pass

    def __m_candidates(self) -> list[dict[str, Any]]:
        """Return rated runs of the previous round and the ended ones of this round."""
        try:
            rounds = self.__m_store.m_read_rounds()
            rows = [row for row in (rounds[0][1] if rounds else []) if row["state"] in self.ENDED]
            earlier = next(
                (group for name, group in rounds[1:] if any(r["rating"] for r in group)), []
            )
            return [row for row in (*rows, *earlier) if row["rating"] is not None]
        except Exception:
            return []
        finally:
            pass

    @staticmethod
    def s_File(row: dict[str, Any], form: str) -> Path | None:
        """Return the file that carries a run's best network in a form, or None."""
        try:
            name = "best_model.pt" if form == "gru" else EvolutionRunFolder.FRONT_RUNNER
            path = Path(row["folder"]) / name
            return path if path.is_file() else None
        except Exception:
            return None
        finally:
            pass

    def m_find(self, form: str) -> dict[str, Any] | None:
        """Return the leading network in "gru" or "evolved" form: name, file and rating."""
        try:
            liked = LikedTeacherStore(self.__m_store).m_current() if form == "gru" else []
            if liked:
                return liked[0]
            found = []
            for row in self.__m_candidates():
                path = self.s_File(row, form)
                if path is not None:
                    found.append({"name": row["name"], "file": str(path), "rating": row["rating"]})
            if form == "evolved":
                found += self.__m_translations()
            best = max(found, key=lambda entry: entry["rating"], default=None)
            return self.__m_leader(found) or best if form == "gru" else best
        except Exception:
            return None
        finally:
            pass

    def __m_leader(self, found: list[dict[str, Any]]) -> dict[str, Any] | None:
        """Return the translated GRU, or a better one that trained later; None without any."""
        try:
            translated = []
            for entry in found:
                folder = self.m_translation(entry)
                finished = EvolutionRunFolder(folder).m_read_status().get("state") == "finished"
                if finished and (folder / EvolutionRunFolder.FRONT_RUNNER).is_file():
                    began = (folder / TrainingSettings.FILE).stat().st_mtime
                    translated.append((entry["rating"], began, entry))
            if not translated:
                return None
            rating, _, held = max(translated, key=lambda known: known[0])
            latest = max(began for _, began, _ in translated)
            later = []
            for entry in found:
                records = Path(entry["file"]).parent / EvolutionRunStore.HISTORY_FILE
                ended = records if records.is_file() else Path(entry["file"])
                if entry["rating"] > rating and ended.stat().st_mtime > latest:
                    later.append(entry)
            return max(later, key=lambda entry: entry["rating"], default=held)
        except (OSError, ValueError):
            return None
        finally:
            pass

    def m_translation(self, champion: dict[str, Any]) -> Path:
        """Return the folder for the translation of a GRU (one per network)."""
        try:
            stamp = champion.get("stamp") or LikedTeacherStore.s_Stamp(Path(champion["file"]))
            return self.__m_store.m_root / self.FOLDER / str(stamp)
        except ValueError:
            raise
        finally:
            pass

    def __m_translations(self) -> list[dict[str, Any]]:
        """Return the finished translation of the leading GRU, if any."""
        try:
            leader = self.m_find("gru")
            if leader is None:
                return []
            folder = self.m_translation(leader)
            row = self.__m_store.m_read_run({"name": leader["name"], "folder": str(folder)})
            path = folder / EvolutionRunFolder.FRONT_RUNNER
            if row["rating"] is None or not path.is_file() or row["state"] == "running":
                return []
            name = f"{leader['name']}, translated"
            return [{"name": name, "file": str(path), "rating": row["rating"]}]
        except Exception:
            return []
        finally:
            pass

    def m_needs_translation(self) -> dict[str, Any] | None:
        """Return the leading GRU while it is not translated.

        A stopped attempt does not count; one that failed or broke off is repeated once.
        """
        try:
            leader = self.m_find("gru")
            if leader is None:
                return None
            status = EvolutionRunFolder(self.m_translation(leader)).m_read_status()
            state = status.get("state")
            silent = time.time() - float(status.get("updated", 0.0)) > self.SILENT_SECONDS
            if state == "failed" or (state == "running" and silent):
                return leader if int(status.get("attempts", 1)) < self.ATTEMPTS else None
            return leader if state in (None, "stopped") else None
        except Exception:
            return None
        finally:
            pass

    def m_translating(self) -> float:
        """Return how many seconds a translation under way still needs, 0 when there is none."""
        try:
            for folder in (self.__m_store.m_root / self.FOLDER).glob("*/"):
                status = EvolutionRunFolder(folder).m_read_status()
                silent = time.time() - float(status.get("updated", 0.0))
                if status.get("state") == "running" and silent < self.SILENT_SECONDS:
                    whole = float(status.get("budget_seconds", 480.0))
                    return max(1.0, whole - float(status.get("trained_seconds", 0.0)))
            return 0.0
        except (OSError, TypeError, ValueError):
            return 0.0
        finally:
            pass

    def m_give(self, folder: Path, kind: str) -> str:
        """Prepare a run's folder before it starts; returns the name of the leading network."""
        try:
            for name in (self.FILE, self.GRU, RoundParents.FILE):
                (folder / name).unlink(missing_ok=True)
            teacher = self.m_find("gru")
            if kind == "gru":
                liked = LikedTeacherStore(self.__m_store).m_current()  # each run starts from one
                place = int("".join(filter(str.isdigit, folder.name)) or 0)
                chosen = liked[place % len(liked)] if liked else teacher
                if TrainingSettings.s_Load(folder, kind).m_get("seeds") < 1:
                    return ""
            else:
                parents, chosen = self.m_gather(kind)
                parents.m_save(folder)
            source = chosen if kind == "gru" else teacher
            if source is not None and kind != "neat":  # HYBRID also learns from its answers
                shutil.copyfile(source["file"], folder / self.GRU)
            if chosen is None:
                return ""
            (folder / self.FILE).write_text(json.dumps(chosen), encoding="utf-8")
            return str(chosen["name"])
        except OSError:
            return ""
        finally:
            pass

    def m_gather(self, kind: str) -> tuple[RoundParents, dict[str, Any] | None]:
        """Return everything a NEAT or HYBRID run is built from, and what is known of the best.

        A method that did not train in the last round is represented by the last one it trained in.
        """
        try:
            parents, own = RoundParents(), self.__m_last(kind)
            foreign = self.__m_foreign_sizes() if kind == "neat" else []
            own = [row for row in own if not self.s_IsCopy(self.s_Best(row), foreign)]
            leader = max(own, key=self.s_Rating, default=None)
            for row in own:
                link = EvolutionRunFolder(Path(row["folder"]))
                origin, best = row["folder"], parents.m_note(link.m_read_genome(), row["folder"])
                parents.m_bests.append(best)
                records = self.__m_store.m_read_history(link.m_path)
                last = link.m_read_genome(int(records[-1]["generation"])) if records else None
                usable = last is not None and not self.s_IsCopy(last, foreign)
                parents.m_finals.append(parents.m_note(last, origin) if usable else best)
                if row is leader:
                    parents.m_best = best
            chosen = None if leader is None else {
                "name": leader["name"], "rating": leader["rating"],
                "file": str(Path(leader["folder"]) / EvolutionRunFolder.FRONT_RUNNER),
            }
            places = {row["name"]: row["folder"]
                      for form in ("neat", "hybrid") for row in self.__m_last(form)}
            large = []  # liked HYBRID networks: far too large to live in NEAT, it breeds with them
            for runner, like in LikedNetworkStore(self.__m_store.m_root).m_previous():
                genome = parents.m_note(like.m_genome, places.get(runner, f"liked for {runner}"))
                heavy = Population_Size(genome)["links"] >= self.LARGE
                (large if kind == "neat" and heavy else parents.m_likes).append(genome)
            if kind == "neat":
                guests = self.__m_last("hybrid")
                parents.m_guests = [
                    parents.m_note(self.s_Best(row), row["folder"]) for row in guests
                ]
                if guests:
                    place = guests.index(max(guests, key=self.s_Rating))
                    parents.m_guest = parents.m_guests[place]
                if large:
                    parents.m_guests, parents.m_guest = large + parents.m_guests, large[0]
                return parents, chosen
            base = next(iter(self.__m_translations()), None)
            genome = None if base is None else self.s_Genome(Path(base["file"]))
            if base is not None and genome is not None:
                parents.m_base = parents.m_guest = parents.m_note(genome, base["file"])
                parents.m_guests = [genome] * max(1, len(own))
            if parents.m_best is None:  # the first HYBRID runs grow from what there is
                chosen = base or self.m_find("evolved")
                parents.m_best = parents.m_base or (
                    None if chosen is None else self.s_Genome(Path(chosen["file"]))
                )
            return parents, chosen
        except Exception as exc:
            print(f"the last round cannot be used: {exc}", flush=True)
            return RoundParents(), None
        finally:
            pass

    def __m_foreign_sizes(self) -> list[dict[str, int]]:
        """Return the sizes of the HYBRID networks and translated GRUs that NEAT runs once got."""
        try:
            folders = [Path(row["folder"]) for row in self.__m_last("hybrid")]
            folders += (self.__m_store.m_root / self.FOLDER).glob("*/")
            networks = [EvolutionRunFolder(folder).m_read_genome() for folder in folders]
            return [Population_Size(genome) for genome in networks if genome is not None]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_IsCopy(genome: Any, sizes: list[dict[str, int]]) -> bool:
        """True for a large network of nearly the same size: a copy that never bred in NEAT."""
        try:
            own = Population_Size(genome)
            return own["links"] >= ChampionSeeder.LARGE and any(
                abs(own["links"] - size["links"]) <= 0.05 * size["links"]
                and abs(own["neurons"] - size["neurons"]) <= 2 for size in sizes
            )
        except Exception:
            return False
        finally:
            pass

    def __m_last(self, kind: str) -> list[dict[str, Any]]:
        """Return the runs of a method, with a network, of the last round that has any."""
        try:
            for _, group in self.__m_store.m_read_rounds()[1:]:
                rows = [row for row in group
                        if row["spec"].get("method", row["spec"].get("kind")) == kind
                        and self.s_Best(row) is not None]
                if rows:
                    return rows
            return []
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Rating(row: dict[str, Any]) -> float:
        """Return a run's rating; runs without one come last."""
        try:
            return -1.0 if row["rating"] is None else float(row["rating"])
        except Exception:
            return -1.0
        finally:
            pass

    @staticmethod
    def s_Best(row: dict[str, Any]) -> Any:
        """Return the best network of a run, or None."""
        try:
            return EvolutionRunFolder(Path(row["folder"])).m_read_genome()
        except Exception:
            return None
        finally:
            pass

    def m_share(self, rows: list[dict[str, Any]], sent: set[tuple[str, str]]) -> int:
        """Send what ended in this round into NEAT runs under way that are worse.

        The best NEAT network goes with changed copies. The best HYBRID network only sends its
        children with the best NEAT network, because it is far larger. That is also why size does
        not count here: with it, no HYBRID network would ever be better than a NEAT run.
        """
        try:
            quality = TrainingRating.s_Load(self.__m_store.m_root).m_quality
            over = [row for row in rows if row["state"] in self.ENDED and row["rating"] is not None]
            best: dict[str, dict[str, Any] | None] = {
                "neat": max((row for row in over if row["spec"].get("kind") == "neat"),
                            key=self.s_Rating, default=None),
                "hybrid": max((row for row in over if row["spec"].get("kind") == "hybrid"),
                              key=lambda row: quality(row["facts"]), default=None),
            }
            count = 0
            for kind, champion in best.items():
                if champion is None:
                    continue
                level = champion["rating"] if kind == "neat" else quality(champion["facts"])
                for row in rows:
                    own = row["rating"] if kind == "neat" else quality(row["facts"])
                    mark = (row["folder"], f"{champion['folder']}|{champion['rating']:.6f}")
                    busy = row["state"] == "running" and row["spec"].get("kind") == "neat"
                    if not busy or mark in sent or (own or 1.0) >= level:
                        continue
                    genome = self.s_Best(champion)
                    mate = self.s_Best(best["neat"] or row) if kind == "hybrid" else None
                    if genome is None or (kind == "hybrid" and mate is None):
                        continue
                    link = EvolutionRunFolder(Path(row["folder"]))
                    plan = TrainingSettings.s_Load(link.m_path, "neat")
                    if link.m_send_command(link.CHILD, self.s_Request(genome, plan, mate)):
                        sent.add(mark)
                        count += 1
            return count
        except Exception:
            return 0
        finally:
            pass

    @staticmethod
    def s_Genome(path: Path) -> Any:
        """Read a network from one of our own files."""
        try:
            return EvolutionRunFolder(path.parent).m_read_file(path.name)
        except Exception:
            return None
        finally:
            pass

    @staticmethod
    def s_Request(genome: Any, plan: TrainingSettings, mate: Any = None) -> ManualChildRequest:
        """One original, protected at first, and changed copies; with a mate only children."""
        try:
            return ManualChildRequest(
                genome, genome.key, ChampionSeeder.SHARED, hand_made=False, mate=mate,
                keep_generations=ChampionSeeder.PROTECTED,
                variant_step=max(1e-6, plan.m_get("seed_step") / 100.0),
            )
        except Exception:
            raise
        finally:
            pass
