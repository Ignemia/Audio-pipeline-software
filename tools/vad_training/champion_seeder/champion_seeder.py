"""Finds the best network so far and hands it to the runs that start next."""

import json
import pickle
import shutil
import time
from pathlib import Path
from typing import Any

from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.liked_network import LikedNetwork
from tools.vad_training.manual_child_request import ManualChildRequest
from tools.vad_training.training_settings import TrainingSettings


class ChampionSeeder:
    """The candidates are the previous round and every run of this round that has ended.

    A GRU cannot be copied into NEAT or HYBRID: its neurons work differently. There a translation
    stands in for it, a NEAT-style network taught to imitate the GRU (command "translate").
    """

    FILE: str = "champion.json"
    GENOME: str = "champion.pkl"
    GRU: str = "champion.pt"
    OWN: str = "own.pkl"
    FOLDER: str = "champions"
    PROTECTED: int = 10
    SILENT_SECONDS: float = 90.0  # a translation that says nothing for so long has ended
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
        """Return the best network in "gru" or "evolved" form: name, file and rating."""
        try:
            found = []
            for row in self.__m_candidates():
                path = self.s_File(row, form)
                if path is not None:
                    found.append({"name": row["name"], "file": str(path), "rating": row["rating"]})
            if form == "evolved":
                found += self.__m_translations()
            return max(found, key=lambda entry: entry["rating"], default=None)
        except Exception:
            return None
        finally:
            pass

    def m_translation(self, champion: dict[str, Any]) -> Path:
        """Return the folder for the translation of a GRU (one per network)."""
        try:
            source = Path(champion["file"])
            stamp = f"{source.parent.parent.name}_{source.parent.name}_{source.stat().st_mtime_ns}"
            return self.__m_store.m_root / self.FOLDER / stamp
        except OSError as exc:
            raise ValueError(f"champion is gone: {exc}") from exc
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
        """Return the leading GRU when it beats every evolved network and is not translated yet."""
        try:
            leader, evolved = self.m_find("gru"), self.m_find("evolved")
            if leader is None or (evolved and evolved["rating"] >= leader["rating"]):
                return None
            done = (self.m_translation(leader) / EvolutionRunFolder.STATUS).is_file()
            return None if done else leader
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
        """Put the champion into a run's folder before it starts; returns its name or ""."""
        try:
            for name in (self.FILE, self.GENOME, self.GRU):
                (folder / name).unlink(missing_ok=True)
            plan = TrainingSettings.s_Load(folder, kind)
            if kind != "hybrid" and plan.m_get("seeds") < 1:
                return ""
            champion = self.m_find("gru" if kind == "gru" else "evolved")
            if champion is None:
                return ""
            shutil.copyfile(champion["file"], folder / (self.GRU if kind == "gru" else self.GENOME))
            teacher = self.m_find("gru") if kind == "hybrid" else None
            if teacher is not None and teacher["rating"] > champion["rating"]:
                # HYBRID networks also learn from the best GRU's answers
                shutil.copyfile(teacher["file"], folder / self.GRU)
            (folder / self.FILE).write_text(json.dumps(champion), encoding="utf-8")
            return str(champion["name"])
        except OSError:
            return ""
        finally:
            pass

    def m_inherit(self, folder: Path, name: str) -> int:
        """Give a fresh run what its runner had in the last round that it trained in.

        That is the best network of the whole run and the winner of its last generation, each
        once. Returns how many networks were handed over.
        """
        try:
            (folder / self.OWN).unlink(missing_ok=True)
            for _, group in self.__m_store.m_read_rounds()[1:]:
                row = next((row for row in group if row["name"] == name), None)
                link = EvolutionRunFolder(Path(row["folder"])) if row is not None else None
                best = link.m_read_genome() if link is not None else None
                if link is None or best is None:
                    continue
                records = self.__m_store.m_read_history(link.m_path)
                last = link.m_read_genome(int(records[-1]["generation"])) if records else None
                family = {LikedNetwork.s_Mark(genome): genome
                          for genome in (best, last) if genome is not None}
                (folder / self.OWN).write_bytes(pickle.dumps(list(family.values())))
                return len(family)
            return 0
        except Exception as exc:
            print(f"{name} starts without its own networks: {exc}", flush=True)
            return 0
        finally:
            pass

    @staticmethod
    def s_Own(folder: Path) -> list[Any]:
        """Return the networks handed over by m_inherit."""
        try:
            path = Path(folder) / ChampionSeeder.OWN
            return list(pickle.loads(path.read_bytes())) if path.is_file() else []
        except Exception:
            return []
        finally:
            pass

    @staticmethod
    def s_Requests(folder: Path, plan: TrainingSettings) -> list[ManualChildRequest]:
        """Return everything a fresh NEAT run starts from: the champion and its own networks."""
        try:
            champion = EvolutionRunFolder(folder).m_read_file(ChampionSeeder.GENOME)
            requests = [] if champion is None else [ChampionSeeder.s_Request(champion, plan)]
            own = ChampionSeeder.s_Own(folder)
            whole = min(int(plan.m_get("own_seeds")), int(plan.m_get("population")) // 4)
            for genome in own[:whole]:
                request = ChampionSeeder.s_Request(genome, plan)
                request.m_copies = max(1, whole // len(own))
                requests.append(request)
            return requests
        except Exception:
            raise
        finally:
            pass

    def m_share(self, rows: list[dict[str, Any]], sent: set[tuple[str, str]]) -> int:
        """Between phases: send a better network into NEAT runs that are under way."""
        try:
            champion = self.m_find("evolved")
            if champion is None:
                return 0
            count, genome = 0, None
            for row in rows:
                mark = (row["folder"], f"{champion['file']}|{champion['rating']:.6f}")
                busy = row["state"] == "running" and row["spec"].get("kind") == "neat"
                if not busy or mark in sent or (row["rating"] or 1.0) >= champion["rating"]:
                    continue
                plan = TrainingSettings.s_Load(Path(row["folder"]), "neat")
                if plan.m_get("seeds") < 1:
                    continue
                link = EvolutionRunFolder(Path(row["folder"]))
                genome = genome or self.s_Genome(Path(champion["file"]))
                if genome is not None and link.m_send_command(
                    link.CHILD, self.s_Request(genome, plan)
                ):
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
    def s_Request(genome: Any, plan: TrainingSettings) -> ManualChildRequest:
        """One original and its variants; the original is protected at first."""
        try:
            copies = min(int(plan.m_get("seeds")), int(plan.m_get("population")) // 2)
            return ManualChildRequest(
                genome, genome.key, copies, keep_generations=ChampionSeeder.PROTECTED,
                variant_step=max(1e-6, plan.m_get("seed_step") / 100.0), hand_made=False,
            )
        except Exception:
            raise
        finally:
            pass
