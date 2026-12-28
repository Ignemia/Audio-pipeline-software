"""The training programs that can be picked: those that come with it and the user's own."""

import json
from pathlib import Path

from tools.app_log import AppLog
from tools.vad_training.enums import TrainingMethod as M
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.training_program import TrainingProgram


class ProgramLibrary:
    """One file per saved program. A saved one replaces a standard one of the same name."""

    FOLDER: str = "programs"
    STANDARD: str = "NEAT, then HYBRID, then GRU"
    HYBRID_ONLY: str = "HYBRID only"
    SHORT: str = "Short test"
    TRAIN_MINUTES: float = 20.0
    WHOLE_MINUTES: float = 30.0  # for the joined and for the smaller network
    RIGHT: tuple[float, float, float] = (75.0, 85.0, 92.5)  # % by stage
    SIZE: float = 30.0  # % of the joined network
    SHORT_MINUTES: float = 1.0
    SHORT_RIGHT: float = 65.0
    SHORT_ROUNDS: int = 2
    NAME_MOST: int = 60

    def __init__(self, root: Path) -> None:
        """Bind the specialists' folder; nothing is written before something is saved."""
        try:
            self.__m_folder: Path = Path(root) / self.FOLDER
        except Exception as exc:
            raise RuntimeError("Failed to initialize ProgramLibrary") from exc
        finally:
            pass

    @staticmethod
    def s_Standard(name: str) -> TrainingProgram:
        """Return a program that comes with it."""
        try:
            library, sounds = ProgramLibrary, TrainingProgram.SOUNDS
            short = name == library.SHORT
            train = library.SHORT_MINUTES if short else library.TRAIN_MINUTES
            whole = library.SHORT_MINUTES if short else library.WHOLE_MINUTES
            most = library.SHORT_ROUNDS if short else 0

            def Stage(method: M, right: float) -> dict[str, ProgramStep]:
                """All four sounds with the same method and goal, then joined as they are."""
                goals = StepGoals(m_right=library.SHORT_RIGHT if short else right)
                made = {sound: ProgramStep(method, train, goals, most) for sound in sounds}
                return {**made, TrainingProgram.JOINED: ProgramStep(M.JOIN)}

            made = TrainingProgram(name)
            first, second, third = library.RIGHT
            small = ProgramStep(M.HYBRID, whole, StepGoals(m_size=library.SIZE), most)
            if name == library.HYBRID_ONLY:
                made.m_add(Stage(M.HYBRID, first)).m_add(Stage(M.HYBRID, second))
                made.m_rows[-1][TrainingProgram.SMALL] = small
                return made
            if name not in (library.STANDARD, library.SHORT):
                raise ValueError(f"there is no program '{name}'")
            made.m_add(Stage(M.NEAT, first)).m_add(Stage(M.HYBRID, second))
            return made.m_add({
                **Stage(M.GRU, third), TrainingProgram.JOINED: ProgramStep(M.GRU, whole),
                TrainingProgram.SMALL: small,
            })
        except Exception:
            raise
        finally:
            pass

    def m_names(self) -> list[str]:
        """Return the names of all programs, the standard ones first."""
        try:
            names = [self.STANDARD, self.HYBRID_ONLY, self.SHORT]
            for path in sorted(self.__m_folder.glob("*.json")):
                try:
                    names.append(str(json.loads(path.read_text(encoding="utf-8"))["name"]))
                except (OSError, ValueError, KeyError, TypeError) as exc:
                    AppLog.s_Expected(exc, None)
                    continue  # not a program: the others can still be picked
            return list(dict.fromkeys(names))
        except OSError as exc:
            return AppLog.s_Expected(exc, [self.STANDARD, self.HYBRID_ONLY, self.SHORT])
        finally:
            pass

    def __m_path(self, name: str) -> Path:
        """Return the file of a program; names that differ get files that differ."""
        try:
            plain = "".join(sign if sign.isalnum() else f"_{ord(sign):x}_" for sign in name)
            return self.__m_folder / f"{plain}.json"
        except Exception:
            raise
        finally:
            pass

    def m_files(self) -> dict[str, bytes]:
        """Return every saved program as it is stored, by the name of its file."""
        try:
            return {path.name: EvolutionRunFolder.s_Read(path)
                    for path in sorted(self.__m_folder.glob("*.json"))}
        except OSError:
            raise
        finally:
            pass

    def m_put(self, files: dict[str, bytes]) -> bool:
        """Have exactly these files, as m_files returned them."""
        try:
            known = self.m_files()
            for name in known.keys() - files.keys():
                EvolutionRunFolder.s_Delete(self.__m_folder / name)
            for name, content in files.items():
                if known.get(name) != content:
                    self.__m_folder.mkdir(parents=True, exist_ok=True)
                    EvolutionRunFolder.s_Write(self.__m_folder / name, content)
            return files != known
        except OSError:
            raise
        finally:
            pass

    def m_load(self, name: str) -> TrainingProgram:
        """Return a program; raises ValueError when there is none or it is damaged."""
        try:
            path = self.__m_path(name)
            if path.is_file():
                raw = json.loads(path.read_text(encoding="utf-8"))
                return TrainingProgram.s_FromDict(raw)
            return self.s_Standard(name)
        except OSError as exc:
            raise ValueError(f"the program cannot be read: {exc}") from exc
        finally:
            pass

    def m_save(self, program: TrainingProgram) -> Path:
        """Keep a program under its name; raises ValueError for a name that cannot be used."""
        try:
            name = program.m_name = program.m_name.strip()
            if not 0 < len(name) <= self.NAME_MOST:
                raise ValueError(f"A name needs 1 to {self.NAME_MOST} letters.")
            self.__m_folder.mkdir(parents=True, exist_ok=True)
            text = json.dumps(program.m_to_dict(), indent=1)
            return EvolutionRunFolder.s_Write(self.__m_path(name), text.encode("utf-8"))
        except ValueError:
            raise
        finally:
            pass
