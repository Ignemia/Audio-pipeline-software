"""Everything that was ever trained for one of the six networks, for the window's list."""

from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.method_handover import MethodHandover
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.network_assembler import NetworkAssembler
from tools.vad_training.sound_trainer import SoundTrainer
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.training_program import TrainingProgram


class ModelHistory:
    """An entry is a folder with networks: program, title, method, values, state, kept, home.

    Trainings that have ended are read once. home is None for rounds from before there were
    programs; part names what was made inside another training.
    """

    PARTS: tuple[tuple[str, str], ...] = (
        (SoundTrainer.SMALL, "its copy"), (NetworkAssembler.GRU, "its GRU"),
    )
    OLD: str = "an earlier version"

    def __init__(self, special: SpecialistRound, store: EvolutionRunStore) -> None:
        """Bind the specialists and the reader of runs."""
        try:
            self.__m_special: SpecialistRound = special
            self.__m_store: EvolutionRunStore = store
            self.__m_ended: dict[str, dict[str, Any]] = {}
        except Exception as exc:
            raise RuntimeError("Failed to initialize ModelHistory") from exc
        finally:
            pass

    @staticmethod
    def s_When(home: StepFolder) -> int:
        """Return when a training ended, 0 before that."""
        try:
            return (home.m_path / StepFolder.DONE).stat().st_mtime_ns
        except OSError as exc:
            return AppLog.s_Expected(exc, 0)
        finally:
            pass

    def __m_entry(
        self, number: int, folder: Path, title: str, home: StepFolder | None
    ) -> dict[str, Any]:
        """Return what the list says about a folder."""
        try:
            known = self.__m_ended.get(str(folder))
            if known is not None and home is not None and known["read"] == self.s_When(home):
                return known  # not when another training has taken its place
            read = None if home is None else self.s_When(home)
            status = EvolutionRunFolder(folder).m_read_status()
            done = home.m_done() if home is not None else None
            step = home.m_step() if home is not None else None
            kind = str(status.get("kind", "hybrid"))  # of rounds without a program
            method = step.m_method.value if step is not None else kind
            if folder.name == SoundTrainer.SMALL:
                method = "hybrid"
            elif folder.name == NetworkAssembler.GRU:
                method = "gru"
            rating = (done or {}).get("rating") if home and folder == home.m_path else None
            entry = {
                "key": str(folder), "folder": folder, "home": home, "program": number,
                "title": title, "method": T.METHODS[method][0], "done": done,
                "goals": home.m_planned().m_goals if home is not None else StepGoals(),
                "values": StepGoals.s_Values(status.get("facts") or {}, rating,
                                             (done or {}).get("size")),
                "state": str(status.get("state", SpecialistRound.WAITING)),
                "failed": bool((done or {}).get("failed")),
                "kept": bool((done or {}).get("better")), "read": read,
            }
            if done is not None:
                self.__m_ended[str(folder)] = entry
            return entry
        except Exception:
            raise
        finally:
            pass

    def m_programs(self) -> dict[int, str]:
        """Return the name of every program that was ever started, by its number."""
        try:
            names = {}
            for path in self.__m_special.m_root.glob("round*"):
                digits = path.name.removeprefix("round")
                if digits.isdigit():
                    program = StepFolder.s_Json(path / StepFolder.PROGRAM) or {}
                    names[int(digits)] = str(program.get("name") or self.OLD)
            return names
        except OSError as exc:
            return AppLog.s_Expected(exc, {})
        finally:
            pass

    def m_entries(self, column: str) -> list[dict[str, Any]]:
        """Return all trainings of a network, the newest first."""
        try:
            found = []
            for number in sorted(self.m_programs(), reverse=True):
                root = self.__m_special.m_root / f"round{number}"
                homes = StepFolder.s_All(root, column)
                for home in reversed(homes):
                    title = f"Stage {home.m_stage} \u00b7 round {home.m_turn}"
                    found.append(self.__m_entry(number, home.m_path, title, home))
                    for name, words in self.PARTS:
                        part = home.m_path / name
                        if (part / EvolutionRunStore.HISTORY_FILE).is_file():
                            found.append(self.__m_entry(number, part, f"{title}, {words}", home))
                old = root / column
                if not homes and (old / EvolutionRunStore.HISTORY_FILE).is_file():
                    found.append(self.__m_entry(number, old, "The only round", None))
            return found
        except Exception:
            raise
        finally:
            pass

    def m_front(self, column: str) -> dict[str, Any] | None:
        """Return the best network of a sound, or the newest complete one of the whole."""
        try:
            folder = self.__m_special.m_folder()
            if folder is None:
                return None
            if column in TrainingProgram.SOUNDS:
                best = MethodHandover.s_Find(folder, column)
                if best is None:
                    return None
                number = int(best.parent.name.removeprefix("round"))
                return {**self.__m_entry(number, best, "Front runner", None), "kept": True}
            whole = [entry for entry in self.m_entries(column) if entry["done"] is not None
                     or entry["home"] is None]
            return {**whole[0], "title": "Front runner", "kept": True} if whole else None
        except (OSError, ValueError) as exc:
            return AppLog.s_Expected(exc, None)
        finally:
            pass

    def m_row(self, entry: dict[str, Any], column: str) -> dict[str, Any]:
        """Return the run's row, as the population and the charts need it."""
        try:
            home, folder = entry["home"], Path(entry["folder"])
            title = TrainingProgram.TITLES[TrainingProgram.COLUMNS.index(column)]
            kind = next(key for key, shown in T.METHODS.items() if shown[0] == entry["method"])
            kind = "hybrid" if kind == "join" else kind
            minutes = home.m_step().m_minutes if home is not None and home.m_step() else 0.0
            return self.__m_store.m_read_run({
                "name": f"{title}, {entry['title'].lower()}", "folder": str(folder), "kind": kind,
                "minutes": minutes,
            })
        except Exception:
            raise
        finally:
            pass
